#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_unindexed_feed.py — the homepage card "Fresh & New : Just Added".

The newest job pages that are still open, newest first, each with its last date.
Pages Google has already indexed (data/gsc_index_state.json) give their place to
pages that still need the link from the homepage.

Until 8 Dec 2026 the list was "not indexed, longest unchecked first", which filled
the card with jobs that had closed months ago.

Output: data/unindexed_feed.json, put on the homepage by generate_all.py on the
NEXT run. That is why a job must stay open for MIN_DAYS_LEFT more days.
"""
import glob
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import seo_pages as S  # noqa: E402

OUT_PATH = os.path.join(ROOT, 'data', 'unindexed_feed.json')
FRESH_WINDOW_DAYS = 21
MAX_ITEMS = 70
MIN_DAYS_LEFT = 2


def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def open_job(slug, canonical_re=re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"')):
    """(heading, last date) of a page whose job can still be applied for, else None."""
    try:
        with open('jobs/%s/index.html' % slug, encoding='utf-8', errors='ignore') as f:
            page = f.read()
    except OSError:
        return None
    heading, canonical = S.H1_RE.search(page), canonical_re.search(page)
    if '"JobPosting"' not in page or not heading or 'content="noindex' in page:
        return None
    if canonical and not canonical.group(1).endswith('/jobs/%s/' % slug):
        return None  # a copy of another page
    last = S.closing_date(page)
    soonest = date.fromisoformat(S.TODAY) + timedelta(days=MIN_DAYS_LEFT)
    return (S.plain(heading.group(1)), last) if last and last >= soonest.isoformat() else None


def main():
    first_seen = load('data/job-first-seen.json')
    indexed = {u for u, r in load('data/gsc_index_state.json').items() if isinstance(r, dict) and r.get('indexed') is True}
    oldest = (date.fromisoformat(S.TODAY) - timedelta(days=FRESH_WINDOW_DAYS)).isoformat()
    slugs = sorted(((str(seen)[:10], slug) for slug, seen in first_seen.items()
                    if oldest <= str(seen)[:10] <= S.TODAY and '/jobs/%s/' % slug not in indexed), reverse=True)
    items, titles = [], set()
    for seen, slug in slugs:
        job = open_job(slug)
        if not job or S.squash(job[0]) in titles:
            continue
        titles.add(S.squash(job[0]))
        last = date.fromisoformat(job[1])
        items.append({'url': '/jobs/%s/' % slug, 'title': S.shorten(job[0], 80), 'type': 'job',
                      'category': 'Last Date: %d %s' % (last.day, last.strftime('%b %Y')), 'added': seen})
        if len(items) == MAX_ITEMS:
            break
    if not items and glob.glob('jobs/*/index.html'):
        print('[fresh-feed] no open job found; keeping the old list')
        return 0
    with open(OUT_PATH, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'generated_at': datetime.now().isoformat(timespec='seconds'), 'window_days': FRESH_WINDOW_DAYS,
                   'count': len(items), 'items': items}, f, ensure_ascii=False, separators=(',', ':'))
    print('[fresh-feed] %d open jobs written, newest added %s' % (len(items), items[0]['added'] if items else '-'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
