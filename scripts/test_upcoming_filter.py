# -*- coding: utf-8 -*-
"""upcoming_filter.py ke niyam ka test. Run: python scripts/test_upcoming_filter.py
Optional: --data  -> Complete_Jobs_Full_Data.json par ginti dikhata hai."""
import os, sys, json
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import upcoming_filter as uf

T = date(2026, 12, 18)
CASES = [
    # (record, expected)
    ({'application_start': '2026-12-24', 'last_date': ''}, 'upcoming'),
    ({'application_start': '2026-12-18', 'last_date': '2027-01-11'}, 'open'),      # aaj shuru = open
    ({'application_start': '2026-11-28', 'last_date': 'Coming Soon'}, 'open'),
    ({'application_start': 'Coming Soon', 'last_date': 'Coming Soon'}, 'upcoming'),
    ({'application_start': 'Coming Soon', 'last_date': ''}, 'upcoming'),
    ({'application_start': '2026-12-24', 'last_date': '2026-12-10'}, 'expired'),
    ({'importantDates': {'applicationBegin': '20/12/2026', 'lastDateApplyOnline': '17/01/2027',
                         'lastDatePayFee': '01/12/2026'}}, 'upcoming'),             # fee date se expired nahi
    ({'importantDates': {'applicationBegin': '01/12/2026', 'lastDateApplyOnline': '17/01/2027'}}, 'open'),
    ({'important_dates': {'application_start_date': '5 January 2027', 'last_date_to_apply': '4 February 2027'}}, 'upcoming'),
    ({'important_dates': {'online application starts': '04.01.2027'}}, 'upcoming'),
    ({'important_dates': {'Form Correction Start': '25.12.2026', 'last_date_to_apply': '20.12.2026'}}, ''),
    ({'important_dates': {'last_date_to_apply': '20.12.2026'}}, ''),               # sirf last date: pata nahi
    ({'important_dates': {'application_start_date': 'To Be Announced'}}, 'upcoming'),
    ({'important_dates': {'exam_date': 'To Be Announced'}}, ''),                   # exam TBA upcoming nahi
    ({'title': 'XYZ Recruitment 2027 Notification Coming Soon'}, 'upcoming'),
    ({'title': 'XYZ Recruitment Coming Soon', 'last_date': '2026-12-01'}, 'expired'),
    ({'important_dates': {'application_start_date': '21 Dec 2026 to 20 Jan 2027'}}, 'upcoming'),
    ({'important_dates': {'last_date_to_apply': '01/12/2026 to 10/12/2026'}}, 'expired'),
]

bad = 0
for rec, exp in CASES:
    got = uf.classify(rec, T)
    if got != exp:
        bad += 1
        print(f'FAIL  expected={exp!r} got={got!r}  {rec}')
print(f'{len(CASES) - bad}/{len(CASES)} pass')

# Duplicate grouping: same job alag titles me.
_G = [('RRC ER 3304 Apprentice Vacancy Online Form', 3304),
      ('RRC Eastern Railway Apprentices Recruitment 2026-27 - Apply Online for 3304 Posts', 3304),
      ('Railway Recruitment Cell, Eastern Railway Apprentice Recruitment 2026', 3304),
      ('NMDC 208 Junior Engineer Online Form 2026', 208),
      ('NMDC 200 Maintenance Assistant Online Form', 200),
      ('HPRCA Clerk Recruitment 2026 - Apply Online for 17 Posts', 17),
      ('HPRCA Sports Coach Recruitment 2026 - Apply Online', 5),
      ('Kota IIIT 30 Non Teaching Posts Online Form', 30),
      ('Kota IIIT Teaching Vacancy Online Form 2026', 25)]
_g = uf.group_same_jobs(_G)
_gb = 0
for a, b, exp in ((0, 1, True), (0, 2, True), (3, 4, False), (5, 6, False), (7, 8, False)):
    if (_g[a] == _g[b]) != exp:
        _gb += 1; print(f'FAIL group {_G[a][0]!r} vs {_G[b][0]!r} expected same={exp}')
print(f'group: {5 - _gb}/5 pass')
bad += _gb

if '--data' in sys.argv:
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    cj = json.load(open(os.path.join(root, 'Complete_Jobs_Full_Data.json'), encoding='utf-8'))
    from collections import Counter
    for name, jobs in (('sarkari_data', (cj.get('sarkari_data') or {}).get('jobs') or []),
                       ('freejobalert_unified', (cj.get('freejobalert_unified') or {}).get('deduped_jobs') or [])):
        c = Counter(uf.classify(j) for j in jobs)
        print(name, dict(c))
sys.exit(1 if bad else 0)
