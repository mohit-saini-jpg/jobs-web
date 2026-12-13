#!/usr/bin/env python3
"""
scripts/validate.py — Pre-deploy 404 and integrity validation
=============================================================
Checks that every job linked from listing/index pages has an
actual index.html on disk, and that no blocked domains leaked
into generated HTML.

Usage:
  python scripts/validate.py          # warns only
  python scripts/validate.py --fail   # exit 1 on any error (CI use)
"""
import json, re, sys, os, glob
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
FAIL    = '--fail' in sys.argv

os.chdir(ROOT)
try:  # Windows consoles are not UTF-8
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

errors   = []
warnings = []

def err(msg):
    errors.append(msg)
    print(f'  [ERROR] {msg}')

def warn(msg):
    warnings.append(msg)
    print(f'  [WARN]  {msg}')

# ── 1. jobs-index.json slug check ─────────────────────────────────────────────
print('Checking jobs-index.json slugs...')
index_path = ROOT / 'jobs-index.json'
if not index_path.exists():
    warn('jobs-index.json not found — skipping slug check')
else:
    try:
        idx = json.loads(index_path.read_text(encoding='utf-8'))
    except Exception as ex:
        err(f'jobs-index.json parse error: {ex}')
        idx = []

    missing_pages = []
    slugs_seen = set()
    dup_slugs = []
    # jobs-index.json is a dict (slug -> job); older builds wrote a list of jobs.
    entries = ([dict(v, slug=k) if isinstance(v, dict) else {'slug': k} for k, v in idx.items()]
               if isinstance(idx, dict) else idx if isinstance(idx, list) else [])
    for job in entries:
        slug = (job.get('slug') or job.get('_canonical_slug') or '').strip()
        if not slug:
            continue
        if slug in slugs_seen:
            dup_slugs.append(slug)
        slugs_seen.add(slug)
        page = ROOT / 'jobs' / slug / 'index.html'
        if not page.exists():
            missing_pages.append(slug)

    if dup_slugs:
        for s in dup_slugs[:10]:
            err(f'Duplicate slug in jobs-index.json: {s}')
    if missing_pages:
        for s in missing_pages[:20]:
            warn(f'jobs-index slug has no built page: /jobs/{s}/')
        print(f'  → {len(missing_pages)} job(s) in index have no built page')
    else:
        print(f'  OK — all {len(slugs_seen)} index slugs have built pages')

# ── 2. Link-to-disk: scan listing HTML for /jobs/{slug}/ hrefs ────────────────
print('Checking listing-page links against disk...')
HREF_RE = re.compile(r'href="/jobs/([^/"]+)/', re.I)
listing_pages = (
    list(glob.glob('section/*/index.html')) +
    list(glob.glob('state/*/index.html')) +
    list(glob.glob('category/**/index.html', recursive=True)) +
    list(glob.glob('education/*/index.html')) +
    ['index.html']
)
link_missing = {}
scanned = 0
for fpath in listing_pages:
    fp = Path(fpath)
    if not fp.exists():
        continue
    scanned += 1
    html = fp.read_text(encoding='utf-8', errors='replace')
    for m in HREF_RE.finditer(html):
        slug = m.group(1)
        page = ROOT / 'jobs' / slug / 'index.html'
        if not page.exists():
            link_missing.setdefault(slug, []).append(str(fpath))

if link_missing:
    for slug, sources in sorted(link_missing.items())[:20]:
        warn(f'Link to /jobs/{slug}/ in [{sources[0]}] has no built page')
    print(f'  → {len(link_missing)} unique broken link target(s) across {scanned} listing pages')
else:
    print(f'  OK — all links in {scanned} listing pages resolve to built pages')

# ── 3. Blocked-domain leak check ──────────────────────────────────────────────
print('Checking for blocked-domain leakage in job pages...')
BLOCKED = {'sarkariresult.com', 'freejobalert.com', 'sarkarinetwork.com',
           'sarkariresultshine.com'}
