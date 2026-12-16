#!/usr/bin/env python3
"""home_redirects_to_gone.py -- SEO audit item A (2026-12-16).

`_redirects` me purane job URL jo homepage `/` par 301 hote the: Google inhe
soft-404 maanta hai. Ye script har aisi `/jobs/<slug>/  /  301` line ko:
  * 301 par us asli naye page par bhejta hai jo milta-julta mile (slug kata hua
    ya hash-suffix wala same job), warna
  * `_gone_urls.txt` me daal deta hai (middleware 410 Gone deta hai) aur
    `_redirects` se line hata deta hai (build_gone_map.py 301 wale path ko
    410 nahi banata).
Non-job rules (`/index.html`, `/view.html` ...) waise hi rehte hain.
Idempotent: dobara chalao to kuch nahi badalta. --dry-run sirf ginti dikhata hai.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RED = os.path.join(ROOT, '_redirects')
GONE = os.path.join(ROOT, '_gone_urls.txt')
HOME_RULE = re.compile(r'^(/jobs/([^/\s]+)/)\s+(?:/|https://www\.topsarkarijobs\.com/?)\s+301!?\s*$')
HASH_TAIL = re.compile(r'-[0-9a-f]{8,12}$')


def _disk_slugs():
    d = os.path.join(ROOT, 'jobs')
    return {s for s in os.listdir(d) if os.path.isfile(os.path.join(d, s, 'index.html'))}


def successor(slug, disk, by_prefix):
    """Same job ka live page, sirf pakka match (koi andaza nahi)."""
    if slug in disk:
        return slug
    base = HASH_TAIL.sub('', slug)
    if base != slug and base in disk:
        return base
    if len(base) >= 40:
        hits = by_prefix.get(base[:40], [])
        # old slug 80 par kata tha / naya kata hua: ek doosre ka prefix ho, aur sirf 1 match
        hits = [h for h in hits if h.startswith(base) or base.startswith(h)]
        if len(hits) == 1:
            return hits[0]
    return None


def main(dry=False):
    disk = _disk_slugs()
    by_prefix = {}
    for s in disk:
        by_prefix.setdefault(s[:40], []).append(s)
    lines = open(RED, encoding='utf-8').read().splitlines()
    gone_txt = open(GONE, encoding='utf-8').read()
    gone_have = {l.strip() for l in gone_txt.splitlines() if l.strip() and not l.startswith('#')}
    out, new_gone, moved = [], [], 0
    for line in lines:
        m = HOME_RULE.match(line.strip())
        if not m:
            out.append(line)
            continue
        path, slug = m.group(1), m.group(2)
        tgt = successor(slug, disk, by_prefix)
        if tgt and tgt != slug:
            out.append(f'{path}  /jobs/{tgt}/  301')
            moved += 1
        elif tgt == slug:
            continue  # page wapas aa gaya: rule hatao, page khud serve hoga
        else:
            if path not in gone_have:
                new_gone.append(path)
                gone_have.add(path)
    dropped = len(lines) - len(out)
    print(f'[home-redirects] successor 301: {moved}, 410 gone: {len(new_gone)}, rules removed: {dropped}')
    if dry:
        return
    with open(RED, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    if new_gone:
        with open(GONE, 'a', encoding='utf-8') as f:
            if not gone_txt.endswith('\n'):
                f.write('\n')
            f.write('# == SEO audit A (2026-12-16): purane /jobs/ jo homepage par 301 the, koi successor nahi ==\n')
            f.write('\n'.join(new_gone) + '\n')


if __name__ == '__main__':
    main('--dry-run' in sys.argv)
