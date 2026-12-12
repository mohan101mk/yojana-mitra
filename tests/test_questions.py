"""The seat question is worded for where the student studies."""

from agents.workers import check_scheme, clarify, implied_answers
from core.schemas import IncomeRange, Profile
from engine.catalog import default_catalog
from engine.questions import describe_profile, question_for

CAT = default_catalog()


def asked(profile: Profile) -> dict:
    profile = implied_answers(profile)
    verdicts = [check_scheme(s, profile) for s in CAT.schemes]
    return {q.field: q for q in clarify(verdicts, profile, max_questions=20, asked={"standard_checks"}).questions}


def base(**kw) -> Profile:
    return Profile(state_of_domicile="karnataka", karnataka_category="cat_1",
                   annual_family_income=IncomeRange(low=150000, high=150000), **kw)


def test_school_students_are_never_asked_about_seats():
    for level in ("class_5", "class_9", "class_10"):
        assert "admission_quota" not in asked(base(education_level=level))


def test_puc_asks_college_type_before_seat():
    qs = asked(base(education_level="puc_2"))
    assert "institution_type" in qs
    assert "admission_quota" not in qs


def test_government_pu_college_settles_the_seat():
    p = implied_answers(base(education_level="puc_2", institution_type="government"))
    assert p.admission_quota.value == "government"
    assert "admission_quota" not in asked(p)


def test_private_pu_college_gets_simple_seat_question():
    qs = asked(base(education_level="puc_2", institution_type="private_unaided"))
    values = [o["value"] for o in qs["admission_quota"].options]
    assert values == ["government", "management"]  # no KCET, COMEDK or NRI


def test_engineering_keeps_entrance_quotas():
    q = question_for("admission_quota", base(education_level="ug", course_stream="engineering"))
    assert {"comedk", "nri"} <= {o["value"] for o in q.options}


def test_details_panel_uses_the_same_wording():
    p = implied_answers(base(education_level="puc_2", institution_type="government"))
    row = next(r for r in describe_profile(p) if r["field"] == "admission_quota")
    assert "CET" not in row["value"]


def test_government_college_degree_is_not_assumed():
    # degree seats can be KCET, COMEDK or management even in a government college
    p = implied_answers(base(education_level="ug", course_stream="engineering", institution_type="government"))
    assert p.admission_quota is None
