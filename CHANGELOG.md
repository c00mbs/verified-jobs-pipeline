# Changelog

## Unreleased — 2026-12-22 repository hygiene

- Dockerfile + docker-compose (non-root demo image), documented
  tag-driven GitHub Release + GHCR workflow (`docs/RELEASING.md`), Dependabot,
  `.editorconfig`/CODEOWNERS, `config.schema.json`, exact-pinned
  `requirements-dev.txt`, `scripts/bench.py` benchmark smoke run, and
  project URLs in `pyproject.toml`. No detection behavior changed.

## 0.2.0

- From-scratch anomaly detection (`src/anomaly.py`): z-scores and Tukey IQR
  fences on log-salary and check-age, plus a duplicate-group signal.
- 0-100 verification score (`src/scoring.py`): freshness decay + source
  trust + anomaly penalty.
- Labeled fictional evaluation (124 listings, 34 anomalous by
  construction): precision 1.000, recall 0.941, F1 0.970 with seeded
  bootstrap 95% CIs. Method and limits: `RESULTS.md`.
