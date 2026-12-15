"""Detail page ke 10 sample types (job, admit, result, answer key, admission, offline,
upcoming, scheme, FJA job, education) bina poora generator chalaye render karo.

    python scripts/render_detail_samples.py <out_dir> [pick.json] [gen_file]

- generate_all.py IMPORT nahi hota (wo poori site bana deta hai): sirf "Loading JSON data"
  se pehle ka code + uske baad ke `def` chalte hain. Kuch bhi repo me nahi likhta.
- SARK pages ke liye asli SARK loop body (generate_all.py se) chalti hai.
- pick.json: {"offline": 4} = us type ka 5th record. gen_file: purana version compare ke liye
  (`git show HEAD:generate_all.py > old.py`).
- Dekhne ke liye: out_dir ko /_p/<type>/ par serve karo, baaki assets repo root se.
"""
import ast, sys, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
GEN = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'generate_all.py')
os.chdir(ROOT); sys.path.insert(0, ROOT)
src = open(GEN, encoding='utf-8').read()
L = src.split('\n')
i0 = next(i for i, l in enumerate(L) if l.startswith('print("Loading JSON data'))
cut = len('\n'.join(L[:i0]))
ns = {'__name__': 'tsj_harness', '__file__': os.path.join(ROOT, 'generate_all.py')}
exec(compile(src[:cut], 'generate_all.py', 'exec'), ns)
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.lineno > i0:
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'generate_all.py', 'exec'), ns)
ns['_related_jobs_html'] = lambda *a, **k: ''
ns['_find_fja_canonical'] = lambda *a, **k: None
ns['_mark_job'] = lambda *a, **k: None
ns.setdefault('_CS_BY_KEY', {})
# SARK loop body: from "il = _prepare_il(job)" to the canon line (real code, not a copy)
a = src.index('    il = _prepare_il(job)\n    for field, key in [')
b = src.index('    canon = f"{BASE_URL}/jobs/{slug}/"\n    # M4 FIX', a)
SARK_BODY = compile('for _once in [0]:\n' + src[a:b], 'sark_body', 'exec')
BC = {'SR_Result': 'Results', 'SR_Admit_Card': 'Admit Card', 'SR_Answer_Key': 'Answer Key',
      'ADMISSIONS': 'Admissions', 'UPCOMING_JOBS': 'Upcoming Jobs', 'OFFLINE_FORM': 'Offline Form'}

def sark(job):
    job = ns['_normalize_sarkari_job'](job)
    slug = ns['get_canonical_slug'](job)
    ns.update(job=job, slug=slug, title=ns['safe'](job.get('title', '')))
    exec(SARK_BODY, ns)
    bc = [(BC.get(job.get('category'), 'Latest Jobs'), ns['BASE_URL'] + '/section/x/')]
    return ns['full'], slug, bc, 'Govt Job'

CJ = json.load(open('Complete_Jobs_Full_Data.json', encoding='utf-8'))
S = CJ['sarkari_data']['jobs']
pick = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and sys.argv[2] != '-' else {}
def first(cat, pred=lambda j: True, n=0):
    c = [j for j in S if j.get('category') == cat and pred(j)]
    return c[min(n, len(c) - 1)]
samples = {}
for name, cat in [('job', 'LATEST_JOBS NEW'), ('admit', 'SR_Admit_Card'), ('result', 'SR_Result'),
                  ('answer_key', 'SR_Answer_Key'), ('admission', 'ADMISSIONS'), ('offline', 'OFFLINE_FORM'),
                  ('upcoming', 'UPCOMING_JOBS')]:
    samples[name] = sark(first(cat, lambda j: 'yojana' not in j.get('title', '').lower(), pick.get(name, 0)))
samples['scheme'] = sark(first('LATEST_JOBS NEW', lambda j: 'yojana' in j.get('title', '').lower()))
# FJA state job
fja = CJ['freejobalert_unified']['deduped_jobs']
fja = fja if isinstance(fja, list) else list(fja.values())
fj = dict(next(j for j in fja if (j.get('important_dates') or {}) and (j.get('basic_details') or {}).get('job_title')))
fj['category'] = 'Graduate'
samples['fja_job'] = (fj, ns['get_canonical_slug'](fj), [('Study Wise', '/category/study/'), ('Graduate', '/x/')], 'Graduate')
# Education item (same dict shape as the /education/ loop)
for sec in CJ['education_jobs']['sections']:
    its = [it for it in sec.get('items', []) if (it.get('detail') or {}).get('important_links')]
    if its:
        it = its[0]; sec_title = sec['title']; name = it.get('name') or it.get('examName'); d = it.get('detail') or {}
        fd = {'basic_details': {'job_title': d.get('title') or name, 'organization_name': sec_title, 'job_location': sec_title,
              'short_information': d.get('short_info', ''), 'last_updated': ns['safe'](it.get('postDate') or it.get('date', ''))},
              'important_dates': {'notification_date': ns['safe'](it.get('date') or it.get('postDate', ''))},
              'important_links': d.get('important_links') or {}, 'sections': d.get('sections') or [], 'faq': [],
              'source_url': ns['safe'](it.get('url', '')), 'category': sec_title}
        samples['education'] = (fd, ns['registered_slug'](name)[:80], [('Education', '/education/'), (sec_title, '/education/x/')], sec_title)
        break
os.makedirs(OUT, exist_ok=True)
for k, (job, slug, bc, lbl) in samples.items():
    h = ns['build_detail_page'](job, slug, ns['BASE_URL'] + f'/jobs/{slug}/', bc, lbl)
    os.makedirs(f'{OUT}/{k}', exist_ok=True)
    open(f'{OUT}/{k}/index.html', 'w', encoding='utf-8').write(h)
    print(k, slug, len(h))
