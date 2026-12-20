"""Employer-source job verification model (sample data only)."""
import json, sys
from datetime import date, timedelta

RECHECK_DAYS = 7

def status(job: dict, today: date) -> str:
    checked = date.fromisoformat(job["last_checked"])
    age = (today - checked).days
    if age <= RECHECK_DAYS:
        return "verified"
    if age <= RECHECK_DAYS + 3:
        return "due"
    return "overdue"

def dedupe(jobs: list[dict]) -> list[dict]:
    best: dict[tuple, dict] = {}
    for job in jobs:
        key = (job["employer"].lower(), job["title"].lower(), job["location"].lower())
        if key not in best or job["last_checked"] > best[key]["last_checked"]:
            best[key] = job
    return list(best.values())

def report(jobs: list[dict], today: date) -> list[dict]:
    return [{**j, "status": status(j, today),
             "recheck_due": (date.fromisoformat(j["last_checked"]) + timedelta(days=RECHECK_DAYS)).isoformat()}
            for j in dedupe(jobs)]

if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/sample_jobs.json"))
    for row in report(jobs, date.today()):
        print(f"{row['status']:>8}  {row['employer']} — {row['title']} ({row['location']})  recheck {row['recheck_due']}")
