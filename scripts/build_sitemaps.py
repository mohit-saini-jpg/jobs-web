#!/usr/bin/env python3
"""
build_sitemaps.py  —  C5 FIX
Rebuilds all sitemaps from the real folder tree so they are never empty/circular.
- sitemap-index.xml  : the ONLY <sitemapindex> (lists child urlsets, never another index)
- sitemap-pages.xml  : the real urlset of core pages (sitemap.xml removed 2026-09-05 — dead
                       duplicate of this file, never referenced by the index or robots.txt)
- child sitemaps     : populated from actual directories that contain index.html
Run from repo root:  python3 scripts/build_sitemaps.py
"""
import os
import re
from datetime import date, timedelta

# ROOT = repo root. Works whether this script lives in scripts/ or .github/workflows/
# because the workflow always runs it from the repo root (CWD).
ROOT = os.environ.get("GITHUB_WORKSPACE") or os.getcwd()
# Safety: if jobs/ isn't here, walk up from the file location to find it.
if not os.path.isdir(os.path.join(ROOT, "jobs")):
    _p = os.path.dirname(os.path.abspath(__file__))
    for _ in range(4):
        if os.path.isdir(os.path.join(_p, "jobs")):
            ROOT = _p; break
        _p = os.path.dirname(_p)
BASE = "https://www.topsarkarijobs.com"
TODAY = date.today().isoformat()

# FIX #11: per-job lastmod — load first-seen dates so /jobs/ URLs get a real
# lastmod (the date the job was first published) instead of the deploy date.
# Google ignores sitemaps where every lastmod is identical to "today".
import json as _json
_JOB_LASTMOD = {}
try:
    _fs_path = os.path.join(ROOT, "data", "job-first-seen.json")
    if os.path.isfile(_fs_path):
        with open(_fs_path, encoding="utf-8") as _f:
            _JOB_LASTMOD = _json.load(_f)
except Exception:
    _JOB_LASTMOD = {}

_DM_RE = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})')


def _lastmod_for(url):
    """Return a real lastmod for /jobs/<slug>/ URLs from first-seen data, or
    None when the date is unknown. Stamping unknown pages with today's date
    every run teaches Google to ignore lastmod for the whole site."""
    try:
        if "/jobs/" in url:
            slug = url.rstrip("/").rsplit("/", 1)[-1]
            d = _JOB_LASTMOD.get(slug)
            d = str(d)[:10] if d and len(str(d)) >= 10 else None
            # SEO system (2026-12-16): job ka asli update (JSON-LD dateModified, data ke
            # last_updated se) first-seen se naya ho to wahi. Aaj ki tareekh nahi lete:
            # wo build-date fallback bhi ho sakti hai.
            try:
                with open(os.path.join(ROOT, "jobs", slug, "index.html"), encoding="utf-8", errors="ignore") as f:
                    m = _DM_RE.search(f.read(60000))
                dm = m.group(1) if m else None
                if dm and dm < TODAY and (not d or dm > d):
                    d = dm
            except OSError:
                pass
            return d
    except Exception:
        pass
    return None

# INDEXING FIX (2026-09-05): a small, fresh-only jobs sitemap. GSC showed
# ~11.8K "not indexed" vs ~850 indexed, with ZERO new pages indexed in 30+
# days — Google is crawl-budget-throttling this site. sitemap-jobs.xml asks it
# to crawl ~8.4K job URLs of which ~43% are already expired. This second,
# tiny sitemap lists only jobs first seen in the last FRESH_DAYS days and is
# put FIRST in sitemap-index.xml, so the newest pages are discovered and
# crawled ahead of everything else (the standard news/jobs-site technique).
FRESH_DAYS = 14
# The owner agreed on 8 Dec 2026; None switches it off. 90 = job pages first seen more than
# 90 days ago leave the sitemap unless their JobPosting is still open. The pages stay live.
# SEO audit B (owner, 16 Dec 2026): every active (not expired) job page goes in the
# sitemap, however old; expired ones are noindex (clean_pages.py) and left out.
MAX_AGE_DAYS = None

def _fresh_job_urls(job_urls):
    cutoff = (date.today() - timedelta(days=FRESH_DAYS)).isoformat()
    out = []
    for u in job_urls:
        slug = u.rstrip("/").rsplit("/", 1)[-1]
        d = str(_JOB_LASTMOD.get(slug) or "")[:10]
        if d and d >= cutoff:
            out.append(u)
    return out

def _recent_job_urls(job_urls):
    if MAX_AGE_DAYS is None:
        return job_urls
    cutoff = (date.today() - timedelta(days=MAX_AGE_DAYS)).isoformat()
    def keep(u):
        slug = u.rstrip("/").rsplit("/", 1)[-1]
        if str(_JOB_LASTMOD.get(slug) or "")[:10] >= cutoff:
            return True
        with open(os.path.join(ROOT, "jobs", slug, "index.html"), encoding="utf-8", errors="ignore") as f:
            return '"JobPosting"' in f.read()
    return [u for u in job_urls if keep(u)]

