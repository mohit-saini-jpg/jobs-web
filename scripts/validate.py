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

    if not slugs_seen:
        # Guard (2026-12-17): format badla ya file khaali -> check chupchap 0 slug par "OK" na bole.
        err(f'jobs-index.json: 0 slugs read (type {type(idx).__name__}) -- slug check ran empty')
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
# Same rule the cleaner uses (scripts/strip_source_promo.py): any source-site
# host, its PDF mirror or CDN (doc.sarkariresults.org.in, *.b-cdn.net ...), or
# a source brand name in visible text. nofollow is NOT an exemption: owner rule
# is that no source link/name shows on the live site at all.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strip_source_promo import source_traces
all_pages = list(glob.glob('jobs/*/index.html'))
domain_violations = []
for fpath in all_pages:
    try:
        html = open(fpath, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    found = source_traces(html)
    if found:
        domain_violations.append(f"source trace {found[:2]}: {fpath}")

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

# ── Internal links that hit a 301 (SEO audit 2026-12-16) ────────────────────────
# Shared nav/source files are copied into every page, so one link there that
# goes through a redirect costs Googlebot an extra hop on thousands of pages.
print('\n[nav-redirect-links] shared files linking to a redirected URL')
try:
    import json as _json
    _rm = _json.loads(open('redirect-map.js', encoding='utf-8').read().split('export default ', 1)[1].rstrip().rstrip(';'))
    _rm.update({r['source']: r['destination'] for r in _json.load(open('vercel.json', encoding='utf-8')).get('redirects', [])
                if not r.get('has') and ':' not in r['source']})
    _nav_bad = []
    for _f in ('header.html', 'footer.html', 'index.html', 'tools/index.html', 'sitemap.html', 'script.js', 'smart-search.js'):
        if not os.path.isfile(_f):
            continue
        for _u in set(re.findall(r'''href=["'](/[^"'?#\s]*)["']''', open(_f, encoding='utf-8', errors='ignore').read())):
            if _u in _rm or (_u + '/') in _rm:
                _nav_bad.append(f'{_f}: {_u}')
    if _nav_bad:
        warn(f'{len(_nav_bad)} link(s) go through a 301, point them at the final URL, e.g. {_nav_bad[0]}')
    else:
        print('  OK')
except (OSError, ValueError, IndexError) as _e:
    warn(f'nav-redirect-links check skipped: {_e}')

# ── SEO system (2026-12-16) ────────────────────────────────────────────────────
# 1) scripts/seo_crawl.py --report ka nateeja: koi CRITICAL bacha = error (docs/SEO_REPORT.md dekho).
# 2) _redirects: /jobs/ page homepage par 301 nahi (soft-404) -> successor 301 ya _gone_urls.txt (410).
# 3) _redirects: ek source ke 2 alag target nahi.
print('\n[seo-system] crawl critical + redirect rules')
try:
    _sc = json.load(open('reports/seo_crawl.json', encoding='utf-8'))
    if _sc.get('critical'):
        _cc = {k: v for k, v in _sc.get('counts', {}).items() if v and k in (
            'no_title', 'no_desc', 'no_canonical', 'no_h1', 'multi_h1', 'ld_invalid', 'jp_expired_indexed',
            'link_301', 'link_404', 'orphan_job')}
        err(f"seo_crawl {_sc.get('date')}: {_sc['critical']} critical SEO issue(s) {_cc} -- see docs/SEO_REPORT.md")
    else:
        print(f"  OK crawl {_sc.get('date')}: 0 critical in {_sc.get('pages')} pages")
except (OSError, ValueError) as _e:
    warn(f'seo crawl report missing ({_e}); run: python scripts/seo_crawl.py --fix --report')
_home, _src = [], {}
for _ln in open('_redirects', encoding='utf-8'):
    _p = _ln.split()
    if len(_p) < 2 or _ln.startswith('#'):
        continue
    if _p[0].startswith('/jobs/') and _p[1] in ('/', 'https://www.topsarkarijobs.com/'):
        _home.append(_p[0])
    _src.setdefault(_p[0], set()).add(_p[1])
_conf = [s for s, t in _src.items() if len(t) > 1]
if _home:
    err(f'{len(_home)} /jobs/ rule(s) 301 to homepage (soft-404), e.g. {_home[0]} -- run scripts/home_redirects_to_gone.py')
if _conf:
    err(f'{len(_conf)} _redirects source(s) with 2+ targets, e.g. {_conf[0]}')
if not _home and not _conf:
    print('  OK redirects')

# -- Sitemap URLs (index-priority 2026-12-22): har sitemap URL 200 + indexable --
# 404 / 301 / 410 / noindex / canonical-elsewhere URL sitemap me = crawl budget barbad. scripts/check_sitemap_urls.py.
print('\n[sitemap-urls] every sitemap URL answers 200 and is indexable')
try:
    import subprocess as _sp
    _r = _sp.run([sys.executable, 'scripts/check_sitemap_urls.py', '--quiet'], capture_output=True, text=True, timeout=600)
    _out = _r.stdout.strip().splitlines()
    if _r.returncode:
        err('sitemap has bad URLs: ' + ' | '.join(l.strip() for l in _out[1:-1]) + ' -- run scripts/check_sitemap_urls.py')
    else:
        print('  OK ' + (_out[0] if _out else ''))
except Exception as _e:
    warn(f'sitemap-urls check skipped: {_e}')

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
