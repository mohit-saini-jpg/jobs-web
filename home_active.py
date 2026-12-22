#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
home_active.py -- home page + /section/last-date-reminder/ ke liye SIRF active items.

Kyun: job page ki value last date ke baad khatam. Home page Google ka sabse bada
crawl entry point hai, isliye wahan sirf wahi links jinki last date nikli nahi,
server-rendered <a href> (JS par depend nahi), aur ek href sirf ek baar.

Data: har jobs/<slug>/index.html se apni last date (seo_pages.closing_date, wahi
jo build_unindexed_feed use karta hai). Scrape wala Last_Date_Reminder data nahi.

generate_all.py se call hota hai (import nahi karta ye module generate_all ko).
"""
import html
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, 'scripts'))
import seo_pages as S  # noqa: E402

TODAY = S.TODAY
_CANON_RE = re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"')
_MONTHS = {m: i + 1 for i, m in enumerate(
    ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
_TXT_DATE = re.compile(r'(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*([A-Za-z]{3,9})\.?,?\s*(\d{4})')
_NUM_DATE = re.compile(r'(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})')


_TH_RE = re.compile(r'<th[^>]*>([^<]{2,40})</th>\s*<td[^>]*>([^<]{1,80})')
_ORG_KEYS = ('organization', 'organisation', 'recruitment board', 'department', 'conducted by', 'board name')


def fact(org='', posts='', label='', iso='', loc=''):
    """Chhoti fact line: 'Org · 120 posts · Last Date: 5 Jan 2027'."""
    org = str(org or '').strip()
    parts = [org if 0 < len(org) <= 45 and ',' not in org and '\ufffd' not in org else '']
    p = str(posts or '').strip()
    if p and p not in ('0', '-'):
        parts.append(p if re.search(r'[A-Za-z]', p) else p + (' post' if p == '1' else ' posts'))
    if loc and loc.lower() not in str(org).lower():
        parts.append(loc)
    if iso:
        parts.append('%s: %s' % (label, nice_date(iso)))
    return ' \u00b7 '.join(x for x in parts if x)


def info_fact(info, label='Last Date'):
    i = info or {}
    return fact(i.get('org', ''), i.get('posts', ''), label, i.get('last', ''), i.get('loc', ''))


def e(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- scan pages
def _read_page(root, slug):
    """(slug, info) ; info = None agar page nahi / noindex / kisi aur page ki copy."""
    try:
        with open(os.path.join(root, 'jobs', slug, 'index.html'), encoding='utf-8', errors='ignore') as f:
            page = f.read()
    except OSError:
        return slug, None
    h1 = S.H1_RE.search(page)
    if not h1 or 'content="noindex' in page:
        return slug, None
    canon = _CANON_RE.search(page)
    if canon and not canon.group(1).endswith('/jobs/%s/' % slug):
        return slug, None
    try:
        last = S.closing_date(page)
    except Exception:
        last = None
    th = dict((S.plain(k).lower(), S.plain(v)) for k, v in _TH_RE.findall(page))
    org = next((th[k] for k in _ORG_KEYS if th.get(k)), '')
    posts = S.stat(page, 'Total Post') or S.stat(page, 'Vacancies') or th.get('total vacancies', '')
    return slug, {'title': S.shorten(S.plain(h1.group(1)), 90), 'last': last or '',
                  'is_job': '"JobPosting"' in page, 'org': org if len(org) <= 45 and ',' not in org and '\ufffd' not in org else '',
                  'posts': posts if re.fullmatch(r'\d[\d,]{0,7}', posts) else '',
                  'loc': th.get('job location', '') if len(th.get('job location', '')) <= 32 and '\ufffd' not in th.get('job location', '') else ''}


def scan_pages(root, slugs=None):
    """{slug: info} -- sab jobs/*/index.html (ya diye gaye slugs) ek baar padhke."""
    if slugs is None:
        slugs = [d for d in os.listdir(os.path.join(root, 'jobs'))
                 if os.path.isfile(os.path.join(root, 'jobs', d, 'index.html'))]
    out = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        for slug, info in ex.map(lambda s: _read_page(root, s), slugs):
            if info:
                out[slug] = info
    return out


def load_first_seen(root):
    try:
        with open(os.path.join(root, 'data', 'job-first-seen.json'), encoding='utf-8') as f:
            return {k: str(v)[:10] for k, v in json.load(f).items()}
    except (OSError, ValueError):
        return {}


def open_jobs(info, first_seen):
    """Active job list (JobPosting + last date aaj ya baad ki), naya pehle."""
    rows = [dict(slug=s, **i) for s, i in info.items()
            if i['is_job'] and i['last'] and i['last'] >= TODAY]
    rows.sort(key=lambda r: (first_seen.get(r['slug'], ''), r['last']), reverse=True)
    return rows


# ---------------------------------------------------------------- date helper
def latest_date_in(text):
    """Text ki sabse badi date (ISO) ya None. '23-24 December 2026' -> 2026-12-24."""
    best = None
    s = str(text or '')
    cands = []
    for d, mon, y in _TXT_DATE.findall(s):
        m = _MONTHS.get(mon[:3].lower())
        if m:
            cands.append((int(y), m, int(d)))
    for d, m, y in _NUM_DATE.findall(s):
        cands.append((int(y), int(m), int(d)))
    for y, m, d in cands:
        try:
            iso = date(y, m, d).isoformat()
        except ValueError:
            continue
        if best is None or iso > best:
            best = iso
    return best


def days_ago(iso):
    try:
        return (date.fromisoformat(TODAY) - date.fromisoformat(iso)).days
    except (TypeError, ValueError):
        return None


def nice_date(iso):
    d = date.fromisoformat(iso)
    return '%d %s %d' % (d.day, d.strftime('%b'), d.year)


# ---------------------------------------------------------------- html bits
def _li(n, href, title, tag=''):
    return ('<li><a href="%s" class="sr-job-link"><span class="sr-num">%d</span>'
            '<span class="sr-job-title">%s</span></a>%s</li>'
            % (e(href), n, e(title), '<p class="sr-fact">%s</p>' % e(tag) if tag else ''))


def _tag(label, text):
    return '<span class="sr-job-date">%s<b>%s</b></span>' % (e(label + ': ' if label else ''), e(text)) if text else ''


class Used:
    """Ek page par ek href ek hi baar."""
    def __init__(self, seen=()):
        self.seen = set(seen)

    def take(self, href):
        if not href or href in self.seen:
            return False
        self.seen.add(href)
        return True


def card(label, url, color, rows, used, limit, wide=False, footer=True):
    """rows: [(slug_or_href, title, tag_html)]. Sirf wahi jo abhi tak page par nahi aaye."""
    lis, n = [], 0
    for href, title, tag in rows:
        if n >= limit:
            break
        if not used.take(href):
            continue
        n += 1
        lis.append(_li(n, href, title, tag))
    if not lis:
        return '', 0
    style = ' style="grid-column:1/-1"' if wide else ''
    foot = ''
    if footer:
        used.seen.add(url)
        foot = '<div class="sr-card-footer"><a href="%s" class="sr-sub-link">View All %s &rarr;</a></div>' % (e(url), e(label))
    return ('<div class="sr-card"%s><div class="sr-card-head" style="background:%s"><div class="left">'
            '<span class="sr-section-title">%s</span></div></div><ul class="sr-job-list">%s</ul>%s</div>'
            % (style, color, e(label), ''.join(lis), foot)), n


_PALETTE = ['#1a56db', '#9b1c1c', '#14532d', '#6d28d9', '#0f766e', '#b45309', '#be123c', '#1e3a5f', '#7c2d12', '#0369a1', '#4d7c0f', '#a21caf']
_LBL_SPLIT = re.compile(r'\s+[-\u2013\u2014:|]\s+|\s+\ufffd\s+')


def short_label(title, kind='job', limit=52):
    """Apna page title chhota: 'UP Police SI Recruitment 2027 - Apply Online for 4543 Posts' -> 'UP Police SI Recruitment 2027 Apply Online'."""
    t = re.sub(r'\s+', ' ', str(title)).strip()
    parts = _LBL_SPLIT.split(t, maxsplit=1)
    base = parts[0].strip()
    low = (parts[1] if len(parts) > 1 else '').lower()
    if kind == 'job':
        if 'online' in low and 'online' not in base.lower():
            base += ' Apply Online'
        elif 'offline' in low and 'offline' not in base.lower():
            base += ' Apply Offline'
        elif 'walk' in low and 'walk' not in base.lower():
            base += ' Walk-in'
    return S.shorten(base, limit)


def tiles_html(items):
    """items: [(href, title, sub, kind)]. Plain-CSS rang-birange tiles, 4 col desktop / 2 col mobile, bina JS."""
    if not items:
        return ''
    css = ('<style>.ft-wrap{grid-column:1/-1;margin:0 0 6px}.ft-h{font-size:.95rem;font-weight:800;color:#0d2257;margin:0 0 8px}'
           '.ft-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}'
           '.ft-tile{display:flex;flex-direction:column;justify-content:center;min-height:84px;padding:10px 12px;border-radius:12px;'
           'color:#fff;text-decoration:none;box-shadow:0 1px 3px rgba(0,0,0,.15)}.ft-tile:hover{filter:brightness(1.1)}'
           '.ft-t{font-weight:800;font-size:.86rem;line-height:1.25}.ft-s{font-size:.7rem;margin-top:4px;opacity:.95}'
           '@media (max-width:640px){.ft-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.ft-t{font-size:.8rem}}</style>')
    t = []
    for i, (href, title, sub, kind) in enumerate(items):
        t.append('<a class="ft-tile" href="%s" style="background:%s"><span class="ft-t">%s</span>%s</a>'
                 % (e(href), _PALETTE[i % len(_PALETTE)], e(short_label(title, kind)), '<span class="ft-s">%s</span>' % e(sub) if sub else ''))
    return css + '<div class="ft-wrap"><h2 class="ft-h">Hot Right Now</h2><div class="ft-grid">%s</div></div>' % ''.join(t)


_A_RE = re.compile(r'<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', re.S)


def dedupe_links(fragment, used):
    """Text ke andar ke links (FAQ, SEO text): jo href page par pehle aa chuka use plain text bana do."""
    def sub(m):
        return m.group(0) if used.take(m.group(1)) else m.group(2)
    return _A_RE.sub(sub, fragment)


def hub_cards(groups, used):
    """groups: [(heading, icon, [(label, url, sub, icon, color)])]. tools-box jaisa style."""
    out = []
    for heading, icon, tiles in groups:
        t = []
        for label, url, sub, ic, color in tiles:
            if not used.take(url):
                continue
            t.append('<a href="%s" class="tool-btn"><i class="fa-solid %s" style="color:%s;"></i><span>%s</span>'
                     '<small style="font-size:.6rem;color:var(--muted);">%s</small></a>' % (e(url), ic, color, e(label), e(sub)))
        if t:
            out.append('<div class="sec-card"><div class="sec-head teal"><div class="left"><i class="fa-solid %s"></i> %s</div></div>'
                       '<div class="tools-grid">%s</div></div>' % (icon, e(heading), ''.join(t)))
    return ''.join(out)


def kal_last_date_card(open_rows, used, url='/section/last-date-reminder/', limit=10):
    """'Kal last date': kal ki last date wale top 10; kam hon to agli nazdeek dates, date label ke saath."""
    tomorrow = (date.fromisoformat(TODAY) + timedelta(days=1)).isoformat()
    pool = sorted((r for r in open_rows if r['last'] >= tomorrow), key=lambda r: (r['last'], r['title']))
    lis, n = [], 0
    for r in pool:
        href = '/jobs/%s/' % r['slug']
        if n >= limit:
            break
        if not used.take(href):
            continue
        n += 1
        label = 'Kal' if r['last'] == tomorrow else nice_date(r['last'])
        _f = fact(r.get('org', ''), r.get('posts', ''), loc=r.get('loc', ''))
        lis.append(_li(n, href, r['title'], (_f + ' \u00b7 ' if _f else '') + 'Last Date: ' + label))
    if not lis:
        return ''
    used.seen.add(url)
    return ('<div class="sr-card"><div class="sr-card-head" style="background:#e11d48"><div class="left">'
            '<span class="sr-section-title">Kal Last Date</span></div></div><ul class="sr-job-list">%s</ul>'
            '<div class="sr-card-footer"><a href="%s" class="sr-sub-link">All Last Date Reminders &rarr;</a></div></div>'
            % (''.join(lis), e(url)))


# ---------------------------------------------------------------- last-date page
def last_date_page_html(open_rows):
    """/section/last-date-reminder/ ka body: active jobs last date ke hisaab se (aaj se aage), date filter ke saath."""
    groups = {}
    for r in open_rows:
        groups.setdefault(r['last'], []).append(r)
    today = date.fromisoformat(TODAY)
    parts = []
    for iso in sorted(groups):
        d = date.fromisoformat(iso)
        diff = (d - today).days
        tag = {0: ' &middot; Aaj', 1: ' &middot; Kal'}.get(diff, ' &middot; %d din baaki' % diff)
        rows = sorted(groups[iso], key=lambda r: r['title'])
        lis = ''.join('<li><a href="/jobs/%s/">%s</a></li>' % (e(r['slug']), e(r['title'])) for r in rows)
        parts.append('<section class="ld-day" data-date="%s"><h2>%s, %s%s <span>(%d jobs)</span></h2><ul>%s</ul></section>'
                     % (iso, d.strftime('%a'), nice_date(iso), tag, len(rows), lis))
    first, last = (min(groups), max(groups)) if groups else (TODAY, TODAY)
    css = ('<style>.ld-wrap{margin:0 10px 18px}.ld-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;'
           'background:#f8fafc;border:1px solid #e5e7eb;border-radius:12px;padding:10px 12px;margin:0 0 14px}'
           '.ld-bar label{font-size:.78rem;font-weight:700;color:#0d2257}.ld-bar input{padding:6px 8px;border:1px solid #cbd5e1;'
           'border-radius:8px;font-size:.85rem}.ld-bar button{padding:6px 12px;border:0;border-radius:8px;background:#0d2257;'
           'color:#fff;font-weight:700;font-size:.8rem;cursor:pointer}.ld-bar button.alt{background:#64748b}'
           '.ld-day{border:1px solid #e5e7eb;border-radius:12px;margin:0 0 10px;background:#fff;content-visibility:auto;'
           'contain-intrinsic-size:0 220px}.ld-day h2{font-size:.95rem;margin:0;padding:9px 12px;background:#fff1f2;color:#9f1239;'
           'border-radius:12px 12px 0 0}.ld-day h2 span{font-weight:500;color:#64748b;font-size:.78rem}'
           '.ld-day ul{list-style:none;margin:0;padding:6px 12px 8px}.ld-day li{padding:5px 0;border-bottom:1px dashed #e5e7eb;'
           'font-size:.86rem;line-height:1.35}.ld-day li:last-child{border:0}.ld-day a{color:#1a56db;text-decoration:none}'
           '.ld-day a:hover{text-decoration:underline}</style>')
    bar = ('<div class="ld-bar"><label for="ldFrom">Se</label><input type="date" id="ldFrom" min="%s" max="%s" value="%s">'
           '<label for="ldTo">Tak</label><input type="date" id="ldTo" min="%s" max="%s">'
           '<button type="button" id="ldKal">Kal</button><button type="button" id="ldWeek">7 din</button>'
           '<button type="button" class="alt" id="ldAll">Sab</button><span id="ldCount" style="font-size:.78rem;color:#64748b"></span></div>'
           % (first, last, first, first, last))
    js = ('<script>(function(){var d=document.querySelectorAll(".ld-day"),f=document.getElementById("ldFrom"),'
          't=document.getElementById("ldTo"),c=document.getElementById("ldCount");'
          'function iso(n){var x=new Date();x.setDate(x.getDate()+n);return x.getFullYear()+"-"+("0"+(x.getMonth()+1)).slice(-2)+"-"+("0"+x.getDate()).slice(-2)}'
          'function run(){var a=f.value||"",b=t.value||"9999",n=0;for(var i=0;i<d.length;i++){var v=d[i].getAttribute("data-date"),'
          'ok=v>=a&&v<=b;d[i].style.display=ok?"":"none";if(ok)n+=d[i].querySelectorAll("li").length}c.textContent=n+" jobs"}'
          'function set(a,b){f.value=a;t.value=b;run()}'
          'f.onchange=t.onchange=run;document.getElementById("ldAll").onclick=function(){set("","")};'
          'document.getElementById("ldKal").onclick=function(){set(iso(1),iso(1))};'
          'document.getElementById("ldWeek").onclick=function(){set(iso(0),iso(7))};set("","")})();</script>')
    intro = ('<p style="margin:0 10px 12px;color:#475569;font-size:.88rem">Sirf wahi sarkari jobs jinki last date aaj ya aage ki hai, '
             'last date ke hisaab se. Total <b>%d</b> active jobs, <b>%d</b> alag last dates.</p>' % (len(open_rows), len(groups)))
    return css + intro + '<div class="ld-wrap">' + bar + ''.join(parts) + '</div>' + js
