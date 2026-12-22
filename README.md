# Verified Jobs Pipeline — Public Demo

A sanitized, sample-data demonstration of employer-source job verification:
every displayed role is checked against its employer source, re-checked at
least weekly, deduplicated, and labeled with its freshness — plus a
from-scratch anomaly-detection layer that flags listings whose salary,
staleness, or duplication pattern looks wrong relative to the corpus.

**Live product:** https://beecome.me/jobs

## Principles
- Employer source first — a listing is only as good as its source check
- Weekly re-verification — stale roles are flagged, never silently kept
- Honest labels — `verified`, `due`, and `overdue` are shown, not hidden
- Dedupe by employer + title + location, keeping the freshest source
- Flags mean "look closer", never "proven fake" — every flag states its reason

## Architecture
```
src/verify.py          Freshness, dedupe, and verification-status logic
src/anomaly.py         Unsupervised anomaly detection, statistics from scratch:
                       z-scores and Tukey IQR fences on log-salary and
                       check-age, plus a duplicate-group signal
src/scoring.py         0-100 verification score: freshness decay (half-life =
                       recheck interval) + source trust + anomaly penalty,
                       joined onto verify.report rows
eval/make_eval_set.py  Seeded generator for the labeled fictional eval set
eval/evaluate.py       Precision/recall/F1 + threshold-sensitivity sweep
data/sample_jobs.json  Fictional sample listings (no live data, no keys)
data/eval_listings.json  124 fictional listings, 34 anomalous by construction
config.example.json    Detector thresholds (defaults shown)
tests/                 Unit tests, runnable as scripts or under pytest
RESULTS.md             Measured eval results, method, and limits
```
Python 3.10+ standard library only — no third-party runtime dependencies
(`requirements.txt` states this; the one optional dev dependency, pytest,
is pinned in `pyproject.toml`). No API keys, no live scraping, no
production data. The production Beecome jobs system is private; this repo
demonstrates the verification model only.

## How detection works
Each listing is compared against the corpus distribution itself — no
labeled training data. Salary is analyzed in log space (pay is
right-skewed; log-salary is closer to symmetric). A listing flags when its
log-salary or check-age is ≥3 standard deviations from the mean, falls
outside the Tukey IQR fence (k=1.5), or belongs to a duplicate group of
≥3 identical employer+title+location postings. Corpora under 8 listings
skip the distribution rules — there is no basis for "unusual" yet.
Thresholds are config, not constants buried in code (`config.example.json`).

## Measured results
On the labeled fictional eval set (124 listings, 34 anomalous by
construction), default config: **precision 1.000, recall 0.941, F1 0.970**
(TP=32, FP=0, FN=2, TN=90; seeded bootstrap 95% CIs over
prediction/label pairs: precision [1.000, 1.000], recall
[0.848, 1.000], F1 [0.918, 1.000] — sampling uncertainty on this
synthetic set only, printed by `python3 eval/evaluate.py`). The 2 misses are borderline-stale listings
inside the age fence. Precision 1.000 reflects how separable the injected
synthetic families are — it is not a claim about real listings.
[RESULTS.md](RESULTS.md) has the full method, per-family breakdown,
threshold sweep, and limits.

## Limits
- Synthetic data only; no labeled real listings exist here, so real-world
  precision/recall are unmeasured.
- Corpus-relative rules normalize away corpus-wide problems (if most
  listings are stale, stale stops looking anomalous).
- One shared salary distribution; real corpora need per-role/region
  reference distributions.
- The verification score's weights and source-trust values are stated
  model priors, not fitted to outcomes.

## Run
```bash
python3 src/verify.py data/sample_jobs.json      # freshness labels
python3 src/scoring.py data/sample_jobs.json     # scores + anomaly flags
python3 eval/evaluate.py                         # measured precision/recall/F1
for t in tests/test_*.py; do python3 "$t"; done  # or: python3 -m pytest tests/ -q
```

## Releases, packages & container

- **Live product:** [beecome.me/jobs](https://beecome.me/jobs) — this repo is the fictional sample-data demo of the verification model only.
- **Releases:** [github.com/c00mbs/verified-jobs-pipeline/releases](https://github.com/c00mbs/verified-jobs-pipeline/releases) — history in [`CHANGELOG.md`](CHANGELOG.md) (current version 0.2.0). No GitHub Release has been published yet; the tag-driven release workflow ready to land is in [`docs/RELEASING.md`](docs/RELEASING.md).
- **Package:** not published to PyPI. Runtime is Python 3.10+ standard library only — `requirements.txt` is intentionally empty of runtime dependencies, and the single optional dev dependency is exact-pinned (`pytest==8.3.4` in `pyproject.toml` and `requirements-dev.txt`), which is the lock for this repo: there is no dependency tree to resolve.
- **Container:** `docker build -t verified-jobs . && docker run --rm verified-jobs`, or `docker compose run --rm verified-jobs`. The image runs the demo verification over the fictional sample as a non-root user. The tag-driven GHCR publish workflow ready to land is in [`docs/RELEASING.md`](docs/RELEASING.md).
- **Config:** [`config.example.json`](config.example.json) (schema: [`config.schema.json`](config.schema.json)). No API keys, no live scraping, no network calls. `.env*` and `config.json` are git-ignored.
- **Benchmarks:** `python3 scripts/bench.py` times anomaly detection + scoring over the 124-listing fictional eval set on this machine only. Measured precision/recall/F1 and limits are above and in [`RESULTS.md`](RESULTS.md).
