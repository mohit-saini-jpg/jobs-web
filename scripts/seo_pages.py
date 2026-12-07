"""
SEO corrections applied to built pages. Used by clean_pages.py; running it again changes nothing.

Structured data may only say what the page itself shows (Google policy), so:
  * JobPosting is removed once the last date has passed (a hidden marker keeps the date,
    because the sitemap builder and expire_jobs.py read "validThrough")
  * salary, PIN code, street address and last date that were filled in by default are dropped
  * FAQ questions that are not visible on the page are dropped
  * retired or wrong types (SpecialAnnouncement, Course) become Article

Also: internal links that lead to a redirect point to the final address, dead ones are
unlinked, and a generic "Government of India ... Recruitment" title takes the page heading.
"""
import datetime
import html
import json
import os
import re

BASE = "https://www.topsarkarijobs.com"
BRAND = " | Top Sarkari Jobs"
TODAY = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date().isoformat()

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>[ \t]*\n?', re.S)
HIDDEN_RE = re.compile(r"<(script|style|noscript|svg)\b.*?</\1>", re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")
H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.S)
TITLE_RE = re.compile(r"(<title[^>]*>)(.*?)(</title>)", re.S)
LINK_RE = re.compile(r'<a\b([^>]*?)\bhref="(/[^"/][^"?#]*|/)([?#][^"]*)?"([^>]*)>(.*?)</a>', re.S)
MONTHS = ("january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december")


def plain(fragment):
    return " ".join(html.unescape(TAG_RE.sub(" ", fragment)).split())


def squash(text):
    return re.sub(r"\W+", "", text.lower())


def date_shown(iso, text):
    """Is this date written anywhere on the page, in any usual form?"""
    y, m, d = (int(x) for x in iso.split("-"))
    month = MONTHS[m - 1]
    numeric = r"\b0?%d\s*[-/.]\s*0?%d\s*[-/.]\s*%d\b" % (d, m, y)
    words = r"\b0?%d(?:st|nd|rd|th)?[\s-]+(?:%s|%s)\.?,?[\s-]+%d\b" % (d, month, month[:3], y)
    words_first = r"\b(?:%s|%s)\.?\s+0?%d(?:st|nd|rd|th)?,?\s+%d\b" % (month, month[:3], d, y)
    return any(re.search(p, text, re.I) for p in (numeric, words, words_first, re.escape(iso)))


STAT_RE = re.compile(r'<div class="stat-val"[^>]*>([^<]*)</div>\s*<div class="stat-lbl">Last Date</div>')
DATE_RE = re.compile(r"\b(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(20\d\d)\b"
                     r"|\b(\d{1,2})(?:st|nd|rd|th)?[\s-]+([A-Za-z]{3,9})\.?,?[\s-]+(20\d\d)\b"
                     r"|\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b")
TABLE_RE = re.compile(r"<table\b.*?</table>", re.S)


def month_number(word):
    word = word.lower()
    return next((i + 1 for i, m in enumerate(MONTHS) if word in (m, m[:3], m[:4])), 0)


def last_date_shown(page):
    """The latest date in the page's own "Last Date" box, or None."""
    stat = STAT_RE.search(page)
    found = []
    for m in DATE_RE.finditer(html.unescape(stat.group(1)) if stat else ""):
        g = m.groups()
        if g[0]:
            d, mo, y = int(g[0]), int(g[1]), int(g[2])
        elif g[3]:
            d, mo, y = int(g[3]), month_number(g[4]), int(g[5])
        else:
            d, mo, y = int(g[7]), month_number(g[6]), int(g[8])
        try:
            found.append(datetime.date(y, mo, d).isoformat())
        except ValueError:
            pass
    return max(found) if found else None


def digits_of(text):
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def has_number(amount, text):
    return re.search(r"(?<!\d)%d(?!\d)" % int(float(amount)), text) is not None


def fix_job(job, visible, heading, tables, shown):
    """Return (new JobPosting or None, closed date or None)."""
    valid = str(job.get("validThrough") or "")[:10]
    if shown and shown != valid:
        valid = shown
        job["validThrough"] = shown + "T23:59:00+05:30"
        job.pop("applicationDeadline", None)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", valid):
        if valid < TODAY:
            return None, valid
        if not date_shown(valid, visible):
            posted = str(job.get("datePosted") or "")[:10]
            try:
                backfilled = datetime.date.fromisoformat(posted) + datetime.timedelta(days=60)
            except ValueError:
                backfilled = None
            if valid.endswith("-12-31") or valid == str(backfilled):
                job.pop("validThrough", None)
                job.pop("applicationDeadline", None)

    digits = digits_of(visible)
    value = (job.get("baseSalary") or {}).get("value") or {}
    amounts = [value.get(k) for k in ("minValue", "maxValue", "value") if value.get(k) is not None]
    # Salary counts as real only when a table on the page states it.
    if "baseSalary" in job and not (amounts and all(has_number(a, tables) for a in amounts)):
        del job["baseSalary"]

    places = job.get("jobLocation")
    for place in places if isinstance(places, list) else [places]:
        address = place.get("address") if isinstance(place, dict) else None
        if not isinstance(address, dict):
            continue
        address.pop("streetAddress", None)
        pin = str(address.get("postalCode") or "")
        if pin and pin not in digits:
            del address["postalCode"]
        # "Delhi" was the default when no place was known.
        if address.get("addressRegion") == "Delhi" and "delhi" not in heading.lower():
            del address["addressRegion"]
            if address.get("addressLocality") == "Delhi":
                del address["addressLocality"]

    job.pop("applicantLocationRequirements", None)  # only meant for work-from-home jobs
    job.pop("speakable", None)                      # not a JobPosting property
    return job, None


