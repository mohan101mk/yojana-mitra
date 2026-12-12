"""Pure-code rule checker: no LLM, deterministic, fast.

Unknown profile values give UNKNOWN, never FAIL. Income is a bracket, so
`income <= 2.5L` is PASS for "1L-2.5L", FAIL for "2.5L-8L"... except that a
bracket straddling the limit stays UNKNOWN.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from core.schemas import (
    Criterion,
    CriterionResult,
    CriterionStatus,
    FuzzyResult,
    IncomeRange,
    Op,
    Profile,
    Scheme,
    SchemeVerdict,
)

PASS, FAIL, UNKNOWN = CriterionStatus.PASS, CriterionStatus.FAIL, CriterionStatus.UNKNOWN


def _norm(v: Any) -> Any:
    if isinstance(v, Enum):
        v = v.value
    if isinstance(v, str):
        return v.strip().lower()
    return v


def _range_check(r: IncomeRange, op: Op, x: Any) -> CriterionStatus:
    low, high = r.low, r.high  # high None = unbounded
    if op == Op.LTE:
        if high is not None and high <= x:
            return PASS
        return FAIL if low > x else UNKNOWN
    if op == Op.LT:
        if high is not None and high < x:
            return PASS
        return FAIL if low >= x else UNKNOWN
    if op == Op.GTE:
        if low >= x:
            return PASS
        return FAIL if high is not None and high < x else UNKNOWN
    if op == Op.GT:
        if low > x:
            return PASS
        return FAIL if high is not None and high <= x else UNKNOWN
    if op == Op.BETWEEN:
        a, b = x
        if low >= a and high is not None and high <= b:
            return PASS
        if (high is not None and high < a) or low > b:
            return FAIL
        return UNKNOWN
    return UNKNOWN


def _scalar_check(v: Any, op: Op, x: Any) -> CriterionStatus:
    ok: bool
    if op == Op.EQ:
        ok = v == _norm(x)
    elif op == Op.NE:
        ok = v != _norm(x)
    elif op == Op.IN:
        ok = v in {_norm(i) for i in x}
    elif op == Op.NOT_IN:
        ok = v not in {_norm(i) for i in x}
    elif op == Op.LT:
        ok = v < x
    elif op == Op.LTE:
        ok = v <= x
    elif op == Op.GT:
        ok = v > x
    elif op == Op.GTE:
        ok = v >= x
    elif op == Op.BETWEEN:
        ok = x[0] <= v <= x[1]
    elif op == Op.IS_TRUE:
        ok = v is True
    elif op == Op.IS_FALSE:
        ok = v is False
    else:  # pragma: no cover
        return UNKNOWN
    return PASS if ok else FAIL


def check(criterion: Criterion, profile: Profile) -> CriterionResult:
    raw = getattr(profile, criterion.field)
    if raw is None:
        return CriterionResult(criterion=criterion, status=UNKNOWN, user_value=None, note="not known yet")
    if isinstance(raw, IncomeRange):
        status = _range_check(raw, criterion.op, criterion.value)
        shown = raw.model_dump()
    else:
        value = _norm(raw)
        try:
            status = _scalar_check(value, criterion.op, criterion.value)
        except TypeError:  # e.g. comparing a string with a number: a data bug, not a user failure
            status = UNKNOWN
        shown = value
    return CriterionResult(criterion=criterion, status=status, user_value=shown)


def evaluate(scheme: Scheme, profile: Profile, fuzzy_results: list[FuzzyResult] | None = None) -> SchemeVerdict:
    """Check every rule of a scheme. Fuzzy rules default to UNKNOWN (shown as
    conditions to confirm) unless an agent has judged them."""
    if fuzzy_results is None:
        fuzzy_results = [FuzzyResult(criterion=f, status=UNKNOWN) for f in scheme.fuzzy_criteria]
    return SchemeVerdict.from_results(
        scheme.id,
        results=[check(c, profile) for c in scheme.criteria],
        alternative_results=[[check(c, profile) for c in group] for group in scheme.alternatives],
        fuzzy_results=fuzzy_results,
    )
