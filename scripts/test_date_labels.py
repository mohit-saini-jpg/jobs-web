#!/usr/bin/env python3
"""python scripts/test_date_labels.py : "revised" wali line kab aakhri tareekh hai, kab nahi."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))
from date_labels import drop_false_extension, is_deadline_label  # noqa: E402

YES = ["Extended Last Date", "Revised Application Last Date", "Ministry letter extending last date", "Date Extended",
       "Extended closing date", "Application period extended up to", "Last date for receipt of application (extended)"]
NO = ["Revised advertisement published", "Date of revised notice", "Corrigendum (revised vacancies)",
      "Online application starts (revised)", "End of fixed tenure (extendable)", "Re-advertisement Date (applications re-opened)"]
assert all(is_deadline_label(x) for x in YES), [x for x in YES if not is_deadline_label(x)]
assert not any(is_deadline_label(x) for x in NO), [x for x in NO if is_deadline_label(x)]


def job(label, value="16.12.2026"):
    return {"important_dates": {"extended_last_date": value, "last_date_to_apply": "31 December 2026"},
            "content_sections": [{"tables": [{"rows": [{"event": label, "date": "16.12.2026"}]}]}]}


wrong, right, unknown = job(NO[0]), job(YES[0]), job(NO[0], "20.12.2026")
assert drop_false_extension(wrong) and "extended_last_date" not in wrong["important_dates"]
assert wrong["important_dates"]["revised advertisement published"] == "16.12.2026"
assert not drop_false_extension(right) and not drop_false_extension(unknown) and not drop_false_extension({})
assert right["important_dates"]["extended_last_date"] and unknown["important_dates"]["extended_last_date"]
print("OK date labels")