# INDEXING FIX (2026-09-05): expired jobs stay live on the site (they keep
# their organic traffic + show an "Applications Closed" banner) but are no
# longer advertised in the sitemap — every expired URL in the sitemap is
# crawl budget taken away from a live one.
_VT_RE = re.compile(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})')

def _is_expired_job(index_path):
    """True if the page's JobPosting validThrough date is in the past."""
    try:
        with open(index_path, encoding="utf-8", errors="ignore") as f:
            head = f.read(40000)
        m = _VT_RE.search(head)
        return bool(m and m.group(1) < TODAY)
    except Exception:
        return False

# QUALITY GATE (2026-12): only substantial, unique job pages are advertised.
# Pages that fail stay live and unchanged; they are just left out of the
# sitemap and the /all-jobs/ listing.
MIN_WORDS = 250
_STRIP_RE = re.compile(r"<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<footer.*?</footer>|<[^>]+>", re.S)
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)

def quality_job_urls(job_urls, keep_thin=False):
    """Return ([(url, title)] newest first, {"thin": n, "duplicate": n}).
    keep_thin=True also keeps thin and same-heading pages (for /all-jobs/ links: no orphan pages)."""
    def first_seen(u):
        return str(_JOB_LASTMOD.get(u.rstrip("/").rsplit("/", 1)[-1]) or "")[:10]

    kept, seen, skipped = [], set(), {"thin": 0, "duplicate": 0}
    for u in sorted(job_urls, key=lambda u: (first_seen(u), u), reverse=True):
        slug = u.rstrip("/").rsplit("/", 1)[-1]
        with open(os.path.join(ROOT, "jobs", slug, "index.html"), encoding="utf-8", errors="ignore") as f:
            page = f.read()
        if len(_STRIP_RE.sub(" ", page).split()) < MIN_WORDS:
            skipped["thin"] += 1
            if not keep_thin:
                continue
        m = _H1_RE.search(page)
        title = " ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split()) if m else ""
        key = re.sub(r"\W+", " ", title).strip().lower()
        if key and key in seen:
            skipped["duplicate"] += 1
            if not keep_thin:
                continue
        seen.add(key)
        kept.append((u, title or slug.replace("-", " ").title()))
    return kept, skipped

def has_index(p):
    return os.path.isfile(os.path.join(p, "index.html"))

def _is_noindex(index_path):
    """True if the page's <head> declares noindex — such pages (e.g.
    dailyupdates.json-sourced /jobs/ pages, which are meant to be shown to
    users but never indexed) must not be advertised to Google via sitemap."""
    try:
        with open(index_path, encoding="utf-8", errors="ignore") as f:
            head = f.read(2000)
        return 'name="robots"' in head.lower() and "noindex" in head.lower()
    except Exception:
        return False

def urls_from_dir(rel_root, changefreq="weekly", priority="0.7", recursive=False,
                  exclude_expired=False):
    """Collect clean URLs for every subdir containing index.html under rel_root."""
    out = []
    base_dir = os.path.join(ROOT, rel_root)
    if not os.path.isdir(base_dir):
        return out
    if recursive:
        for dp, dns, fns in os.walk(base_dir):
            if "index.html" in fns:
                rel = os.path.relpath(dp, ROOT).replace(os.sep, "/")
                if rel == rel_root:  # skip the hub root itself here; added separately
                    continue
                ip = os.path.join(dp, "index.html")
                if _is_noindex(ip) or (exclude_expired and _is_expired_job(ip)):
                    continue
                out.append(f"{BASE}/{rel}/")
    else:
        for name in sorted(os.listdir(base_dir)):
            d = os.path.join(base_dir, name)
            if os.path.isdir(d) and has_index(d):
                ip = os.path.join(d, "index.html")
                if _is_noindex(ip) or (exclude_expired and _is_expired_job(ip)):
                    continue
                out.append(f"{BASE}/{rel_root}/{name}/")
    return out

# Only URLs that answer 200 and are their own canonical belong in a sitemap.
def _moved_paths():
    """Paths that vercel.json / _redirects redirect away, or that answer 410."""
    out = set()
    try:
        with open(os.path.join(ROOT, "vercel.json"), encoding="utf-8") as f:
            out |= {r["source"] for r in _json.load(f).get("redirects", []) if not r.get("has")}
    except Exception as e:
        print(f"WARNING: vercel.json redirects not read: {e}")
    for name in ("_redirects", "_gone_urls.txt"):
        try:
            with open(os.path.join(ROOT, name), encoding="utf-8", errors="ignore") as f:
                for line in f:
                    parts = line.split()
                    if parts and not parts[0].startswith("#") and "?" not in parts[0]:
                        src = parts[0].replace(BASE, "")
                        if len(parts) < 2 or parts[1].replace(BASE, "").rstrip("/") != src.rstrip("/"):
                            out.add(src)
        except FileNotFoundError:
            pass
    return {p.rstrip("/") + "/" for p in out}

