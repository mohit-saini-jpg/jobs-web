#!/usr/bin/env python3
"""
feed.xml: RSS 2.0 of the newest indexable job pages (from sitemap-jobs-new.xml, which
build_sitemaps.py already limits to live, self-canonical, non-noindex pages).

Why: feed readers (Feedly, Inoreader), IFTTT/Zapier-style tools and blog platforms can
pick up new jobs on their own and link back. Title/description come from each page's own
<title> and meta description (no invented text). Run after build_sitemaps.py.

Run from repo root:  python3 scripts/build_rss.py
"""
import email.utils
import html
import os
import re
import datetime

BASE = "https://www.topsarkarijobs.com"
LIMIT = 100
LOC_RE = re.compile(r"<url><loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>")
TITLE_RE = re.compile(r"<title>([^<]*)</title>")
DESC_RE = re.compile(r'<meta\s+[^>]*?name=["\']description["\'][^>]*?content=["\']([^"\']*)')


def main():
    if not os.path.exists("sitemap-jobs-new.xml"):
        print("[rss] sitemap-jobs-new.xml missing, skip")
        return
    rows = LOC_RE.findall(open("sitemap-jobs-new.xml", encoding="utf-8").read())
    rows.sort(key=lambda r: r[1], reverse=True)
    items = []
    for url, lastmod in rows:
        path = url[len(BASE) + 1:] + "index.html"
        if not os.path.isfile(path):
            continue
        page = open(path, encoding="utf-8", errors="ignore").read(20000)
        t, d = TITLE_RE.search(page), DESC_RE.search(page)
        if not t:
            continue
        day = datetime.datetime.strptime(lastmod[:10], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
        items.append(
            "<item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid>"
            "<pubDate>%s</pubDate><description>%s</description></item>"
            % (html.escape(html.unescape(t.group(1).strip()), quote=False), url, url,
               email.utils.format_datetime(day),
               html.escape(html.unescape(d.group(1).strip()) if d else "", quote=False)))
        if len(items) >= LIMIT:
            break
    now = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
           "<title>Top Sarkari Jobs - Latest Government Jobs</title><link>%s/</link>"
           '<atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>'
           "<description>Latest government job notifications, results and admit cards.</description>"
           "<language>en-in</language><lastBuildDate>%s</lastBuildDate>\n%s\n</channel></rss>\n"
           % (BASE, BASE, now, "\n".join(items)))
    with open("feed.xml", "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("[rss] feed.xml: %d items" % len(items))


if __name__ == "__main__":
    main()
