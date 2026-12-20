import sys
from datetime import date
sys.path.insert(0, "src")
from verify import status, dedupe, report

TODAY = date(2026, 12, 20)
def job(checked): return {"employer":"A","title":"T","location":"L","last_checked":checked}

assert status(job("2026-12-19"), TODAY) == "verified"
assert status(job("2026-12-11"), TODAY) == "due"
assert status(job("2026-12-01"), TODAY) == "overdue"
assert len(dedupe([job("2026-12-10"), job("2026-12-19")])) == 1
assert report([job("2026-12-19")], TODAY)[0]["recheck_due"] == "2026-12-26"
print("verify tests passed")
