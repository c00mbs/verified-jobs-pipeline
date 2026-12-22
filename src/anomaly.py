"""Anomaly detection over job listings, implemented from scratch (stdlib only).

Why these methods
-----------------
A listing can look wrong in a few measurable ways: a salary far outside what
comparable listings pay, a posting that has sat unchecked far longer than
its peers, or the same role reposted many times (a duplication signal).
No labeled training data exists for this demo, so detection is unsupervised:
each listing is compared against the distribution of the corpus itself.

Two complementary outlier rules are used per numeric feature:

* **z-score** — distance from the mean in standard deviations. Sensitive,
  but the mean/std are themselves pulled by the outliers being hunted, so
  it is paired with:
* **IQR fences** (Tukey) — values below Q1 - k*IQR or above Q3 + k*IQR.
  Quartiles are robust: a few extreme listings barely move them.

Salary is analyzed in log space: pay distributions are right-skewed, and
log-salary is closer to symmetric, which makes both rules better calibrated
(a $300k listing among $70k peers and a $15k listing are both ~4x off, and
log space treats those deviations comparably).

Duplication is a count signal, not a distribution: listings sharing
normalized (employer, title, location) form a group; group size at or above
the configured threshold is flagged, because legitimate reposts in this
model are deduplicated to one row (see verify.dedupe).

Every flag carries a human-readable reason with the measured value and the
threshold it crossed. Flags mean "look closer", never "proven fake": a real
executive salary and a stale-but-real role will flag too. See RESULTS.md
for measured precision/recall on a labeled fictional set and its limits.
"""
import json
import math
from datetime import date

DEFAULT_CONFIG = {
    "z_threshold": 3.0,        # |z| at/above this flags (log-salary, age)
    "iqr_k": 1.5,              # Tukey fence multiplier
    "duplicate_threshold": 3,  # group size at/above this flags
    "min_corpus": 8,           # below this, distribution rules are skipped
}


def load_config(path=None):
    """Return DEFAULT_CONFIG merged with overrides from a JSON file."""
    cfg = dict(DEFAULT_CONFIG)
    if path:
        with open(path) as fh:
            overrides = json.load(fh)
        unknown = set(overrides) - set(DEFAULT_CONFIG)
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        cfg.update(overrides)
    return cfg


# --- descriptive statistics, from scratch ---------------------------------

def mean(xs):
    return sum(xs) / len(xs)


def std(xs):
    """Population standard deviation (the corpus is the whole population
    being screened, not a sample from it)."""
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def percentile(sorted_xs, p):
    """Linear-interpolation percentile (the common 'type 7' definition):
    rank = p * (n - 1), interpolated between neighboring order statistics."""
    if not sorted_xs:
        raise ValueError("percentile of empty sequence")
    if len(sorted_xs) == 1:
        return float(sorted_xs[0])
    rank = p * (len(sorted_xs) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(sorted_xs[int(rank)])
    frac = rank - lo
    return sorted_xs[lo] * (1 - frac) + sorted_xs[hi] * frac


def quartiles(xs):
    s = sorted(xs)
    return percentile(s, 0.25), percentile(s, 0.5), percentile(s, 0.75)


def z_scores(xs):
    """z = (x - mean) / std. Constant input -> all zeros (no spread,
    nothing can be an outlier relative to it)."""
    sd = std(xs)
    if sd == 0:
        return [0.0] * len(xs)
    m = mean(xs)
    return [(x - m) / sd for x in xs]


def iqr_fences(xs, k=1.5):
    q1, _, q3 = quartiles(xs)
    iqr = q3 - q1
    return q1 - k * iqr, q3 + k * iqr


# --- feature extraction ----------------------------------------------------

def _key(job):
    return (job["employer"].strip().lower(),
            job["title"].strip().lower(),
            job["location"].strip().lower())


def features(jobs, today):
    """Per-listing numeric signals. Salary may be absent (None)."""
    groups = {}
    for job in jobs:
        groups[_key(job)] = groups.get(_key(job), 0) + 1
    out = []
    for job in jobs:
        salary = job.get("salary")
        checked = date.fromisoformat(job["last_checked"])
        out.append({
            "salary": float(salary) if salary else None,
            "log_salary": math.log(salary) if salary else None,
            "age_days": (today - checked).days,
            "duplicate_count": groups[_key(job)],
        })
    return out


# --- detection -------------------------------------------------------------

def _distribution_flags(values, label, cfg, fmt="{:.2f}"):
    """Return {index: [reason, ...]} for one feature's present values.
    `values` is a list of (index, value) pairs."""
    flags = {}
    if len(values) < cfg["min_corpus"]:
        return flags
    xs = [v for _, v in values]
    zs = z_scores(xs)
    lo, hi = iqr_fences(xs, cfg["iqr_k"])
    for (idx, x), z in zip(values, zs):
        reasons = []
        if abs(z) >= cfg["z_threshold"]:
            reasons.append(
                f"{label} z-score {z:+.2f} (|z| >= {cfg['z_threshold']})")
        if x < lo or x > hi:
            reasons.append(
                f"{label} {fmt.format(x)} outside IQR fence "
                f"[{fmt.format(lo)}, {fmt.format(hi)}] (k={cfg['iqr_k']})")
        if reasons:
            flags[idx] = reasons
    return flags


def detect(jobs, today, config=None):
    """Screen listings; return one result dict per input listing, in order:
    {index, flagged, reasons, signals}. Unsupervised: thresholds come from
    config, reference distributions from the corpus itself."""
    cfg = dict(DEFAULT_CONFIG, **(config or {}))
    feats = features(jobs, today)

    salary_vals = [(i, f["log_salary"]) for i, f in enumerate(feats)
                   if f["log_salary"] is not None]
    age_vals = [(i, float(f["age_days"])) for i, f in enumerate(feats)]

    reasons = {i: [] for i in range(len(jobs))}
    for idx, rs in _distribution_flags(salary_vals, "log-salary", cfg).items():
        reasons[idx].extend(rs)
    for idx, rs in _distribution_flags(age_vals, "age-days", cfg,
                                       fmt="{:.0f}").items():
        reasons[idx].extend(rs)
    for i, f in enumerate(feats):
        if f["duplicate_count"] >= cfg["duplicate_threshold"]:
            reasons[i].append(
                f"duplicate group size {f['duplicate_count']} "
                f"(>= {cfg['duplicate_threshold']})")

    return [{"index": i, "flagged": bool(reasons[i]), "reasons": reasons[i],
             "signals": feats[i]} for i in range(len(jobs))]
