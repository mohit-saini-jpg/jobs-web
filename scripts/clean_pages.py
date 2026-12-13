#!/usr/bin/env python3
"""
Remove repeated filler text from the built pages. Safe to run again and again.

  * the "verify on official website" warning box above every page
  * the job name repeated in front of every section heading (first one keeps it)
  * "Related jobs" boxes that only repeat the list shown above them
  * generic second and third paragraphs of the "About ..." box on list pages
  * merged and nested scraped tables (see fix_tables.py)
  * empty rows inside job cards
  * source-site promotions copied by the scrapers (see strip_source_promo.py)

List pages get one summary paragraph counted from their own cards (see hub_summary.py).

It also links /page-design.css (the reading layout) into the same pages.

Run from repo root:  python3 scripts/clean_pages.py            (whole site)
                     python3 scripts/clean_pages.py FILE...    (selected pages)
"""
import glob
import hashlib
import html
import json
import os
import re
import sys

from fix_tables import fix_tables
from hub_summary import add_summary
from seo_pages import fix as fix_seo, fix_links
from strip_source_promo import clean_html as strip_source_promo

FOLDERS = ("jobs", "education", "state", "section", "category", "district",
           "qualification", "state-jobs", "vle")
LIST_FOLDERS = ("section", "category", "district", "qualification")

NOTICE_RE = re.compile(r'<div class="notice"[^>]*>(?:(?!<div|</div>).){0,400}?</div>\s*', re.S)
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
SEC_H2_RE = re.compile(r'(<div class="sec-head"[^>]*>(?:\s*<i[^>]*></i>)?\s*<h2[^>]*>)([^<]+)(</h2>)')
REL_RE = re.compile(r'<div class="rel-jobs"[^>]*>(?:(?!<div).)*?</div>', re.S)
SEO_RE = re.compile(r'(<div class="seo-content"[^>]*>\s*<h2[^>]*>(?:(?!</h2>).)*</h2>\s*<p[^>]*>(?:(?!</p>).)*</p>)'
                    r'(?:\s*<p[^>]*>(?:(?!</p>|<a ).)*</p>)+(\s*</div>)', re.S)
CARD_RE = re.compile(r'<article class="job-card".*?</article>', re.S)
ROW_RE = re.compile(r"<tr><th>((?:(?!</th>).)*)</th><td>((?:(?!</td>).)*)</td></tr>", re.S)
LONG_DATA_RE = re.compile(r'( data-(?:qual|org|post)=")([^"]{121,})"')
EMPTY_VALUES = {"see full details", "see details", "see notification", "check notification", "n/a", "na", "-", ""}


LABEL_RE = re.compile(r"\b(?:Job Overview|Important Dates|Vacancy Details|Eligibility|Age Limit|Salary|Pay Scale|"
                      r"Application Fee|Selection Process|Exam Pattern|Syllabus|Important Instructions|"
                      r"How to Apply|How to Download|How to Check|Important Links|Frequently Asked Questions)\b")


def words(text):
    return re.findall(r"\w+", html.unescape(re.sub(r"<[^>]+>", " ", text)).lower())


DESIGN_RE = re.compile(r'<link rel="stylesheet" href="/page-design\.css[^"]*"\s*/?>\s*')


def file_version(name):
    with open(name, "rb") as f:
        text = b"\n".join(f.read().splitlines())  # same hash with LF or CRLF
    return hashlib.sha1(text).hexdigest()[:8]


def design_link():
    return '<link rel="stylesheet" href="/page-design.css?v=%s"/>\n' % file_version("page-design.css")


# The generator stamps these with the time of the run. The site carried 293 addresses of the
# same file, and Googlebot spent 38% of its requests on them. The version now follows the content.
SCRIPT_RE = re.compile(r'(src="/(tsj-init|tsj-footer-init|tsj-menu|faq-init)\.js)(?:\?v=[^"]*)?"')
_versions = {}


def stable_scripts(page):
    def tag(m):
        name = m.group(2) + ".js"
        if name not in _versions:
            _versions[name] = file_version(name)
        return '%s?v=%s"' % (m.group(1), _versions[name])
    return SCRIPT_RE.sub(tag, page)


