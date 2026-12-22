"""Tests for src/anomaly.py. Run: python3 tests/test_anomaly.py
(also collected by pytest). Fictional data only."""
import math
import sys
from datetime import date, timedelta

sys.path.insert(0, "src")
from anomaly import (mean, std, percentile, quartiles, z_scores, iqr_fences,
                    features, detect, load_config, DEFAULT_CONFIG)

TODAY = date(2026, 12, 20)


def job(salary=70000, age=2, employer="A", title="T", location="L"):
    return {"employer": employer, "title": title, "location": location,
            "source": "aggregator", "salary": salary,
            "last_checked": (TODAY - timedelta(days=age)).isoformat()}


def test_statistics_known_values():
    assert mean([1, 2, 3, 4]) == 2.5
    assert math.isclose(std([2, 4, 4, 4, 5, 5, 7, 9]), 2.0)  # population std
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
    assert quartiles([1, 2, 3, 4]) == (1.75, 2.5, 3.25)
    assert iqr_fences([1, 2, 3, 4], k=1.5) == (-0.5, 5.5)
    zs = z_scores([10, 10, 10, 10])
    assert zs == [0.0] * 4  # constant input: nothing is an outlier


def test_detect_flags_salary_outlier_and_stale_and_duplicates():
    jobs = [job(salary=65000 + 1000 * i, employer=f"E{i}") for i in range(12)]
    jobs.append(job(salary=400000, employer="Inflated"))
    jobs.append(job(salary=70000, age=90, employer="Stale"))
    jobs += [job(employer="Dup", title="Same") for _ in range(4)]
    out = detect(jobs, TODAY)
    by_employer = {j["employer"]: r for j, r in zip(jobs, out)}
    assert by_employer["Inflated"]["flagged"]
    assert any("log-salary" in r for r in by_employer["Inflated"]["reasons"])
    assert by_employer["Stale"]["flagged"]
    assert any("age-days" in r for r in by_employer["Stale"]["reasons"])
    assert by_employer["Dup"]["flagged"]
    assert any("duplicate" in r for r in by_employer["Dup"]["reasons"])
    assert not any(r["flagged"] for j, r in zip(jobs, out)
                   if j["employer"].startswith("E"))


def test_small_corpus_skips_distribution_rules():
    jobs = [job(salary=70000, employer="A"), job(salary=900000, employer="B")]
    out = detect(jobs, TODAY)
    assert not any(r["flagged"] for r in out)  # below min_corpus: no basis


def test_missing_salary_is_tolerated():
    jobs = [job(employer=f"E{i}") for i in range(10)]
    jobs[0]["salary"] = None
    out = detect(jobs, TODAY)
    assert out[0]["signals"]["log_salary"] is None
    assert not out[0]["flagged"]


def test_features_counts_duplicates_case_insensitively():
    jobs = [job(employer="Acme"), job(employer="ACME"), job(employer="Other")]
    feats = features(jobs, TODAY)
    assert [f["duplicate_count"] for f in feats] == [2, 2, 1]
    assert feats[0]["age_days"] == 2


def test_load_config_merges_and_rejects_unknown():
    assert load_config() == DEFAULT_CONFIG
    assert load_config("config.example.json") == DEFAULT_CONFIG
    import json, tempfile, os
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"nope": 1}, fh)
        path = fh.name
    try:
        load_config(path)
        raise AssertionError("unknown key should raise")
    except ValueError:
        pass
    finally:
        os.unlink(path)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("anomaly tests passed")
