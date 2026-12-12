"""Condition judge (LLM, fast tier): for conditions that rules can't express
(e.g. "only 2 boy children per family"), decide from what the user actually
said. Defaults to UNKNOWN; marks FAIL only on clear evidence."""

from __future__ import annotations

from pydantic import BaseModel

from core.llm import LLM
from core.schemas import CriterionStatus, FuzzyResult, Scheme


class Judgement(BaseModel):
    key: str
    status: CriterionStatus
    reasoning: str = ""


class Judgements(BaseModel):
    judgements: list[Judgement]


SYSTEM = """You check scholarship conditions against what a user has said.
For each condition reply pass, fail or unknown:
- pass: the user's words clearly show the condition is met.
- fail: the user's words clearly show it is NOT met.
- unknown: anything else. This is the default. Never assume.
Keep reasoning to one short sentence."""


async def judge_conditions(llm: LLM, schemes: list[Scheme], user_messages: list[str]) -> dict[str, list[FuzzyResult]]:
    """One batched call for all schemes' fuzzy conditions. Returns results per scheme id."""
    items = {f"{s.id}#{i}": (s, f) for s in schemes for i, f in enumerate(s.fuzzy_criteria)}
    defaults = {s.id: [FuzzyResult(criterion=f, status=CriterionStatus.UNKNOWN) for f in s.fuzzy_criteria] for s in schemes}
    said = "\n".join(f"- {m}" for m in user_messages if m.strip())
    if not items or not said:
        return defaults

    conditions = "\n".join(f"{k}: {f.description}" for k, (_, f) in items.items())
    prompt = f"What the user said:\n{said}\n\nConditions (key: condition):\n{conditions}"
    out = await llm.structured(prompt, Judgements, system=SYSTEM, agent="condition-judge")

    results = {sid: list(rs) for sid, rs in defaults.items()}
    for j in out.judgements:
        if j.key not in items:
            continue
        scheme, crit = items[j.key]
        idx = int(j.key.rsplit("#", 1)[1])
        results[scheme.id][idx] = FuzzyResult(criterion=crit, status=j.status, reasoning=j.reasoning)
    return results