# Share image: /api/og only redirects to one of these files, and every page had its own
# /api/og address, so crawlers asked for thousands of them. Same choice as in vercel.json.
OG_RE = re.compile(r'(https://www\.topsarkarijobs\.com)/api/og(?:\?[^"\s<>]*)?')
OG_TYPE_RE = re.compile(r"[?&;]type=(results|admit|scheme|study)(?![a-z])")


def share_image(m):
    kind = OG_TYPE_RE.search(m.group(0))
    return "%s/og-%s.png" % (m.group(1), kind.group(1) if kind else "jobs")


# Let the browser keep the header and footer for the hour that vercel.json allows.
NO_STORE_RE = re.compile(r"""(fetch\((['"])/(?:header|footer)\.html\2),\s*\{cache:(['"])no-store\3\}\)""")


def fewer_requests(page):
    return NO_STORE_RE.sub(r"\1)", OG_RE.sub(share_image, page))


HIDE_MARK = "# Pages whose address redirects (written by scripts/clean_pages.py, do not edit below)\n"


def hide_redirected_pages():
    """Vercel serves a file before it asks api/old-url.js, so a page whose address is in
    redirect-map.js must not be deployed. The file itself stays in the repository."""
    with open("redirect-map.js", encoding="utf-8") as f:
        rules = json.loads(f.read().split("export default ", 1)[1].rstrip().rstrip(";"))
    hidden = set()
    for source, target in rules.items():
        address = source.rstrip("/") + "/"
        if re.fullmatch(r"/[\w/-]+/", address) and target != address and os.path.isfile(address[1:] + "index.html"):
            hidden.add(address + "index.html\n")
    with open(".vercelignore", encoding="utf-8") as f:
        own = f.read().split(HIDE_MARK)[0].rstrip("\n") + "\n"
    with open(".vercelignore", "w", encoding="utf-8", newline="\n") as f:
        f.write(own + HIDE_MARK + "".join(sorted(hidden)))
    print("%d redirected pages kept out of the deployment" % len(hidden))


def add_design(page, link):
    page = DESIGN_RE.sub("", page)
    return page.replace("</head>", link + "</head>", 1)


HOME_CRUMB = '<a href="/">Home</a><span class="bc-sep">›</span>'


def plain(text):
    return html.unescape(re.sub(r"<[^>]+>", " ", text)).split()


def drop_notice(m):
    text = " ".join(plain(m.group(0))).lower()
    return "" if "verify" in text and "official" in text else m.group(0)


def shorten_headings(page):
    """"<Job name> Age Limit" becomes "Age Limit". The first such heading keeps the name."""
    h1 = H1_RE.search(page)
    if not h1:
        return page
    title = words(h1.group(1))
    known = set(title)
    out, last, kept_full = [], 0, False
    for m in SEC_H2_RE.finditer(page):
        text = m.group(2)
        label = LABEL_RE.search(text)
        if not label:
            continue
        name = words(text[:label.start()])
        # Cut only when what comes before the label is just the job name.
        if len(name) < 2 or name[:2] != title[:2] or not set(name) <= known:
            continue
        if not kept_full:
            kept_full = True
            continue
        out.append(page[last:m.start(2)])
        out.append(text[label.start():])
        last = m.end(2)
    out.append(page[last:])
    return "".join(out)


def tidy_card(m):
    def row(r):
        label = " ".join(plain(r.group(1))).lower()
        value = " ".join(plain(r.group(2)))
        if value.lower() in EMPTY_VALUES or (label.startswith("multiple posts") and "full details" in value.lower()):
            return ""
        if label == "post name" and re.fullmatch(r"[\d,]+\+?", value):
            return "<tr><th>%s</th><td>%s</td></tr>" % (r.group(1).replace("Post Name", "Total Post"), r.group(2))
        return r.group(0)

    # Hidden search text repeated whole paragraphs and made list pages several MB.
    card = LONG_DATA_RE.sub(lambda a: a.group(1) + a.group(2)[:120].rsplit("&", 1)[0] + '"', m.group(0))
    card = ROW_RE.sub(row, card)
    return card.replace('<table class="jc-info"></table>', "")


def drop_duplicate_related(page):
    shown = set()
    for card in CARD_RE.findall(page):
        shown.update(re.findall(r"""(?:href="|location\.href=')(/[^"']+)""", card))

    def check(m):
        links = re.findall(r'href="([^"]+)"', m.group(0))
        return "" if links and all(link in shown for link in links) else m.group(0)

    return REL_RE.sub(check, page)


