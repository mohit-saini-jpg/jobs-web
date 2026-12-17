"""sync_social_profiles.py -- data/social-profiles.json ki list static pages ke Organization `sameAs` me likhta hai.

Sirf woh `"sameAs": [...]` badalta hai jisme hamara Facebook Page/profile id hai (hamara Organization,
employer ka nahi). generate_all.py wahi JSON khud padhta hai (job/listing pages).
Run: python scripts/sync_social_profiles.py          (--check: sirf batao, kuch mat likho; exit 1 agar purana)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
MARKS = ('facebook.com/topsarkarijobs', '61597633293253', '61587033757932')  # hamara Facebook Page id (naya), purana personal profile id
FILES = ['index.html', 'footer.html', 'category.html', 'govt-services.html', 'helpdesk.html', 'redirect.html',
         'tools/about.html'] + [f'{d}/index.html' for d in (
             'about', 'apply-request', 'contact', 'correction-policy', 'data', 'disclaimer', 'editorial-policy',
             'fact-check-policy', 'govt-services', 'helpdesk', 'privacy', 'terms')]
BLOCK = re.compile(r'("sameAs"\s*:\s*)\[([^\]]*)\]')


def main():
    """social-profiles.json ki list static pages ke Organization sameAs me likho (--check: sirf batao)."""
    urls = json.load(open('data/social-profiles.json', encoding='utf-8'))['sameAs']
    stale = []
    for f in FILES:
        if not os.path.isfile(f):
            continue
        page = open(f, encoding='utf-8', newline='').read()

        def repl(m):
            """Ek sameAs block: hamara (Facebook id wala) ho to nayi list se badlo, file ka indent rakho."""
            if not any(k in m.group(2) for k in MARKS):
                return m.group(0)
            body = m.group(2)
            ind = re.search(r'\n([ \t]*)"', body)
            if ind:  # multi-line, keep the file's indentation
                pad = ind.group(1)
                close = re.search(r'\n([ \t]*)$', body)
                return m.group(1) + '[\n' + ',\n'.join(pad + json.dumps(u) for u in urls) + '\n' + (close.group(1) if close else '') + ']'
            return m.group(1) + '[' + ', '.join(json.dumps(u) for u in urls) + ']'
        new = BLOCK.sub(repl, page)
        if new != page:
            stale.append(f)
            if '--check' not in sys.argv:
                open(f, 'w', encoding='utf-8', newline='').write(new)
    print(f'[social] {len(urls)} profiles; {"stale" if "--check" in sys.argv else "updated"}: {len(stale)} {stale[:5]}')
    if '--check' in sys.argv and stale:
        sys.exit(1)


if __name__ == '__main__':
    main()
