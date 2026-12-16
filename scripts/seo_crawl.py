"""SEO crawler over local generated HTML (audit 2026-12-16). Small aggregated output.
Run: python scripts/seo_crawl.py > reports/seo_crawl.txt   (~15 min, read-only)
See docs/SEO_AUDIT.md."""
import os, re, json, sys, collections, random
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
SITE = 'https://www.topsarkarijobs.com'
SKIP = {'.git', 'node_modules', 'data', 'scraper', 'scripts', 'DOCUMENTATION', 'docs', 'reports', 'checks', 'api', 'supabase', '.github', 'fonts'}
pages = {}
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in SKIP and not d.startswith('.')]
    for f in fn:
        if f.endswith('.html'):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ROOT).replace('\\', '/')
            pages[rel] = p

def ptype(rel):
    if '/' not in rel: return 'root:' + rel
    return rel.split('/')[0]

def url_of(rel):
    if rel.endswith('/index.html'): return '/' + rel[:-10]
    if rel == 'index.html': return '/'
    return '/' + rel

RE = {
 'title': re.compile(r'<title[^>]*>(.*?)</title>', re.S | re.I),
 'desc': re.compile(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)', re.I),
 'canon': re.compile(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']*)', re.I),
 'robots': re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\']([^"\']*)', re.I),
 'h1': re.compile(r'<h1[\s>]', re.I),
 'hreflang': re.compile(r'hreflang=["\']([^"\']*)', re.I),
 'ld': re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S | re.I),
 'href': re.compile(r'<a\s[^>]*href=["\']([^"\'#]+)', re.I),
 'img': re.compile(r'<img\s[^>]*>', re.I),
 'headcss': re.compile(r'<link[^>]+rel=["\']stylesheet["\'][^>]*>', re.I),
 'headjs': re.compile(r'<script[^>]+src=[^>]*>', re.I),
 'lang': re.compile(r'<html[^>]*lang=["\']([^"\']*)', re.I),
 'viewport': re.compile(r'name=["\']viewport', re.I),
}
stat = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
titles = collections.defaultdict(list); descs = collections.defaultdict(list); canons = collections.defaultdict(list)
inlinks = collections.Counter()
broken = collections.Counter(); broken_ex = {}
allurls = {url_of(r) for r in pages}
def note(t, k, rel, n=3):
    stat[t][k] += 1
    if len(ex[(t, k)]) < n: ex[(t, k)].append(rel)

def find_types(o, out):
    if isinstance(o, dict):
        t = o.get('@type')
        if t: out.append((t if isinstance(t, str) else ','.join(t), o))
        for v in o.values(): find_types(v, out)
    elif isinstance(o, list):
        for v in o: find_types(v, out)

