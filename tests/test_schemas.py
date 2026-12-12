import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from core.schemas import (
    Criterion,
    CriterionResult,
    CriterionStatus,
    EligibilityStatus,
    EducationLevel,
    IncomeRange,
    Op,
    Profile,
    Scheme,
    SchemeVerdict,
    is_official_url,
)
from ingest.sources import SOURCES

FIXTURE = Path(__file__).parent / "fixtures" / "sample_scheme.json"


def load_fixture() -> dict:
    return json.loads(FIXTURE.read_text())


# --- official URLs ---------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://ssp.postmatric.karnataka.gov.in/CA/",
        "https://scholarships.gov.in/",
        "https://www.myscheme.gov.in/schemes/vfas",
        "http://sw.kar.nic.in/",
    ],
)
def test_official_urls_accepted(url):
    assert is_official_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.buddy4study.com/article/ssp-scholarship",
        "https://gov.in.example.com/",  # gov.in inside another domain
        "https://fakegov.in/",  # ends with "gov.in" but isn't a subdomain
        "ftp://scholarships.gov.in/",
        "not a url",
    ],
)
def test_unofficial_urls_rejected(url):
    assert not is_official_url(url)


def test_source_registry_is_official():
    assert SOURCES and all(is_official_url(s.url) for s in SOURCES)


# --- scheme ----------------------------------------------------------------


def test_fixture_scheme_loads():
    scheme = Scheme.model_validate(load_fixture())
    assert scheme.states == ["karnataka"]
    assert scheme.fields_used() == {"state_of_domicile", "education_level", "annual_family_income", "karnataka_category"}
    assert scheme.verified_by_human is False


def test_scheme_rejects_aggregator_source():
    data = load_fixture()
    data["source_urls"] = ["https://www.buddy4study.com/article/vidyasiri-scholarship"]
    with pytest.raises(ValidationError, match="official"):
        Scheme.model_validate(data)


def test_scheme_rejects_unofficial_apply_url():
    data = load_fixture()
    data["apply_url"] = "https://example.com/apply"
    with pytest.raises(ValidationError, match="official"):
        Scheme.model_validate(data)


def test_scheme_id_must_be_slug():
    data = load_fixture()
    data["id"] = "Post Matric SC"
    with pytest.raises(ValidationError):
        Scheme.model_validate(data)


# --- criteria --------------------------------------------------------------


def test_criterion_rejects_unknown_field():
    with pytest.raises(ValidationError, match="unknown profile field"):
        Criterion(field="caste", op=Op.EQ, value="sc", source_text="x")


@pytest.mark.parametrize(
    "op,value",
    [
        (Op.IN, "sc"),  # needs a list
        (Op.IN, []),  # needs a non-empty list
        (Op.LTE, "250000"),  # needs a number
        (Op.LTE, True),  # bools aren't numbers
        (Op.BETWEEN, [10, 5]),  # low > high
        (Op.IS_TRUE, True),  # takes no value
        (Op.EQ, None),  # needs a value
    ],
)
def test_criterion_value_must_match_op(op, value):
    field = "has_disability" if op == Op.IS_TRUE else "age"
    with pytest.raises(ValidationError):
        Criterion(field=field, op=op, value=value, source_text="x")


def test_income_only_supports_numeric_ops():
    with pytest.raises(ValidationError, match="numeric"):
        Criterion(field="annual_family_income", op=Op.EQ, value=100000, source_text="x")
    Criterion(field="annual_family_income", op=Op.LTE, value=250000, source_text="x")


def test_criterion_needs_source_text():
    with pytest.raises(ValidationError):
        Criterion(field="age", op=Op.LTE, value=30, source_text="")


# --- profile ---------------------------------------------------------------


def test_profile_defaults_to_unknown():
    p = Profile()
    assert p.known_fields() == set()


def test_profile_known_and_missing():
    p = Profile(
        state_of_domicile=" Karnataka ",
        education_level=EducationLevel.UG,
        annual_family_income=IncomeRange(low=100000, high=250000),
    )
    assert p.state_of_domicile == "karnataka"
    assert p.known_fields() == {"state_of_domicile", "education_level", "annual_family_income"}
    assert p.missing({"education_level", "social_category"}) == {"social_category"}


def test_profile_has_no_identity_fields():
    with pytest.raises(ValidationError):
        Profile(aadhaar_number="1234")


def test_income_range_validation():
    with pytest.raises(ValidationError):
        IncomeRange(low=300000, high=100000)
    assert IncomeRange(low=800000).high is None
    assert IncomeRange.exact(150000) == IncomeRange(low=150000, high=150000)


# --- verdicts --------------------------------------------------------------


def _result(status: CriterionStatus, field: str = "age") -> CriterionResult:
    return CriterionResult(
        criterion=Criterion(field=field, op=Op.LTE, value=30, source_text="x"),
        status=status,
    )


def test_verdict_all_pass_is_eligible():
    v = SchemeVerdict.from_results("s", [_result(CriterionStatus.PASS), _result(CriterionStatus.PASS)])
    assert v.status == EligibilityStatus.ELIGIBLE


def test_verdict_any_fail_is_not_eligible_even_with_unknowns():
    v = SchemeVerdict.from_results("s", [_result(CriterionStatus.UNKNOWN), _result(CriterionStatus.FAIL)])
    assert v.status == EligibilityStatus.NOT_ELIGIBLE


def test_verdict_unknown_needs_info_and_lists_missing_fields():
    v = SchemeVerdict.from_results(
        "s",
        [_result(CriterionStatus.PASS), _result(CriterionStatus.UNKNOWN, field="marks_percentage")],
    )
    assert v.status == EligibilityStatus.NEEDS_INFO
    assert v.missing_fields == {"marks_percentage"}
