# Contributing

Fictional sample data only — no live listings, no scraping, no keys.

- Python 3.10+ standard library only at runtime; pytest is the one
  optional, pinned dev dependency (`pyproject.toml`).
- Run every test file and `python3 eval/evaluate.py` before proposing
  a change. If measured numbers move, update `RESULTS.md` and the
  README table from the fresh run, including bootstrap intervals.
- Flags mean "look closer", never "proven fake": every new signal must
  state its reason and its false-positive risk in `RESULTS.md`.
