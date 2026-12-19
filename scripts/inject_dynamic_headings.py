#!/usr/bin/env python3
"""
scripts/inject_dynamic_headings.py
==================================
(Name kept because the CI workflows call it.) Since 2026-12 this does the
OPPOSITE of what the name says: it applies page_text.humanize_detail_html()
to built job pages, the same pass generate_all.py now runs on every page it
builds:

- section <h2>s become short labels ("Important Dates", not
  "<Job Title> : Important Dates & Timelines"); the H1 already has the title
- LLM commentary cards (Expert Analysis, Who Should Apply, Preparation Tips,
  Salary/Cutoff Insights, Next Steps ...) are removed
- same-meaning duplicate cards are merged without losing data

Why it is still needed: ORPHAN pages (slug changed / job gone from the JSON)
are never rewritten by the generator. Idempotent, so running it on fresh
pages changes nothing. Regex-only edits (no BeautifulSoup re-serialisation);
AI marker comments are kept and stay balanced.

Usage:
  python scripts/inject_dynamic_headings.py            # dry run
  python scripts/inject_dynamic_headings.py --apply
  python scripts/inject_dynamic_headings.py --apply --verbose
"""

import sys, os, glob
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
APPLY   = '--apply' in sys.argv
VERBOSE = '--verbose' in sys.argv
sys.path.insert(0, str(ROOT))
import page_text  # noqa: E402

stats = {'scanned': 0, 'migrated': 0, 'already': 0, 'errors': 0}


def migrate(html, path):
    new_html = page_text.humanize_detail_html(html)
    return new_html, int(new_html != html)

# ── Main ─────────────────────────────────────────────────────────────────────
def work(fpath):
    """One page. Returns (status, message). Runs in a worker process."""
    try:
        original = open(fpath, encoding='utf-8', errors='replace').read()
    except Exception as ex:
        return 'error', f'  ERROR reading {fpath}: {ex}'
    try:
        new_html, n = migrate(original, fpath)
    except Exception as ex:
        return 'error', f'  ERROR cleaning {fpath}: {ex}'
    if n == 0:
        return 'already', ''
    msg = ''
    if VERBOSE or not APPLY:
        slug = fpath.split(os.sep)[-2]
        msg = f"  {'WOULD FIX' if not APPLY else 'FIXED'} [{slug[:55]}]"
    if APPLY:
        try:
            tmp = Path(fpath).with_suffix('.tmp')
            tmp.write_text(new_html, encoding='utf-8')
            tmp.replace(fpath)
        except Exception as ex:
            return 'error', f'  ERROR writing {fpath}: {ex}'
    return 'migrated', msg


pages = sorted(glob.glob(str(ROOT / 'jobs' / '*' / 'index.html')))
print(f"{'[DRY RUN] ' if not APPLY else ''}Scanning {len(pages)} job pages…")
stats['scanned'] = len(pages)

# Pages are independent: use all CPU cores (this step took 24 min on one core in CI).
workers = int(os.environ.get('HEADINGS_WORKERS', '0')) or (os.cpu_count() or 1)
if workers > 1 and len(pages) > 200 and hasattr(os, 'fork'):
    import multiprocessing as mp
    with mp.get_context('fork').Pool(workers) as pool:
        results = pool.imap_unordered(work, pages, chunksize=64)
        for status, msg in results:
            stats[status] += 1
            if msg:
                print(msg)
else:
    for fpath in pages:
        status, msg = work(fpath)
        stats[status] += 1
        if msg:
            print(msg)

print()
print('=' * 60)
print(f"  Pages scanned      : {stats['scanned']}")
print(f"  Pages cleaned      : {stats['migrated']}")
print(f"  Already clean      : {stats['already']}")
print(f"  Errors             : {stats['errors']}")
if not APPLY:
    print("\n  DRY RUN — no files written. Run with --apply to clean.")
print('=' * 60)
