#!/usr/bin/env python3
"""
Read Search Console data from exports/ and print what to work on.

Accepts the JSON of scripts/export_google_data.js, or the CSV files of the Search Console
"Export" button (Queries.csv, Pages.csv). Writes exports/gsc_report.md.

Run from repo root:  python3 scripts/analyze_gsc_export.py
"""
import csv
import glob
import json
import os
import re

BRAND = re.compile(r"top\s*sark|sarkari\s*top|topsark", re.I)


def number(text):
    return float(re.sub(r"[^\d.]", "", str(text)) or 0)


def load():
    """({"query": rows, "page": rows}, rows of the period before or None); row = name, clicks, impressions, position."""
    files = sorted(glob.glob("exports/gsc_performance_*.json"))
    if files:
        with open(files[-1], encoding="utf-8") as f:
            data = json.load(f)

        def rows(period, kind):
            return [(r["keys"][0], r["clicks"], r["impressions"], r["position"]) for r in data[period][kind]]
        return ({k: rows("last28", k) for k in ("query", "page")},
                {k: rows("before28", k) for k in ("query", "page")})
    found = {}
    for kind, name in (("query", "Queries"), ("page", "Pages")):
        for path in glob.glob("exports/**/%s.csv" % name, recursive=True):
            with open(path, encoding="utf-8-sig") as f:
                found[kind] = [(r[0], number(r[1]), number(r[2]), number(r[4])) for r in list(csv.reader(f))[1:] if len(r) >= 5]
    return found, None


def table(title, rows):
    lines = ["", "## " + title, "", "| Name | Clicks | Impressions | Position |", "|---|---:|---:|---:|"]
    lines += ["| %s | %d | %d | %.1f |" % (r[0].replace("|", "/"), r[1], r[2], r[3]) for r in rows[:30]]
    return lines if rows else ["", "## " + title, "", "None."]


def main():
    now, before = load()
    if not now:
        print("No data in exports/. See reports/GSC_GA4_DATA_REQUEST.md.")
        return
    queries, pages = now.get("query", []), now.get("page", [])
    by_views = lambda r: -r[2]
    plain = [q for q in queries if not BRAND.search(q[0])]
    out = ["# Search Console report", "",
           "Clicks from queries: %d, of which brand name %d." % (
               sum(q[1] for q in queries), sum(q[1] for q in queries if BRAND.search(q[0])))]
    out += table("Close to page one (position 8 to 20)", sorted((q for q in plain if 8 <= q[3] <= 20 and q[2] >= 10), key=by_views))
    out += table("Seen but not clicked (position under 8, CTR under 2%)",
                 sorted((q for q in plain if q[3] < 8 and q[2] >= 20 and q[1] / q[2] < 0.02), key=by_views))
    out += table("Pages with most impressions", sorted(pages, key=by_views))
    if before:
        old = {r[0]: r for r in before.get("page", [])}
        lost = [(u, c - old[u][1], i, p) for u, c, i, p in pages if u in old and c < old[u][1]]
        out += table("Pages that lost clicks (change against the 28 days before)", sorted(lost, key=lambda r: r[1]))
    os.makedirs("exports", exist_ok=True)
    with open("exports/gsc_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("Written: exports/gsc_report.md")


if __name__ == "__main__":
    main()
