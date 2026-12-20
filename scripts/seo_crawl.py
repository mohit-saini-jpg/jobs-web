#!/usr/bin/env python3
"""seo_crawl.py -- roz ka SEO crawler (SEO system, 2026-12-16). Local generated HTML padhta hai.

Har indexable page (noindex nahi, canonical khud par) ke liye:
  CRITICAL: title / meta description / canonical gayab, h1 0 ya 1 se zyada, JSON-LD invalid,
            expired JobPosting index me, internal link 301 ya 404 par, indexable job page orphan.
  WARNING : title > 70, description > 165 / < 70, duplicate title, thin job page (< 250 shabd),
            JobPosting bina validThrough.
--fix     : jin pages me auto-fix wali galti hai unpar scripts/clean_pages.py (seo_pages.fix:
            fix_links, fix_title, fix_description, one_h1 ...) chalata hai, phir unhe dobara jaanchta hai.
--report  : docs/SEO_REPORT.md (jo apne aap theek nahi hua) + reports/seo_crawl.json (validate.py padhta hai).
--fail    : critical > 0 ho to exit 1.
Run: python scripts/seo_crawl.py --fix --report        (CI: auto-update-jobs.yml, clean_pages ke baad)
"""
import collections, datetime, html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from seo_pages import moved, exists, shorten, plain, fit_title, TITLE_RE, TITLE_MAX, BRAND, CUT_END_RE, PHRASE_HEAD_RE  # noqa: E402  (same logic as the fixer)

SITE = 'https://www.topsarkarijobs.com'
SCOPE = ('jobs', 'education', 'category', 'section', 'qualification', 'state-jobs', 'all-jobs', 'district', 'state', 'blog')
TODAY = datetime.date.today().isoformat()
MIN_WORDS = 250
CRITICAL = ('no_title', 'no_desc', 'no_canonical', 'no_h1', 'multi_h1', 'ld_invalid', 'jp_expired_indexed',
            'link_301', 'link_404', 'orphan_job')
FIXABLE = {'multi_h1', 'no_h1', 'link_301', 'link_404', 'title_long', 'desc_long', 'title_cut'}
LABEL = {
    'no_title': '<title> gayab', 'no_desc': 'meta description gayab', 'no_canonical': 'canonical gayab',
    'no_h1': 'h1 nahi', 'multi_h1': '1 se zyada h1', 'ld_invalid': 'JSON-LD invalid',
    'jp_expired_indexed': 'expired JobPosting index me', 'link_301': 'internal link 301 par',
    'link_404': 'internal link 404 par', 'orphan_job': 'indexable job page jise koi link nahi karta',
    'title_long': 'title > 70', 'title_cut': 'title adhoore shabd par khatam ("... Admit", "... for")', 'desc_long': 'description > 165', 'desc_short': 'description < 70',
    'dup_title': 'duplicate title', 'thin_job': 'thin job page (< 250 shabd)', 'jp_no_validthrough': 'JobPosting bina validThrough',
}
RE = {
    'title': re.compile(r'<title[^>]*>(.*?)</title>', re.S | re.I),
    'desc': re.compile(r'<meta\s+[^>]*?name=["\']description["\'][^>]*?content=["\']([^"\']*)', re.I),
    'canon': re.compile(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']*)', re.I),
    'robots': re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\']([^"\']*)', re.I),
    'h1': re.compile(r'<h1[\s>]', re.I),
    'ld': re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S | re.I),
    'href': re.compile(r'<a\s[^>]*?href=["\']([^"\'#]+)', re.I),
    'vt': re.compile(r'"@type"\s*:\s*"JobPosting".*?"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})', re.S),
    'strip': re.compile(r'<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<footer.*?</footer>|<[^>]+>', re.S),
    'tpl': re.compile(r'\$\{|\{\{'),
}


def walk():
    """Homepage + SCOPE folders ke saare index.html (repo-relative path)."""
    out = ['index.html']
    for top in SCOPE:
        for dp, _dn, fn in os.walk(top):
            if 'index.html' in fn:
                out.append(os.path.join(dp, 'index.html').replace('\\', '/'))
    return out


def url_of(rel):
    """File path -> site URL path (jobs/x/index.html -> /jobs/x/)."""
    return '/' if rel == 'index.html' else '/' + rel[:-len('index.html')]