_MOVED = _moved_paths()
_CANON_RE = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', re.I)

def servable(url):
    rel = url[len(BASE):]
    if rel != "/" and rel in _MOVED:
        return False
    index = os.path.join(ROOT, rel.strip("/"), "index.html")
    if not os.path.isfile(index):
        return False
    with open(index, encoding="utf-8", errors="ignore") as f:
        m = _CANON_RE.search(f.read())
    return not m or m.group(1).rstrip("/") == url.rstrip("/")

def tool_urls():
    """The tool pages are real .html addresses (tools/pdf/merge-pdf.html). Only pages that
    are their own canonical and not noindex are listed."""
    out = []
    for dp, _, names in os.walk(os.path.join(ROOT, "tools")):
        for name in sorted(names):
            path = os.path.join(dp, name)
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            if not name.endswith(".html") or "/" + rel + "/" in _MOVED or _is_noindex(path):
                continue
            url = f"{BASE}/{rel}".replace("/index.html", "/")
            with open(path, encoding="utf-8", errors="ignore") as f:
                m = _CANON_RE.search(f.read())
            if m and m.group(1) == url and url != f"{BASE}/tools/":
                out.append(url)
    return sorted(out)

# A list page without a single job is left out until it has one again (403 of 698
# district pages were empty in December 2026; Google crawled and refused them).
def without_empty_lists(urls):
    def empty(u):
        with open(os.path.join(ROOT, u[len(BASE):].strip("/"), "index.html"), encoding="utf-8", errors="ignore") as f:
            page = f.read()
        # Category guide pages (data-seo-hub) stay in the sitemap even with 0 jobs
        return 'class="cat-h1"' in page and ">0 records<" in page and 'data-seo-hub="1"' not in page
    return [u for u in urls if not empty(u)]

def write_urlset(path, urls, changefreq="weekly", priority="0.7", as_is=()):
    # FIX #11: normalize trailing slash before dedup so /jobs/x and /jobs/x/
    # don't both appear; use per-job lastmod from first-seen data.
    # SEO FIX: NEVER emit a legacy ".html" path into any sitemap — only clean,
    # extension-less canonical URLs are allowed (legacy .html are redirect stubs).
    seen, uniq = set(), []
    for u in urls:
        # drop any legacy .html filename (e.g. /about.html, /result.html)
        if re.search(r'\.html/?$', u, re.I):
            continue
        nu = u.rstrip("/") + "/"
        if nu not in seen and servable(nu):
            seen.add(nu); uniq.append(nu)
    uniq += as_is  # addresses already checked by the caller
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in uniq:
        d = _lastmod_for(u)
        lastmod = f'<lastmod>{d}</lastmod>' if d else ''
        lines.append(f'  <url><loc>{u}</loc>{lastmod}'
                     f'<changefreq>{changefreq}</changefreq><priority>{priority}</priority></url>')
    lines.append('</urlset>')
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(uniq)

def write_index(path, children):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for c in children:
        lines.append(f'  <sitemap><loc>{BASE}/{c}</loc><lastmod>{TODAY}</lastmod></sitemap>')
    lines.append('</sitemapindex>')
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

