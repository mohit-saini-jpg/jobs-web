#!/usr/bin/env python3
"""
Measure every built page once and write the result to data/site-scan.json (totals) and,
with --rows FILE, one JSON line per page for further analysis. Reads only; changes no page.

Run from repo root:  python3 scripts/scan_site.py [--rows FILE]
"""
import collections
import glob
import json
import re
import sys

from seo_pages import (AI_SPAN_RE, HIDDEN_RE, TITLE_RE, TODAY, H1_RE, last_date_shown, plain)

FOLDERS = ("jobs", "education", "state", "section", "category", "district", "qualification",
           "state-jobs", "vle", "all-jobs", "tools")
CANON_RE = re.compile(r'rel="canonical"\s+href="https?://[^/"]+([^"]*)')
DESC_RE = re.compile(r'<meta\s+name="description"\s+content="([^"]*)')
HREF_RE = re.compile(r'<a\b[^>]*?\bhref="([^"#?]+)')
AI_FAQ_RE = re.compile(r"<!-- TSJ_AI_FAQ_START -->(.*?)<!-- TSJ_AI_FAQ_END -->", re.S)
# Sources the data is collected from; a link to them is not an official link.
SOURCES = re.compile(r"freejobalert|sarkariresult|sarkariresultshine|topsarkarijobs|rojgarresult|"
                     r"whatsapp|telegram|t\.me|facebook|instagram|youtube|twitter|x\.com|google\.|play\.google|arattai", re.I)
WORD_RE = re.compile(r"\w+", re.U)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def sitemap_urls():
    urls = collections.Counter()
    for path in glob.glob("sitemap-*.xml"):
        if path != "sitemap-index.xml":
            urls.update(set(re.findall(r"<loc>https?://[^/<]+([^<]*)</loc>", read(path))))
    return urls


def measure(path, page):
    url = "/" + path.replace("\\", "/")
    url = url[:-len("index.html")] if url.endswith("/index.html") else url
    body = page[page.find("</head>"):]
    shown = HIDDEN_RE.sub(" ", body)
    ai = " ".join([m.group(2) for m in AI_SPAN_RE.finditer(shown)] + AI_FAQ_RE.findall(shown))
    words = WORD_RE.findall(plain(shown).lower())
    title, h1, desc, canon = TITLE_RE.search(page), H1_RE.search(page), DESC_RE.search(page), CANON_RE.search(page)
    links = HREF_RE.findall(shown)
    last = last_date_shown(page) if "detail-h1" in page else None
    shingles = {hash(" ".join(words[i:i + 8])) for i in range(0, max(0, len(words) - 8))}
    return {
        "url": url, "type": url.split("/")[1], "detail": 'class="detail-h1"' in page,
        "title": plain(title.group(2)) if title else "", "h1": plain(h1.group(1)) if h1 else "",
        "desc": desc.group(1) if desc else "", "canon": canon.group(1) if canon else "",
        "noindex": bool(re.search(r'name="robots"\s+content="[^"]*noindex', page)),
        "words": len(words), "ai_words": len(WORD_RE.findall(plain(ai))),
        "last": last, "open": None if not last else last >= TODAY,
        "jobposting": '"@type": "JobPosting"' in page or '"@type":"JobPosting"' in page,
        "official": sum(1 for x in links if x.startswith("http") and not SOURCES.search(x)),
        "pdf": any(x.lower().endswith(".pdf") for x in links if not SOURCES.search(x)),
        "updated": bool(re.search(r"Updated\s+\d{1,2}\s+\w+\s+20\d\d|Last Updated", plain(shown)[:4000])),
        "links": sorted({x for x in links if x.startswith("/")}), "kb": len(page) // 1024,
        "_s": shingles,
    }


def main():
    rows = []
    paths = [p for f in FOLDERS for p in glob.glob(f + "/**/*.html", recursive=True)]
    paths += glob.glob("*.html")
    for path in paths:
        page = read(path)
        if "<title" in page:
            rows.append(measure(path, page))
    # A word group seen on more than 20 pages of the same type is template text.
    for kind in {r["type"] for r in rows}:
        group = [r for r in rows if r["type"] == kind]
        seen = collections.Counter(s for r in group for s in r["_s"])
        limit = max(3, min(20, len(group) // 10))
        for r in group:
            own = {s for s in r["_s"] if seen[s] <= limit}
            r["unique_words"] = len(own)
            r["copies"] = round(1 - sum(seen[s] == 1 for s in own) / len(own), 2) if own else 1
            del r["_s"]
    maps = sitemap_urls()
    disk = {r["url"]: r for r in rows}
    indexable = [r for r in rows if not r["noindex"] and r["canon"] in ("", r["url"])]
    linked = {l for r in rows for l in r["links"] if l != r["url"]}
    total = {"date": TODAY, "types": {}}
    for kind in sorted({r["type"] for r in rows}):
        g = [r for r in rows if r["type"] == kind]
        i = [r for r in g if not r["noindex"] and r["canon"] in ("", r["url"])]
        total["types"][kind if kind in FOLDERS else "root"] = {
            "pages": len(g), "indexable": len(i), "in_sitemap": sum(r["url"] in maps for r in i),
            "closed": sum(r["open"] is False for r in i), "open": sum(r["open"] is True for r in i),
            "thin_under_250_unique": sum(r["unique_words"] < 250 for r in i),
            "no_official_link": sum(r["detail"] and not r["official"] for r in i),
            "no_updated_line": sum(r["detail"] and not r["updated"] for r in i),
            "ai_words_share": round(sum(r["ai_words"] for r in i) / max(1, sum(r["words"] for r in i)), 3),
        } if kind in FOLDERS else {"pages": total["types"].get("root", {}).get("pages", 0) + len(g)}
    dup = lambda key: sum(n for v, n in collections.Counter(r[key] for r in indexable if r[key]).items() if n > 1)
    total.update({
        "duplicate_titles": dup("title"), "duplicate_descriptions": dup("desc"),
        "no_h1": sum(not r["h1"] for r in indexable), "no_canonical": sum(not r["canon"] for r in rows),
        "closed_with_jobposting": sum(r["jobposting"] and r["open"] is False for r in rows),
        "sitemap_urls": len(maps), "sitemap_in_two_files": sum(n > 1 for n in maps.values()),
        "sitemap_not_canonical_or_noindex": sum(1 for u in maps if u in disk and (disk[u]["noindex"] or disk[u]["canon"] not in ("", u))),
        "sitemap_closed_jobs": sum(1 for u in maps if u in disk and disk[u]["open"] is False),
        "sitemap_without_internal_link": sum(1 for u in maps if u in disk and u not in linked),
    })
    with open("data/site-scan.json", "w", encoding="utf-8") as f:
        json.dump(total, f, indent=1)
    if "--rows" in sys.argv:
        with open(sys.argv[sys.argv.index("--rows") + 1], "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps(total, indent=1))


if __name__ == "__main__":
    main()
