# -*- coding: utf-8 -*-
"""New Edu Updates box, extra admission rows, admission last date. Run: python scripts/test_education_box.py"""
import datetime, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [ROOT, os.path.join(ROOT, 'scraper')]
from bs4 import BeautifulSoup
import education_filter as ef
import scraper_education as se

BOX = '''<table class="nutbl"><tr><td><ul><li><a href="https://x/b">Box B</a></li></ul>
<ul><li><a href="https://x/a">Box A</a></li></ul></td><td><ul><li><a href="https://x/c">Box C</a></li></ul></td></tr></table>'''
links = se.parse_new_updates(BeautifulSoup(BOX, 'html.parser'))
assert [t for t, _ in links] == ['Box B', 'Box A', 'Box C'], links          # source order
assert se.parse_new_updates(BeautifulSoup('<p/>', 'html.parser')) == []

known = {'https://x/a': {'name': 'Table A', '_scraped_from': 'https://x/a', 'detail': {}}}
fetch = lambda u: None if u.endswith('c') else {'title': 'Page ' + u[-1], '_official_url': ''}
items = se.build_new_updates(links, known, fetch)
assert [(i['name'], i['boxTitle']) for i in items] == [('Page b', 'Box B'), ('Table A', 'Box A')], items
assert 'boxTitle' not in known['https://x/a']                               # table record unchanged

today = datetime.date(2026, 12, 20)
assert se.keep_extra_admission_row('01/12/2026', 'XYZ University Admission 2027', today)
assert not se.keep_extra_admission_row('01/01/2026', 'XYZ University Admission 2027', today)
assert not se.keep_extra_admission_row('01/12/2026', 'XYZ University Result 2026', today)

def d(*rows):
    return {'sections': [{'content': [{'type': 'table', 'headers': ['Event', 'Date'], 'rows': list(rows)}]}]}
assert ef.last_apply_date(d(['Last Date to Apply', '31/12/2026'])) == datetime.date(2026, 12, 31)
assert ef.last_apply_date(d(['Application Last Date', '5 January 2027 (Tuesday)'],
                            ['Last Date With Late Fee', '20/01/2027'])) == datetime.date(2027, 1, 5)
assert ef.last_apply_date(d(['Registration Closes', 'January 7, 2027'])) == datetime.date(2027, 1, 7)
assert ef.last_apply_date(d(['Reporting Last Date', '31/12/2026'], ['Start Date', '01/12/2026'])) is None
assert ef.last_apply_date(d(['Last Date', 'To be announced'])) is None
assert ef.last_apply_date(None) is None
print('OK: education box / admission date tests pass')
