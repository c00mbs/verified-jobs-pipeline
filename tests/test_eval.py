"""Tests for eval/evaluate.py against the committed fictional eval set.
Run: python3 tests/test_eval.py (also collected by pytest)."""
import json
import os
import sys

sys.path.insert(0, "eval")
sys.path.insert(0, "src")
from evaluate import evaluate, bootstrap_ci

ROWS = json.load(open(os.path.join("data", "eval_listings.json")))


def test_eval_set_shape():
    assert len(ROWS) == 124
    assert sum(r["label"] for r in ROWS) == 34
    assert all(r["employer"].startswith("Example") for r in ROWS)


def test_metrics_are_consistent():
    m = evaluate(ROWS)
    assert m["tp"] + m["fp"] + m["fn"] + m["tn"] == m["n"]
    assert m["tp"] + m["fn"] == m["positives"]
    for key in ("precision", "recall", "f1"):
        assert 0.0 <= m[key] <= 1.0
    # Regression floor, not a quality claim: the detector must keep
    # catching most injected anomalies on this synthetic set.
    assert m["recall"] >= 0.85
    assert m["precision"] >= 0.85


def test_per_family_counts_sum_to_n():
    m = evaluate(ROWS)
    assert sum(c["n"] for c in m["per_family"].values()) == m["n"]


def test_bootstrap_ci_is_seeded_and_bounded():
    a = bootstrap_ci(ROWS, reps=200)
    b = bootstrap_ci(ROWS, reps=200)
    assert a == b  # seeded: same input, same interval
    m = evaluate(ROWS)
    for key in ("precision", "recall", "f1"):
        lo, hi = a[key]
        assert 0.0 <= lo <= hi <= 1.0


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("eval tests passed")
