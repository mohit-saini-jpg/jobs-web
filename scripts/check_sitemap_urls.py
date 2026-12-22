#!/usr/bin/env python3
"""
check_sitemap_urls.py: har sitemap URL ki jaanch (bina network): 404 / redirect / 410 / noindex / canonical.
Exit 1 agar koi bhi kharab URL mile. Chalao: python scripts/check_sitemap_urls.py [--quiet]

Kharab = (a) disk par index.html nahi (404), (b) vercel.json / _redirects / redirect-map me source (301),
(c) _gone_urls.txt me (410), (d) noindex, (e) canonical kisi aur URL par, (f) legacy .html.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sitemaps as sm  # noqa: E402

LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
ROBOTS = re.compile(r'<meta\s+name="robots"\s+content="([^"]*)"', re.I)


def sitemap_files():
    idx = open(os.path.join(sm.ROOT, "sitemap-index.xml"), encoding="utf-8").read()
    return [u[len(sm.BASE) + 1:] for u in LOC.findall(idx)]


def main():
    bad = {}
    total = 0
    for name in sitemap_files():
        path = os.path.join(sm.ROOT, name)
        if not os.path.isfile(path):
            bad.setdefault("sitemap file missing", []).append(name)
            continue
        for url in LOC.findall(open(path, encoding="utf-8").read()):
            total += 1
            rel = url[len(sm.BASE):] if url.startswith(sm.BASE) else None
            if rel is None:
                bad.setdefault("foreign host", []).append((name, url))
                continue
            if re.search(r"\.html/?$", rel) and not rel.startswith("/tools/"):
                bad.setdefault("legacy .html", []).append((name, url))
            if rel != "/" and rel.rstrip("/") + "/" in sm._MOVED:
                bad.setdefault("redirect/410 source", []).append((name, url))
                continue
            fp = os.path.join(sm.ROOT, rel.strip("/"), "index.html") if not rel.endswith(".html") \
                else os.path.join(sm.ROOT, rel.strip("/"))
            if rel == "/":
                fp = os.path.join(sm.ROOT, "index.html")
            if not os.path.isfile(fp):
                bad.setdefault("404 (no file)", []).append((name, url))
                continue
            head = open(fp, encoding="utf-8", errors="ignore").read(8000)
            m = ROBOTS.search(head)
            if m and "noindex" in m.group(1).lower():
                bad.setdefault("noindex", []).append((name, url))
            c = sm._CANON_RE.search(head)
            if c and c.group(1).rstrip("/") != url.rstrip("/"):
                bad.setdefault("canonical elsewhere", []).append((name, url))
    quiet = "--quiet" in sys.argv
    print(f"sitemap URLs checked: {total}")
    for k, v in bad.items():
        print(f"  {k}: {len(v)}")
        if not quiet:
            for x in v[:15]:
                print("    ", x)
    print("RESULT:", "FAIL" if bad else "OK (0 redirecting/404/noindex URLs)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
