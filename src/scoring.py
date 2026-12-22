"""Freshness/verification scoring, integrated with the existing pipeline.

verify.py answers "is this listing's source check fresh?" with a label
(verified / due / overdue). This module turns that label plus two more
signals into one transparent 0-100 score per listing:

    score = 100 * (0.55 * freshness + 0.25 * source_trust
                   + 0.20 * (1 - anomaly_penalty))

* freshness: exponential decay on days since last source check,
  0.5 ** (age_days / HALF_LIFE_DAYS) — a check from today scores 1.0,
  one half-life old scores 0.5. Half-life = RECHECK_DAYS (7), so a listing
  exactly at its recheck deadline has freshness 0.5.
* source_trust: employer careers page 1.0, aggregator 0.6, anything else
  0.4. These are stated priors of the demo model, not measured rates.
* anomaly_penalty: 0.5 if anomaly.detect flags the listing, else 0 —
  a flag halves only its own 20% component (max -10 points), because a
  flag means "look closer", not "proven fake".

Weights are explicit constants so the tradeoff is auditable and tunable;
they are not fitted to outcomes (no outcome data exists in this demo).
The categorical status from verify.py is carried through unchanged —
the score complements the label, it does not replace it.
"""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import report, RECHECK_DAYS
from anomaly import detect

HALF_LIFE_DAYS = RECHECK_DAYS
SOURCE_TRUST = {"employer careers page": 1.0, "aggregator": 0.6}
DEFAULT_SOURCE_TRUST = 0.4
WEIGHTS = {"freshness": 0.55, "source_trust": 0.25, "anomaly": 0.20}
ANOMALY_PENALTY = 0.5


def freshness(age_days):
    return 0.5 ** (max(age_days, 0) / HALF_LIFE_DAYS)


def verification_score(job, today, flagged):
    age = (today - date.fromisoformat(job["last_checked"])).days
    parts = {
        "freshness": freshness(age),
        "source_trust": SOURCE_TRUST.get(job.get("source", ""),
                                         DEFAULT_SOURCE_TRUST),
        "anomaly": 1.0 - (ANOMALY_PENALTY if flagged else 0.0),
    }
    score = 100 * sum(WEIGHTS[k] * parts[k] for k in WEIGHTS)
    return round(score, 1), {k: round(v, 3) for k, v in parts.items()}


def scored_report(jobs, today, config=None):
    """verify.report rows (deduped, status-labeled) joined with anomaly
    flags and verification scores. Anomaly screening runs on the full
    input corpus — duplicates must be visible to be counted — and flags
    are then mapped onto the deduped rows by listing identity."""
    flags = detect(jobs, today, config)
    flagged_keys = set()
    reasons_by_key = {}
    for job, result in zip(jobs, flags):
        if result["flagged"]:
            key = (job["employer"].lower(), job["title"].lower(),
                   job["location"].lower())
            flagged_keys.add(key)
            reasons_by_key.setdefault(key, []).extend(result["reasons"])

    rows = []
    for row in report(jobs, today):
        key = (row["employer"].lower(), row["title"].lower(),
               row["location"].lower())
        flagged = key in flagged_keys
        score, parts = verification_score(row, today, flagged)
        rows.append({**row, "anomaly_flagged": flagged,
                     "anomaly_reasons": sorted(set(reasons_by_key.get(key, []))),
                     "verification_score": score, "score_parts": parts})
    return sorted(rows, key=lambda r: -r["verification_score"])


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_jobs.json"
    with open(path) as fh:
        jobs = json.load(fh)
    for row in scored_report(jobs, date.today()):
        flag = " FLAG" if row["anomaly_flagged"] else ""
        print(f"{row['verification_score']:5.1f}  {row['status']:>8}  "
              f"{row['employer']} — {row['title']} ({row['location']}){flag}")
        for reason in row["anomaly_reasons"]:
            print(f"         - {reason}")
