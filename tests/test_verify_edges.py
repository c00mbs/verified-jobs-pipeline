"""Edge cases for the verification model. Sample/fictional data only.
Run: python3 tests/test_verify_edges.py  (also collected by pytest)"""
import sys
from datetime import date
sys.path.insert(0, "src")
from verify import status, dedupe, report, RECHECK_DAYS

TODAY = date(2026, 12, 20)
def job(checked, employer="A", title="T", location="L"):
    return {"employer": employer, "title": title, "location": location,
            "last_checked": checked}

def test_freshness_boundaries():
    assert status(job("2026-12-13"), TODAY) == "verified"   # exactly 7 days
    assert status(job("2026-12-12"), TODAY) == "due"        # 8 days
    assert status(job("2026-12-10"), TODAY) == "due"        # exactly 10 days
    assert status(job("2026-12-09"), TODAY) == "overdue"    # 11 days
    assert status(job("2026-12-20"), TODAY) == "verified"   # today
    assert RECHECK_DAYS == 7

def test_dedupe_keeps_freshest_and_is_case_insensitive():
    rows = [job("2026-12-10"), job("2026-12-19", employer="a", title="t")]
    out = dedupe(rows)
    assert len(out) == 1 and out[0]["last_checked"] == "2026-12-19"

def test_dedupe_keeps_distinct_locations():
    rows = [job("2026-12-19", location="L1"), job("2026-12-19", location="L2")]
    assert len(dedupe(rows)) == 2

def test_report_labels_every_row_and_sets_recheck():
    out = report([job("2026-12-01"), job("2026-12-19", title="U")], TODAY)
    by_title = {r["title"]: r for r in out}
    assert by_title["T"]["status"] == "overdue"
    assert by_title["U"]["status"] == "verified"
    assert by_title["U"]["recheck_due"] == "2026-12-26"

if __name__ == "__main__":
    test_freshness_boundaries()
    test_dedupe_keeps_freshest_and_is_case_insensitive()
    test_dedupe_keeps_distinct_locations()
    test_report_labels_every_row_and_sets_recheck()
    print("verify edge tests passed")
