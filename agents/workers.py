"""The deterministic agents: no LLM, so they're instant and always agree with
the official rules.

- search_group:   one per department group; drops schemes a known fact rules out
- check_scheme:   one per candidate; full verdict incl. alternative rule groups
- clarify:        picks the fewest questions that settle the most schemes
- rank:           orders eligible schemes by the user's focus and deadline
- collect_documents: merges and de-duplicates documents across matches
"""

from __future__ import annotations

from collections import Counter
from datetime import date

from pydantic import BaseModel

from core.documents import Document, documents_for
from core.schemas import (
    CriterionStatus,
    EligibilityStatus,
    FuzzyResult,
    Profile,
    Scheme,
    SchemeVerdict,
)
from engine.catalog import Catalog, focus_tags
from engine.questions import (
    BASE_PRIORITY,
    PRE_DEGREE_LEVELS,
    QUESTIONS,
    SCHOOL_LEVELS,
    STANDARD_CHECK_FIELDS,
    Question,
    question_for,
)
from engine.rules import check, evaluate


def search_group(catalog: Catalog, group: str, profile: Profile) -> list[Scheme]:
    """Candidates in this group that no required rule already rules out."""
    out = []
    for s in catalog.in_group(group):
        if any(check(c, profile).status == CriterionStatus.FAIL for c in s.criteria):
            continue
        out.append(s)
    return out


def check_scheme(scheme: Scheme, profile: Profile, fuzzy: list[FuzzyResult] | None = None) -> SchemeVerdict:
    return evaluate(scheme, profile, fuzzy)


class Clarification(BaseModel):
    questions: list[Question]
    unlocks: dict[str, int]  # field -> how many undecided schemes it could settle


def clarify(verdicts: list[SchemeVerdict], profile: Profile, max_questions: int = 3, asked: set[str] | None = None) -> Clarification:
    asked = asked or set()
    counts: Counter[str] = Counter()
    for v in verdicts:
        if v.status == EligibilityStatus.NEEDS_INFO:
            counts.update(f for f in v.missing_fields if f in QUESTIONS and getattr(profile, f) is None)
    # Ask about the residence before the hostel type, and disability before its percentage.
    if "in_government_hostel" in counts and profile.residence is None:
        counts["residence"] += counts.pop("in_government_hostel")
    if "disability_percentage" in counts and profile.has_disability is None:
        counts["has_disability"] += counts.pop("disability_percentage")
    if profile.residence is not None and profile.residence.value == "day_scholar":
        counts.pop("in_government_hostel", None)
    # Seat type: never for school students; for PUC/ITI/diploma ask the
    # school or college type first, since a government college settles it.
    level = profile.education_level.value if profile.education_level else None
    if level in SCHOOL_LEVELS:
        counts.pop("admission_quota", None)
    elif level in PRE_DEGREE_LEVELS and profile.institution_type is None and "admission_quota" in counts:
        counts["institution_type"] += counts.pop("admission_quota")
    if "standard_checks" not in asked:
        combined = sum(counts.pop(f, 0) for f in STANDARD_CHECK_FIELDS)
        if combined:
            counts["standard_checks"] = combined

    def order(f: str) -> tuple[int, int, int]:
        base = BASE_PRIORITY.index(f) if f in BASE_PRIORITY else len(BASE_PRIORITY)
        return (f in asked, -counts[f], base)

    fields = sorted(counts, key=order)[:max_questions]
    return Clarification(questions=[question_for(f, profile) for f in fields], unlocks={f: counts[f] for f in fields})


def implied_answers(profile: Profile) -> Profile:
    """Facts that follow from other facts, so we don't ask them."""
    updates: dict = {}
    if profile.residence is not None and profile.residence.value == "day_scholar" and profile.in_government_hostel is None:
        updates["in_government_hostel"] = False
    if profile.has_disability is False and profile.disability_percentage is None:
        updates["disability_percentage"] = 0
    # Government schools, PU colleges, ITIs and polytechnics have no paid
    # management or COMEDK/NRI quota: every seat there is a regular seat.
    level = profile.education_level.value if profile.education_level else None
    if (profile.admission_quota is None and profile.institution_type is not None
            and profile.institution_type.value == "government" and level in SCHOOL_LEVELS | PRE_DEGREE_LEVELS):
        updates["admission_quota"] = "government"
    return profile.merged(Profile(**updates)) if updates else profile


class Ranked(BaseModel):
    scheme_id: str
    score: float
    reasons: list[str]


def rank(schemes: list[Scheme], focus: list[str], today: date | None = None) -> list[Ranked]:
    today = today or date.today()
    out = []
    for s in schemes:
        score, reasons = 0.0, []
        matched = focus_tags(s) & set(focus)
        if matched:
            score += 10 * len(matched)
            reasons.append("matches: " + ", ".join(sorted(matched)))
        if s.deadline:
            days = (s.deadline - today).days
            if days < 0:
                score -= 50
                reasons.append("deadline passed")
            elif days <= 30:
                score += 5
                reasons.append(f"closes in {days} days")
        out.append(Ranked(scheme_id=s.id, score=score, reasons=reasons))
    return sorted(out, key=lambda r: (-r.score, r.scheme_id))


def collect_documents(schemes: list[Scheme]) -> list[tuple[Document, list[str]]]:
    """Each document once, with the ids of the schemes that need it."""
    needed: dict[str, list[str]] = {}
    for s in schemes:
        for code in s.documents:
            needed.setdefault(code, []).append(s.id)
    return [(d, needed[d.code]) for d in documents_for(list(needed))]
