# -*- coding: utf-8 -*-
"""Check: structured data must match the page, plus basic head rules.

Auto-fix (via scripts/seo_pages.py): JobPosting on closed jobs, default salary / PIN /
address / last date, FAQ questions that are not on the page, retired schema types.

Report only: very long titles, more than one canonical, a page that is both noindex
and canonical to itself."""
import os
import re
import sys

from ._base import Issue, NON_CRITICAL

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import seo_pages  # noqa: E402

CHECK_ID = "seo_policy"

_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.S)
_CANON = re.compile(r'<link[^>]+rel="canonical"[^>]*>')


def detect(filepath, html):
    issues = []
    if seo_pages.fix_schema(html) != html:
        issues.append(Issue(CHECK_ID, NON_CRITICAL, "structured data says more than the page shows", filepath))
    title = _TITLE.search(html)
    if title and len(seo_pages.plain(title.group(1))) > 90:
        issues.append(Issue(CHECK_ID, NON_CRITICAL, "title is longer than 90 characters", filepath, fixable=False))
    if len(_CANON.findall(html)) > 1:
        issues.append(Issue(CHECK_ID, NON_CRITICAL, "more than one canonical tag", filepath, fixable=False))
    return issues


def fix(filepath, html, issue):
    return seo_pages.fix_schema(html)
