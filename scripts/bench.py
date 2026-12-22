"""Micro-benchmark over the fictional eval set — this machine's numbers only.

Run: python3 scripts/bench.py
No network, no live data. A smoke benchmark, not a performance claim.
"""
import json
import pathlib
import sys
import time
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from scoring import scored_report  # noqa: E402


def main() -> None:
    jobs = json.loads((ROOT / "data" / "eval_listings.json").read_text())
    if isinstance(jobs, dict):
        jobs = jobs.get("listings", [])
    today = date.today()
    iterations = 200
    scored_report(jobs, today)  # warm up / fail loud if the API moved
    start = time.perf_counter()
    for _ in range(iterations):
        scored_report(jobs, today)
    elapsed = time.perf_counter() - start
    print(f"scored_report ({len(jobs)} fictional listings)  {iterations} ops  "
          f"{elapsed * 1000:.1f} ms  {iterations / elapsed:,.0f} ops/sec")
    print("Fictional data, single machine - a smoke benchmark, not a performance claim.")


if __name__ == "__main__":
    main()
