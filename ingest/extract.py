"""Turn SSP eligibility tables into structured Scheme files.

    python -m ingest.extract            # all schemes, cached per scheme
    python -m ingest.extract --force    # ignore the cache

The smart-tier model converts each official eligibility table into rules.
Everything that can be decided without a model is done in code: deadlines,
links, documents, and the class-level rule implied by SSP's pre/post-matric
listing. Every rule must quote its source row; rules whose quote isn't found
in the official text are dropped and reported for review.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import typing
from datetime import date
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from core.documents import COMMON_DOCUMENTS
from core.events import EventBus
from core.llm import LLM, LLMError, Tier, from_env
from core.schemas import (
    POST_MATRIC_LEVELS,
    PRE_MATRIC_LEVELS,
    Criterion,
    FuzzyCriterion,
    Op,
    Profile,
    Scheme,
    SchemeLevel,
    SourceRow,
    StudyLevel,
)
from ingest.ssp import (
    RAW_DIR,
    SSP_ELIGIBILITY,
    SSP_HOME,
    SSPScheme,
    load_eligibility,
    load_scheme_list,
    parse_deadlines,
    parse_kannada_list,
)

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "extracted"
SCHEMES_DIR = ROOT / "data" / "schemes"
ACADEMIC_YEAR = "2026-27"

# Fields the extractor may use. Identity/session fields are left out.
EXTRACTABLE_FIELDS = [f for f in Profile.model_fields if f not in {"for_whom", "district", "age", "social_category"}]


class Extraction(BaseModel):
    name: str = Field(description="Clean English scheme name")
    summary: str = Field(description="One plain-English sentence: who it is for and what it gives")
    summary_kn: str = Field(description="The same sentence in simple Kannada")
    benefit: str = Field(description="Type of support as stated in the source, e.g. 'Fee reimbursement'. No amounts unless stated.")
    benefit_kn: str
    criteria: list[Criterion] = Field(description="Rules that must ALL pass")
    alternatives: list[list[Criterion]] = Field(
        default_factory=list,
        description="Only for category-dependent rules: groups where at least ONE group must fully pass",
    )
    fuzzy_criteria: list[FuzzyCriterion] = Field(
        default_factory=list, description="Rules that cannot be expressed with the profile fields"
    )


def field_guide() -> str:
    lines = []
    for name in EXTRACTABLE_FIELDS:
        info = Profile.model_fields[name]
        ann = info.annotation
        args = [a for a in typing.get_args(ann) if a is not type(None)]
        kind = args[0] if args else ann
        if isinstance(kind, type) and issubclass(kind, Enum):
            desc = "one of " + ", ".join(m.value for m in kind)
        elif kind is bool:
            desc = "true/false (use op is_true / is_false)"
        elif name == "annual_family_income":
            desc = "rupees; use lt/lte/gt/gte/between with numbers, e.g. 2.5 lakh = 250000"
        else:
            desc = getattr(kind, "__name__", str(kind))
        note = f" ({info.description})" if info.description else ""
        lines.append(f"- {name}: {desc}{note}")
    return "\n".join(lines)


SYSTEM = """You convert official Karnataka scholarship eligibility tables into structured rules.
Be exact and conservative:
- Use only what the table says. Never add rules, amounts or conditions that are not stated.
- source_text must be copied word for word from one row's description (a short exact substring is fine).
- If a row says "All" or places no restriction, produce no rule for it.
- If a rule cannot be expressed with the fields below, put it in fuzzy_criteria (with a Kannada description).
- Rows like "Entry of OTR Number" are application steps, not eligibility: skip them.
- "OBC category" on this portal means Karnataka backward classes: karnataka_category in [cat_1, cat_2a, cat_2b, cat_3a, cat_3b].
- Minority students: religion in [muslim, christian, sikh, buddhist, jain, parsi].
- When a limit depends on the category (e.g. "2.5 lakh for Category 1, 1 lakh for others"), put the
  category + its limits in `alternatives`, one group per category set, and keep shared rules in `criteria`.
