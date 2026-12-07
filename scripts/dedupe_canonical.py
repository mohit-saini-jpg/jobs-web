#!/usr/bin/env python3
"""
Job pages published twice: same heading, last date, vacancies and place.

One address of each group stays the original; the others keep working but name it as
canonical, so Google indexes one copy. Nothing is deleted or redirected. Safe to run again.

Run from repo root:  python3 scripts/dedupe_canonical.py [--dry-run]
"""
import collections
import glob
import re
import sys

from seo_pages import BASE, H1_RE, plain, squash, stat

CANON_RE = re.compile(r'(<link\s+rel="canonical"\s+href=")([^"]*)(")')
SHARED_RE = re.compile(r'(<meta\s+property="og:url"\s+content="|<link[^>]*\bhreflang="[^"]*"[^>]*\bhref=")[^"]*(")')


def url_of(path):
    return BASE + "/" + path.replace("\\", "/")[:-len("index.html")]


def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read()


def main():
    paths = glob.glob("jobs/*/index.html") + glob.glob("state/**/index.html", recursive=True)
    groups = collections.defaultdict(list)
    for path in paths:
        page = read(path)
        h1 = H1_RE.search(page)
        canon = CANON_RE.search(page)
        if not h1 or not canon or 'class="detail-h1"' not in page or 'content="noindex' in page:
            continue
        heading = squash(plain(h1.group(1)))
        if len(heading) < 20:  # too short to prove two pages are the same job
            continue
        key = (heading, stat(page, "Last Date"), stat(page, "Vacancies"), stat(page, "Location"))
        groups[key].append((path, canon.group(2)))

    changed = copies = 0
    for members in groups.values():
        urls = {url_of(p) for p, _ in members}
        # Pages already pointing outside the group were handled by another rule.
        own = [(p, c) for p, c in members if c in urls]
        if len(own) < 2:
            continue
        # Stable choice: /jobs/ before /state/, then the shortest address.
        original = min((url_of(p) for p, _ in own), key=lambda u: ("/jobs/" not in u, len(u), u))
        for path, canon in own:
            if url_of(path) == original:
                continue
            copies += 1
            if canon == original:
                continue
            page = CANON_RE.sub(lambda m: m.group(1) + original + m.group(3), read(path), count=1)
            page = SHARED_RE.sub(lambda m: m.group(1) + original + m.group(2), page)
            changed += 1
            if "--dry-run" not in sys.argv:
                with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                    f.write(page)
    print("Duplicate job pages: %d copies point to an original (%d updated now)" % (copies, changed))


if __name__ == "__main__":
    main()
