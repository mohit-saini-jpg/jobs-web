#!/usr/bin/env python3
"""
scripts/test_home_active.py -- home page + /section/last-date-reminder/ guard.
Chalao (generate_all.py ke baad): python scripts/test_home_active.py
Check: home main me ek href sirf ek baar; Latest/Offline/Kal cards me har job active (last date nikli nahi);
last-date page ki dates aaj se aage aur badhte kram me; date parser.
"""
import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import home_active as H  # noqa: E402

fails = []


def check(ok, msg):
    print(('  ok   ' if ok else '  FAIL ') + msg)
    if not ok:
        fails.append(msg)


check(H.latest_date_in('23-24 December 2026') == '2026-12-24', 'date range -> last day')
check(H.latest_date_in('Before Exam') is None, 'no date -> None')
check(H.latest_date_in('05/01/2027') == '2027-01-05', 'dd/mm/yyyy')

home = open('index.html', encoding='utf-8').read()
main = home[home.index('<main'):home.index('</main>')]
hrefs = re.findall(r'<a\s[^>]*?href="([^"]*)"', main)
dups = [h for h, n in collections.Counter(hrefs).items() if n > 1 and not h.startswith("'+")]
check(not dups, 'no duplicate href in home main (%d links)%s' % (len(hrefs), (': ' + ', '.join(dups[:5])) if dups else ''))

for label in ('Latest Jobs', 'Offline Form', 'Kal Last Date'):
    m = re.search(r'<span class="sr-section-title">%s</span>.*?</ul>' % re.escape(label), home, re.S)
    if not m:
        print('  skip %s (card empty today)' % label)
        continue
    slugs = re.findall(r'href="/jobs/([^/"]+)/"', m.group(0))
    bad = []
    for s in slugs:
        _, info = H._read_page(ROOT, s)
        if not info or (info['last'] and info['last'] < H.TODAY):
            bad.append(s)
    check(slugs and not bad, '%s: %d jobs, all active%s' % (label, len(slugs), (' BAD ' + ', '.join(bad[:3])) if bad else ''))

for label in ('Latest Jobs', 'Result', 'Admit Card', 'Answer Key', 'Admission', 'Upcoming Jobs', 'Offline Form'):
    m = re.search(r'<span class="sr-section-title">%s</span>.*?</ul>' % re.escape(label), home, re.S)
    if m:
        rows, facts = m.group(0).count('<li>'), m.group(0).count('class="sr-fact"')
        check(rows and facts >= rows * 0.8, '%s: %d rows, %d with fact line' % (label, rows, facts))

nt = home.count('class="ft-tile"')
check(8 <= nt <= 12, 'featured tiles: %d (8-12)' % nt)
check('Fresh &amp; New' not in home and 'Fresh & New : Just Added' not in home, 'Fresh & New list removed')

ld = open('section/last-date-reminder/index.html', encoding='utf-8').read()
dates = re.findall(r'class="ld-day" data-date="(\d{4}-\d\d-\d\d)"', ld)
check(bool(dates) and dates == sorted(dates) and dates[0] >= H.TODAY, 'last-date page: %d dates, ascending, from today' % len(dates))
check('id="ldFrom"' in ld, 'last-date page has date filter')

print('FAIL: %d' % len(fails) if fails else 'ALL OK')
sys.exit(1 if fails else 0)
