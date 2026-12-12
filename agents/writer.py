"""Writer (LLM, fast tier) and Verifier (code).

The writer turns the structured results into a short, warm reply in the
user's language. The verifier checks that reply: every number and date in it
must appear in the facts we gave the writer, and it may only name schemes we
gave it. If the check fails, the writer is asked once more; then we fall
back to a safe template. The results themselves are shown as cards by the
UI, straight from the data, so the reply never has to carry the facts alone.
"""

from __future__ import annotations

import re

from pydantic import BaseModel

from core.llm import LLM, LLMError

SYSTEM = """You write replies for Yojana Mitra, a helper for Karnataka government scholarships.
Write 2 to 4 short sentences in {language_name}, warm and plain, for a student or parent.
Use ONLY the facts given. Do not add amounts, dates, percentages, scheme names or rules that are not in the facts.
The detailed results appear as cards below your message, so summarise, don't list everything.
If there are questions to ask, end by inviting the user to answer them (they appear as buttons).
Never promise the user will get the scholarship; say they appear to qualify based on the official rules.
No markdown headings, no bullet lists."""


class WriterFacts(BaseModel):
    language: str
    intent: str
    need: str = ""
    eligible: list[dict] = []  # name, benefit, deadline
    almost: list[dict] = []  # name, missing
    questions: list[str] = []
    eligible_count: int = 0
    almost_count: int = 0
    not_eligible_count: int = 0
    total_checked: int = 0
    off_topic: bool = False
    scheme_not_found: str | None = None


_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def verify(reply: str, facts: WriterFacts, scheme_names: list[str]) -> list[str]:
    """Problems found in the reply; empty means it's safe to show."""
    problems = []
    allowed = set(_NUM.findall(facts.model_dump_json()))
    for n in _NUM.findall(reply):
        if n not in allowed:
            problems.append(f"number not in facts: {n}")
    given = {f["name"].lower() for f in facts.eligible + facts.almost}
    for name in scheme_names:
        if name.lower() in reply.lower() and name.lower() not in given:
            problems.append(f"mentions scheme not in results: {name}")
    if not reply.strip():
        problems.append("empty reply")
    return problems


def template_reply(f: WriterFacts) -> str:
    kn = f.language == "kn"
    if f.off_topic:
        return ("ನಾನು ಕರ್ನಾಟಕದ ಸರ್ಕಾರಿ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ. ವಿದ್ಯಾರ್ಥಿಯ ಬಗ್ಗೆ ಹೇಳಿ, ಸೂಕ್ತ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕುತ್ತೇನೆ."
                if kn else "I can only help with Karnataka government scholarships. Tell me about the student and I'll find schemes that fit.")
    parts = []
    n_yes = f.eligible_count or len(f.eligible)
    n_maybe = f.almost_count or len(f.almost)
    if n_yes:
        parts.append(f"ಅಧಿಕೃತ ನಿಯಮಗಳ ಪ್ರಕಾರ ನೀವು {n_yes} ಯೋಜನೆಗಳಿಗೆ ಅರ್ಹರಾಗಿರುವಂತೆ ಕಾಣುತ್ತದೆ." if kn
                     else f"Based on the official rules, you appear to qualify for {n_yes} scheme{'s' if n_yes != 1 else ''}.")
    if n_maybe:
        parts.append(f"ಇನ್ನೂ {n_maybe} ಯೋಜನೆಗಳಿಗೆ ಸ್ವಲ್ಪ ಹೆಚ್ಚು ಮಾಹಿತಿ ಬೇಕು." if kn
                     else f"{n_maybe} more could fit once I know a little more.")
    if not n_yes and not n_maybe:
        parts.append("ಈ ಮಾಹಿತಿಯ ಪ್ರಕಾರ ಯಾವುದೇ ಯೋಜನೆ ಹೊಂದುತ್ತಿಲ್ಲ." if kn
                     else "With what you've told me, none of the schemes fit yet.")
    if f.questions:
        parts.append("ಕೆಳಗಿನ ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಿ." if kn else "Please answer the questions below.")
    return " ".join(parts)


async def write_reply(llm: LLM | None, facts: WriterFacts, scheme_names: list[str]) -> tuple[str, list[str], bool]:
    """Returns (reply, problems_found, used_template)."""
    if llm is None:
        return template_reply(facts), [], True
    system = SYSTEM.format(language_name="Kannada" if facts.language == "kn" else "English")
    prompt = f"Facts (JSON):\n{facts.model_dump_json(indent=1)}"
    all_problems: list[str] = []
    for attempt in range(2):
        try:
            reply = (await llm.text(prompt, system=system, agent="writer")).strip()
        except LLMError as exc:
            all_problems.append(f"writer failed: {exc}")
            break
        problems = verify(reply, facts, scheme_names)
        if not problems:
            return reply, all_problems, False
        all_problems += problems
        prompt += f"\n\nYour previous reply had problems: {problems}. Rewrite using only the facts."
    return template_reply(facts), all_problems, True
