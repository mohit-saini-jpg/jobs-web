# -*- coding: utf-8 -*-
"""offline_filter.py ke niyam ka test. Run: python scripts/test_offline_filter.py
Optional: --data -> Complete_Jobs_Full_Data.json par pehle/baad ginti."""
import os, sys, json
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import offline_filter as of

T = date(2026, 12, 22)
CASES = [
    ({'basic_details': {'job_title': 'X Recruitment 2026 - Apply Offline', 'application_mode': 'Offline'}}, 'offline'),
    ({'basic_details': {'job_title': 'X Recruitment 2026 - Apply Online', 'application_mode': 'Online'}}, 'online'),
    ({'basic_details': {'job_title': 'X Recruitment 2026 - Apply Offline for 5 Posts'}}, 'offline'),   # title se
    ({'basic_details': {'job_title': 'X Recruitment', 'application_mode': 'Online/Offline'}}, 'unknown'),
    ({'basic_details': {'job_title': 'X Offline Form 2026', 'application_mode': 'Online/Offline'}}, 'offline'),
    ({'title': 'UP Saharanpur ECCE Educator Online Form 2026'}, 'online'),
    ({'title': 'MDNL Various Post Offline Form 2026'}, 'offline'),
    ({'title': 'Walk-in Interview 2026 for Doctor'}, 'unknown'),                                      # walk-in akela offline nahi
    ({'title': 'ABC Recruitment', 'how_to_apply': ['Send the filled form by speed post to the office.']}, 'offline'),
    ({'title': 'ABC Recruitment', 'how_to_apply': ['Apply online at the official website.']}, 'online'),
    ({'title': 'ABC Recruitment', 'how_to_apply': ['Apply online or send by post.']}, 'unknown'),
    ({'title': 'ABC Recruitment'}, 'unknown'),
    ({'category': 'OFFLINE_FORM', 'title': 'Old shine item'}, 'offline'),
    ({'title': 'SR job', 'apply_mode': 'Offline'}, 'offline'),
]
ACTIVE = [
    ({'important_dates': {'last_date_to_apply': '31 December 2026'}}, True),
    ({'importantDates': {'lastDateApplyOnline': '21/12/2026'}}, False),
    ({'importantDates': {'lastDateApplyOnline': '22/12/2026'}}, True),     # aaj tak
    ({'important_dates': {'last_date_to_apply': 'Notify Soon'}}, False),   # bina date active nahi
    ({}, False),
]
bad = 0
for rec, exp in CASES:
    got = of.classify(rec)
    if got != exp:
        bad += 1; print('FAIL classify', rec, 'got', got, 'want', exp)
for rec, exp in ACTIVE:
    got = of.is_active(rec, T)
    if got != exp:
        bad += 1; print('FAIL active', rec, 'got', got, 'want', exp)
if '--data' in sys.argv:
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Complete_Jobs_Full_Data.json'), encoding='utf-8'))
    fja = (d.get('freejobalert_unified') or {}).get('deduped_jobs') or []
    sr = [j for j in (d.get('sarkari_data') or {}).get('jobs', []) if j.get('category') in ('SR_Latest_Jobs', 'LATEST_JOBS NEW', 'OFFLINE_FORM')]
    old = [j for j in fja if 'offline' in ((j.get('basic_details') or {}).get('job_title', '') + ' ' + (j.get('basic_details') or {}).get('application_mode', '')).lower()]
    new = [j for j in fja + sr if of.classify(j) == 'offline']
    print('pehle (FJA title/mode "offline", date check nahi):', len(old))
    print('baad (sab sources, classify=offline):', len(new), '| active:', sum(of.is_active(j) for j in new))
print('OK offline_filter' if not bad else f'{bad} FAIL')
sys.exit(1 if bad else 0)
