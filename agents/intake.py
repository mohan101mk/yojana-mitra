"""Intake agent (LLM, fast tier): reads the user's message and pulls out facts
for the profile, what kind of visit this is, and the language to reply in."""

from __future__ import annotations

import re
from enum import Enum

from pydantic import BaseModel, Field

from core.llm import LLM
from core.schemas import Profile
from ingest.extract import field_guide


class Intent(str, Enum):
    NEED = "need"  # "fees are too high, need help"
    DISCOVERY = "discovery"  # "what scholarships can I get?"
    SPECIFIC_SCHEME = "specific_scheme"  # "am I eligible for Vidyasiri?"
    HOW_TO_APPLY = "how_to_apply"  # "what documents for ...?"
    ANSWER = "answer"  # just answering our question ("2nd PUC", "SC")
    OFF_TOPIC = "off_topic"


class Focus(str, Enum):
    FEES = "fees"
    HOSTEL_FOOD = "hostel_food"
    STIPEND = "stipend"
    MERIT_AWARD = "merit_award"


class IntakeResult(BaseModel):
    profile_update: Profile = Field(default_factory=Profile, description="Only facts the user stated or clearly implied")
    intent: Intent
    language: str = Field(description='"kn" if the user writes in Kannada (script or transliterated), else "en"')
    need: str = Field(default="", description="The user's need in a few English words, if any")
    focus: list[Focus] = Field(default_factory=list, description="Kinds of help the user is asking for")
    scheme_query: str | None = Field(default=None, description="Scheme name the user asks about, if any")


SYSTEM = """You are the intake step of a Karnataka government scholarship finder.
Extract facts about the STUDENT from the latest message. Rules:
- Only include facts that are stated or clearly implied. Never guess. Leave everything else null.
- "my daughter" -> gender female, for_whom other. "I am in 2nd PUC" -> education_level puc_2, for_whom self.
- Engineering/BE/BTech -> education_level ug (unless diploma/masters is said), course_stream engineering.
  MBBS/BDS/nursing -> course_stream medical. BA/BSc/BCom -> education_level ug, course_stream general.
  "8th standard" -> class_8. SSLC -> class_10.
- Caste words: SC/Dalit -> karnataka_category sc; ST -> st; "OBC" alone is ambiguous -> leave null;
  "2A", "category 2A", "3B" -> cat_2a, cat_3b; "Category 1" -> cat_1. Muslim usually cat_2b but only set
  religion unless the category is stated.
- Income: "1.2 lakh" -> {{"low":120000,"high":120000}}; "below 2 lakh" -> {{"low":0,"high":200000}};
  "around 3 lakh" -> {{"low":300000,"high":300000}}.
- Parent is a farmer / construction worker / weaver / fisherman / taxi driver / soldier -> parent_occupation.
- Live in Karnataka / Bengaluru / any Karnataka district -> state_of_domicile karnataka.
- intent: need (asks for help with a problem), discovery (what can I get), specific_scheme (names a scheme),
  how_to_apply (documents / steps / where to apply), answer (only answering a question), off_topic.
- The conversation so far is context only; extract from the LATEST message.
Profile fields:
{fields}
"""

_KANNADA = re.compile(r"[ಀ-೿]")


async def run_intake(llm: LLM, message: str, history: list[str], profile: Profile) -> IntakeResult:
    context = "\n".join(f"- {h}" for h in history[-6:]) or "(none)"
    known = profile.model_dump_json(exclude_none=True)
    prompt = f"Conversation so far:\n{context}\n\nAlready known profile: {known}\n\nLatest message:\n{message}"
    result = await llm.structured(prompt, IntakeResult, system=SYSTEM.format(fields=field_guide()), agent="intake")
    if _KANNADA.search(message):
        result.language = "kn"
    if result.language not in ("en", "kn"):
        result.language = "en"
    return result
