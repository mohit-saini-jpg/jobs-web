#!/usr/bin/env python3
"""
Build /all-jobs/ : plain HTML listing pages that link to every open, quality job
page, so that no job page is reachable only through the sitemap.
Also writes data/seo-quality-report.json.
Run from repo root:  python3 scripts/build_job_index.py
"""
import html
import json
import os
import re
import shutil
from datetime import date, timedelta

import build_sitemaps as sm

PER_PAGE = 200
OUT = os.path.join(sm.ROOT, "all-jobs")
MARK = "<!-- tsj-all-jobs-link -->"
LINK = (MARK + '<p style="text-align:center;margin:16px 0">'
        '<a href="/all-jobs/">All open government jobs (full list)</a></p>\n')


def page_path(n):
    return "/all-jobs/" if n == 1 else f"/all-jobs/page-{n}/"


def render(n, total, items):
    suffix = "" if n == 1 else f" - Page {n}"
    links = "\n".join(
        f'<li><a href="{u[len(sm.BASE):]}">{html.escape(html.unescape(t))}</a></li>' for u, t in items)
    pager = " ".join(
        f"<strong>{i}</strong>" if i == n else f'<a href="{page_path(i)}">{i}</a>'
        for i in range(1, total + 1))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>All Open Government Jobs{suffix} | Top Sarkari Jobs</title>
<meta name="description" content="Full list of government job notifications that are currently open, newest first, with direct links to eligibility, last date and apply details{suffix}.">
<link rel="canonical" href="{sm.BASE}{page_path(n)}">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/fonts/fa/all.min.css">
<style>.aj a{{color:#1d6dbc}}.aj{{max-width:900px;margin:0 auto;padding:20px 16px}}.aj li{{margin:8px 0;line-height:1.5}}.aj nav{{line-height:2.4;word-spacing:8px}}</style>
<script src="/analytics.js" defer></script>
</head>
<body>
<div id="headerPlaceholder"></div>
<main class="aj">
<h1>All Open Government Jobs{suffix}</h1>
<ul>
{links}
</ul>
<nav aria-label="Pages">{pager}</nav>
<p><a href="/all-jobs/education/">Education updates and qualification wise pages</a></p>
</main>
<div id="footerPlaceholder"></div>
<script src="/tsj-config.js"></script>
<script src="/tsj-init.js"></script>
<script src="/tsj-footer-init.js"></script>
<script src="/tsj-menu.js" defer></script>
</body>
</html>
"""


def other_pages():
    """(url, heading) of education and qualification pages, so each has a plain link."""
    items = []
    for url in sm.urls_from_dir("qualification") + sm.urls_from_dir("education", recursive=True):
        if not sm.servable(url):
            continue
        with open(os.path.join(sm.ROOT, url[len(sm.BASE):].strip("/"), "index.html"),
                  encoding="utf-8", errors="ignore") as f:
            m = re.search(r"<h1[^>]*>(.*?)</h1>", f.read(), re.S)
        if m:
            items.append((url, " ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split())))
    return items


def write_other():
    items = other_pages()
    if not items:
        return
    page = render(1, 1, items)
    page = page.replace("<title>All Open Government Jobs", "<title>Education Updates and Qualification Pages")
    page = page.replace("<h1>All Open Government Jobs", "<h1>Education Updates and Qualification Pages")
    page = page.replace("Full list of government job notifications that are currently open, newest first, with direct links to eligibility, last date and apply details.",
                        "All education updates (results, admit cards, admissions) and qualification wise government job pages on Top Sarkari Jobs.")
    page = page.replace(f'href="{sm.BASE}/all-jobs/"', f'href="{sm.BASE}/all-jobs/education/"')
    page = page.replace('<nav aria-label="Pages"><strong>1</strong></nav>', '<nav aria-label="Pages"><a href="/all-jobs/">All open jobs</a></nav>')
    os.makedirs(os.path.join(OUT, "education"), exist_ok=True)
    with open(os.path.join(OUT, "education", "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


def write_llms_full(listed):
    """llms.txt plus the newest open jobs, for AI search assistants."""
    with open(os.path.join(sm.ROOT, "llms.txt"), encoding="utf-8") as f:
        head = f.read().rstrip()
    jobs = "\n".join(f"- [{html.unescape(t)}]({u})" for u, t in listed[:500])
    with open(os.path.join(sm.ROOT, "llms-full.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{head}\n\n## Open government jobs (newest first)\n\n{jobs}\n")


def add_link(rel, before):
    path = os.path.join(sm.ROOT, rel)
    with open(path, encoding="utf-8", newline="") as f:
        page = f.read()
    if MARK in page or before not in page:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(page.replace(before, LINK + before, 1))


def main():
    live = sm.urls_from_dir("jobs", exclude_expired=True)
    # A page that now redirects (e.g. a duplicate merged by dedupe_canonical.py) is not listed:
    # the list would link through a 301 (SEO gate link_301, 2026-12-17).
    from seo_pages import moved
    live = [u for u in live if not moved(u[len(sm.BASE):] if u.startswith(sm.BASE) else u)]
    # thin pages bhi list: sitemap se bahar hain par orphan nahi rehne chahiye (SEO audit B)
    listed, skipped = sm.quality_job_urls(live, keep_thin=True)
    if len(listed) < 100:
        raise SystemExit(f"Only {len(listed)} jobs found; leaving /all-jobs/ unchanged")

    total = (len(listed) + PER_PAGE - 1) // PER_PAGE
    for n in range(1, total + 1):
        folder = OUT if n == 1 else os.path.join(OUT, f"page-{n}")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render(n, total, listed[(n - 1) * PER_PAGE:n * PER_PAGE]))
    for name in os.listdir(OUT):
        if name.startswith("page-") and name[5:].isdigit() and int(name[5:]) > total:
            shutil.rmtree(os.path.join(OUT, name))

    write_other()
    write_llms_full(listed)
    add_link("index.html", "</main>")
    add_link(os.path.join("sitemap", "index.html"), "<!-- QUICK LINKS")

    week_ago = (date.today() - timedelta(days=7)).isoformat()
    report = {
        "date": date.today().isoformat(),
        "open_job_pages": len(live),
        "listed": len(listed),
        "left_out_thin": skipped["thin"],
        "left_out_duplicate_title": skipped["duplicate"],
        "new_in_last_7_days": sum(1 for d in sm._JOB_LASTMOD.values() if str(d)[:10] >= week_ago),
        "listing_pages": total,
    }
    with open(os.path.join(sm.ROOT, "data", "seo-quality-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(report)


if __name__ == "__main__":
    main()
