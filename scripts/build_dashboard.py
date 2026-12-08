#!/usr/bin/env python3
"""
Build reports/seo_dashboard.html from data that is already on disk:
data/site-scan.json (scripts/scan_site.py), data/gsc_index_state.json and, when present,
the newest exports/gsc_performance_*.json. A number that was not measured says so.

Run from repo root:  python3 scripts/scan_site.py && python3 scripts/build_dashboard.py
"""
import collections
import glob
import html
import json
import os

LABELS = (("duplicate_titles", "Ek jaise title wale pages"), ("duplicate_descriptions", "Ek jaisi description"),
          ("no_h1", "Bina H1"), ("closed_with_jobposting", "Band job par JobPosting"),
          ("sitemap_urls", "Sitemap me URL"), ("sitemap_in_two_files", "Do sitemap me ek hi URL"),
          ("sitemap_not_canonical_or_noindex", "Sitemap me galat URL"),
          ("sitemap_without_internal_link", "Sitemap me, par koi link nahi"))


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def table(head, rows):
    cell = lambda tag, v: "<%s>%s</%s>" % (tag, html.escape(str(v)), tag)
    return "<div class=w><table><tr>%s</tr>%s</table></div>" % (
        "".join(cell("th", h) for h in head),
        "".join("<tr>%s</tr>" % "".join(cell("td", v) for v in r) for r in rows))


def main():
    scan, state = read("data/site-scan.json"), read("data/gsc_index_state.json")
    files = sorted(glob.glob("exports/gsc_performance_*.json"))
    gsc = read(files[-1]) if files else {}
    parts = ["<h2>Google me index (URL Inspection API)</h2>"]
    if state:
        reasons = collections.Counter(v.get("coverage") or "Kaaran abhi nahi padha gaya" for v in state.values())
        parts.append("<p>%d job URL jaanche gaye, %d index me mile. Ek baar index mila URL dobara nahi jaancha jata.</p>"
                     % (len(state), sum(bool(v.get("indexed")) for v in state.values())))
        parts.append(table(("Google ka kaaran", "URL"), reasons.most_common(12)))
    else:
        parts.append("<p>Not measured.</p>")
    parts.append("<h2>Google search, 28 din</h2>")
    if gsc:
        rows = []
        for key, name in (("last28", "Abhi"), ("before28", "Pehle")):
            t = (gsc[key]["total"] or [{}])[0]
            rows.append((name, gsc[key]["from"] + " se " + gsc[key]["to"], int(t.get("clicks", 0)), int(t.get("impressions", 0))))
        parts.append(table(("", "Tareekh", "Clicks", "Impressions"), rows))
    else:
        parts.append("<p>Not measured: exports/ me koi file nahi.</p>")
    parts.append("<h2>Site ki jaanch (%s)</h2>" % html.escape(scan.get("date", "not measured")))
    parts.append(table(("Cheez", "Ginti"), [(name, scan.get(key, "not measured")) for key, name in LABELS]))
    parts.append(table(("Folder", "Pages", "Indexable", "Sitemap me", "Open job", "Band job", "250 se kam apne shabd"),
                       [(k, v.get("pages"), v.get("indexable", "-"), v.get("in_sitemap", "-"), v.get("open", "-"),
                         v.get("closed", "-"), v.get("thin_under_250_unique", "-")) for k, v in scan.get("types", {}).items()]))
    os.makedirs("reports", exist_ok=True)
    with open("reports/seo_dashboard.html", "w", encoding="utf-8") as f:
        f.write("<!DOCTYPE html><html lang=hi-Latn><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                "<meta name=robots content=noindex><title>SEO dashboard</title><style>:root{color-scheme:light dark}"
                "body{font:16px/1.5 system-ui;max-width:900px;margin:24px auto;padding:0 16px}.w{overflow-x:auto}"
                "table{border-collapse:collapse;margin:12px 0}td,th{border-bottom:1px solid #8886;padding:6px 14px 6px 0;"
                "text-align:left;font-variant-numeric:tabular-nums}</style><h1>SEO dashboard</h1>" + "".join(parts))
    print("Written: reports/seo_dashboard.html")


if __name__ == "__main__":
    main()
