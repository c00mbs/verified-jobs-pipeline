"""Tests for src/scoring.py. Run: python3 tests/test_scoring.py
(also collected by pytest). Fictional data only."""
import sys
from datetime import date, timedelta

sys.path.insert(0, "src")
from scoring import freshness, verification_score, scored_report, WEIGHTS
from verify import RECHECK_DAYS

TODAY = date(2026, 12, 20)


def job(age=0, source="employer careers page", employer="A", salary=70000):
    return {"employer": employer, "title": "T", "location": "L",
            "source": source, "salary": salary,
            "last_checked": (TODAY - timedelta(days=age)).isoformat()}


def test_freshness_half_life():
    assert freshness(0) == 1.0
    assert freshness(RECHECK_DAYS) == 0.5
    assert freshness(2 * RECHECK_DAYS) == 0.25
    assert freshness(-3) == 1.0  # future-dated check clamps, never > 1


def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def test_score_bounds_and_ordering():
    fresh, _ = verification_score(job(age=0), TODAY, flagged=False)
    stale, _ = verification_score(job(age=30), TODAY, flagged=False)
    flagged, _ = verification_score(job(age=0), TODAY, flagged=True)
    aggregator, _ = verification_score(job(age=0, source="aggregator"),
                                       TODAY, flagged=False)
    assert fresh == 100.0
    assert 0 <= stale < fresh
    assert flagged == fresh - 10.0  # anomaly component halved: -0.20*0.5*100
    assert aggregator < fresh


def test_scored_report_integrates_pipeline():
    jobs = [job(age=1, employer=f"E{i}", salary=65000 + 1000 * i)
            for i in range(12)]
    jobs.append(job(age=1, employer="Inflated", salary=400000,
                    source="aggregator"))
    rows = scored_report(jobs, TODAY)
    assert len(rows) == 13  # dedupe kept all distinct employers
    assert all("status" in r and "verification_score" in r for r in rows)
    inflated = next(r for r in rows if r["employer"] == "Inflated")
    assert inflated["anomaly_flagged"] and inflated["anomaly_reasons"]
    assert rows[0]["verification_score"] >= rows[-1]["verification_score"]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("scoring tests passed")
