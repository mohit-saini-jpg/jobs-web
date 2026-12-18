#!/usr/bin/env python3
"""Merge /vle/admin/ homepage edits (Supabase table daily_updates) into dailyupdates.json.

Owner adds/hides items for the 4 manual homepage sections ("Govt Scheme & Yojna",
"ImportantCSC PDF", "ImportantCSC link", "Today Updates") in /vle/admin/. The
homepage shows them at once via daily-updates-live.js. This script, run in the
pipeline BEFORE generate_all.py, writes them into dailyupdates.json so the build
also has them (no-JS/SEO cards, section listing, /jobs/<slug>/ detail page).

Rules (same key as daily-updates-live.js: section + url, lowercased, no trailing /):
  * active row, url not in that section -> new item {name, url, src: "admin"} on top
  * active row, item has "hidden"        -> "hidden" removed (un-hide)
  * inactive row, item in that section   -> "hidden": true (generate_all.py skips it in
    homepage card + section listing; its /jobs/<slug>/ page stays, no URL breaks)
Never deletes an item. Network/config error or empty table -> file untouched, exit 0.
Reads with the public anon key from config.json (table is public-read under RLS).

Usage: python scripts/sync_daily_updates.py [--dry-run]
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DU_FILE = ROOT / 'dailyupdates.json'
CONFIG = ROOT / 'config.json'
SECTIONS = ('Govt Scheme & Yojna', 'ImportantCSC PDF', 'ImportantCSC link', 'Today Updates')


def norm_url(u):
    return str(u or '').strip().lower().rstrip('/')


def fetch_rows():
    cfg = json.loads(CONFIG.read_text(encoding='utf-8')).get('supabase') or {}
    url, key = cfg.get('url'), cfg.get('anonKey')
    if not url or not key:
        raise RuntimeError('config.json me supabase url/anonKey nahi')
    api = (url.rstrip('/') + '/rest/v1/daily_updates'
           '?select=section,name,url,is_active,created_at&order=created_at.asc&limit=2000')
    req = urllib.request.Request(api, headers={'apikey': key, 'Authorization': 'Bearer ' + key})
    with urllib.request.urlopen(req, timeout=20) as r:
        rows = json.load(r)
    if not isinstance(rows, list):
        raise RuntimeError('unexpected response')
    return rows


def merge(du, rows):
    """Apply rows to du in place. Returns list of change notes."""
    by_title = {s.get('title'): s for s in du.get('sections', [])}
    notes = []
    # oldest first, each new one inserted at index 0 -> newest ends on top
    for r in rows:
        sec, name, url = r.get('section'), (r.get('name') or '').strip(), (r.get('url') or '').strip()
        if sec not in SECTIONS or sec not in by_title or not url:
            continue
        items = by_title[sec].setdefault('items', [])
        k = norm_url(url)
        hit = next((it for it in items if norm_url(it.get('url')) == k), None)
        if r.get('is_active'):
            if hit is None and name:
                items.insert(0, {'name': name, 'url': url, 'src': 'admin'})
                notes.append(f'+ {sec}: {name}')
            elif hit is not None and hit.get('hidden'):
                del hit['hidden']
                notes.append(f'un-hide {sec}: {hit.get("name")}')
        elif hit is not None and not hit.get('hidden'):
            hit['hidden'] = True
            notes.append(f'hide {sec}: {hit.get("name")}')
    return notes


def main():
    dry = '--dry-run' in sys.argv
    try:
        rows = fetch_rows()
    except Exception as e:  # pipeline must not fail on this
        print(f'[sync_daily_updates] skip: {e}')
        return 0
    if not rows:
        print('[sync_daily_updates] table khaali, kuch nahi badla')
        return 0
    du = json.loads(DU_FILE.read_text(encoding='utf-8'))
    notes = merge(du, rows)
    for n in notes:
        print('  ' + n)
    if notes and not dry:
        DU_FILE.write_text(json.dumps(du, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'[sync_daily_updates] {len(rows)} rows, {len(notes)} changes{" (dry-run)" if dry else ""}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
