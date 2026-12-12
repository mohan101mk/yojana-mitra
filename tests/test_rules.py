import json
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from core.schemas import (
    Criterion,
    CriterionStatus,
    EducationLevel,
    EligibilityStatus,
    IncomeRange,
    KarnatakaCategory,
    Op,
    Profile,
    Scheme,
    SocialCategory,
)
from engine.rules import check, evaluate
from ingest.fetch import NotOfficialError, PoliteFetcher

FIXTURE = Path(__file__).parent / "fixtures" / "sample_scheme.json"
PASS, FAIL, UNKNOWN = CriterionStatus.PASS, CriterionStatus.FAIL, CriterionStatus.UNKNOWN


def income_rule(op: Op, value) -> Criterion:
    return Criterion(field="annual_family_income", op=op, value=value, source_text="x")


@pytest.mark.parametrize(
    "rng,op,limit,expected",
    [
        ((100000, 250000), Op.LTE, 250000, PASS),
        ((250000, 800000), Op.LTE, 250000, UNKNOWN),  # straddles the limit
        ((300000, 800000), Op.LTE, 250000, FAIL),
        ((800000, None), Op.LTE, 250000, FAIL),
        ((0, 100000), Op.LT, 100000, UNKNOWN),  # could be exactly 1L
        ((0, 99999), Op.LT, 100000, PASS),
        ((250000, 1000000), Op.GT, 250000, UNKNOWN),
        ((300000, 900000), Op.BETWEEN, [250000, 1000000], PASS),
        ((0, 100000), Op.BETWEEN, [250000, 1000000], FAIL),
        ((800000, None), Op.GTE, 250000, PASS),
    ],
)
def test_income_bracket_logic(rng, op, limit, expected):
    profile = Profile(annual_family_income=IncomeRange(low=rng[0], high=rng[1]))
    assert check(income_rule(op, limit), profile).status == expected


def test_unknown_field_is_unknown_not_fail():
    assert check(income_rule(Op.LTE, 250000), Profile()).status == UNKNOWN


def test_enum_and_bool_checks():
    p = Profile(education_level=EducationLevel.UG, passed_previous_year=True, is_year_repeater=False)
    assert check(Criterion(field="education_level", op=Op.IN, value=["ug", "pg"], source_text="x"), p).status == PASS
    assert check(Criterion(field="education_level", op=Op.EQ, value="pg", source_text="x"), p).status == FAIL
    assert check(Criterion(field="passed_previous_year", op=Op.IS_TRUE, source_text="x"), p).status == PASS
    assert check(Criterion(field="is_year_repeater", op=Op.IS_TRUE, source_text="x"), p).status == FAIL
    assert check(Criterion(field="marks_percentage", op=Op.GTE, value=60, source_text="x"), Profile(marks_percentage=72.5)).status == PASS


def test_criterion_rejects_impossible_enum_value():
    with pytest.raises(ValidationError, match="cannot be"):
        Criterion(field="karnataka_category", op=Op.EQ, value="obc", source_text="x")


def test_social_category_derived_from_karnataka_category():
    assert Profile(karnataka_category=KarnatakaCategory.CAT_2A).social_category == SocialCategory.OBC
    assert Profile(karnataka_category=KarnatakaCategory.SC).social_category == SocialCategory.SC


def test_profile_merge_rederives_category():
    p = Profile(karnataka_category=KarnatakaCategory.SC)
    merged = p.merged(Profile(karnataka_category=KarnatakaCategory.CAT_1, marks_percentage=80))
    assert merged.social_category == SocialCategory.OBC
    assert merged.marks_percentage == 80


# --- whole-scheme evaluation with alternatives (fixture mimics Vidyasiri) ---


def scheme() -> Scheme:
    return Scheme.model_validate(json.loads(FIXTURE.read_text()))


def base(**kw) -> Profile:
    return Profile(state_of_domicile="karnataka", education_level=EducationLevel.UG, **kw)


def test_cat1_under_2_5_lakh_is_eligible():
    v = evaluate(scheme(), base(karnataka_category=KarnatakaCategory.CAT_1, annual_family_income=IncomeRange(low=100000, high=250000)))
    assert v.status == EligibilityStatus.ELIGIBLE
    assert [c.description for c in v.conditions_to_confirm]  # fuzzy rule shown, not blocking


def test_cat2a_over_1_lakh_is_not_eligible():
    v = evaluate(scheme(), base(karnataka_category=KarnatakaCategory.CAT_2A, annual_family_income=IncomeRange(low=100001, high=250000)))
    assert v.status == EligibilityStatus.NOT_ELIGIBLE


def test_unknown_category_needs_info_and_asks_category():
    v = evaluate(scheme(), base(annual_family_income=IncomeRange(low=0, high=100000)))
    assert v.status == EligibilityStatus.NEEDS_INFO
    assert "karnataka_category" in v.missing_fields


def test_sc_student_fails_every_alternative():
    v = evaluate(scheme(), base(karnataka_category=KarnatakaCategory.SC, annual_family_income=IncomeRange(low=0, high=50000)))
    assert v.status == EligibilityStatus.NOT_ELIGIBLE
    assert v.missing_fields == set()


def test_required_rule_failure_wins():
    v = evaluate(scheme(), Profile(state_of_domicile="karnataka", education_level=EducationLevel.CLASS_5))
    assert v.status == EligibilityStatus.NOT_ELIGIBLE


# --- fetcher ---------------------------------------------------------------


def test_fetcher_refuses_non_government_urls():
    with pytest.raises(NotOfficialError):
        PoliteFetcher().get("https://www.buddy4study.com/")


def test_fetcher_refuses_redirect_off_government():
    def handler(request):
        if request.url.host == "ssp.karnataka.gov.in":
            return httpx.Response(302, headers={"location": "https://example.com/"})
        return httpx.Response(200, text="elsewhere")

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    with pytest.raises(NotOfficialError, match="redirected"):
        PoliteFetcher(client=client).get("https://ssp.karnataka.gov.in/")


def test_fetcher_waits_between_requests_to_same_host():
    waits = []
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="ok")))
    f = PoliteFetcher(min_interval=5, client=client, sleep=waits.append)
    f.get("https://ssp.karnataka.gov.in/a")
    f.get("https://ssp.karnataka.gov.in/b")
    assert len(waits) == 1 and waits[0] > 4


def test_blocking_condition_keeps_needs_info_until_confirmed():
    from core.schemas import CriterionStatus, FuzzyCriterion, FuzzyResult, SchemeVerdict
    cond = FuzzyCriterion(description="Child of HIV-affected parents", source_text="x", blocking=True)
    unknown = SchemeVerdict.from_results("s", [], [FuzzyResult(criterion=cond, status=CriterionStatus.UNKNOWN)])
    assert unknown.status.value == "needs_info"
    confirmed = SchemeVerdict.from_results("s", [], [FuzzyResult(criterion=cond, status=CriterionStatus.PASS)])
    assert confirmed.status.value == "eligible"
    soft = FuzzyCriterion(description="Must have a FRUITS ID", source_text="y")
    assert SchemeVerdict.from_results("s", [], [FuzzyResult(criterion=soft, status=CriterionStatus.UNKNOWN)]).status.value == "eligible"
