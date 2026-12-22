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
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys

from fix_tables import fix_tables
from hub_summary import add_summary
from seo_pages import TODAY as SEO_TODAY, fix as fix_seo, fix_links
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
    try:  # GSC-cleared 410 pages (scripts/apply_gsc_410.py): file stays in the repo, not deployed
        in_block = False
        for line in open("_gone_urls.txt", encoding="utf-8", errors="ignore"):
            line = line.strip()
            if line.startswith("# == GSC-cleared 410"):
                in_block = True
            elif not line:
                in_block = False
            elif in_block and re.fullmatch(r"/[\w/-]+/", line) and os.path.isfile(line[1:] + "index.html"):
                hidden.add(line + "index.html\n")
    except OSError:
        pass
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


# Owner agreed on 13 Dec 2026. Pages stay live (no URL breaks), only Google is told to skip them.
STATE_COPY_NOINDEX = True    # /state/<state>/<job>/: old copies of /jobs/<slug>/ pages
# SEO audit B (owner, 16 Dec 2026): expired job = noindex,follow right away (was 90 days).
# Page stays live; if the last date moves forward the noindex is undone automatically.
OLD_CLOSED_NOINDEX_DAYS = 0  # job whose last date passed this many days ago; None = off
STATE_COPY_RE = re.compile(r'<link\s+rel="canonical"\s+href="https://www\.topsarkarijobs\.com/state/[^/"]+/[^/"]+/"')
VALID_THROUGH_RE = re.compile(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})')
OLD_CLOSED_MARK = "<!--TSJ_OLD_CLOSED_NOINDEX-->"
HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>")
INDEX_ROBOTS = "index,follow,max-snippet:-1,max-image-preview:large"


QUICK_OVERVIEW_RE = re.compile(r"\s+[-–—]\s+Quick Overview\b")  # the source page's box name, not the title
DOUBLE_YEAR_RE = re.compile(r"\b(20\d\d)(?:\s+\1)+\b")
EMPTY_INTRO_RE = re.compile(r'(<div class="short-info"><i class="fa-solid fa-circle-info"></i>)\s*'
                            r'(The official notification does not (?:yet )?(?:specify|mention|give|state|list)[^<]*)</div>')


def trim_gap_intro(m):
    """The intro opens with what the notification leaves out; keep only what it does say."""
    rest = re.split(r"[;.]\s+|\.$", m.group(2), 1)
    rest = rest[1].strip() if len(rest) > 1 else ""
    rest = re.sub(r"^(?:but|and|however|while)\b[,\s]*", "", rest, flags=re.I)
    if len(rest) < 25:
        return ""
    return "%s %s%s</div>" % (m.group(1), rest[0].upper(), rest[1:])
QUICK_AFTER_NAME_RE = re.compile(
    r"(\b(?:20\d\d(?:-\d\d)?|Results?|Card|Table|List|Key|Exam|Admission|Syllabus|Schedule|Notice|"
    r"Vacancy|Recruitment|Nursing|Form|Counselling|Registration))\s*[:–—-]?\s+Quick Overview\b")
QUICK_BEFORE_NAME_RE = re.compile(r"([>\"]\s*)Quick Overview\s*[:–—-]\s+(?=[A-Z0-9])")
APPLY_HEADING = "How to Apply Online Step-by-Step"
APPLY_MODE_RE = re.compile(r"<th>Application Mode</th><td>([^<]*)</td>")


def fix_page_wording(page):
    """Headings that do not fit the page: the source's "Quick Overview" box name, and
    "Apply Online" on walk-in or offline jobs."""
    page = QUICK_OVERVIEW_RE.sub("", page)
    page = QUICK_AFTER_NAME_RE.sub(r"\1", page)
    page = QUICK_BEFORE_NAME_RE.sub(r"\1", page)
    head_end = page.find("</head>")
    if head_end > 0:  # "Jobs 2026 2026" in title and descriptions
        page = DOUBLE_YEAR_RE.sub(r"\1", page[:head_end]) + page[head_end:]
    page = EMPTY_INTRO_RE.sub(trim_gap_intro, page)
    if APPLY_HEADING not in page:
        return page
    mode = APPLY_MODE_RE.search(page)
    mode = html.unescape(mode.group(1)).lower() if mode else ""
    h1 = H1_RE.search(page)
    heading = html.unescape(h1.group(1)).lower() if h1 else ""
    if "walk" in mode or (not mode and re.search(r"walk[\s-]?in", heading)):
        return page.replace(APPLY_HEADING, "How to Attend the Walk-in Interview")
    if mode.startswith("offline") or (not mode and "apply offline" in heading):
        return page.replace(APPLY_HEADING, "How to Apply Offline Step-by-Step")
    return page


EMPTY_SHARE_DESC_RE = re.compile(r'(<meta\s+(?:name|property)="(?:og|twitter):description"\s+content=")(")')
PAGE_DESC_RE = re.compile(r'<meta\s+name="description"\s+content="([^"]+)"')


def fill_share_description(page):
    """A share description left empty (its text was source-site promo) takes the page description."""
    desc = PAGE_DESC_RE.search(page)
    if not desc or not EMPTY_SHARE_DESC_RE.search(page):
        return page
    return EMPTY_SHARE_DESC_RE.sub(lambda m: m.group(1) + desc.group(1) + m.group(2), page)