for rel, p in pages.items():
    t = ptype(rel)
    try: h = open(p, encoding='utf-8', errors='replace').read()
    except Exception: continue
    stat[t]['pages'] += 1
    head = h.split('</head>', 1)[0]
    m = RE['title'].search(head); title = m.group(1).strip() if m else ''
    if not title: note(t, 'no_title', rel)
    elif len(title) > 65: note(t, 'title>65', rel)
    elif len(title) < 25: note(t, 'title<25', rel)
    if len(RE['title'].findall(h)) > 1: note(t, 'multi_title', rel)
    m = RE['desc'].search(head); d = m.group(1).strip() if m else ''
    if not d: note(t, 'no_desc', rel)
    elif len(d) > 165: note(t, 'desc>165', rel)
    elif len(d) < 70: note(t, 'desc<70', rel)
    if len(RE['desc'].findall(h)) > 1: note(t, 'multi_desc', rel)
    m = RE['canon'].findall(h); c = m[0] if m else ''
    if not m: note(t, 'no_canon', rel)
    if len(m) > 1: note(t, 'multi_canon', rel)
    rb = (RE['robots'].search(head).group(1).lower() if RE['robots'].search(head) else '')
    noidx = 'noindex' in rb
    if noidx: note(t, 'noindex', rel)
    if c:
        exp = SITE + url_of(rel)
        if c != exp and not noidx: note(t, 'canon_other', rel + ' -> ' + c)
        if not c.startswith(SITE): note(t, 'canon_not_abs_www', rel + ' -> ' + c)
    if not noidx:
        if title: titles[title].append(rel)
        if d: descs[d].append(rel)
    n1 = len(RE['h1'].findall(h))
    if n1 == 0: note(t, 'no_h1', rel)
    if n1 > 1: note(t, 'multi_h1', rel)
    hl = RE['hreflang'].findall(head)
    if hl: stat[t]['hreflang:' + ','.join(sorted(set(hl)))] += 1
    lm = RE['lang'].search(h); stat[t]['lang:' + (lm.group(1) if lm else 'NONE')] += 1
    if not RE['viewport'].search(head): note(t, 'no_viewport', rel)
    # JSON-LD
    for blk in RE['ld'].findall(h):
        try: o = json.loads(blk)
        except Exception: note(t, 'ld_invalid_json', rel); continue
        ts = []; find_types(o, ts)
        for ty, obj in ts:
            if ty in ('JobPosting', 'FAQPage', 'BreadcrumbList', 'Organization', 'WebSite', 'ItemList', 'WebPage', 'CollectionPage', 'Article', 'NewsArticle', 'EducationalOccupationalProgram', 'Event'):
                stat[t]['ld:' + ty] += 1
            if ty == 'JobPosting':
                for k in ('title', 'description', 'datePosted', 'hiringOrganization', 'validThrough', 'employmentType'):
                    if not obj.get(k): note(t, 'JP_missing_' + k, rel)
                if not obj.get('jobLocation') and not obj.get('applicantLocationRequirements'):
                    note(t, 'JP_missing_jobLocation', rel)
                jl = obj.get('jobLocation')
                if isinstance(jl, dict):
                    a = jl.get('address') or {}
                    if isinstance(a, dict) and not a.get('addressCountry'): note(t, 'JP_loc_no_country', rel)
                vt = str(obj.get('validThrough') or '')
                if vt and vt[:10] < __import__('datetime').date.today().isoformat() and not noidx: note(t, 'JP_expired_indexed', rel)
                ho = obj.get('hiringOrganization')
                if isinstance(ho, dict) and not ho.get('name'): note(t, 'JP_org_no_name', rel)
                if len(str(obj.get('description', ''))) < 100: note(t, 'JP_desc_short', rel)
            if ty == 'FAQPage':
                me = obj.get('mainEntity') or []
                if not me: note(t, 'FAQ_empty', rel)
                for q in (me if isinstance(me, list) else [me]):
                    if not isinstance(q, dict) or not q.get('name') or not (q.get('acceptedAnswer') or {}).get('text'):
                        note(t, 'FAQ_bad_q', rel); break
            if ty == 'BreadcrumbList':
                for i, it in enumerate(obj.get('itemListElement') or []):
                    if not isinstance(it, dict) or it.get('position') != i + 1 or not it.get('name'):
                        note(t, 'BC_bad', rel); break
                    if i < len(obj['itemListElement']) - 1 and not it.get('item'):
                        note(t, 'BC_no_item', rel); break
    if sum(1 for blk in RE['ld'].findall(h) if '"FAQPage"' in blk) > 1: note(t, 'multi_FAQPage', rel)
    if sum(1 for blk in RE['ld'].findall(h) if '"BreadcrumbList"' in blk) > 1: note(t, 'multi_Breadcrumb', rel)
    # CWV
    imgs = RE['img'].findall(h)
    for im in imgs:
        if 'width=' not in im or 'height=' not in im: note(t, 'img_no_dims', rel, 2); break
    for im in imgs:
        if not re.search(r'\balt=', im): note(t, 'img_no_alt', rel, 2); break
    blk_css = [x for x in RE['headcss'].findall(head) if 'media="print"' not in x and "media='print'" not in x and 'onload' not in x]
    stat[t]['blocking_css_total'] += len(blk_css)
    blk_js = [x for x in RE['headjs'].findall(head) if 'defer' not in x and 'async' not in x and 'type="module"' not in x]
    stat[t]['blocking_js_total'] += len(blk_js)
    if blk_js and len(ex[(t, 'blocking_js')]) < 3: ex[(t, 'blocking_js')].append(rel + ' :: ' + blk_js[0][:120])
    stat[t]['bytes_total'] += len(h)
    # links
    for href in set(RE['href'].findall(h)):
        if href.startswith(SITE): href = href[len(SITE):] or '/'
        if not href.startswith('/') or href.startswith('//'): continue
        u = href.split('?')[0]
        if not u: continue
        inlinks[u] += 1
        if u in allurls or u.rstrip('/') + '/' in allurls: continue
        if os.path.exists(os.path.join(ROOT, u.lstrip('/'))): continue
        broken[u] += 1
        broken_ex.setdefault(u, rel)

for t in sorted(stat):
    s = stat[t]
    print('##', t, dict(sorted(s.items())))
print('\n## examples')
for (t, k), v in sorted(ex.items()):
    print(t, k, v[:3])
dup_t = {k: v for k, v in titles.items() if len(v) > 1}
dup_d = {k: v for k, v in descs.items() if len(v) > 1}
print('\n## dup titles groups', len(dup_t), 'pages', sum(len(v) for v in dup_t.values()))
for k, v in sorted(dup_t.items(), key=lambda x: -len(x[1]))[:8]: print(len(v), k[:80], v[:2])
print('## dup desc groups', len(dup_d), 'pages', sum(len(v) for v in dup_d.values()))
for k, v in sorted(dup_d.items(), key=lambda x: -len(x[1]))[:8]: print(len(v), k[:80], v[:2])
print('\n## broken internal targets', len(broken), 'refs', sum(broken.values()))
for u, n in broken.most_common(25): print(n, u, '<-', broken_ex[u])
# orphans: indexable pages with no inbound links
orph = collections.Counter(); orph_ex = collections.defaultdict(list)
for rel in pages:
    u = url_of(rel)
    if inlinks[u] == 0 and inlinks[u.rstrip('/')] == 0:
        t = ptype(rel); orph[t] += 1
        if len(orph_ex[t]) < 2: orph_ex[t].append(u)
print('\n## orphans (no inlink from any html)', dict(orph))
for t, v in orph_ex.items(): print(t, v)
os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
json.dump({'inlinks': dict(inlinks)}, open(os.path.join(ROOT, 'reports', 'seo_inlinks.json'), 'w'))