FULL_CARDS = 100  # beyond this a card becomes one line; list pages were several MB
HEAD_LINK_RE = re.compile(r'<h2>\s*<a href="([^"]+)">(.*?)</a>\s*</h2>', re.S)
LAST_DATE_RE = re.compile(r"Last Date</th><td[^>]*>(.*?)</td>", re.S)
ROBOTS_RE = re.compile(r'(<meta\s+name="robots"\s+content=")[^"]*(")')


def one_line(card):
    """A compact entry that keeps the link and stays findable by the page's search box."""
    link = HEAD_LINK_RE.search(card)
    if not link:
        return card
    opening = card[:card.find(">") + 1]
    data = "".join(' %s="%s"' % (name, value[:80].rsplit("&", 1)[0])
                   for name, value in re.findall(r'\b(data-(?:title|org|qual|post))="([^"]*)"', opening))
    date = LAST_DATE_RE.search(card)
    date = " ".join(plain(date.group(1))) if date else ""
    return '<div class="job-card jc-mini"%s><a href="%s">%s</a>%s</div>' % (
        data, link.group(1), link.group(2).strip(),
        "<span>Last date: %s</span>" % html.escape(date) if date else "")


def compact_long_list(page):
    cards = list(CARD_RE.finditer(page))
    if len(cards) <= FULL_CARDS:
        return page
    out, last = [], 0
    for card in cards[FULL_CARDS:]:
        out.append(page[last:card.start()])
        out.append(one_line(card.group(0)))
        last = card.end()
    out.append(page[last:])
    return "".join(out)


# The owner agreed to the first on 8 Dec 2026; the second stays OFF for now.
NOINDEX_EMPTY_LISTS = True      # list pages that show "0 records"
QUALIFICATION_CANONICAL = False  # /qualification/x/ names its twin /category/study/x/ as the original
CANONICAL_RE = re.compile(r'(<link\s+rel="canonical"\s+href="https://www\.topsarkarijobs\.com)/qualification/([^/"]+)/"')


def twin(m):
    if not os.path.isfile("category/study/%s/index.html" % m.group(2)):
        return m.group(0)
    return '%s/category/study/%s/"' % (m.group(1), m.group(2))


def clean(page, folder, link):
    if NOINDEX_EMPTY_LISTS and 'class="cat-h1"' in page and ">0 records<" in page:
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page)
    if QUALIFICATION_CANONICAL and folder == "qualification":
        page = CANONICAL_RE.sub(twin, page)
    if folder == "vle":  # near-empty notice boards: keep them out of Google for now
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page)
    page = fewer_requests(stable_scripts(add_design(page, link)))
    page = NOTICE_RE.sub(drop_notice, page)
    page = strip_source_promo(page)  # source-site quiz, widgets, profile links
    page = page.replace(HOME_CRUMB * 2, HOME_CRUMB, 1)
    page = shorten_headings(page)
    page = fix_tables(page)
    # The scraper's key name is not a useful heading.
    page = page.replace('>Sections</h2>', '>Details</h2>')
    if '<article class="job-card"' in page:
        page = drop_duplicate_related(page)
        page = CARD_RE.sub(tidy_card, page)
        page = compact_long_list(page)
    if folder in LIST_FOLDERS:
        page = SEO_RE.sub(r"\1\2", page)
    page = fix_seo(page)
    return add_summary(page) if 'class="cat-h1"' in page and folder != "vle" else page


# Root pages that only need their internal links corrected.
LINK_PAGES = ("sitemap.html", "latest-jobs-section.html")


def main():
    paths = sys.argv[1:] or [p for f in FOLDERS for p in glob.glob(f + "/**/*.html", recursive=True)]
    link = design_link()
    changed = 0
    for path in paths:
        folder = path.replace("\\", "/").split("/")[0]
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            page = f.read()
        new = clean(page, folder, link)
        if new != page:
            with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(new)
            changed += 1
    for path in () if sys.argv[1:] else LINK_PAGES:
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            page = f.read()
        new = fix_links(page)
        if new != page:
            with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(new)
    print("Cleaned %d of %d pages" % (changed, len(paths)))
    if not sys.argv[1:]:
        hide_redirected_pages()


if __name__ == "__main__":
    main()