def old_closed_noindex(page):
    """Noindex a job page whose last date is long past; undo it if the date moves forward."""
    if OLD_CLOSED_NOINDEX_DAYS is None:
        return page
    cutoff = (datetime.date.fromisoformat(SEO_TODAY) - datetime.timedelta(days=OLD_CLOSED_NOINDEX_DAYS)).isoformat()
    m = VALID_THROUGH_RE.search(page[:60000])
    old = bool(m and m.group(1) < cutoff)
    marked = OLD_CLOSED_MARK in page
    if old and not marked:
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page, 1)
        return HEAD_OPEN_RE.sub(lambda m: m.group(0) + OLD_CLOSED_MARK, page, 1)
    if marked and not old:
        page = ROBOTS_RE.sub(r"\g<1>%s\2" % INDEX_ROBOTS, page, 1)
        return page.replace(OLD_CLOSED_MARK, "", 1)
    return page


def twin(m):
    if not os.path.isfile("category/study/%s/index.html" % m.group(2)):
        return m.group(0)
    return '%s/category/study/%s/"' % (m.group(1), m.group(2))


EMPTY_AI_PAIR = "<!-- TSJ_AI_BLOCK_START --><!-- TSJ_AI_BLOCK_END -->"


def drop_empty_ai_markers(page):
    """Empty AI marker pairs pile up on some pages (10 pages had up to 11). Keep one
    pair only when the page has no other AI block; validate.py counts them."""
    start = "<!-- TSJ_AI_BLOCK_START -->"
    if page.count(start) < 2 or EMPTY_AI_PAIR not in page:
        return page
    keep_one = page.count(start) == page.count(EMPTY_AI_PAIR)
    first = page.find(EMPTY_AI_PAIR)
    page = re.sub(re.escape(EMPTY_AI_PAIR) + r"\n?", "", page)
    if keep_one:
        page = page[:first] + EMPTY_AI_PAIR + "\n" + page[first:]
    return page


_HUB = {}


def _hub_data():
    """category_pages.classify + state-jobs hubs, loaded once (SEO system 2026-12-16)."""
    if not _HUB:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        try:
            import category_pages
            _HUB["cp"] = category_pages
        except Exception:
            _HUB["cp"] = None
        states = [s for s in sorted(os.listdir("state-jobs")) if os.path.isfile("state-jobs/%s/index.html" % s)
                  and s not in ("jk", "dadra-nh", "andaman-nicobar", "daman-diu")] if os.path.isdir("state-jobs") else []
        _HUB["st"] = [(s, re.compile(r"\b" + re.escape(s).replace(r"\-", r"[\s-]+") + r"\b", re.I)) for s in states]
    return _HUB


def add_hub_links(page):
    """Old job pages (not rebuilt by generate_all.py) get the same category/state hub links
    that _hub_links_html() puts on new pages. Pages that have them already are left alone."""
    if "hub-links" in page or "</body>" not in page:
        return page
    h1 = H1_RE.search(page)
    if not h1:
        return page
    title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h1.group(1))).split())
    hub, links = _hub_data(), []
    if hub["cp"]:
        for slug, jobs in hub["cp"].classify([{"title": title}], str).items():
            if jobs and os.path.isfile("category/%s/index.html" % slug) and len(links) < 3:
                links.append(("/category/%s/" % slug, hub["cp"]._BY_SLUG[slug][1]))
    for slug, rx in hub["st"]:
        if rx.search(title):
            links.append(("/state-jobs/%s/" % slug, slug.replace("-", " ").title() + " Govt Jobs"))
            break
    if not links:
        return page
    nav = ('<nav class="rel-section hub-links" aria-label="Browse related job pages" style="max-width:900px;margin:12px auto;padding:0 12px">'
           '<strong>Browse Related:</strong> ' + " | ".join('<a href="%s">%s</a>' % (h, html.escape(t)) for h, t in links) + "</nav>\n")
    i = page.rfind("</body>")
    return page[:i] + nav + page[i:]


def clean(page, folder, link):
    if NOINDEX_EMPTY_LISTS and 'class="cat-h1"' in page and ">0 records<" in page:
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page)
    if QUALIFICATION_CANONICAL and folder == "qualification":
        page = CANONICAL_RE.sub(twin, page)
    if STATE_COPY_NOINDEX and folder == "state" and STATE_COPY_RE.search(page):
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page)
    if folder == "vle":  # near-empty notice boards: keep them out of Google for now
        page = ROBOTS_RE.sub(r"\1noindex,follow\2", page)
    page = fewer_requests(stable_scripts(add_design(page, link)))
    page = fix_page_wording(page)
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
    if folder == "jobs":
        page = old_closed_noindex(page)
        page = add_hub_links(page)
    page = fill_share_description(page)
    page = drop_empty_ai_markers(page)
    return add_summary(page) if 'class="cat-h1"' in page and folder != "vle" else page


# Root pages that only need their internal links corrected.
LINK_PAGES = ("sitemap.html", "latest-jobs-section.html")


_LINK = None


def _work(path):
    """One page: read, clean, write if changed. Returns 1 when changed (runs in a worker)."""
    folder = path.replace("\\", "/").split("/")[0]
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        page = f.read()
    new = clean(page, folder, _LINK)
    if new != page:
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(new)
        return 1
    return 0


def main():
    global _LINK
    paths = sys.argv[1:] or [p for f in FOLDERS for p in glob.glob(f + "/**/*.html", recursive=True)]
    _LINK = design_link()
    # Pages are independent: spread them over all CPU cores (CI timed out at 60 min
    # when this ran on one core). Workers are forked, so they inherit _LINK.
    workers = int(os.environ.get("CLEAN_WORKERS", "0")) or (os.cpu_count() or 1)
    if workers > 1 and len(paths) > 200 and hasattr(os, "fork"):
        import multiprocessing as mp
        with mp.get_context("fork").Pool(workers) as pool:
            changed = sum(pool.imap_unordered(_work, paths, chunksize=64))
    else:
        changed = sum(_work(p) for p in paths)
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