- "Promoted to present year" / "passed in all subjects" -> passed_previous_year is_true.
- "Year repeater: Not eligible" -> is_year_repeater is_false.
- "Not allotted hostel seat in SC/ST/OBC/Minority hostels" -> in_government_hostel is_false.
- Excluded seat types (Management, ComedK, NRI, private seat) -> admission_quota not_in [...].
- Excluded evening college / KSOU -> is_evening_or_distance_course is_false.
- Class ranges for school students -> education_level in [class_N, ...]; PUC = puc_1/puc_2.
Allowed fields:
{fields}
Allowed ops: eq, ne, in, not_in, lt, lte, gt, gte, between, is_true, is_false.
"""


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return "-".join(s.split("-")[:6]) or "scheme"


def build_prompt(s: SSPScheme, rows_en: list[dict], rows_kn: list[dict], description_kn: str) -> str:
    table = "\n".join(f"- {r['EligibilityName']}: {r['EligibilityDescription']}" for r in rows_en)
    table_kn = "\n".join(f"- {r['EligibilityName']}: {r['EligibilityDescription']}" for r in rows_kn)
    return (
        f"Scheme: {s.name}\nDepartment: {s.department}\n"
        f"Listed under: {'Prematric (Class 1 to 10)' if s.level == 'pre_matric' else 'Postmatric (Class 11 and above)'}\n"
        f"Official Kannada description: {description_kn}\n\n"
        f"Eligibility table (English):\n{table}\n\nEligibility table (Kannada):\n{table_kn}"
    )


def check_quotes(ex: Extraction, rows_en: list[dict]) -> tuple[Extraction, list[str]]:
    """Drop rules whose source_text isn't in the official English rows."""
    corpus = _norm_text(" ".join(f"{r['EligibilityName']}: {r['EligibilityDescription']}" for r in rows_en))
    issues: list[str] = []

    def ok(c: Criterion | FuzzyCriterion) -> bool:
        if _norm_text(c.source_text) in corpus:
            return True
        issues.append(f"dropped rule, quote not in source: {c.source_text!r}")
        return False

    groups = [[c for c in g if ok(c)] for g in ex.alternatives]
    if any(len(g) != len(og) for g, og in zip(groups, ex.alternatives)):
        issues.append("an alternative group lost rules; alternatives dropped entirely for safety")
        groups = []
    return ex.model_copy(update={
        "criteria": [c for c in ex.criteria if ok(c)],
        "alternatives": groups,
        "fuzzy_criteria": [f for f in ex.fuzzy_criteria if ok(f)],
    }), issues


def level_rule(s: SSPScheme, ex: Extraction) -> list[Criterion]:
    """SSP lists every scheme as pre-matric or post-matric. If the model gave no
    class rule, add the one implied by that listing."""
    if any(c.field == "education_level" for c in [*ex.criteria, *(c for g in ex.alternatives for c in g)]):
        return []
    if s.level == "pre_matric":
        return [Criterion(field="education_level", op=Op.IN, value=[l.value for l in PRE_MATRIC_LEVELS],
                          source_text="Listed on SSP under Prematric (Class 1 to 10)")]
    return [Criterion(field="education_level", op=Op.IN, value=[l.value for l in POST_MATRIC_LEVELS],
                      source_text="Listed on SSP under Postmatric (Class 11 and above)")]


def documents_for(rows_en: list[dict], rules: list[Criterion]) -> list[str]:
    docs = list(COMMON_DOCUMENTS)
    fields = {c.field for c in rules}
    if any("OTR" in r["EligibilityName"] and "mandatory" in r["EligibilityDescription"].lower() for r in rows_en):
        docs.append("nsp_otr")
    if fields & {"karnataka_category", "social_category", "is_nt_snt", "religion", "community"}:
        docs.append("caste_certificate")
    if "annual_family_income" in fields:
        docs.append("income_certificate")
    if "has_disability" in fields or "disability_percentage" in fields:
        docs.append("udid")
    if any(c.field == "parent_occupation" and "unclean_occupation" in str(c.value) for c in rules):
        docs.append("unclean_occupation_certificate")
    return docs


def is_central(name: str) -> bool:
    return bool(re.search(r"\(GoI\)|Central|Yasasvi|Yashasvi", name, re.I))


