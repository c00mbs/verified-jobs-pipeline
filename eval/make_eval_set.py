"""Generate the labeled fictional evaluation set (data/eval_listings.json).

Every listing is invented; labels are known by construction. Normal
listings draw salary ~ Normal(72k, 19k) clipped to [34k, 165k] and a
source-check age of 0-24 days (a few borderline normals run 25-32 days).
Anomalous listings are injected in four families mirroring the failure
modes the detector targets:

* salary_inflated  180k-420k (two borderline cases at 155k-165k)
* salary_implausible_low  8k-18k for full-time-titled roles
* stale  last checked 45-120 days ago (two borderline at 34-40 days)
* duplicate_cluster  the same employer+title+location posted 4x

Borderline cases are deliberate: a detector that scores perfectly on
synthetic data has usually been tuned to the generator. Fixed seed, so
the set is byte-reproducible: python3 eval/make_eval_set.py
"""
import json
import random
from datetime import date, timedelta

TODAY = date(2026, 12, 20)
SEED = 42

TITLES = ["Operations Manager", "Store Manager", "Shift Supervisor",
          "Logistics Coordinator", "Customer Service Lead",
          "Inventory Analyst", "Assistant Manager", "Warehouse Lead"]
CITIES = ["Vineland, NJ", "Philadelphia, PA", "Camden, NJ",
          "Wilmington, DE", "Trenton, NJ", "Allentown, PA"]
SOURCES = ["employer careers page", "aggregator"]


def listing(rng, i, salary, age_days, label, family):
    return {
        "employer": f"Example Employer {i:03d}",
        "title": rng.choice(TITLES),
        "location": rng.choice(CITIES),
        "source": rng.choice(SOURCES),
        "salary": int(round(salary)),
        "last_checked": (TODAY - timedelta(days=age_days)).isoformat(),
        "label": label,          # 1 = anomalous by construction
        "family": family,
    }


def build():
    rng = random.Random(SEED)
    rows, i = [], 0

    def add(salary, age, label, family):
        nonlocal i
        i += 1
        rows.append(listing(rng, i, salary, age, label, family))

    for _ in range(84):  # ordinary normals
        add(min(max(rng.gauss(72000, 19000), 34000), 165000),
            rng.randint(0, 24), 0, "normal")
    for _ in range(6):   # borderline normals: older checks, still real
        add(min(max(rng.gauss(72000, 19000), 34000), 165000),
            rng.randint(25, 32), 0, "normal_borderline_age")
    for _ in range(6):
        add(rng.uniform(180000, 420000), rng.randint(0, 14), 1, "salary_inflated")
    for _ in range(2):   # borderline inflated
        add(rng.uniform(155000, 165000), rng.randint(0, 14), 1, "salary_inflated")
    for _ in range(6):
        add(rng.uniform(8000, 18000), rng.randint(0, 14), 1, "salary_implausible_low")
    for _ in range(6):
        add(min(max(rng.gauss(72000, 19000), 34000), 165000),
            rng.randint(45, 120), 1, "stale")
    for _ in range(2):   # borderline stale
        add(min(max(rng.gauss(72000, 19000), 34000), 165000),
            rng.randint(34, 40), 1, "stale")
    for cluster in range(3):  # duplicate clusters: 4 copies each
        base = listing(rng, 900 + cluster, rng.gauss(72000, 10000),
                       rng.randint(0, 10), 1, "duplicate_cluster")
        base["employer"] = f"Example Duplicator {cluster + 1}"
        for _ in range(4):
            rows.append(dict(base))

    rng.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = build()
    with open("data/eval_listings.json", "w") as fh:
        json.dump(rows, fh, indent=1)
    pos = sum(r["label"] for r in rows)
    print(f"wrote {len(rows)} fictional listings ({pos} anomalous, "
          f"{len(rows) - pos} normal) to data/eval_listings.json")