ANCHOR_RE = re.compile(r'<a\b[^>]*>', re.I)
all_pages = list(glob.glob('jobs/*/index.html'))
domain_violations = []
for fpath in all_pages:
    try:
        html = open(fpath, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    # Only flag blocked domains inside href attributes (not in page text), and
    # only if the link is NOT already rel="nofollow" — a nofollow link already
    # tells search engines not to pass trust/equity to that domain, so it no
    # longer counts as an SEO leak even though the href itself is still needed
    # for the redirect UX.
    for tag in ANCHOR_RE.findall(html):
        tag_lower = tag.lower()
        if 'href="http' not in tag_lower:
            continue
        if 'nofollow' in tag_lower:
            continue
        for domain in BLOCKED:
            if f'href="https://{domain}' in tag_lower or f'href="http://{domain}' in tag_lower:
                domain_violations.append(f"'{domain}' in href: {fpath}")

if domain_violations:
    for v in domain_violations[:20]:
        err(v)
else:
    print(f'  OK — no blocked domains in hrefs across {len(all_pages)} job pages')

# ── 4. Duplicate TSJ_AI_BLOCK sentinels ───────────────────────────────────────
print('Checking for duplicate AI block sentinels...')
dup_ai = []
for fpath in all_pages:
    try:
        content = open(fpath, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    if content.count('<!-- TSJ_AI_BLOCK_START -->') > 1:
        dup_ai.append(fpath)
    if content.count('<!-- TSJ_AI_FAQ_START -->') > 1:
        dup_ai.append(f'{fpath} (FAQ)')

if dup_ai:
    for f in dup_ai[:10]:
        err(f'Duplicate AI sentinel in: {f}')
else:
    print(f'  OK — no duplicate AI sentinels in {len(all_pages)} job pages')

# ── Page quality guard ────────────────────────────────────────────────────────
# Mistakes found in the Dec 2026 audit. scripts/clean_pages.py and scripts/seo_pages.py
# fix them on every run; a count above zero here means a new page slipped past them.
print('Checking page quality (Dec 2026 audit rules)...')
CLOSED_DAYS = 90
_cutoff = (__import__('datetime').date.today() - __import__('datetime').timedelta(days=CLOSED_DAYS)).isoformat()
_rules = {
    'quick_overview': (re.compile(r'\s[-\u2013]\s+Quick Overview\b'), 'source box name "Quick Overview" in a heading'),
    'walkin_apply_online': (None, 'walk-in job says "How to Apply Online"'),
    'empty_intro': (re.compile(r'class="short-info"><i[^>]*></i>\s*The official notification does not'), 'overview starts with a gap note'),
    'default_org': (re.compile(r'"hiringOrganization":\s*\{[^}]*"name":\s*"Government of India"'), 'JobPosting employer is the default "Government of India"'),
    'double_year': (re.compile(r'<title>[^<]*\b(20\d\d)\s+\1\b'), 'year twice in title'),
    'source_brand': (re.compile(r'freejobalert', re.I), 'source site name left on page'),
    'old_closed_indexable': (None, f'job closed more than {CLOSED_DAYS} days ago is still indexable'),
}
_found = {k: [] for k in _rules}
_vt = re.compile(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})')
for fpath in all_pages:
    try:
        content = open(fpath, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    visible = re.sub(r'<script\b.*?</script>', ' ', content, flags=re.S)  # code comments are not shown
    for key, (rx, _) in _rules.items():
        if rx is not None and rx.search(visible if key == 'source_brand' else content):
            _found[key].append(fpath)
    if 'How to Apply Online Step-by-Step' in content and re.search(
            r'<th>Application Mode</th><td>[^<]*[Ww]alk', content):
        _found['walkin_apply_online'].append(fpath)
    m = _vt.search(content[:60000])
    if m and m.group(1) < _cutoff and 'noindex' not in content[:content.find('</head>')]:
        _found['old_closed_indexable'].append(fpath)
for fpath in glob.glob('state/*/*/index.html'):
    content = open(fpath, encoding='utf-8', errors='ignore').read(20000)
    if 'noindex' not in content:
        _found.setdefault('state_copy_indexable', []).append(fpath)
_rules['state_copy_indexable'] = (None, '/state/<state>/<job>/ copy page is indexable')
_summary = []
for key, files in _found.items():
    label = _rules[key][1]
    if files:
        warn(f'{len(files)} page(s): {label}, e.g. {files[0]}')
    _summary.append(f'| {label} | {len(files)} |')
if not any(_found.values()):
    print('  OK — no page breaks the audit rules')
if os.environ.get('GITHUB_STEP_SUMMARY'):
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as fh:
        fh.write('### Page quality guard\n\n| Rule | Pages |\n|---|---|\n' + '\n'.join(_summary) + '\n')

# ── Summary ────────────────────────────────────────────────────────────────────
print()
print(f'VALIDATION SUMMARY:')
print(f'  Errors:   {len(errors)}')
print(f'  Warnings: {len(warnings)}')

if errors and FAIL:
    sys.exit(1)
elif errors:
    print('  (run with --fail to exit 1 on errors)')
else:
    print('  All checks passed.')