async def extract_one(llm: LLM, s: SSPScheme, kn: dict, deadlines: dict, force: bool) -> tuple[Scheme | None, list[str]]:
    key = f"{s.metric_type}-{s.scheme_id}"
    rows_en, rows_kn = load_eligibility(s, "en-US"), load_eligibility(s, "kn-IN")
    if not rows_en:
        return None, ["no eligibility table on SSP; skipped"]
    description_kn, dept_kn = kn.get((s.scheme_id, s.metric_type), (None, None))

    cache = CACHE_DIR / f"{key}.json"
    if cache.exists() and not force:
        ex = Extraction.model_validate_json(cache.read_text(encoding="utf-8"))
    else:
        prompt = build_prompt(s, rows_en, rows_kn, description_kn or "")
        ex = await llm.structured(prompt, Extraction, system=SYSTEM.format(fields=field_guide()), agent=f"extract:{key}")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(ex.model_dump_json(indent=2), encoding="utf-8")

    ex, issues = check_quotes(ex, rows_en)
    criteria = [*level_rule(s, ex), *ex.criteria]
    rules = [*criteria, *(c for g in ex.alternatives for c in g)]
    deadline = deadlines.get((s.level, s.department))
    by_name_kn = {r["EligibilityName"]: r for r in rows_kn}
    source_rows = [
        SourceRow(
            name_en=r["EligibilityName"],
            description_en=r["EligibilityDescription"],
            name_kn=(rows_kn[i]["EligibilityName"] if i < len(rows_kn) else None),
            description_kn=(rows_kn[i]["EligibilityDescription"] if i < len(rows_kn) else None),
        )
        for i, r in enumerate(rows_en)
    ]
    del by_name_kn
    scheme = Scheme(
        id=f"ssp-{'pre' if s.level == 'pre_matric' else 'post'}-{s.scheme_id}-{slugify(ex.name)}",
        name=ex.name,
        name_kn=description_kn,
        description_kn=description_kn,
        level=SchemeLevel.CENTRAL if is_central(s.name) else SchemeLevel.STATE,
        study_level=StudyLevel(s.level),
        department=s.department,
        department_kn=dept_kn,
        states=["karnataka"],
        summary=ex.summary,
        summary_kn=ex.summary_kn,
        benefit=ex.benefit,
        benefit_kn=ex.benefit_kn,
        criteria=criteria,
        alternatives=ex.alternatives,
        fuzzy_criteria=ex.fuzzy_criteria,
        documents=documents_for(rows_en, rules),
        source_rows=source_rows,
        apply_url=SSP_HOME,
        source_urls=[f"{SSP_ELIGIBILITY}?scheme_id={s.scheme_id}&lang=en-US&MetricType={s.metric_type}", SSP_HOME],
        ssp_scheme_id=key,
        academic_year=ACADEMIC_YEAR,
        deadline=date.fromisoformat(deadline) if deadline else None,
        last_verified=date.today(),
        verified_by_human=False,
    )
    return scheme, issues


async def run(force: bool = False, only: set[str] | None = None) -> None:
    bus = EventBus()
    llm = from_env(events=bus, tier=Tier.SMART)
    kn = parse_kannada_list((RAW_DIR / "schemes_page.html").read_text(encoding="utf-8"))
    deadlines = parse_deadlines((RAW_DIR / "homepage.html").read_text(encoding="utf-8"))
    schemes = [s for s in load_scheme_list() if not only or f"{s.metric_type}-{s.scheme_id}" in only]
    SCHEMES_DIR.mkdir(parents=True, exist_ok=True)

    report: dict[str, list[str]] = {}

    async def one(s: SSPScheme) -> None:
        key = f"{s.metric_type}-{s.scheme_id}"
        try:
            scheme, issues = await extract_one(llm, s, kn, deadlines, force)
        except (LLMError, ValidationError) as exc:
            report[key] = [f"FAILED: {str(exc)[:300]}"]
            print(f"  FAIL {key} {s.name}", file=sys.stderr)
            return
        if scheme is not None:
            (SCHEMES_DIR / f"{scheme.id}.json").write_text(scheme.model_dump_json(indent=2), encoding="utf-8")
        if issues:
            report[key] = issues
        print(f"  ok   {key} {s.name[:60]} {'(' + str(len(issues)) + ' issues)' if issues else ''}", file=sys.stderr)

    await asyncio.gather(*(one(s) for s in schemes))
    (ROOT / "data" / "extraction_report.json").write_text(json.dumps(dict(sorted(report.items())), indent=2, ensure_ascii=False), encoding="utf-8")
    calls = [e.payload for e in bus.events]
    print(f"{len(calls)} model calls, {sum(c['input_tokens'] for c in calls)} in / {sum(c['output_tokens'] for c in calls)} out tokens", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", nargs="*", help="keys like 2-29")
    args = ap.parse_args()
    asyncio.run(run(force=args.force, only=set(args.only) if args.only else None))
