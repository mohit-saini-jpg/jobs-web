# -*- coding: utf-8 -*-
"""Education keyword classifier (2026-12-18).

/education/ ke category pages + Admission section FreeJobAlert education data
(CJ['education_jobs']) se sirf TITLE ke shabdon se bante hain. Koi data gadha
nahi jaata. Har item ek hi best category me jaata hai: neeche ki list upar se
neeche padhi jaati hai, jo pehle match ho (sabse khaas shabd) wahi jeetta hai.

classify(title) -> category slug ('other' agar kuch match na ho)
Ye module generate_all.py ko import nahi karta. Test: python scripts/test_education_filter.py
"""
import datetime
import re

# (slug, naam, group, regex). ORDER = priority (khaas pehle).
_RULES = [
    ('admit-card',        'Admit Card',          'Admit Card & Answer Key',
     r'admit\s*card|hall\s*ticket|call\s*letter|e-?admit|exam\s*city\s*(?:slip|intimation)?\s*admit'),
    ('answer-key',        'Answer Key',          'Admit Card & Answer Key',
     r'answer\s*key|response\s*sheet|objection'),
    ('score-card',        'Score Card / Rank Card', 'Result & Merit',
     r'score\s*card|scorecard|rank\s*card|marks?\s*card|marksheet'),
    ('cut-off',           'Cut Off',             'Result & Merit', r'cut[\s-]*off'),
    ('merit-list',        'Merit List',          'Result & Merit', r'merit\s*list|rank\s*list|toppers?\s*list'),
    ('selection-list',    'Selection List',      'Result & Merit',
     r'selection\s*list|selected\s*candidates?|shortlist\w*'),
    ('syllabus',          'Syllabus',            'Exam Information', r'syllabus'),
    ('exam-pattern',      'Exam Pattern',        'Exam Information', r'exam\s*pattern|paper\s*pattern|marking\s*scheme|test\s*pattern'),
    ('question-paper',    'Question Paper',      'Exam Information',
     r'question\s*papers?|previous\s*(?:year\s*)?papers?|model\s*papers?|sample\s*papers?|old\s*papers?'),
    ('mock-test',         'Mock Test',           'Exam Information', r'mock\s*test|practice\s*test|mock\s*paper'),
    ('time-table',        'Time Table / Date Sheet', 'Exam Information',
     r'time\s*-?\s*table|date\s*sheet|datesheet|exam\s*schedule|exam\s*routine'),
    ('exam-calendar',     'Exam Calendar',       'Exam Information', r'exam\w*\s*calendar|calendar\s*of\s*exam'),
    ('academic-calendar', 'Academic Calendar',   'Exam Information', r'academic\s*(?:calendar|schedule|session)|calendar'),
    ('exam-city',         'Exam City / Centre',  'Exam Information',
     r'exam\s*city|city\s*intimation|exam\s*cent(?:re|er)|test\s*cent(?:re|er)|cent(?:re|er)\s*(?:list|details?|allotment)'),
    ('seat-matrix',       'Vacancy / Seat Matrix', 'Admission & Counselling',
     r'seat\s*matrix|seat\s*(?:vacancy|availability)|vacant\s*seats?|vacancy\s*(?:list|matrix|details?)|intake'),
    ('counselling',       'Counselling',         'Admission & Counselling', r'counsel+ing|choice\s*filling|seat\s*allot\w*|allotment|spot\s*round'),
    ('fee-payment',       'Fee Payment',         'Admission & Counselling',
     r'fee\s*(?:payment|submission|deposit|structure|last\s*date)|pay\s*fee|payment\s*of\s*fee'),
    ('correction-window', 'Correction Window',   'Admission & Counselling',
     r'correction|edit\s*window|modif(?:y|ication)\s*(?:window|form|application)|re-?open(?:ed|s)?\s*(?:edit|correction)'),
    ('application-form',  'Application Form',    'Admission & Counselling',
     r'application\s*form|apply\s*online|online\s*form|admission\s*form|how\s*to\s*apply|form\s*(?:fill|submission)|apply\s*now'),
    ('registration',      'Registration',        'Admission & Counselling', r'registration|register'),
    ('result',            'Result',              'Result & Merit', r'result|declared'),
    ('scholarship',       'Scholarship',         'Notification & Scholarship', r'scholarship|fellowship|stipend'),
    ('important-dates',   'Important Dates',     'Exam Information', r'important\s*dates?|key\s*dates?|dates?\s*(?:extended|announced|released|out)|extended|revised\s*dates?'),
    ('admission',         'Admission',           'Admission & Counselling',
     r'admissions?|\bpravesh\b|enrol+ment'),
    ('exam',              'Exam',                'Exam Information', r'\bexams?\b|\btests?\b|examination'),
    ('notification',      'Notification / Notice', 'Notification & Scholarship',
     r'notification|notice|circular|advertisement|brochure|bulletin|announcement'),
]
_COMPILED = [(s, n, g, re.compile(rx, re.I)) for s, n, g, rx in _RULES]
OTHER = ('other', 'Other', 'Other')

