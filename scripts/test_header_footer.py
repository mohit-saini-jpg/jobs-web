#!/usr/bin/env python3
"""Header/footer/mobile menu must be the same on every kind of page.

Loads real pages in a local server (external requests blocked), compares the rendered
markup, counts the "Browse More" blocks and checks the header/footer internal links.

  python scripts/test_header_footer.py [--shots out.png]
"""
import functools
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def first_job():
    out = subprocess.run(['git', 'ls-files', 'jobs/*/index.html'], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split('\n')
    return '/' + out[0].replace('index.html', '')


PARTS = {'header': 'header.site-header', 'menu': '#mobileMenu',
         'footer': 'footer.site-footer', 'bottom': 'nav.mobile-bottom-bar'}


def markup_hash(page, selector):
    """Hash of tags, classes, links and text; runtime state is ignored."""
    sig = page.eval_on_selector_all(selector, """els => els.map(function walk(n) {
        if (n.id === 'google_translate_element') return 'translate';
        if (n.id === 'menuJobResults') return '';  // search box added by the homepage script
        var c = (n.getAttribute('class') || '').split(/\\s+/)
                  .filter(x => x && !/^(active|open)$/.test(x)).join('.');
        var own = [...n.childNodes].filter(x => x.nodeType === 3)
                  .map(x => x.textContent.replace(/\\s+/g, ' ').trim()).join('');
        return n.tagName + '.' + c + '|' + (n.getAttribute('href') || '') + '|' + own +
               '(' + [...n.children].filter(x => x.id !== 'menuJobResults').map(walk).join(',') + ')';
    })""")
    return '%d:%s' % (len(sig), hashlib.sha1(''.join(sig).encode()).hexdigest()[:8])


def link_ok(href, redirects):
    path = href.split('#')[0].split('?')[0]
    target = os.path.join(ROOT, path.lstrip('/'))
    if path.endswith('/'):
        target = os.path.join(target, 'index.html')
    return os.path.isfile(target) or path in redirects


def main():
    shots = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
    pages = {'home': '/', 'section': '/section/latest-jobs/', 'jobs': first_job(),
             'blog': '/blog/', 'tool': '/tools/image/passport-photo.html'}
    with open(os.path.join(ROOT, 'vercel.json'), encoding='utf-8') as f:
        redirects = {r['source'] for r in json.load(f).get('redirects', [])}

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % server.server_address[1]

    rows, links, images = {}, set(), []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in ((375, 812), (1280, 800)):
            context = browser.new_context(viewport={'width': width, 'height': height})
            context.route('**/*', lambda route: route.continue_()
                          if route.request.url.startswith(base) else route.abort())
            for name, url in pages.items():
                page = context.new_page()
                page.goto(base + url, wait_until='load')
                page.wait_for_selector('footer.site-footer', state='attached')
                page.wait_for_selector('#mobileMenu', state='attached')
                page.wait_for_timeout(600)
                if width == 375:
                    rows[name] = {k: markup_hash(page, s) for k, s in PARTS.items()}
                    html = page.content()
                    rows[name]['browse'] = len(re.findall(r'class="rel-section rel-collapsible', html))
                    rows[name]['follow'] = len(re.findall(r'class="rel-card-head c-social"', html))
                    links.update(page.eval_on_selector_all(
                        ','.join('%s a[href^="/"]' % s for s in PARTS.values()),
                        'els => els.map(a => a.getAttribute("href"))'))
                if shots and name in ('home', 'jobs'):
                    top = page.screenshot()
                    page.eval_on_selector('footer.site-footer .footer-bottom',
                                       'e => e.scrollIntoView({block: "end", behavior: "instant"})')
                    page.wait_for_timeout(500)
                    images.append(('%s %dpx' % (name, width), top, page.screenshot()))
                page.close()
            context.close()
        browser.close()
    server.shutdown()

    cols = list(PARTS) + ['browse', 'follow']
    print('page     ' + ''.join('%-12s' % c for c in cols))
    for name, row in rows.items():
        print('%-9s' % name + ''.join('%-12s' % row[c] for c in cols))
    broken = sorted(h for h in links if not link_ok(h, redirects))
    differ = [k for k in PARTS if len({r[k] for r in rows.values()}) != 1]
    missing = [k for k in PARTS if any(not r[k].startswith('1:') for r in rows.values())]
    doubled = [n for n, r in rows.items() if r['browse'] > 1 or r['follow'] > 1]
    print('internal links: %d, broken: %s' % (len(links), broken or 'none'))
    print('differ: %s | not exactly one: %s | duplicate blocks: %s'
          % (differ or 'none', missing or 'none', doubled or 'none'))

    if shots:
        contact_sheet(images, shots)
    return 1 if broken or differ or missing or doubled else 0


def contact_sheet(images, out):
    import io
    from PIL import Image, ImageDraw
    cells = []
    for label, top, bottom in images:
        for part, png in (('top', top), ('footer', bottom)):
            img = Image.open(io.BytesIO(png)).convert('RGB')
            img.thumbnail((640, 700))
            cell = Image.new('RGB', (img.width, img.height + 22), 'white')
            ImageDraw.Draw(cell).text((4, 5), '%s %s' % (label, part), fill='black')
            cell.paste(img, (0, 22))
            cells.append(cell)
    # first four cells are mobile, last four desktop
    lines = [cells[:4], cells[4:]]
    width = max(sum(c.width + 10 for c in line) for line in lines)
    sheet = Image.new('RGB', (width, sum(max(c.height for c in line) + 10 for line in lines)), '#888')
    y = 0
    for line in lines:
        x = 0
        for c in line:
            sheet.paste(c, (x, y))
            x += c.width + 10
        y += max(c.height for c in line) + 10
    sheet.save(out)


if __name__ == '__main__':
    sys.exit(main())
