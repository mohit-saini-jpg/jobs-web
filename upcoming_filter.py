# -*- coding: utf-8 -*-
"""Upcoming job filter (2026-12-18).

Upcoming section (homepage card + /section/upcoming-jobs/) ab kisi ek scraped
category se nahi, SAARI jobs se banta hai. Ek job "upcoming" tabhi hai jab
record ki apni date/text ye kahe (andaza nahi):

  1. Apply start date asli date hai aur aaj ke BAAD hai, ya
  2. Apply start field me date nahi, "Coming Soon" / "To Be Announced" jaisa
     text hai (notification aane wali), ya
  3. Start field hi nahi, aur last date field / title "Coming Soon" kehta hai.

Jis job ki koi last date nikal chuki hai wo kabhi upcoming nahi. Jis job ki
apply start date aa gayi (aaj ya pehle) wo 'open' hai: upcoming se bahar.

classify(job, today) -> 'upcoming' | 'open' | 'expired' | ''
Ye module generate_all.py ko import nahi karta. Test: python scripts/test_upcoming_filter.py
"""
import re
from datetime import date

_MONTHS = {m: i for i, m in enumerate(
    ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}

_NUM_RX = re.compile(r'\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b|\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b')
_DMY_TXT = re.compile(r'\b(\d{1,2})(?:st|nd|rd|th)?[\s\-.,]*([A-Za-z]{3,9})\.?[\s\-.,]*(\d{4})\b')
_MDY_TXT = re.compile(r'\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b')

SOON_RX = re.compile(
    r'coming soon|available soon|update soon|notif\w* soon|out soon|releas\w* soon|start\w* soon'
    r'|to be (?:announced|notified|declared|released|updated)|will be (?:announced|notified|released|available|updated)'
    r'|(?:announced|notified|released) (?:later|shortly)|\btba\b|\btbn\b', re.I)
_TITLE_SOON_RX = re.compile(r'coming soon|notification (?:out |release )?soon|\bupcoming\b', re.I)

# Keys that mean "application start" (camelCase/underscore/space keys sab).
_START_KEY_RX = re.compile(
    r'(?:appl\w*|apply|online|registration|form|submission|reg)\W*(?:\w+\W+)?(?:start|begin|commenc|open)'
    r'|(?:start|begin|commenc|open)\w*\W+(?:\w+\W+)?(?:appl\w*|apply|online|registration|form|submission)'
    r'|^start date$')
# Keys that mean "last date to apply" (fee/exam/correction last dates nahi).
_LAST_KEY_RX = re.compile(
    r'last\W*date(?!\W*(?:pay|fee|for fee|correction|of fee))|closing date|application closing|last date$'
    r'|^last date apply|date to apply')

# Ye keys apply-start/last-date nahi hain, chahe shabd mil jaayein.
_SKIP_KEY_RX = re.compile(r'correct|edit|modif|admit|exam|counsel|result|answer|\bfee|payment|interview|verification')


def _norm_key(k):
    k = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', str(k or ''))
    return re.sub(r'[\s_]+', ' ', k).strip().lower()


def _mk(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except (TypeError, ValueError):
        return None


def all_dates(text):
    """Text me jitni asli (din-mahina-saal) dates hain, order me. Sirf mahina-saal
    ("February 2027") ko date nahi maana jaata."""
    s = str(text or '')
    found = []
    for m in _NUM_RX.finditer(s):
        d = _mk(m.group(1), m.group(2), m.group(3)) if m.group(1) else _mk(m.group(6), m.group(5), m.group(4))
        if d: found.append((m.start(), d))
    for m in _DMY_TXT.finditer(s):
        mo = _MONTHS.get(m.group(2)[:3].lower())
        d = _mk(m.group(3), mo, m.group(1)) if mo else None
        if d: found.append((m.start(), d))
    for m in _MDY_TXT.finditer(s):
        mo = _MONTHS.get(m.group(1)[:3].lower())
        d = _mk(m.group(3), mo, m.group(2)) if mo else None
        if d: found.append((m.start(), d))
    found.sort(key=lambda x: x[0])
    out = []
    for _, d in found:
        if d not in out: out.append(d)
    return out


def _date_fields(job):
    """Saari date fields ek dict me: important_dates, importantDates aur flat
    application_start / last_date (sarkarinetwork wale records)."""
    out = {}
    for src in (job.get('important_dates'), job.get('importantDates')):
        if isinstance(src, dict):
            for k, v in src.items():
                if v not in (None, '') and not isinstance(v, (dict, list)):
                    out.setdefault(str(k), str(v))
    for k in ('application_start', 'application_begin', 'start_date', 'last_date'):
        v = job.get(k)
        if v not in (None, '') and not isinstance(v, (dict, list)):
            out.setdefault(k, str(v))
    return out


def start_last(job):
    """(start_values, last_values): record ki apply-start aur last-date values."""
    starts, lasts = [], []
    for k, v in _date_fields(job).items():
        nk = _norm_key(k)
        if _SKIP_KEY_RX.search(nk):
            continue
        if _START_KEY_RX.search(nk):
            starts.append(v)
        elif _LAST_KEY_RX.search(nk) or nk in ('last date', 'extended last date'):
            lasts.append(v)
    return starts, lasts


def _title(job):
    bd = job.get('basic_details') or {}
    return str(bd.get('job_title') or job.get('title') or job.get('name') or '')


def classify(job, today=None):
    """'upcoming' / 'open' / 'expired' / '' (pata nahi). Sirf record ki
    apni values se: koi date ya text khud se nahi gadha jaata."""
    today = today or date.today()
    starts, lasts = start_last(job)
    last_d = [d for v in lasts for d in all_dates(v)[-1:]]   # range me aakhri date
    if last_d and max(last_d) < today:
        return 'expired'
    start_d = [d for v in starts for d in all_dates(v)[:1]]  # range me pehli date
    if start_d:
        return 'upcoming' if min(start_d) > today else 'open'
    if any(SOON_RX.search(v) for v in starts):
        return 'upcoming'
    if not starts and not last_d:
        if any(SOON_RX.search(v) for v in lasts) or _TITLE_SOON_RX.search(_title(job)):
            return 'upcoming'
    return ''


def start_value(job):
    """Card par dikhane ke liye apply-start ka asli text ('' agar nahi)."""
    starts, _ = start_last(job)
    for v in starts:
        if all_dates(v): return v.strip()
    for v in starts:
        if v.strip(): return v.strip()
    return ''


def last_value(job):
    _, lasts = start_last(job)
    for v in lasts:
        if v.strip(): return v.strip()
    return ''


def sort_key(job, today=None):
    """Jaldi shuru hone wali pehle; "Coming Soon" wali (bina date) aakhir me."""
    starts, _ = start_last(job)
    ds = [d for v in starts for d in all_dates(v)[:1]]
    return (0, min(ds).toordinal()) if ds else (1, 0)
