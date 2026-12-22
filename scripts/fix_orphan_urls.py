#!/usr/bin/env python3
"""
fix_orphan_urls.py: purane URL jo ab 404 dete hain -> 301 (sahi page mila) ya 410 (kuch nahi mila).

Root cause (index-priority, 2026-12-22): ~1,000 /jobs/<slug>/ slug kabhi publish hue (data/job-first-seen.json,
posted_jobs.txt) par baad me slug badla / page hata, aur na 301 bana na 410 -> Google ko 404 (GSC "Not found").
Ye script har run me: (1) wo purane URL dhoondhta hai jinki disk par page nahi aur redirect/410 bhi nahi,
(2) naam se milta hua LIVE page mile to `_redirects` me 301, (3) warna `_gone_urls.txt` me 410.
Apne block alag rakhta hai (marker niche), baaki file nahi chhedta. Dobara chalao to wahi result (idempotent).

Chalao:  python scripts/fix_orphan_urls.py [--dry]    (phir build_redirect_map.py + build_gone_map.py CI me chalte hain)
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://www.topsarkarijobs.com"
R_MARK = "# ══ Auto: orphan slug 301 (scripts/fix_orphan_urls.py) ══"
G_MARK = "# ══ Auto: orphan slug 410 (scripts/fix_orphan_urls.py) ══"
NOISE = set("apply online offline recruitment notification out vacancy vacancies for and more posts post 2025 2026 2027 "
            "of in the to form walkin walk interview latest new advt advertisement jobs job result check download "
            "key highlights quick overview released direct link".split())
MIN_SCORE = 0.75


def read_lines(name):
    try:
        return open(name, encoding="utf-8", errors="ignore").read().splitlines()
    except FileNotFoundError:
        return []


def moved_sources():
    """Path jo pehle se 301 ya 410 hain (apne auto blocks ke bina: unhe hum dobara banate hain)."""
    out = set()
    try:
        for r in json.load(open("vercel.json", encoding="utf-8")).get("redirects", []):
            if not r.get("has"):
                out.add(r["source"].rstrip("/") + "/")
    except Exception:
        pass
    for name, mark in (("_redirects", R_MARK), ("_gone_urls.txt", G_MARK)):
        auto = False
        for line in read_lines(name):
            if line.startswith("# ══ Auto: orphan"):
                auto = line == mark
                continue
            if auto and not line.strip():
                auto = False
            if auto:
                continue
            p = line.split()
            if p and not p[0].startswith("#") and "?" not in p[0]:
                out.add(p[0].replace(BASE, "").rstrip("/") + "/")
    return out


def known_paths():
    """Wo /jobs/ path jo kabhi publish hue."""
    c = set()
    try:
        c |= {"/jobs/%s/" % s for s in json.load(open("data/job-first-seen.json", encoding="utf-8"))}
    except Exception:
        pass
    for l in read_lines("posted_jobs.txt"):
        l = l.strip()
        if l.startswith("http") and "/jobs/" in l:
            c.add(re.sub(r"^https?://[^/]+", "", l).split("?")[0].rstrip("/") + "/")
    try:  # purane sitemaps (git history) se bhi
        revs = subprocess.run(["git", "log", "--format=%h", "-n", "40", "--", "sitemap-jobs.xml"],
                              capture_output=True, text=True).stdout.split()
        for r in revs[::5]:
            t = subprocess.run(["git", "show", "%s:sitemap-jobs.xml" % r], capture_output=True, text=True,
                               encoding="utf-8", errors="ignore").stdout
            c |= {u.replace(BASE, "") for u in re.findall(r"<loc>([^<]+)</loc>", t)}
    except Exception:
        pass
    return {p for p in c if re.fullmatch(r"/jobs/[^/]+/", p)}


def tokens(slug):
    return [t for t in slug.split("-") if t and t not in NOISE]


def nums(toks):
    return {t for t in toks if t.isdigit()}


_CANON = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', re.I)
_ROBOTS = re.compile(r'<meta\s+name="robots"\s+content="([^"]*)"', re.I)


def live_slugs(moved):
    """Slug jinka page disk par hai, apna canonical hai, redirect source nahi, noindex nahi."""
    out = {}
    for s in os.listdir("jobs"):
        p = "/jobs/%s/" % s
        fp = "jobs/%s/index.html" % s
        if p in moved or not os.path.isfile(fp):
            continue
        with open(fp, encoding="utf-8", errors="ignore") as f:
            head = f.read(6000)
        c = _CANON.search(head)
        r = _ROBOTS.search(head)
        if (c and c.group(1).rstrip("/") != BASE + p.rstrip("/")) or (r and "noindex" in r.group(1).lower()):
            continue
        out[s] = set(tokens(s))
    return out


_KINDS = (("answerkey", "answer"), ("admit", "admit"), ("result", "result"), ("admission", "admission"),
          ("counselling", "admission"), ("syllabus", "syllabus"), ("cutoff", "result"))


def kind(slug):
    """Page ki kism slug se: result / admit / answer / admission / syllabus, warna job."""
    s = slug.replace("-", "")
    for key, name in _KINDS:
        if key in s:
            return name
    return "job"


def best_match(slug, live, index):
    """Sirf pakka match: (a) kata hua (truncated) slug ya (b) bahut milta naam, same kism, same ginti.
    Galat 301 soft-404 banata hai, isliye shak ho to None (410)."""
    toks = tokens(slug)
    ts = set(toks)
    if len(ts) < 4:
        return None, 0
    kd = kind(slug)
    cand = set()
    for t in ts:
        cand |= index.get(t, set())
    scored = []
    for c in cand:
        cs = live[c]
        if len(cs) < 4 or kind(c) != kd:
            continue
        if nums(toks) and nums(cs) and nums(toks) != nums(cs):
            continue  # alag vacancy ginti = alag job
        j = len(ts & cs) / len(ts | cs)
        raw = slug.rstrip("-")
        if c.startswith(raw) or raw.startswith(c):  # kata hua slug (80 akshar)
            j = max(j, 0.9)
        scored.append((j, c))
    scored.sort(reverse=True)
    if not scored or scored[0][0] < 0.85:
        return None, scored[0][0] if scored else 0
    if len(scored) > 1 and scored[0][0] - scored[1][0] < 0.05 and not scored[0][1].startswith(slug.rstrip("-")):
        return None, scored[0][0]
    return scored[0][1], scored[0][0]


def write_block(name, mark, lines):
    old = read_lines(name)
    out, skip = [], False
    for line in old:
        if line.startswith("# ══ Auto: orphan"):
            skip = line == mark
            if skip:
                continue
        if skip and not line.strip():
            skip = False
            continue
        if not skip:
            out.append(line)
    while out and not out[-1].strip():
        out.pop()
    if lines:
        out += ["", mark] + lines + [""]
    with open(name, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def main():
    dry = "--dry" in sys.argv
    moved = moved_sources()
    live = live_slugs(moved)
    index = {}
    for s, ts in live.items():
        for t in ts:
            index.setdefault(t, set()).add(s)
    orphans = sorted(p for p in known_paths()
                     if p not in moved and not os.path.isfile(p.strip("/") + "/index.html"))
    r301, g410 = [], []
    for p in orphans:
        slug = p.strip("/").split("/")[-1]
        tgt, _ = best_match(slug, live, index)
        if tgt:
            r301.append("%s  /jobs/%s/  301" % (p, tgt))
        else:
            g410.append(p)
    print("orphan (404 abhi): %d -> 301: %d, 410: %d" % (len(orphans), len(r301), len(g410)))
    if dry:
        for x in r301[:25]:
            print("  ", x)
        return
    write_block("_redirects", R_MARK, r301)
    write_block("_gone_urls.txt", G_MARK, g410)


if __name__ == "__main__":
    main()
