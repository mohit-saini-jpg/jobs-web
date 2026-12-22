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

from seo_pages import BASE, CARD_HTML, H1_RE, TABLE_RE, plain, squash, stat

CANON_RE = re.compile(r'(<link\s+rel="canonical"\s+href=")([^"]*)(")')
TITLE_TAG_RE = re.compile(r"<title>([^<]*)</title>")
SHARED_RE = re.compile(r'(<meta\s+property="og:url"\s+content="|<link[^>]*\bhreflang="[^"]*"[^>]*\bhref=")[^"]*(")')


# "Not specified" on one copy and an empty box on the other is the same unknown value
# (2026-12-18: BOBCAPS BDM copies were not merged).
UNKNOWN = {"not specified", "not mentioned", "n/a", "na", "notify later", "notify soon", "not available"}


def vstat(page, label):
    value = stat(page, label)
    return "" if value.strip(" .").lower() in UNKNOWN else value


def path_of(url):
    return url[len(BASE):]


def url_of(path):
    return BASE + "/" + path.replace("\\", "/")[:-len("index.html")]


def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read()


def apply_source_map():
    """Data-stage duplicate (SR=FJA recruitment key, data/source-dup-map.json): duplicate page ka canonical
    original URL par. Sirf canonical (301 tab jab traffic na ho: GSC dekh kar, haath se). Safe to run again."""
    import json
    import os
    if not os.path.exists("data/source-dup-map.json"):
        return
    try:
        pairs = json.load(open("data/source-dup-map.json", encoding="utf-8")).get("dup_to_original", {})
    except Exception:
        return
    done = 0
    for dup, orig in pairs.items():
        dpath, opath = "jobs/%s/index.html" % dup, "jobs/%s/index.html" % orig
        if dup == orig or not (os.path.exists(dpath) and os.path.exists(opath)):
            continue
        page = read(dpath)
        m = CANON_RE.search(page)
        target = BASE + "/jobs/%s/" % orig
        if not m or m.group(2) == target or 'content="noindex' in page:
            continue
        page = CANON_RE.sub(lambda mm: mm.group(1) + target + mm.group(3), page, count=1)
        page = SHARED_RE.sub(lambda mm: mm.group(1) + target + mm.group(2), page)
        done += 1
        if "--dry-run" not in sys.argv:
            with open(dpath, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(page)
    print("Source duplicate (SR=FJA): %d pages now point to the original (canonical)" % done)


def main():
    apply_source_map()
    paths = (glob.glob("jobs/*/index.html") + glob.glob("state/**/index.html", recursive=True)
             + glob.glob("education/*/*/index.html"))
    groups = collections.defaultdict(list)
    for path in paths:
        page = read(path)
        h1 = H1_RE.search(page)
        canon = CANON_RE.search(page)
        if not h1 or not canon or 'content="noindex' in page:
            continue
        heading = squash(plain(h1.group(1)))
        old_tpl = 'class="detail-h1"' not in page
        if old_tpl and (not path.replace("\\", "/").startswith("jobs/") or len(heading) < 30):
            continue  # older job template (no stat boxes): only long headings, matched with the title below
        if len(heading) < 20 or old_tpl:  # too short alone to prove two pages are the same job:
            title = TITLE_TAG_RE.search(page)  # add the <title> (2026-12-16: "AKNU Result 2026" copies)
            if not title:
                continue
            heading += " | " + squash(plain(title.group(1)))
        # Location is not in the key: one copy says "Delhi", the other "New Delhi" (2026-12-16,
        # 177 same-job groups missed). Clearly different places are split again below.
        key = (heading, vstat(page, "Last Date"), vstat(page, "Vacancies"))
        content = len(plain(" ".join(CARD_HTML.findall(page) + TABLE_RE.findall(page))))
        groups[key].append((path, canon.group(2), content, squash(stat(page, "Location") or "").lower()))

    def same_place(a, b):
        return not a or not b or a in b or b in a

    split = {}
    for key, members in groups.items():
        places = []  # (place, members) inside this key only: fast even with 20k pages
        for m in members:
            box = next((b for pl, b in places if same_place(pl, m[3])), None)
            if box is None:
                box = []
                places.append((m[3], box))
            box.append(m[:3])
        for i, (_, box) in enumerate(places):
            split[(key, i)] = box
    groups = split

    # Owner decision 2026-12-17: duplicates are MERGED (301 copy -> original), not only
    # canonical. The file stays in the repo; clean_pages.hide_redirected_pages() keeps it
    # out of the deployment, seo_crawl/clean_pages repoint links to the original.
    sources, targets = set(), set()
    for line in read("_redirects").splitlines():
        bits = line.split()
        if len(bits) >= 2 and not line.startswith("#"):
            sources.add(bits[0])
            targets.add(bits[1])
    merges = []
    changed = copies = 0
    for members in groups.values():
        urls = {url_of(p) for p, _, _ in members}
        # Pages already pointing outside the group were handled by another rule.
        own = [(p, c, n) for p, c, n in members if c in urls]
        if len(own) < 2:
            continue
        # A thin copy is never the original. Then a stable choice: /jobs/ before /state/, the shortest address.
        full = max(n for _, _, n in own) * 0.7
        # Never a page that already redirects; keep an existing redirect target (no chains).
        cands = [url_of(p) for p, _, n in own if n >= full and path_of(url_of(p)) not in sources]
        if not cands:
            continue
        original = min(cands, key=lambda u: (path_of(u) not in targets, "/jobs/" not in u, len(u), u))
        for path, canon, _ in own:
            copies += url_of(path) != original
            src = path_of(url_of(path))
            if url_of(path) != original and src not in sources:
                merges.append("%s  %s  301" % (src, path_of(original)))
                sources.add(src)
            if canon == original:
                continue
            page = CANON_RE.sub(lambda m: m.group(1) + original + m.group(3), read(path), count=1)
            page = SHARED_RE.sub(lambda m: m.group(1) + original + m.group(2), page)
            changed += 1
            if "--dry-run" not in sys.argv:
                with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                    f.write(page)
    print("Duplicate job pages: %d copies point to an original (%d updated now)" % (copies, changed))
    print("Duplicate job pages: %d new 301 merges" % len(merges))
    if merges and "--dry-run" not in sys.argv:
        with open("_redirects", "a", encoding="utf-8", newline="\n") as f:
            f.write("\n# == Duplicate merge (dedupe_canonical.py) ==\n" + "\n".join(merges) + "\n")
        # This step runs after build_redirect_map/build_gone_map in CI: rebuild them now.
        import subprocess
        for script in ("build_redirect_map.py", "build_gone_map.py"):
            subprocess.run([sys.executable, script], check=False)
    elif "--show" in sys.argv:
        print("\n".join(merges[::max(1, len(merges) // 15)]))


if __name__ == "__main__":
    main()
