# -*- coding: utf-8 -*-
"""
Complete_Jobs_Full_Data.json par job ledger chalao (repo root se):  python scraper/job_ledger_run.py [--dry]
Workflows (scraper-fja-education, merge-sr) merge/keep_latest_sr ke BAAD chalate hain, taaki ledger
hamesha final JSON + origin/main ke ledger par chale (git reset --hard ledger nahi mitata).
--dry: kuch likhta nahi, sirf report.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import job_ledger  # noqa: E402

DATA = "Complete_Jobs_Full_Data.json"


def main():
    dry = "--dry" in sys.argv
    with open(DATA, encoding="utf-8") as f:
        master = json.load(f)
    rep = job_ledger.process(master, write=not dry)
    print(f"[LEDGER] new={len(rep['new'])} changed={len(rep['changed'])} SR=FJA pairs={rep['pairs']} "
          f"secondary={rep['secondary']} list_only={rep['list_only']} expired_dropped={rep['expired_dropped']} "
          f"ledger={rep['ledger_size']}{' (baseline)' if rep.get('bootstrap') else ''}")
    for c in rep["changed"][:10]:
        print(f"  changed: {c['title'][:70]} -> {c['what']}")
    if not dry:
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump(master, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
