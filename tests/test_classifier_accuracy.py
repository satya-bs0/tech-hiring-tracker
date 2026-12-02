"""Accuracy of the rule-based classifier against a small hand-labelled set (tests/labelled_jobs.csv).

Run `pytest -s tests/test_classifier_accuracy.py` to see the per-field accuracy and the misses.
"""
import csv
from pathlib import Path

from jobtracker.classify.rules import classify_rules
from jobtracker.models import Job

ROWS = list(csv.DictReader((Path(__file__).parent / "labelled_jobs.csv").open()))


def _predict(row):
    return classify_rules(Job(job_id="x", company="TestCo", category="t", ats="t",
                              title=row["title"], description_text=row["description"]))


def test_labelled_set_accuracy():
    fam = ai = sen = 0
    misses = []
    for r in ROWS:
        j = _predict(r)
        ok_f = j.role_family == r["role_family"]
        ok_a = int(j.is_ai_ml) == int(r["is_ai_ml"])
        ok_s = j.seniority == r["seniority"]
        fam += ok_f
        ai += ok_a
        sen += ok_s
        if not (ok_f and ok_a and ok_s):
            misses.append(f'{r["title"][:45]:45} fam={j.role_family}/{r["role_family"]} ai={int(j.is_ai_ml)}/{r["is_ai_ml"]} sen={j.seniority}/{r["seniority"]}')
    n = len(ROWS)
    print(f"\nlabelled rows: {n}")
    print(f"role_family accuracy: {fam / n:.1%}")
    print(f"is_ai_ml accuracy:    {ai / n:.1%}")
    print(f"seniority accuracy:   {sen / n:.1%}")
    print("misses (predicted/expected):\n  " + "\n  ".join(misses))
    assert fam / n >= 0.85
    assert ai / n >= 0.90
    assert sen / n >= 0.80
