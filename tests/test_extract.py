"""Post-extraction validation must only ever make eligibility stricter."""

from core.schemas import Criterion, FuzzyCriterion, Op
from ingest.extract import Extraction, check_quotes, target_guard


def extraction(**kw) -> Extraction:
    base = dict(name="X", summary="s", summary_kn="s", benefit="b", benefit_kn="b",
                criteria=[], alternatives=[], fuzzy_criteria=[])
    return Extraction(**{**base, **kw})


def test_unquoted_rule_becomes_condition_not_deleted():
    rule = Criterion(field="karnataka_category", op=Op.IN, value=["sc"], source_text="made up text")
    ex, issues = check_quotes(extraction(criteria=[rule]), ["Caste: SC students only"])
    assert ex.criteria == []
    assert [f.source_text for f in ex.fuzzy_criteria] == ["made up text"]
    assert issues


def test_quote_found_in_kannada_or_name_is_kept():
    rule = Criterion(field="education_level", op=Op.IN, value=["ug"], source_text="ಪದವಿ")
    ex, _ = check_quotes(extraction(criteria=[rule]), ["Course: Degree", "ತರಗತಿ: ಪದವಿ"])
    assert ex.criteria == [rule]


def test_broken_alternatives_become_one_condition():
    good = Criterion(field="karnataka_category", op=Op.EQ, value="cat_1", source_text="Cat-1")
    bad = Criterion(field="annual_family_income", op=Op.LTE, value=250000, source_text="invented")
    ex, _ = check_quotes(extraction(alternatives=[[good, bad]]), ["Category: Cat-1"])
    assert ex.alternatives == []
    assert len(ex.fuzzy_criteria) == 1 and "Cat-1" in ex.fuzzy_criteria[0].description


def test_guard_adds_condition_when_group_unchecked():
    ex = extraction(criteria=[Criterion(field="education_level", op=Op.IN, value=["ug"], source_text="BE")])
    rules, fuzzy, issues = target_guard("HIV/Leprasy Scholarship", "ಎಚ್‌ಐವಿ", ex)
    assert rules == [] and len(fuzzy) == 1 and "HIV/Leprasy Scholarship" in fuzzy[0].description
    assert issues


def test_guard_adds_field_rule_when_a_field_exists():
    ex = extraction(criteria=[Criterion(field="education_level", op=Op.IN, value=["ug"], source_text="BE")])
    rules, fuzzy, _ = target_guard("Scholarship for Disable students", None, ex)
    assert fuzzy == [] and [(r.field, r.op) for r in rules] == [("has_disability", Op.IS_TRUE)]
    assert rules[0].source_text == "Scholarship for Disable students"
    rules, _, _ = target_guard("MBA MCA Fee Reiumbursment for SCST Students", None, ex)
    assert rules[0].value == ["sc", "st"]


def test_guard_quiet_when_group_is_checked():
    ex = extraction(criteria=[Criterion(field="has_disability", op=Op.IS_TRUE, value=None, source_text="Disabled")])
    assert target_guard("Scholarship for Disable students", None, ex) == ([], [], [])
    ex = extraction(fuzzy_criteria=[FuzzyCriterion(description="Student or parent affected by HIV", source_text="HIV")])
    assert target_guard("HIV/Leprasy Scholarship", None, ex) == ([], [], [])


def test_group_conditions_without_a_field_block_eligible():
    from ingest.extract import mark_blocking
    hiv = FuzzyCriterion(description="Applicant must be an HIV/Leprosy affected student", source_text="x")
    doc = FuzzyCriterion(description="Must have a valid FRUITS ID", source_text="y")
    out = mark_blocking([hiv, doc])
    assert [f.blocking for f in out] == [True, False]
