#!/usr/bin/env python3
"""
Auto-fix broken job links:
- Checks all sections-index.json slugs vs actual disk pages
- Adds 301 redirects for slugs that have fuzzy-match on disk
- Reports truly missing pages
"""
import json, os, re, sys

ROOT = '.'
jobs_dir = os.path.join(ROOT, 'jobs')
redirects_path = os.path.join(ROOT, '_redirects')
summary_path = os.environ.get('GITHUB_STEP_SUMMARY', '/tmp/summary.md')

def slugify(t):
    t = str(t).lower()
    t = re.sub(r'[^a-z0-9\s-]', '', t)
    t = re.sub(r'[\s_-]+', '-', t)
    return t.strip('-')[:80].strip('-') or 'page'

def norm(s):
    """Normalize slug for fuzzy matching: remove all non-alphanumeric"""
    return re.sub(r'[^a-z0-9]', '', s.lower())

# Load current redirects
existing = open(redirects_path, encoding='utf-8').read() if os.path.exists(redirects_path) else ''
# One source = one target (2026-12-16: the prefix pick changed between runs and appended a 2nd
# target for the same source -> validate.py [seo-system] error). Skip sources that already have a rule.
existing_src = {l.split()[0] for l in existing.splitlines() if l.strip() and not l.startswith('#')}

# Get all valid disk pages (exclude "Page Not Available" pages)
disk_pages = set()
if os.path.isdir(jobs_dir):
    for d in os.listdir(jobs_dir):
        page_path = os.path.join(jobs_dir, d, 'index.html')
        if os.path.isfile(page_path):
            try:
                content = open(page_path, encoding='utf-8').read()
                if 'Page Not Available' not in content:
                    disk_pages.add(d)
            except Exception:
                pass

print(f"Valid disk pages: {len(disk_pages)}")

# Build normalized → actual slug map
disk_norm = {}
for s in disk_pages:
    n = norm(s)
    if n not in disk_norm:
        disk_norm[n] = s

# Load sections-index.json
si_path = os.path.join(ROOT, 'sections-index.json')
si = json.load(open(si_path, encoding='utf-8'))

broken = []
ok_count = 0
seen_broken = set()

for cat, items in si.items():
    if not isinstance(items, list):
        continue
    for item in items:
        slug = item.get('slug', '')
        if not slug:
            continue
        if slug in disk_pages:
            ok_count += 1
            continue
        if slug in seen_broken:
            continue
        seen_broken.add(slug)

        # Try normalized (fuzzy) match
        n = norm(slug)
        if n in disk_norm:
            broken.append((slug, disk_norm[n], 'fuzzy', cat))
            continue

        # Try prefix match (first 35 normalized chars)
        prefix = n[:35]
        matches = [v for k, v in disk_norm.items() if k.startswith(prefix) and len(k) >= len(prefix)]
        if matches:
            # Pick longest match
            best = max(matches, key=lambda x: len(os.path.commonprefix([norm(x), n])))
            broken.append((slug, best, 'prefix', cat))
        else:
            broken.append((slug, None, 'no-match', cat))

print(f"OK links: {ok_count}")
print(f"Broken links: {len(broken)}")

# Build redirect rules for fixable ones
new_rules = []
truly_missing = []

for broken_slug, match, match_type, cat in broken:
    if match and match_type in ('fuzzy', 'prefix'):
        rule = f"/jobs/{broken_slug}/  /jobs/{match}/  301"
        if f"/jobs/{broken_slug}/" not in existing_src:
            new_rules.append(rule)
            print(f"  REDIRECT: {broken_slug[:55]}")
            print(f"         -> {match[:55]}")
    else:
        truly_missing.append((broken_slug, cat))

# Write new redirects
if new_rules:
    block = f"\n# Auto-fixed broken links ({len(new_rules)}) — {__import__('datetime').date.today()}\n"
    block += '\n'.join(new_rules) + '\n'
    with open(redirects_path, 'a', encoding='utf-8') as f:
        f.write(block)
    print(f"\nAdded {len(new_rules)} redirect rules to _redirects")
else:
    print("\nNo new redirects needed — all links OK")

if truly_missing:
    print(f"\nTruly missing ({len(truly_missing)}) — need new scrape:")
    for slug, cat in truly_missing[:15]:
        print(f"  [{cat}] {slug}")

# GitHub Actions summary
summary = f"""## Broken Link Check Results

| Metric | Count |
|--------|-------|
| Valid disk pages | {len(disk_pages)} |
| OK links | {ok_count} |
| Auto-fixed (redirect added) | {len(new_rules)} |
| Truly missing (no match found) | {len(truly_missing)} |
"""

if truly_missing:
    summary += "\n### Truly Missing Pages (no fuzzy match — need scraper re-run):\n"
    for slug, cat in truly_missing[:15]:
        summary += f"- `[{cat}]` `{slug}`\n"

with open(summary_path, 'w', encoding='utf-8') as f:
    f.write(summary)

sys.exit(0)
