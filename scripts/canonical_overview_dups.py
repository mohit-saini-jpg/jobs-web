#!/usr/bin/env python3
"""
canonical_overview_dups.py: "<topic> Quick Overview" jaise saathi pages jinka heading kisi aur khuli page jaisa hi hai
-> canonical us page par (index-priority, 2026-12-22).

Kyun: GSC "Crawled - currently not indexed" me ye duplicate heading wale pages bharte the (217 pages: result /
date sheet / admission ke "-quick-overview" jode). Google ek hi copy index karta hai; ye canonical se bata dete hain.
Page online rehta hai, koi noindex/301/delete nahi. Sirf slug me 'overview' wale, sirf apne-canonical wale, sirf wahi
jinke heading ka dusra (naya, quality-gate se pass) page servable ho. Dobara chalane par wahi nateeja.

Chalao: python scripts/canonical_overview_dups.py [--dry-run]    (build_sitemaps se pehle)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sitemaps as sm  # noqa: E402

CANON_RE = re.compile(r'(<link\s+rel="canonical"\s+href=")([^"]*)(")')
SHARED_RE = re.compile(r'(<meta\s+property="og:url"\s+content="|<link[^>]*\bhreflang="[^"]*"[^>]*\bhref=")[^"]*(")')


def key(title):
    return re.sub(r"\W+", " ", title).strip().lower()


def main():
    dry = "--dry-run" in sys.argv
    urls = sm.urls_from_dir("jobs", exclude_expired=True)
    kept, _ = sm.quality_job_urls(urls)
    all_, _ = sm.quality_job_urls(urls, keep_thin=True)
    kept_urls = {u for u, _ in kept}
    by_key = {}
    for u, t in kept:
        if sm.servable(u.rstrip("/") + "/"):
            by_key.setdefault(key(t), u.rstrip("/") + "/")
    done = 0
    for u, t in all_:
        if u in kept_urls:
            continue
        nu = u.rstrip("/") + "/"
        slug = nu.rstrip("/").rsplit("/", 1)[-1]
        orig = by_key.get(key(t))
        if "overview" not in slug or not orig or orig == nu or not sm.servable(nu):
            continue
        path = os.path.join(sm.ROOT, "jobs", slug, "index.html")
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            page = f.read()
        new = CANON_RE.sub(lambda m: m.group(1) + orig + m.group(3), page, count=1)
        new = SHARED_RE.sub(lambda m: m.group(1) + orig + m.group(2), new)
        if new != page:
            done += 1
            if not dry:
                with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                    f.write(new)
    print(f"Overview duplicates: {done} pages now name the original as canonical" + (" (dry run)" if dry else ""))


if __name__ == "__main__":
    main()
