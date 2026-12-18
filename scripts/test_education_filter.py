# -*- coding: utf-8 -*-
"""education_filter.py ke niyam ka test. Run: python scripts/test_education_filter.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import education_filter as ef

CASES = [
    ('NEET UG 2026 Counselling Round 1 Schedule', 'counselling'),
    ('JoSAA Seat Allotment Result Round 2', 'counselling'),
    ('B.Ed Admission 2026 Online Form', 'application-form'),
    ('XYZ University Admission 2026 Notification', 'admission'),
    ('XYZ University PG Admission 2026', 'admission'),
    ('CUET UG 2026 Registration Started', 'registration'),
    ('MBBS Seat Matrix 2026', 'seat-matrix'),
    ('Admission Fee Payment Last Date Extended', 'fee-payment'),
    ('Application Correction Window Open', 'correction-window'),
    ('UP Board Class 10 Result 2026 Declared', 'result'),
    ('XYZ University Merit List 2026 Out', 'merit-list'),
    ('XYZ College Merit List Result', 'merit-list'),
    ('NEET Cut Off 2026', 'cut-off'),
    ('JEE Main Score Card 2026', 'score-card'),
    ('CBSE Admit Card 2026 Class 12', 'admit-card'),
    ('SSC Exam City Intimation Slip', 'exam-city'),
    ('CTET Answer Key 2026 Out', 'answer-key'),
    ('CUET Syllabus 2026', 'syllabus'),
    ('JEE Main Exam Pattern 2026', 'exam-pattern'),
    ('Bihar Board Previous Year Question Paper', 'question-paper'),
    ('Free Mock Test NEET', 'mock-test'),
    ('Rajasthan Board Time Table 2026', 'time-table'),
    ('Bihar Board Date Sheet 2026', 'time-table'),
    ('University Exam Calendar 2026-27', 'exam-calendar'),
    ('Academic Calendar 2026-27', 'academic-calendar'),
    ('NTA Important Dates 2026', 'important-dates'),
    ('NMMS Scholarship 2026 Apply', 'scholarship'),
    ('Scholarship Result 2026', 'result'),
    ('Board Practical Exam 2026', 'exam'),
    ('Important Notice for Students', 'notification'),
    ('Campus Placement Drive Update', 'other'),
    ('', 'other'),
]
bad = 0
for t, exp in CASES:
    got = ef.classify(t)
    if got != exp:
        bad += 1
        print(f'FAIL  {t!r}: expected={exp} got={got}')
# har slug ek group me, har group ki list poori
slugs = [s for _, cs in ef.ordered_categories() for s, _ in cs]
if len(slugs) != len(set(slugs)) or set(slugs) != set(ef.CATEGORY_INFO):
    bad += 1; print('FAIL  category order/info mismatch')
if not ef.is_admission('B.Ed Admission 2026') or ef.is_admission('UP Board Result 2026'):
    bad += 1; print('FAIL  is_admission')
print(f'{len(CASES) - sum(1 for t,e in CASES if ef.classify(t)!=e)}/{len(CASES)} pass')
sys.exit(1 if bad else 0)