def as_article(node):
    keep = ("@context", "url", "description", "datePublished", "dateModified",
            "author", "publisher", "mainEntityOfPage", "image")
    new = {k: node[k] for k in keep if k in node}
    new["@type"] = "Article"
    new["headline"] = str(node.get("name") or node.get("headline") or "")[:110]
    new.setdefault("description", node.get("text") or new["headline"])
    if node.get("datePosted"):
        new.setdefault("datePublished", node["datePosted"])
    return new


def fix_schema(page):
    if "application/ld+json" not in page:
        return page
    body = page[page.find("</head>") + 1:]
    visible = plain(HIDDEN_RE.sub(" ", body))
    seen = squash(visible)
    tables = digits_of(plain(" ".join(TABLE_RE.findall(body))))
    shown = last_date_shown(page)
    h1 = H1_RE.search(page)
    title = TITLE_RE.search(page)
    heading = " ".join(plain(m) for m in (h1.group(1) if h1 else "", title.group(2) if title else ""))

    def block(m):
        try:
            node = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(node, dict):
            return m.group(0)
        before = json.dumps(node, sort_keys=True)
        kind = node.get("@type")
        if kind == "JobPosting":
            node, closed = fix_job(node, visible, heading, tables, shown)
            if closed:
                return '<!--TSJ_CLOSED "validThrough":"%s"-->\n' % closed
        elif kind == "FAQPage":
            asked = [q for q in node.get("mainEntity") or []
                     if isinstance(q, dict) and squash(plain(str(q.get("name", "")))) in seen]
            if not asked:
                return ""
            node["mainEntity"] = asked
        elif kind in ("SpecialAnnouncement", "Course"):
            node = as_article(node)
        if json.dumps(node, sort_keys=True) == before:
            return m.group(0)
        text = json.dumps(node, ensure_ascii=False).replace("</", "<\\/")
        return '<script type="application/ld+json">%s</script>\n' % text

    return LD_RE.sub(block, page)


SALARY_SECTION_RE = re.compile(
    r'<section class="sec-card"><div class="sec-head"[^>]*>(?:\s*<i[^>]*></i>)?\s*<h2[^>]*>[^<]*Salary Insights</h2>'
    r"(?:(?!</section>).)*</section>\s*", re.S)
# Figures that were filled in by default when the notification gave no salary.
MADE_UP = (("21700", "69100"), ("18000", "92300"))


def drop_made_up_salary(page):
    """Remove an AI "Salary Insights" box that repeats a default figure as fact."""
    if "Salary Insights" not in page:
        return page
    tables = digits_of(plain(" ".join(TABLE_RE.findall(page))))

    def box(m):
        text = digits_of(plain(m.group(0)))
        for low, high in MADE_UP:
            if has_number(low, text) and has_number(high, text) and not has_number(high, tables):
                return ""
        return m.group(0)

    return SALARY_SECTION_RE.sub(box, page)


def load_redirects():
    moves = {}
    try:
        with open("_redirects", encoding="utf-8") as f:
            for line in f:
                part = line.split()
                if len(part) >= 2 and part[0].startswith("/") and part[1].startswith("/"):
                    moves[part[0]] = part[1]
        with open("vercel.json", encoding="utf-8") as f:
            for rule in json.load(f).get("redirects", []):
                if "has" not in rule and ":" not in rule["source"] and "(" not in rule["source"]:
                    moves[rule["source"]] = rule["destination"]
    except OSError:
        pass
    return moves


REDIRECTS = load_redirects()
_exists = {}


def exists(path):
    if path not in _exists:
        local = path.lstrip("/")
        _exists[path] = (path == "/" or os.path.isfile(local)
                         or os.path.isfile(os.path.join(local, "index.html")))
    return _exists[path]


def moved(path):
    """Final address of a redirected path, or None."""
    new, hops = path, 0
    while hops < 5:
        target = REDIRECTS.get(new) or REDIRECTS.get(new.rstrip("/") if new.endswith("/") else new + "/")
        if not target or target == new:
            break
        new, hops = target, hops + 1
    return new if new != path else None


def fix_links(page):
    def link(m):
        before, path, tail, after, inner = m.groups()
        target = moved(path)
        if target and exists(target.split("#")[0].split("?")[0]):
            return '<a%shref="%s%s"%s>%s</a>' % (before, target, tail or "", after, inner)
        # Only job and section pages are checked for being dead; other paths may be served by rules.
        if path.startswith(("/jobs/", "/section/", "/qualification/")) and not target and not exists(path):
            attrs = re.sub(r'\s*(?:target|rel)="[^"]*"', "", before + after).rstrip()
            return "<span%s>%s</span>" % (attrs, inner)
        return m.group(0)

    return LINK_RE.sub(link, page)


def fix_title(page):
    title = TITLE_RE.search(page)
    h1 = H1_RE.search(page)
    if not title or not h1:
        return page
    if not re.match(r"Government of India\b.*Recruitment", html.unescape(title.group(2)).strip()):
        return page
    name = plain(h1.group(1))
    if len(name) > 70:
        name = name[:70].rsplit(" ", 1)[0]
    name = name.rstrip(" ,-–|:")
    if len(name) + len(BRAND) <= 65:
        name += BRAND
    return page[:title.start(2)] + html.escape(name, quote=False) + page[title.end(2):]


def fix(page):
    return fix_title(fix_links(fix_schema(drop_made_up_salary(page))))