# Display order of groups (landing page), and categories within each group.
GROUP_ORDER = ['Admission & Counselling', 'Exam Information', 'Admit Card & Answer Key',
               'Result & Merit', 'Notification & Scholarship', 'Other']
_CAT_ORDER = {
    'Admission & Counselling': ['admission', 'counselling', 'seat-matrix', 'registration', 'application-form',
                                'fee-payment', 'correction-window'],
    'Exam Information': ['exam', 'exam-pattern', 'syllabus', 'question-paper', 'mock-test', 'time-table',
                         'exam-calendar', 'academic-calendar', 'important-dates', 'exam-city'],
    'Admit Card & Answer Key': ['admit-card', 'answer-key'],
    'Result & Merit': ['result', 'merit-list', 'selection-list', 'cut-off', 'score-card'],
    'Notification & Scholarship': ['notification', 'scholarship'],
    'Other': ['other'],
}
# Ye categories /section/admissions/ + homepage Admission card me jaati hain.
ADMISSION_SLUGS = frozenset({'admission', 'counselling', 'registration', 'application-form'})

CATEGORY_INFO = {s: (n, g) for s, n, g, _ in _COMPILED}
CATEGORY_INFO['other'] = ('Other', 'Other')


def classify(title):
    """Title -> category slug. Pehla (sabse khaas) match jeetta hai; kuch nahi to 'other'."""
    t = str(title or '')
    for slug, _n, _g, rx in _COMPILED:
        if rx.search(t):
            return slug
    return 'other'


def is_admission(title):
    return classify(title) in ADMISSION_SLUGS


# Admission ki aakhri tareekh (2026-12-20): detail tables ki "Last Date" rows se.
_LD_LABEL = re.compile(r'last\s*date|closing\s*date|end\s*date|apply\s*(?:by|till|before)|'
                       r'(?:registration|application)s?\s*(?:ends?|closes?|closing)\b', re.I)
_LD_SKIP = re.compile(r'report|join|correction|edit|objection|choice|result|rank|upload|document|'
                      r'fee\s*payment\s*last|with\s+late|start|open', re.I)
_MONTHS = {m: i for i, m in enumerate(
    ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), 1)}
_DMY = re.compile(r'\b(\d{1,2})[-/.](\d{1,2})[-/.](20\d\d)\b')
_DMONY = re.compile(r'\b(\d{1,2})(?:st|nd|rd|th)?[\s-]+([A-Za-z]{3,9})\.?,?[\s-]+(20\d\d)\b')
_MONDY = re.compile(r'\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b')


def _dates_in(text):
    found = [(int(y), int(m), int(d)) for d, m, y in _DMY.findall(text)]
    found += [(int(y), _MONTHS.get(m[:3].lower()), int(d)) for d, m, y in _DMONY.findall(text)]
    found += [(int(y), _MONTHS.get(m[:3].lower()), int(d)) for m, d, y in _MONDY.findall(text)]
    for y, m, d in found:
        try:
            yield datetime.date(y, m, d)
        except (TypeError, ValueError):
            pass


def last_apply_date(detail):
    """Scraped detail -> sabse aage ki application/registration last date, ya None.
    Sirf table ki "Last Date" jaisi row; tareekh na mile to andaza nahi lagate."""
    best = None
    for sec in (detail or {}).get('sections') or []:
        for block in sec.get('content') or []:
            if block.get('type') != 'table':
                continue
            for row in [block.get('headers') or []] + (block.get('rows') or []):
                if len(row) < 2:
                    continue
                label = str(row[0])
                if not _LD_LABEL.search(label) or _LD_SKIP.search(label):
                    continue
                for dt in _dates_in(' '.join(str(c) for c in row[1:])):
                    if best is None or dt > best:
                        best = dt
    return best


def ordered_categories():
    """[(group, [(slug, naam), ...]), ...] display order me."""
    return [(g, [(s, CATEGORY_INFO[s][0]) for s in _CAT_ORDER[g]]) for g in GROUP_ORDER]
