#!/usr/bin/env python3
"""
gsc_candidates.py: 410 ke candidate URL (sirf list, kuch badalta nahi). Output: data/gsc-candidates.json.

Candidate = disk par page hai AUR (a) purane source (sarkarinetwork / sarkariresultshine) ka page, ya (b) JobPosting ki
last date 30+ din pehle nikal chuki. Redirect/410 wale pehle se nahi. Final faisla scripts/gsc_keep_list.js (GSC) karta hai.
Source pehchan: job data ka `_scraped_from` host ya slug prefix (sn_/shine_). Data CI me padhta hai (Complete_Jobs_Full_Data.json).
Chalao: python scripts/gsc_candidates.py
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://www.topsarkarijobs.com"
OLD_SOURCES = ("sarkarinetwork", "sarkariresultshine", "sarkariresult.shine", "shine")
VT = re.compile(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})')
TODAY = datetime.date.today()
CUT = (TODAY - datetime.timedelta(days=30)).isoformat()


def slug_of(job):
    s = job.get("slug") or ""
    return s.strip("/").split("/")[-1]


def source_slugs():
    out = {}
    try:
        d = json.load(open("Complete_Jobs_Full_Data.json", encoding="utf-8"))
    except Exception as e:
        print("WARNING: job data not read:", e)
        return out
    jobs = d.get("jobs", d) if isinstance(d, dict) else d
    for j in jobs if isinstance(jobs, list) else []:
        src = (j.get("_scraped_from") or "").lower()
        if any(k in src for k in OLD_SOURCES) and slug_of(j):
            out[slug_of(j)] = "old-source"
    return out


def moved():
    out = set()
    for n in ("_redirects", "_gone_urls.txt"):
        for l in open(n, encoding="utf-8", errors="ignore"):
            p = l.split()
            if p and not p[0].startswith("#"):
                out.add(p[0].replace(BASE, "").rstrip("/") + "/")
    return out


def main():
    src = source_slugs()
    mv = moved()
    cands = {}
    for slug in os.listdir("jobs"):
        p = "/jobs/%s/" % slug
        fp = "jobs/%s/index.html" % slug
        if p in mv or not os.path.isfile(fp):
            continue
        reason = src.get(slug) or ("old-source" if re.match(r"(sn|shine)_", slug) else "")
        if not reason:
            m = VT.search(open(fp, encoding="utf-8", errors="ignore").read(60000))
            if m and m.group(1) < CUT:
                reason = "expired-30d"
        if reason:
            cands[BASE + p] = reason
    json.dump({"date": TODAY.isoformat(), "candidates": cands}, open("data/gsc-candidates.json", "w"), separators=(",", ":"))
    from collections import Counter
    print("candidates:", len(cands), dict(Counter(cands.values())))


if __name__ == "__main__":
    sys.exit(main())
