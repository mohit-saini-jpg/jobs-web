# -*- coding: utf-8 -*-
"""Offline Form filter (2026-12-22).

Offline Form section (homepage card + /section/offline-form/) kisi dedicated scraped list se nahi,
SAARI jobs se banta hai (upcoming_filter jaisa). Job ka apna record kahe tabhi offline:

  1. apply_mode / application_mode field: sirf "offline" -> offline, sirf "online" -> online
  2. title: "apply offline" / "offline form" / "offline application" / "by post" ... -> offline
  3. how-to-apply text: speed/registered post, "apply offline" (aur "apply online" na ho) -> offline
  4. warna 'unknown' (pool me nahi). Walk-in akela offline nahi maana jata (site ka purana rule).

classify(job) -> 'offline' | 'online' | 'unknown'
is_active(job, today) -> last date aaj ya aage (bina date = active nahi maana)
Ye module generate_all.py ko import nahi karta. Test: python scripts/test_offline_filter.py
"""
import re
from datetime import date

import upcoming_filter as uf

_TITLE_OFF = re.compile(r'apply offline|offline form|offline application|offline mode|by (?:speed |registered )?post|\boffline\b', re.I)
_TITLE_ON = re.compile(r'apply online|online form|online application', re.I)
_HOW_OFF = re.compile(r'speed post|registered post|by post|apply offline|offline (?:mode|application|form)|'
                      r'send (?:the )?(?:duly )?filled|hard copy|reach (?:the )?(?:office|address)', re.I)
_HOW_ON = re.compile(r'apply online|online (?:mode|application|form|registration)', re.I)


def _mode(job):
    bd = job.get('basic_details') if isinstance(job.get('basic_details'), dict) else {}
    for v in (bd.get('application_mode'), job.get('apply_mode'), job.get('application_mode'),
              job.get('applyMode'), (job.get('meta') or {}).get('applyMode') if isinstance(job.get('meta'), dict) else ''):
        if isinstance(v, str) and v.strip():
            return v.strip().lower()
    return ''


def _title(job):
    bd = job.get('basic_details') if isinstance(job.get('basic_details'), dict) else {}
    return str(bd.get('job_title') or job.get('title') or job.get('name') or '')


def _howto(job):
    parts = []
    for k in ('how_to_apply', 'howToApply'):
        v = job.get(k)
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, list):
            parts.extend(x if isinstance(x, str) else ' '.join(str(y) for y in (x.values() if isinstance(x, dict) else [x])) for x in v)
    return ' '.join(parts)[:4000]


def classify(job):
    if not isinstance(job, dict):
        return 'unknown'
    if job.get('category') == 'OFFLINE_FORM':
        return 'offline'
    mode = _mode(job)
    m_off, m_on = 'offline' in mode, 'online' in mode
    if m_off and not m_on:
        return 'offline'
    if m_on and not m_off:
        return 'online'
    title = _title(job)
    t_off, t_on = bool(_TITLE_OFF.search(title)), bool(_TITLE_ON.search(title))
    if t_off and not t_on:
        return 'offline'
    if t_on and not t_off:
        return 'online'
    how = _howto(job)
    h_off, h_on = bool(_HOW_OFF.search(how)), bool(_HOW_ON.search(how))
    if h_off and not h_on:
        return 'offline'
    if h_on and not h_off:
        return 'online'
    return 'unknown'


def last_date(job):
    """Sabse aakhri asli last date (date), warna None."""
    ds = uf.all_dates(uf.last_value(job))
    return max(ds) if ds else None


def is_active(job, today=None):
    d = last_date(job)
    return bool(d and d >= (today or date.today()))


def sort_key(job):
    """Jaldi band hone wali pehle."""
    d = last_date(job)
    return d.toordinal() if d else 10 ** 7
