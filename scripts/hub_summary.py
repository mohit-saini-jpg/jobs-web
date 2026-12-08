"""
One summary paragraph for list pages (state, section, category, qualification, district),
counted from the job cards that are on the page. Used by clean_pages.py; running it again
changes nothing while the cards and the day stay the same.
"""
import html
import re

from seo_pages import DATE_RE, MONTHS, TODAY, month_number, plain

SUMMARY_RE = re.compile(r"<!--TSJ_HUB-->.*?<!--/TSJ_HUB-->", re.S)
H1_RE = re.compile(r'(<h1 class="cat-h1"[^>]*>)(.*?)(</h1>)', re.S)
CARD_RE = re.compile(r'<article class="job-card".*?</article>|<div class="job-card jc-mini".*?</div>', re.S)
LINK_RE = re.compile(r'<a href="(/[^"]+)">(.*?)</a>', re.S)
LAST_RE = re.compile(r"Last Date</th><td[^>]*>(.*?)</td>|<span>Last date: (.*?)</span>", re.S)
POSTS_RE = re.compile(r'<span class="jc-vac">\s*([\d,]+)')
OTHER_HUBS = (("/section/results/", "Results"), ("/section/admit-card/", "Admit Cards"),
              ("/section/answer-key/", "Answer Keys"))


def last_day(text):
    """The latest date written in the text as YYYY-MM-DD, or None."""
    days = []
    for g in (m.groups() for m in DATE_RE.finditer(text)):
        d, mo, y = (g[0], g[1], g[2]) if g[0] else (g[3], month_number(g[4]), g[5]) if g[3] else (g[7], month_number(g[6]), g[8])
        if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31:
            days.append("%s-%02d-%02d" % (y, int(mo), int(d)))
    return max(days) if days else None


def in_words(day):
    y, m, d = day.split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1].title(), y)


def add_summary(page):
    bare = SUMMARY_RE.sub("", page)
    heading = H1_RE.search(bare)
    cards = CARD_RE.findall(bare)
    if not heading or len(cards) < 3:
        return bare
    dated, posts = [], 0
    for card in cards:
        link, last = LINK_RE.search(card), LAST_RE.search(card)
        day = last_day(plain(last.group(1) or last.group(2))) if last else None
        if link and day and day >= TODAY:
            dated.append((day, link.group(1), plain(link.group(2))))
            vacancies = POSTS_RE.search(card)
            posts += int(vacancies.group(1).replace(",", "")) if vacancies else 0
    if len(dated) < 3:  # results, admit cards and similar lists have no last date
        return bare
    dated.sort()
    text = "Is list me %d bhartiyan hain. Inme se %d ki last date abhi baaki hai" % (len(cards), len(dated))
    text += " (card par likhe kul %s post)." % "{:,}".format(posts) if posts else "."
    day, url, name = dated[0]
    name = name if len(name) <= 90 else name[:90].rsplit(" ", 1)[0] + "..."
    text += ' Sabse pehle band hone wali: <a href="%s">%s</a>, %s.' % (url, html.escape(name, quote=False), in_words(day))
    text += " Ye list roz naye notification ke saath update hoti hai; apply karne se pehle official notification dekhein. Ye bhi dekhein: %s." % ", ".join(
        '<a href="%s">%s</a>' % hub for hub in OTHER_HUBS)
    box = '<!--TSJ_HUB--><p class="hub-sum" style="margin:4px 10px 8px;line-height:1.6">%s</p><!--/TSJ_HUB-->' % text
    return bare[:heading.end()] + box + bare[heading.end():]
