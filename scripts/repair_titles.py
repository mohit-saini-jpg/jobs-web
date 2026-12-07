#!/usr/bin/env python3
"""
Repair <title> tags that the old AI step cut in the middle of a word
("... Admit Car | Top Sarkari Jobs"). That code sliced long titles to exactly
46 characters, so only those are touched.
Run from repo root:  python3 scripts/repair_titles.py
"""
import html
import os
import re

SITE = " | Top Sarkari Jobs"
CUT_AT = 65 - len(SITE)
MARK = "<!-- tsj-ai-enriched -->"
TITLE_RE = re.compile(r"<title>([^<]*)</title>")


REFERENCE_RE = re.compile(
    r'<h1[^>]*>(.*?)</h1>|<meta (?:name="description"|property="og:description") content="([^"]*)"', re.S)


def words(text):
    return set(re.findall(r"\w+", html.unescape(re.sub(r"<[^>]+>", " ", text)).lower()))


def repaired(title, page):
    bare = html.unescape(title)
    if not bare.endswith(SITE):
        return None
    bare = bare[:-len(SITE)]
    if len(bare) != CUT_AT or " " not in bare:
        return None
    head, last = bare.rsplit(" ", 1)
    # Keep the last word when the page uses it as a whole word: it was not cut.
    known = words(" ".join(a or b for a, b in REFERENCE_RE.findall(page)))
    tail = re.findall(r"\w+", last.lower())
    # "2" out of "2026" also appears on its own somewhere: treat it as cut.
    cut_number = bool(tail) and tail[-1].isdigit() and any(
        len(w) > len(tail[-1]) and w.isdigit() and w.startswith(tail[-1]) for w in known)
    if tail and not cut_number and all(w in known for w in tail):
        head = bare
    new = head.rstrip(" ,;:|-–(&") + SITE
    return None if new == html.unescape(title) else new


def main():
    fixed = 0
    for name in os.listdir("jobs"):
        path = os.path.join("jobs", name, "index.html")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            page = f.read()
        if MARK not in page:
            continue
        m = TITLE_RE.search(page)
        new = repaired(m.group(1), page) if m else None
        if not new:
            continue
        page = page[:m.start(1)] + html.escape(new) + page[m.end(1):]
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(page)
        fixed += 1
    print(f"Repaired {fixed} cut-off titles")


if __name__ == "__main__":
    main()
