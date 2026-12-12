"""Score the rule checker against labelled students.

    python -m eval.run_eval            # summary + every disagreement
    python -m eval.run_eval --json     # machine-readable

Labels in eval/cases.json come from the official SSP eligibility rows, not
from data/schemes, so this measures the extraction as well as the checker.
No model calls: this runs the deterministic part of the pipeline only.

Two errors matter most and are reported first:
  wrong_eligible   we say "you qualify" and the official rule says no (or
                   cannot be decided): the student may waste an application
                   or, worse, lose money counting on it.
  wrongly_ruled_out we say "not eligible" when they are, or when it cannot
                   be decided: the student never applies.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from agents.workers import check_scheme
from core.schemas import IncomeRange, Profile
from engine.catalog import Catalog, default_catalog

CASES = Path(__file__).parent / "cases.json"


def resolve(catalog: Catalog, short: str) -> str | None:
    """'2-30' -> 'ssp-post-30-...', '1-5' -> 'ssp-pre-5-...'."""
    kind, num = short.split("-", 1)
    prefix = f"ssp-{'pre' if kind == '1' else 'post'}-{num}-"
    hits = [i for i in catalog.by_id if i.startswith(prefix)]
    return hits[0] if len(hits) == 1 else None


def build_profile(base: dict, over: dict) -> Profile:
    data = {**base, **over}
    if "income" in data:
        x = data.pop("income")
        data["annual_family_income"] = IncomeRange(low=x, high=x)
    return Profile.model_validate(data)


def outcome(expected: str, got: str) -> str:
    if got == expected:
        return "match"
    if got == "eligible":
        return "wrong_eligible"
    if got == "not_eligible":
        return "wrongly_ruled_out"
    # got needs_info
    return "asks_instead" if expected == "eligible" else "unsure_instead"


def run(catalog: Catalog | None = None) -> dict:
    catalog = catalog or default_catalog()
    spec = json.loads(CASES.read_text())
    rows, skipped = [], []
    for case in spec["cases"]:
        profile = build_profile(spec["base_profile"], case["profile"])
        for short, (expected, why) in case["expect"].items():
            sid = resolve(catalog, short)
            if sid is None:
                skipped.append({"case": case["id"], "scheme": short, "reason": "scheme not in catalog"})
                continue
            v = check_scheme(catalog.by_id[sid], profile)
            got = v.status.value
            rows.append({
                "case": case["id"], "scheme": short, "expected": expected, "got": got,
                "outcome": outcome(expected, got), "why": why,
                "missing": sorted(v.missing_fields),
            })
    counts = Counter(r["outcome"] for r in rows)
    n = len(rows)

    # Missing facts: drop one field at a time. A missing fact may turn an
    # answer into "needs info", but must never flip it to the wrong side.
    flips = []
    trials = 0
    for case in spec["cases"]:
        full = {**spec["base_profile"], **case["profile"]}
        for field in full:
            partial = {k: v for k, v in full.items() if k != field}
            profile = build_profile({}, partial)
            for short, (expected, _) in case["expect"].items():
                sid = resolve(catalog, short)
                if sid is None or expected == "needs_info":
                    continue
                trials += 1
                got = check_scheme(catalog.by_id[sid], profile).status.value
                if (expected == "not_eligible" and got == "eligible") or (expected == "eligible" and got == "not_eligible"):
                    flips.append({"case": case["id"], "scheme": short, "dropped": field, "expected": expected, "got": got})
    said_eligible = sum(1 for r in rows if r["got"] == "eligible")
    return {
        "labels": n,
        "cases": len(spec["cases"]),
        "skipped": skipped,
        "counts": dict(counts),
        "exact_rate": round(counts["match"] / n, 3) if n else None,
        # of all "you qualify" answers, how many were wrong
        "wrong_eligible_rate": round(counts["wrong_eligible"] / said_eligible, 3) if said_eligible else 0.0,
        "wrongly_ruled_out": counts["wrongly_ruled_out"],
        "missing_fact_trials": trials,
        "missing_fact_flips": flips,
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    r = run()
    if args.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return 0
    c = Counter(r["counts"])
    print(f"{r['labels']} labels across {r['cases']} students")
    print(f"  wrong 'eligible':     {c['wrong_eligible']}  ({r['wrong_eligible_rate']:.0%} of eligible answers)")
    print(f"  wrongly ruled out:    {c['wrongly_ruled_out']}")
    print(f"  exact:                {c['match']}  ({r['exact_rate']:.0%})")
    print(f"  asked instead of yes: {c['asks_instead']}   (safe: the student is still shown the scheme)")
    print(f"  unsure instead of no: {c['unsure_instead']}   (safe: shown as 'needs an answer')")
    print(f"  missing-fact flips:   {len(r['missing_fact_flips'])} of {r['missing_fact_trials']} one-fact-removed checks")
    for f in r["missing_fact_flips"]:
        print(f"    without {f['dropped']}: {f['case']} / {f['scheme']} expected {f['expected']}, got {f['got']}")
    for s in r["skipped"]:
        print(f"  skipped {s['case']} / {s['scheme']}: {s['reason']}")
    order = ["wrong_eligible", "wrongly_ruled_out", "asks_instead", "unsure_instead"]
    bad = sorted((x for x in r["rows"] if x["outcome"] != "match"), key=lambda x: order.index(x["outcome"]))
    if bad:
        print("\nDisagreements:")
    for x in bad:
        extra = f"  missing: {', '.join(x['missing'])}" if x["missing"] else ""
        print(f"  [{x['outcome']}] {x['case']} / {x['scheme']}: expected {x['expected']}, got {x['got']}"
              f"  (official: {x['why']}){extra}")
    return 1 if c["wrong_eligible"] or c["wrongly_ruled_out"] or r["missing_fact_flips"] else 0


if __name__ == "__main__":
    sys.exit(main())
