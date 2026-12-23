#!/usr/bin/env python3
"""Kya "revised / extended" wali line sach me aakhri tareekh hai? (stdlib only: scraper aur generate_all.py dono use karte hain)

2026-12-23: "Revised advertisement published: 16.12.2026" extended_last_date ban gaya, aur khuli bhartiyan "Closed" dikhi.
"""
import re

_DEADLINE = re.compile(r"\blast\b|\bclos(?:e|es|ing)\b|deadline|\btill\b|\bup ?to\b|\bend date\b|\bdue\b|\bapply by\b", re.I)
_OTHER = re.compile(r"advert|notif|\bnotice|circular|corrigend|addend|publish|\bissued\b|\breleas|vacanc|"
                    r"\b(?:start|begin|commence)|tenure|contract|extendable|re-?open", re.I)


def is_deadline_label(label):
    """False: notice / corrigendum / form shuru / tenure ki tareekh, aakhri tareekh nahi."""
    label = str(label or "")
    return bool(_DEADLINE.search(label)) or not _OTHER.search(label)


def drop_false_extension(job):
    """Purane data me galat bani extended_last_date ko uske asli label par rakhta hai. True agar badla.
    Asli label notice ki table se aata hai; label na mile, ya ek bhi label aakhri tareekh ka ho, to kuch nahi badalta."""
    dates = (job or {}).get("important_dates")
    value = str(dates.get("extended_last_date") or "").strip() if isinstance(dates, dict) else ""
    if not value:
        return False
    labels = []
    for section in job.get("content_sections") or []:
        for table in (section.get("tables") or []) if isinstance(section, dict) else []:
            for row in (table.get("rows") or []) if isinstance(table, dict) else []:
                cells = [str(v).strip() for v in row.values()] if isinstance(row, dict) else []
                if len(cells) >= 2 and value in cells[1:]:
                    labels.append(cells[0])
    if not labels or any(is_deadline_label(x) for x in labels):
        return False
    del dates["extended_last_date"]
    dates.setdefault(labels[0].lower().rstrip(":").strip(), value)
    return True