def main():
    counts = {}

    # Jobs — live (non-expired) only; see _is_expired_job / _fresh_job_urls.
    listed, skipped = quality_job_urls(urls_from_dir("jobs", exclude_expired=True))
    job_urls = _recent_job_urls(sorted(u for u, _ in listed))
    # index-priority (2026-12-22): ACTIVE pages ki alag list + purane result/admit/answer-key/admission
    # (>90 din) sitemap-jobs se bahar (page live + indexable, sirf crawl budget active par jata hai).
    priority_items, stale = [], set()
    try:
        import build_priority_sitemap as _bp
        priority_items, _pstats, stale = _bp.collect(listed)
        before = len(job_urls)
        job_urls = [u for u in job_urls if u.rstrip("/") + "/" not in stale]
        print(f"Priority: {len(priority_items)} active {_pstats}; {before - len(job_urls)} stale notice pages left out of jobs sitemap")
    except Exception as e:
        print(f"WARNING: priority classification failed: {e}")
    print(f"Quality gate left out: {skipped['thin']} thin, {skipped['duplicate']} duplicate-title job pages")
    # Every job is in exactly one of the two files.
    fresh = _fresh_job_urls(job_urls)
    counts["sitemap-jobs.xml"] = write_urlset(
        "sitemap-jobs.xml", sorted(set(job_urls) - set(fresh)), "weekly", "0.8")
    counts["sitemap-jobs-new.xml"] = write_urlset(
        "sitemap-jobs-new.xml", fresh, "daily", "0.9")

    # States: state-jobs/<slug>/ is the only real hub URL (state/<slug>/ hub
    # duplicates were removed 2026-08-28 -- vercel.json 301s that path to
    # state-jobs/<slug>/, so submitting it would just submit a redirect).
    state_urls = urls_from_dir("state-jobs")
    state_urls = [u for u in state_urls if not u.endswith("/index.html/")]
    counts["sitemap-states.xml"] = write_urlset(
        "sitemap-states.xml", state_urls, "weekly", "0.7")

    # Education (recursive: state -> topic)
    counts["sitemap-education.xml"] = write_urlset(
        "sitemap-education.xml", urls_from_dir("education", recursive=True), "weekly", "0.6")

    # Categories (recursive)
    counts["sitemap-categories.xml"] = write_urlset(
        "sitemap-categories.xml", without_empty_lists(urls_from_dir("category", recursive=True)), "weekly", "0.6")

    # Sections
    counts["sitemap-sections.xml"] = write_urlset(
        "sitemap-sections.xml", without_empty_lists(urls_from_dir("section")), "daily", "0.7")

    # Districts (recursive: state -> district). urls_from_dir(recursive=True) skips
    # the hub root, so add /district/ itself explicitly (mirrors how /education/ is
    # added via core). Without this the whole /district/ tree was absent from the
    # sitemap (698 indexable pages) and a regen dropped the /district/ hub too.
    district_dir = os.path.join(ROOT, "district")
    district_urls = without_empty_lists(urls_from_dir("district", recursive=True))
    if os.path.isdir(district_dir) and has_index(district_dir):
        district_urls = [f"{BASE}/district/"] + district_urls
    counts["sitemap-districts.xml"] = write_urlset(
        "sitemap-districts.xml", district_urls, "weekly", "0.6")

    # Qualification (extra hub, fold into sections file if desired) -> own optional file
    qual_urls = urls_from_dir("qualification")

    # Core static pages -> sitemap-pages.xml is the REAL urlset (sitemap.xml
    # used to duplicate this exact same list; removed 2026-09-05 -- it was
    # never a child of sitemap-index.xml or referenced anywhere else in the
    # codebase, so it was pure dead weight sitting on disk, not something
    # Google ever actually crawled).
    core = [f"{BASE}/"]
    # "search" deliberately excluded: search/index.html is noindex + disallowed
    # in robots.txt (it's the live search UI, not indexable content) -- listing
    # it here submitted a URL to Google that's blocked from ever being crawled.
    for p in ["about","contact","terms","privacy","disclaimer","helpdesk","sitemap",
              "tools","govt-services","resume-maker","education",
              "state","state-jobs","apply-request",
              "editorial-policy","fact-check-policy","correction-policy"]:
        d = os.path.join(ROOT, p)
        if os.path.isdir(d) and has_index(d):
            core.append(f"{BASE}/{p}/")
    core += qual_urls
    # /all-jobs/ listing pages (scripts/build_job_index.py)
    if has_index(os.path.join(ROOT, "all-jobs")):
        core += [f"{BASE}/all-jobs/"] + urls_from_dir("all-jobs")

    # sitemap-pages.xml — ALWAYS regenerate from clean core URLs so it can never
    # go stale and reintroduce legacy .html paths.
    counts["sitemap-pages.xml"] = write_urlset("sitemap-pages.xml", core, "monthly", "0.5", tool_urls())

    # THE ONLY INDEX — references child urlsets ONLY (never another index).
    # sitemap-jobs-new.xml deliberately FIRST: the freshest pages get seen first.
    # sitemap-priority.xml (sirf ACTIVE pages, scripts/build_priority_sitemap.py) sabse pehle.
    children = []
    if priority_items:
        _bp.write(priority_items)
        children.append("sitemap-priority.xml")
    children += ["sitemap-jobs-new.xml", "sitemap-pages.xml", "sitemap-sections.xml",
                "sitemap-jobs.xml", "sitemap-categories.xml",
                "sitemap-states.xml", "sitemap-education.xml",
                "sitemap-districts.xml"]
    # /blog/ (scripts/build_blog.py writes this file only when there is a post)
    if os.path.isfile(os.path.join(ROOT, "sitemap-blog.xml")):
        children.append("sitemap-blog.xml")
    write_index("sitemap-index.xml", children)

    print("Sitemap rebuild complete:")
    for k, v in counts.items():
        print(f"  {k:28s} {v:>6} urls")

if __name__ == "__main__":
    main()
