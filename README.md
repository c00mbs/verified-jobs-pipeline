# Verified Jobs Pipeline — Public Demo

A sanitized, sample-data demonstration of employer-source job verification:
every displayed role is checked against its employer source, re-checked at
least weekly, deduplicated, and labeled with its freshness.

**Live product:** https://beecome.me/jobs

## Principles
- Employer source first — a listing is only as good as its source check
- Weekly re-verification — stale roles are flagged, never silently kept
- Honest labels — `verified`, `due`, and `overdue` are shown, not hidden
- Dedupe by employer + title + location, keeping the freshest source

## Architecture
```
src/verify.py     Freshness, dedupe, and verification-status logic
data/sample_jobs.json  Fictional sample listings (no live data, no keys)
tests/test_verify.py   Unit tests
```
No API keys, no live scraping, no production data. The production Beecome
jobs system is private; this repo demonstrates the verification model only.

## Run
```bash
python3 src/verify.py data/sample_jobs.json
python3 -m pytest tests/ -q   # or: python3 tests/test_verify.py
```
