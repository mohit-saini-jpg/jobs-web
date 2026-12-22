#!/usr/bin/env python3
"""
build_priority_sitemap.py: sitemap-priority.xml = sirf ACTIVE pages (index-priority, 2026-12-22).

Kya jata hai:
  - khuli job (JobPosting, validThrough aaj ya aage)
  - taaza result / admit card / answer key (RESULT_DAYS), admission (ADMISSION_DAYS)
  - scheme / yojana (lambe chalne wale: umar ki seema nahi)
  - live hub pages (latest jobs, results, admit card, answer key, admissions, schemes)
Kya nahi: expired job, noindex, redirect/410, apna canonical na ho wala, thin page.
lastmod = asli badlav (first-seen ya JSON-LD dateModified), build date kabhi nahi.
Order: sabse naya lastmod pehle. Chalao: python scripts/build_priority_sitemap.py (build_sitemaps ke baad).
Output: sitemap-priority.xml, data/priority-urls.json (IndexNow / Google submit isse padhte hain).
"""
import json
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sitemaps as sm  # noqa: E402

TODAY = sm.TODAY
RESULT_DAYS = 30      # result / admit card / answer key: itne din tak "current"
ADMISSION_DAYS = 60   # admission form
MIN_WORDS = sm.MIN_WORDS

HUBS = ["/", "/section/latest-jobs/", "/section/results/", "/section/admit-card/",
        "/section/answer-key/", "/section/admissions/", "/section/govt-scheme-yojna/",
        "/section/last-date-reminder/", "/section/upcoming-jobs/", "/section/today-updates/"]

_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_TYPES = [  # pehla match jeetta hai
    ("answer-key", re.compile(r"answer\s*key", re.I)),
    ("admit-card", re.compile(r"admit\s*card|hall\s*ticket|call\s*letter", re.I)),
    ("result", re.compile(r"\bresults?\b|merit\s*list|cut[\s-]*off", re.I)),
    ("scheme", re.compile(r"\byojan[ae]\b|\byojna\b|\bscheme\b", re.I)),
    ("admission", re.compile(r"admission|counsel+ing", re.I)),
]
_JOBPOSTING_RE = re.compile(r'"@type"\s*:\s*"JobPosting"')


def classify(head, title):
    """('job'|'result'|'admit-card'|'answer-key'|'admission'|'scheme'|None, expired?)"""
    m = sm._VT_RE.search(head)
    expired = bool(m and m.group(1) < TODAY)
    if _JOBPOSTING_RE.search(head):
        return "job", expired
    for name, rx in _TYPES:
        if rx.search(title):
            return name, False
    return None, False


STALE_DAYS = 90       # result/admit card/answer key/admission isse purani: sitemap se bahar (page live rehta hai)


def collect(listed=None):
    """(active [(url, type, lastmod)], stats, stale {url}).
    listed = build_sitemaps.quality_job_urls(...) ka output (khuli, noindex-nahi, thin/dup-nahi pages);
    None ho to yahi se banta hai. stale = purane result/admit/answer-key/admission: sitemap-jobs.xml se bahar
    (crawl budget active par), page online + indexable rehta hai, kuch delete/noindex nahi."""
    if listed is None:
        listed, _ = sm.quality_job_urls(sm.urls_from_dir("jobs", exclude_expired=True))
    out, stats, stale = [], {}, set()
    stale_cut = (date.today() - timedelta(days=STALE_DAYS)).isoformat()
    for url, _title in listed:
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        nu = url.rstrip("/") + "/"
        if not sm.servable(nu):  # redirect/410/canonical-elsewhere nahi
            continue
        try:
            with open(os.path.join(sm.ROOT, "jobs", slug, "index.html"), encoding="utf-8", errors="ignore") as f:
                head = f.read(60000)
        except OSError:
            continue
        t = _TITLE_RE.search(head)
        title = " ".join(re.sub(r"<[^>]+>", " ", t.group(1)).split()) if t else slug.replace("-", " ")
        kind, expired = classify(head, title)
        if not kind or expired:
            continue
        lm = sm._lastmod_for(nu)
        if kind in ("result", "admit-card", "answer-key", "admission"):
            limit = ADMISSION_DAYS if kind == "admission" else RESULT_DAYS
            cutoff = (date.today() - timedelta(days=limit)).isoformat()
            if lm and lm < stale_cut:
                stale.add(nu)
            if not lm or lm < cutoff:
                continue
        vt = sm._VT_RE.search(head)
        out.append((nu, kind, lm or "", vt.group(1) if vt else ""))
        stats[kind] = stats.get(kind, 0) + 1
    return out, stats, stale


def write(items):
    items = sorted(items, key=lambda x: (x[2], x[0]), reverse=True)  # sitemap: naya lastmod pehle
    hubs = [f"{sm.BASE}{h}" for h in HUBS if sm.servable(f"{sm.BASE}{h}")]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for h in hubs:  # hub ki lastmod nahi (rozana badalti hai, asli tareekh pata nahi) -> chhodi
        lines.append(f'  <url><loc>{h}</loc><changefreq>daily</changefreq><priority>1.0</priority></url>')
    for u, kind, lm, _dl in items:
        tag = f"<lastmod>{lm}</lastmod>" if lm else ""
        lines.append(f'  <url><loc>{u}</loc>{tag}<changefreq>daily</changefreq><priority>0.9</priority></url>')
    lines.append("</urlset>")
    with open(os.path.join(sm.ROOT, "sitemap-priority.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(sm.ROOT, "data", "priority-urls.json"), "w", encoding="utf-8") as f:
        json.dump({"date": TODAY, "urls": [{"url": u, "type": k, "lastmod": lm, "deadline": dl} for u, k, lm, dl in sorted(items, key=lambda x: (x[3] or "9999", x[0]))]},
                  f, separators=(",", ":"))
    return len(hubs)


def main():
    items, stats, stale = collect()
    hubs = write(items)
    print(f"sitemap-priority.xml: {hubs} hubs + {len(items)} pages {stats}; stale (>{STALE_DAYS}d) notice pages: {len(stale)}")


if __name__ == "__main__":
    main()
