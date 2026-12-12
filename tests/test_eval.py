"""The labelled-student eval is a gate: no harmful answers allowed."""

from eval.run_eval import run


def test_no_harmful_answers_on_labelled_students():
    r = run()
    assert not r["skipped"], r["skipped"]
    assert r["counts"].get("wrong_eligible", 0) == 0, [x for x in r["rows"] if x["outcome"] == "wrong_eligible"]
    assert r["counts"].get("wrongly_ruled_out", 0) == 0, [x for x in r["rows"] if x["outcome"] == "wrongly_ruled_out"]
    assert not r["missing_fact_flips"], r["missing_fact_flips"][:5]