def check(rel):
    """{'idx': bool, 'issues': [..], 'links': {path}, 'title': str, 'words': int}"""
    try:
        h = open(rel, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    head = h.split('</head>', 1)[0]
    r = {'issues': [], 'links': set(), 'title': '', 'words': 0}
    m = RE['robots'].search(head)
    canon = RE['canon'].findall(head)
    url = SITE + url_of(rel)
    r['idx'] = (not (m and 'noindex' in m.group(1).lower()) and (not canon or canon[0] == url)
                and not moved(url_of(rel)))  # redirected away (e.g. /jobs/ -> /all-jobs/): never served
    for href in set(RE['href'].findall(h)):
        if href.startswith(SITE):
            href = href[len(SITE):] or '/'
        if href.startswith('/') and not href.startswith('//') and not RE['tpl'].search(href):
            r['links'].add(href.split('?')[0])
    if rel.startswith('jobs/'):
        r['words'] = len(RE['strip'].sub(' ', h).split())
        r['thin_mark'] = THIN_MARK in head
    if not r['idx']:
        return r
    iss = r['issues']
    t = RE['title'].search(head)
    title = ' '.join(html.unescape(t.group(1)).split()) if t else ''  # '&amp;' = 1 char, not 5
    r['title'] = title
    h1m = re.search(r'<h1\b[^>]*>(.*?)</h1>', h, re.S)
    r['h1'] = plain(h1m.group(1)) if h1m else ''
    if not title:
        iss.append('no_title')
    elif len(title) > 70:
        iss.append('title_long')
    bare = title[:-len(BRAND)] if title.endswith(BRAND) else title
    if title and (CUT_END_RE.search(bare) or PHRASE_HEAD_RE.search(bare)):
        iss.append('title_cut')
    d = RE['desc'].search(head)
    d = d.group(1).strip() if d else ''
    if not d:
        iss.append('no_desc')
    elif len(d) > 165:
        iss.append('desc_long')
    elif len(d) < 70:
        iss.append('desc_short')
    if not canon:
        iss.append('no_canonical')
    n1 = len(RE['h1'].findall(h))
    if n1 == 0:
        iss.append('no_h1')
    elif n1 > 1:
        iss.append('multi_h1')
    for blk in RE['ld'].findall(h):
        try:
            json.loads(blk)
        except ValueError:
            iss.append('ld_invalid')
            break
    if '"JobPosting"' in h:
        vt = RE['vt'].search(h)
        if not vt:
            iss.append('jp_no_validthrough')
        elif vt.group(1) < TODAY:
            iss.append('jp_expired_indexed')
    for p in r['links']:
        if p in ('/', ''):
            continue
        if moved(p):
            iss.append('link_301')
        elif not exists(p) and p.startswith(('/jobs/', '/section/', '/qualification/', '/category/', '/state-jobs/', '/education/', '/all-jobs/', '/blog/')):
            iss.append('link_404')
    if rel.startswith('jobs/') and r['words'] < MIN_WORDS:
        iss.append('thin_job')
    r['issues'] = list(dict.fromkeys(iss))
    return r


def crawl(paths, res):
    """Har page check() karo; result res[path] me likho."""
    for rel in paths:
        x = check(rel)
        if x is not None:
            res[rel] = x
    return res


def autofix(res):
    """Fixable issue wale pages clean_pages.py se theek karo (300 ke batch), phir dobara check. Return: kitne pages."""
    todo = [rel for rel, x in res.items() if set(x['issues']) & FIXABLE]
    for i in range(0, len(todo), 300):
        subprocess.run([sys.executable, 'scripts/clean_pages.py', *todo[i:i + 300]], cwd=ROOT,
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'), stdout=subprocess.DEVNULL)
    crawl(todo, res)
    return len(todo)


def last_date(rel):
    """Page ke "Last Date" se chhota date text (dup title alag karne ke liye); nahi mila to khaali."""
    from seo_pages import stat
    page = open(rel, encoding='utf-8', errors='surrogateescape').read()
    ld = re.sub(r'\s+', ' ', stat(page, 'Last Date') or '').strip()
    ld = re.split(r'\s+(?:till|upto|up to|at|by)\b', ld, maxsplit=1)[0]
    return ld if 0 < len(ld) <= 20 else ''


def tail_titles(h1s):
    """{rel: title} keeping each heading's own ending, or {} when that does not make them unique."""
    words = {rel: h.split() for rel, h in h1s.items()}
    if any(not w for w in words.values()) or len({' '.join(w).lower() for w in words.values()}) < len(words):
        return {}
    cp = 0
    for col in zip(*words.values()):
        if len({c.lower() for c in col}) > 1:
            break
        cp += 1
    cut = max(1, cp - 2)  # keep 2 shared words before the difference ("Pre Exam | Date")
    out = {}
    for rel, w in words.items():
        tail = shorten(' '.join(w[cut:]), 35)
        room = TITLE_MAX - len(tail) - 1
        head = shorten(' '.join(w[:cut]), room) if room > 15 else ''
        out[rel] = fit_title(f'{head} {tail}'.strip())
    return out if len(set(out.values())) == len(out) and all(out.values()) else {}


def fix_dup_titles(res):
    """Same <title> on several indexable pages: each takes its own h1 (cut to TITLE_MAX)
    when that makes the group unique. Pages with the same h1 too are left (real duplicates:
    dedupe_canonical.py handles them)."""
    groups = collections.defaultdict(list)
    for rel, x in res.items():
        if x['idx'] and x['title']:
            groups[x['title']].append(rel)
    changed = []
    for title, rels in groups.items():
        if len(rels) < 2:
            continue
        new = {rel: shorten(res[rel].get('h1', ''), TITLE_MAX) for rel in rels}
        if any(not v for v in new.values()):
            continue
        if len(set(new.values())) < len(rels):
            # Headings differ only at the end ("... Pre Exam Date" / "... Pre Exam Postponed"),
            # which the cut removed (SEO_REPORT 2026-12-17): shorten the shared part, keep the tail.
            tails = tail_titles({rel: res[rel].get('h1', '') for rel in rels})
            if tails:
                new = tails
        if len(set(new.values())) < len(rels):
            # Same heading, different jobs (2026-12-16: 564 pages): tell them apart by the
            # page's own Last Date. Only when every last date is known and different.
            lds = {rel: last_date(rel) for rel in rels}
            if not all(lds.values()) or len(set(lds.values())) < len(rels):
                continue
            new = {rel: shorten(res[rel]['h1'], TITLE_MAX - len(lds[rel]) - 13) + ' | Last Date ' + lds[rel]
                   for rel in rels}
            if len(set(new.values())) < len(rels):
                continue
        for rel, t in new.items():
            t2 = t + BRAND if len(t) + len(BRAND) <= TITLE_MAX else t
            page = open(rel, encoding='utf-8', errors='surrogateescape', newline='').read()
            m = TITLE_RE.search(page)
            if not m:
                continue
            import html as _h
            page = page[:m.start(2)] + _h.escape(t2, quote=False) + page[m.end(2):]
            open(rel, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(page)
            changed.append(rel)
    crawl(changed, res)
    return len(changed)


THIN_MARK = '<!--TSJ_THIN'
THIN_META = '<meta name="robots" content="noindex,follow">'
THIN_RE = re.compile(r'<meta name="robots" content="noindex,follow"><!--TSJ_THIN(?: (.*?))?-->')
ROBOTS_TAG_RE = re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\']([^"\']*)["\'][^>]*>', re.I)


def fix_thin(res):
    """Thin job page (< MIN_WORDS words, SEO_REPORT 2026-12-17): noindex,follow with a marker that
    keeps the old robots value, so Google skips the page but still follows its links. When the
    page grows (generator adds content) the old robots tag comes back."""
    changed = []
    for rel, x in res.items():
        if not rel.startswith('jobs/'):
            continue
        add = x['idx'] and 'thin_job' in x['issues']
        drop = x.get('thin_mark') and x.get('words', 0) >= MIN_WORDS
        if not (add or drop):
            continue
        page = open(rel, encoding='utf-8', errors='surrogateescape', newline='').read()
        head, sep, body = page.partition('</head>')
        if add:
            old = ROBOTS_TAG_RE.search(head)
            if old and 'noindex' in old.group(1).lower():
                continue
            tag = THIN_META + THIN_MARK + (' ' + old.group(1) if old else '') + '-->'
            head = (head[:old.start()] + tag + head[old.end():] if old else
                    re.sub(r'(<head\b[^>]*>)', lambda m: m.group(1) + '\n' + tag, head, 1))
        else:
            m = THIN_RE.search(head)
            if not m:
                continue
            back = f'<meta name="robots" content="{m.group(1)}"/>' if m.group(1) else ''
            head = head[:m.start()] + back + head[m.end():]
        open(rel, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(head + sep + body)
        changed.append(rel)
    crawl(changed, res)
    return len(changed)


def summarize(res):
    """Saare results se issue count + har issue ke 5 example URL; orphan/dup title bhi yahi ginta hai."""
    inlinks = collections.Counter()
    for rel, x in res.items():
        me = url_of(rel)
        for p in x['links']:
            p = moved(p) or p
            if p != me:
                inlinks[p if p.endswith('/') or '.' in p.rsplit('/', 1)[-1] else p + '/'] += 1
    titles = collections.defaultdict(list)
    count, ex = collections.Counter(), collections.defaultdict(list)

    def note(k, rel):
        """Issue k ka count badhao, pehle 5 example URL rakho."""
        count[k] += 1
        if len(ex[k]) < 5:
            ex[k].append(url_of(rel))
    for rel, x in res.items():
        if not x['idx']:
            continue
        for k in x['issues']:
            note(k, rel)
        if rel.startswith('jobs/') and inlinks[url_of(rel)] == 0:
            note('orphan_job', rel)
        if x['title']:
            titles[x['title']].append(rel)
    for t, rels in titles.items():
        if len(rels) > 1:
            for rel in rels:
                note('dup_title', rel)
    return count, ex


def write_report(count, ex, fixed, total):
    """reports/seo_crawl.json aur docs/SEO_REPORT.md likho."""
    crit = sum(count[k] for k in CRITICAL)
    os.makedirs('reports', exist_ok=True)
    json.dump({'date': TODAY, 'pages': total, 'critical': crit, 'auto_fixed_pages': fixed,
               'counts': dict(count), 'examples': ex}, open('reports/seo_crawl.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    lines = [f'# SEO Report ({TODAY})', '',
             'Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).',
             f'Pages jaanche: {total}. Auto-fix chala: {fixed} pages. **Critical: {crit}**.', '',
             '## Critical (validate.py inhe error maanta hai)', '', '| Galti | Pages | Udaharan |', '|---|---|---|']
    lines += [f'| {LABEL[k]} | {count[k]} | {", ".join(ex[k][:3])} |' for k in CRITICAL if count[k]] or ['| koi nahi | 0 | - |']
    lines += ['', '## Warning (apne aap theek nahi hota, dhyan do)', '', '| Galti | Pages | Udaharan |', '|---|---|---|']
    lines += [f'| {LABEL[k]} | {count[k]} | {", ".join(ex[k][:3])} |' for k in LABEL if k not in CRITICAL and count[k]]
    lines += ['', 'Thin pages `--fix` par noindex,follow (`<!--TSJ_THIN-->`) ho jate hain, `/all-jobs/` se jude rehte hain.',
              'Duplicate title zyada tar ek hi org ki alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain:',
              'data me department/last date aane par apne aap alag honge. "bina validThrough" = notice me pakki last',
              'date nahi ("within 30 days"): date gadhna nakli data hoga, isliye chhoda.', '']
    open('docs/SEO_REPORT.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return crit


def main():
    """Crawl, (--fix) autofix + dup title + thin fix, phir (--report) report; critical par exit 1."""
    paths = walk()
    res = crawl(paths, {})
    fixed = (autofix(res) + fix_dup_titles(res) + fix_thin(res)) if '--fix' in sys.argv else 0
    count, ex = summarize(res)
    if '--fix' in sys.argv and count['orphan_job']:
        # A page can change after build_job_index (closed/canonical by a later fixer, 2026-12-16 CI):
        # rebuild the /all-jobs/ list and crawl it again so the orphan gets its link.
        subprocess.run([sys.executable, 'scripts/build_job_index.py'], check=False)
        crawl([p for p in walk() if p.replace('\\', '/').startswith('all-jobs/')], res)
        count, ex = summarize(res)
    crit = sum(count[k] for k in CRITICAL)
    if '--report' in sys.argv:
        write_report(count, ex, fixed, len(res))
    print(f'[seo-crawl] pages {len(res)}, auto-fixed {fixed}, critical {crit}')
    for k in LABEL:
        if count[k]:
            print(f'  {"CRIT" if k in CRITICAL else "warn"} {k}: {count[k]}  e.g. {ex[k][:2]}')
    if '--fail' in sys.argv and crit:
        sys.exit(1)


if __name__ == '__main__':
    main()
