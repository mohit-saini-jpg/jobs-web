# -*- coding: utf-8 -*-
"""Job pages must only state real facts. REPORT ONLY: the fixes live in
scripts/seo_pages.py, which runs on every page after this check.

  * a default value that the generator fills in when the notification gives none
  * no link to an official site or PDF
  * an impossible date, or a posting date in the future
  * JobPosting markup on a job whose last date has passed"""
import datetime
import json
import os
import re
import sys

from ._base import Issue, NON_CRITICAL

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import seo_pages as seo  # noqa: E402

CHECK_ID = "job_facts"
_LINK_RE = re.compile(r'<a\b[^>]*?\bhref="(https?://[^"]+)')
_NOT_OFFICIAL = re.compile(r"freejobalert|sarkariresult|rojgarresult|topsarkarijobs|whatsapp|telegram|//t\.me|facebook|"
                           r"instagram|youtube|twitter|//x\.com|google\.|arattai", re.I)


def _real_date(value):
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def detect(filepath, html):
    if 'class="detail-h1"' not in html:
        return []
    found = []
    try:
        if seo.unproven(seo.plain(html[html.find("</head>"):]), seo.notification_figures(html)):
            found.append("pay range that the notification does not give")
        if not any(not _NOT_OFFICIAL.search(u) for u in _LINK_RE.findall(html)):
            found.append("no official link")
        today = datetime.date.fromisoformat(seo.TODAY)
        for block in seo.LD_RE.findall(html):
            try:
                node = json.loads(block)
            except ValueError:
                continue  # checks/jsonld_valid.py reports this
            if not isinstance(node, dict) or node.get("@type") != "JobPosting":
                continue
            posted = _real_date(node.get("datePosted"))
            if not posted:
                found.append("JobPosting without a valid datePosted")
            elif posted > today:
                found.append("datePosted is in the future")
            if node.get("validThrough"):
                last = _real_date(node["validThrough"])
                if not last:
                    found.append("validThrough is not a real date")
                elif last < today:
                    found.append("closed job still marked as open (JobPosting)")
    except Exception:
        return []
    return [Issue(CHECK_ID, NON_CRITICAL, text, filepath, fixable=False) for text in found]


def fix(filepath, html, issue):
    return html
