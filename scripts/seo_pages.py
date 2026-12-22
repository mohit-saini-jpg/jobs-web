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
from urllib.parse import quote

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


def dates_in(text):
    """Every date written in the text, as 2026-12-31."""
    text = re.sub(r"\b(20\d\d)-(\d\d)-(\d\d)\b", r"\3-\2-\1", text)
    text = re.sub(r"\b(\d{1,2})([-/.])(\d{1,2}|[A-Za-z]{3})\2(2\d)\b(?![-/.]?\d)", r"\1\2\3\g<2>20\4", text)  # 24/10/26, 10-Dec-26
    found = []
    for m in DATE_RE.finditer(text):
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
    return found


def last_date_shown(page):
    """The latest date in the page's own "Last Date" box, or None."""
    stat = STAT_RE.search(page)
    return max(dates_in(html.unescape(stat.group(1))) if stat else [], default=None)


# How a page without a date in that box says until when one can apply or walk in.
ENDS = re.compile(r"last date|clos(?:es?|ing)\b|deadline|apply by|walk[\s-]*in|interview|applications? ends?", re.I)
NOT_END = re.compile(r"notif|notice|advert|start|open|commenc|\bage\b|update|tenure|result|admit|reference|no\.", re.I)
ONGOING = re.compile(r"\bevery\b|\beach\b|\bdaily\b|weekly|monthly|till\b.*\bfilled|until\b.*\bfilled|any working day|rolling|(?<![ap]m )(?<![ap]\.m\. )onwards|"
                     r"days (?:from|of|after)", re.I)
PAIR_RE = re.compile(r"<tr[^>]*>\s*<t[dh][^>]*>(.*?)</t[dh]>\s*<t[dh][^>]*>(.*?)</t[dh]>", re.S)
SAID_RE = re.compile(r"(?:last date|closing date|deadline|walk[\s-]*in(?:[\s-]*interview)?|interview date)s?\b[^#.]{0,60}?(?=\d|"
                     r"(?:%s))" % "|".join(m.title() for m in MONTHS), re.I)


def closing_date(page):
    """Until when one can apply: the "Last Date" box, else the latest last, walk-in or interview date on the page."""
    boxed = last_date_shown(page)
    if boxed:
        return boxed
    stat = STAT_RE.search(page)
    if stat and ONGOING.search(stat.group(1)):
        return None
    body = FACTS_RE.sub(" ", AI_SPAN_RE.sub(" ", HIDDEN_RE.sub(" ", page[page.find("</head>") + 1:])))
    found = []
    for key, value in PAIR_RE.findall(body):
        key, value = plain(key), plain(value)
        if ENDS.search(key) and not NOT_END.search(key) and len(key) < 90:
            if ONGOING.search(key + " " + value):
                return None
            found += dates_in(value)
    text, rows = own_text(page), bool(found)
    for m in SAID_RE.finditer(text):
        # With dates in the tables, only a later "last date" (late fee, extension) still counts.
        if re.search(r"soon|announce|exam", m.group(0), re.I) or (rows and not m.group(0).lower().startswith("last date")):
            continue
        said = text[m.start():m.end() + 45]
        if ONGOING.search(said):
            if rows:
                continue
            return None
        found += dates_in(said)
    return max(found, default=None)


def digits_of(text):
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def has_number(amount, text):
    return re.search(r"(?<!\d)%d(?!\d)" % int(float(amount)), text) is not None


PAY_LABEL = re.compile(r"salary|pay\s*scale|pay\s*level|pay\s*matrix|pay\s*band|\bpay\b|remuneration|stipend|"
                       r"emolument|honorarium|वेतन|मानदेय", re.I)
NOT_PAY_LABEL = re.compile(r"fee|date|payment|last", re.I)
# Figures that are not a monthly amount: leave the salary out rather than guess.
NOT_MONTHLY = re.compile(r"per\s*annum|annum|\bp\.\s*a\b|per\s*year|yearly|lakh|\blpa\b|\bctc\b|per\s*day|daily|"
                         r"per\s*hour|per\s*lecture|per\s*class|per\s*visit", re.I)
AMOUNT = re.compile(r"(?<![\d.,])(?:\d{1,3}(?:,\d{2,3})+|\d{4,6})(?![\d,])")
ROW_HTML = re.compile(r"<tr\b.*?</tr>", re.S)
CELL_HTML = re.compile(r"<t([dh])\b[^>]*>(.*?)</t[dh]>", re.S)


def pay_from_tables(body):
    """(lowest, highest) monthly pay written in the page's tables, else None."""
    found = []
    for table in TABLE_RE.findall(body):
        rows = [CELL_HTML.findall(r) for r in ROW_HTML.findall(table)]
        column = None
        for cells in rows:
            texts = [plain(c) for _, c in cells]
            if not texts:
                continue
            if all(kind == "h" for kind, _ in cells):
                column = next((i for i, t in enumerate(texts)
                               if PAY_LABEL.search(t) and not NOT_PAY_LABEL.search(t)), None)
                continue
            if len(texts) >= 2 and len(texts[0]) < 60 and PAY_LABEL.search(texts[0]) \
                    and not NOT_PAY_LABEL.search(texts[0]):
                found.append(texts[0] + " " + " ".join(texts[1:]))
            elif column is not None and column < len(texts):
                found.append(texts[column])
    text = " ; ".join(found)
    if not text or NOT_MONTHLY.search(text):
        return None
    text = re.sub(r"(?:grade\s*pay|\bGP\b)\D{0,8}[\d,]+", " ", text, flags=re.I)
    amounts = [int(a.replace(",", "")) for a in AMOUNT.findall(text)]
    amounts = [a for a in amounts if 3000 <= a <= 500000 and not 1990 <= a <= 2099]
    return (min(amounts), max(amounts)) if amounts else None


UNDATED_DAYS = 30  # a job without any closing date counts as open this long


KV_TABLE_RE = re.compile(r'<table class="kv-table">(.*?)</table>', re.S)
KV_ROW_RE = re.compile(r"<tr><th>([^<]{2,40})</th><td>(.*?)</td></tr>", re.S)
KEY_POINTS_RE = re.compile(r"<h2>Key Points</h2></div><div class=\"sec-body\"><div[^>]*>(.*?)</div>", re.S)
EMPTY_DESC_RE = re.compile(r"^the official notification does not (?:yet )?(?:specify|mention|give|state|list)", re.I)
DEFAULT_ORG = "Government of India"
NO_PLACE = {"india", "all india", "across india", "various", "multiple", "pan india", "na", "n/a", "-"}
TITLE_TAIL_RE = re.compile(r"\s*(?:recruitment|bharti|vacancy|notification)\b.*$|\s*[-–—:|]\s*(?:apply|walk[\s-]?in|online form|last date).*$", re.I)


def overview_facts(page):
    """Label -> text of the "Job Overview" table that the reader sees."""
    m = KV_TABLE_RE.search(page)
    if not m:
        return {}
    return {plain(k).lower(): plain(v) for k, v in KV_ROW_RE.findall(m.group(1)) if plain(v)}


def job_description(heading, facts, page):
    """Description for Google Jobs made only of what the page shows."""
    parts = ["<p>%s.</p>" % html.escape(heading.rstrip(" .")) if heading else ""]
    rows = [(k, v) for k, v in facts.items() if k not in ("last updated", "official website", "details")]
    if rows:
        parts.append("<ul>%s</ul>" % "".join(
            "<li>%s: %s</li>" % (html.escape(k.title()), html.escape(v)) for k, v in rows))
    points = KEY_POINTS_RE.search(page)
    if points and plain(points.group(1)):
        parts.append("<p>%s</p>" % html.escape(plain(points.group(1))))
    return "".join(parts)


JOB_WORDS = set("""faculty teacher teachers teaching non-teaching staff engineer engineers officer officers
assistant assistants professor professors driver drivers clerk clerks stenographer steno constable peon manager
managers executive executives trainee trainees apprentice apprentices nurse nursing doctor doctors specialist
consultant consultants fellow fellows research project scientist scientists technician technicians attendant
guard operator operators supervisor supervisors special judicial magistrate lecturer lecturers principal
coordinator accountant junior senior various multiple post posts mts gds and messenger worker workers helper
helpers young chief deputy associate data entry jr sr electrical mechanical technical medical
safety programme program field lab laboratory officer-in-charge director asst secretary gr grade
fellowship jco soldier soldiers tradesmen rally sepoy agniveer judge judges additional ad-hoc one year""".split())


ACRONYM_RE = re.compile(r"^[A-Z][A-Z0-9&.-]{1,11}$")
CAMPUS_NAMES = {"IIT", "NIT", "IIM", "IIIT", "AIIMS", "IISER", "NIPER", "ESIC", "NIFT", "KVS", "JNV", "ICAR", "CSIR"}


QUICK_ANSWER_ORG_RE = re.compile(r"Quick answer:\s*(.+?)\s+(?:has|have)\s+(?:announced|released|invited|notified|published)\b")
INTRO_RE = re.compile(r'<div class="short-info">(.*?)</div>', re.S)


def job_organisation(heading, facts, intro=""):
    """Employer name as the page shows it: the overview row, else the heading before the post name."""
    for key in ("organization name", "organisation name", "organization", "board"):
        name = facts.get(key, "")
        if 2 <= len(name) <= 120 and name.lower() not in NO_PLACE and name != DEFAULT_ORG:
            return name
    said = QUICK_ANSWER_ORG_RE.search(intro or "")
    if said and 2 <= len(said.group(1)) <= 120:
        return said.group(1).strip()
    post = facts.get("post name") or facts.get("post") or ""
    if post and post.lower() in heading.lower():
        lead = heading[:heading.lower().find(post.lower())].strip(" -–:,(")
        if 2 <= len(lead) <= 60 and len(lead.split()) <= 6:
            return lead
    lead = re.split(r"\s+(?:recruitment|bharti|vacancy|notification|online form|walk[\s-]?in|20\d\d)\b",
                    heading, 1, flags=re.I)[0].strip(" -–:")
    if lead == heading:
        return ""
    words = []
    tokens = lead.split()
    if ACRONYM_RE.match(tokens[0]) and tokens[0].upper() not in CAMPUS_NAMES:
        keep = 1  # "BHEL Rajbhasha Anuvadak" -> "BHEL", "MD SGM" stays
        while keep < len(tokens) and ACRONYM_RE.match(tokens[keep]):
            keep += 1
        tokens = tokens[:keep]
    for word in tokens:
        if word.lower().strip("(),.") in JOB_WORDS:
            break
        words.append(word)
    name = " ".join(words).strip(" -–:,(")
    if 2 <= len(name) <= 70 and len(words) <= 8:
        return name
    if "," in lead:  # "Deputy Commissioner Office, Bellary Technical Programmer"
        first = lead.split(",", 1)[0].strip()
        if 2 <= len(first) <= 60 and len(first.split()) <= 6:
            return first
    return ""


def job_title(heading, facts):
    """Google wants the job title, not "Recruitment 2026 - Apply Online"."""
    post = facts.get("post name") or facts.get("post") or ""
    if 3 <= len(post) <= 110 and post.lower() not in NO_PLACE:
        return post
    for_posts = re.search(r"\bfor\s+(?:\d[\d,]*\s+)?(.+?)(?:\s+(?:posts?|vacanc(?:y|ies)))?(?:\s*[-–(|].*)?$", heading, re.I)
    if for_posts and len(for_posts.group(1)) >= 3 and for_posts.group(1).lower() not in ("posts", "post", "various posts", "vacancies"):
        return for_posts.group(1).strip(" ,")
    short = TITLE_TAIL_RE.sub("", heading).strip(" -–:,")
    return short if len(short.split()) >= 2 else heading


def fix_job(job, visible, heading, pay, shown, facts=None, page=""):
    """Return (new JobPosting or None, closed date or None)."""
    facts = facts or {}
    valid = str(job.get("validThrough") or "")[:10]
    if shown and shown != valid:
        valid = shown
        job["validThrough"] = shown + "T23:59:00+05:30"
        job.pop("applicationDeadline", None)
    posted = str(job.get("datePosted") or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", valid):
        if valid < TODAY:
            return None, valid
        if not shown and not date_shown(valid, visible):
            try:
                backfilled = datetime.date.fromisoformat(posted) + datetime.timedelta(days=60)
            except ValueError:
                backfilled = None
            if valid.endswith("-12-31") or valid == str(backfilled):
                job.pop("validThrough", None)
                job.pop("applicationDeadline", None)
    oldest = datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=UNDATED_DAYS)
    if not job.get("validThrough") and posted < oldest.isoformat():
        return None, None  # nothing on the page says it is still open

    digits = digits_of(visible)
    # Salary comes only from the pay rows of the notification tables on this page.
    if pay:
        job["baseSalary"] = {"@type": "MonetaryAmount", "currency": "INR",
                             "value": {"@type": "QuantitativeValue", "minValue": pay[0],
                                       "maxValue": pay[1], "unitText": "MONTH"}}
    else:
        job.pop("baseSalary", None)

    # A job cannot have been posted in the future (the application start date was used).
    if str(job.get("datePosted") or "")[:10] > TODAY:
        job["datePosted"] = TODAY + "T00:00:00+05:30"
    if "dateModified" in job and str(job["dateModified"])[:10] < str(job.get("datePosted") or "")[:10]:
        job["dateModified"] = job["datePosted"]

    low = heading.lower()
    if re.search(r"\bapprentice", low):
        job["employmentType"] = "INTERN"
    elif re.search(r"\bpart[\s-]?time\b", low):
        job["employmentType"] = "PART_TIME"
    elif re.search(r"\bcontract(?:ual)?\b", low):
        job["employmentType"] = "CONTRACTOR"

    organisation = (job.get("hiringOrganization") or {}).get("name")
    slug = str(job.get("url") or "").rstrip("/").rsplit("/", 1)[-1]
    if "identifier" not in job and organisation and slug:
        job["identifier"] = {"@type": "PropertyValue", "name": organisation, "value": slug}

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
        if (address.get("addressRegion") == "Delhi" and "delhi" not in heading.lower()
                and "delhi" not in facts.get("job location", "").lower()):
            del address["addressRegion"]
            if address.get("addressLocality") == "Delhi":
                del address["addressLocality"]

    # Employer, title, description and place: only what the page shows.
    org = job.get("hiringOrganization") if isinstance(job.get("hiringOrganization"), dict) else {}
    if heading and (not org.get("name") or org.get("name") == DEFAULT_ORG):
        intro = INTRO_RE.search(page)
        name = job_organisation(heading, facts, plain(intro.group(1)) if intro else "")
        if name:
            org = dict(org, **{"@type": "Organization", "name": name})
            job["hiringOrganization"] = org
            if isinstance(job.get("identifier"), dict):
                job["identifier"]["name"] = name
    if heading:
        job["title"] = job_title(heading, facts)
    desc = plain(str(job.get("description") or ""))
    if heading and (len(desc) < 150 or EMPTY_DESC_RE.match(desc)):
        job["description"] = job_description(heading, facts, page)
    place = facts.get("job location", "")
    loc = job.get("jobLocation")
    if place and place.lower() not in NO_PLACE and isinstance(loc, dict) and isinstance(loc.get("address"), dict):
        address = loc["address"]
        if not address.get("addressRegion") and not address.get("addressLocality"):
            bits = [b.strip() for b in place.split(",") if b.strip()]
            if len(bits) <= 3 and all(len(b) <= 40 for b in bits):
                address["addressRegion"] = bits[-1]
                if len(bits) > 1:
                    address["addressLocality"] = bits[0]
        if address.get("addressLocality") and address.get("addressLocality") == address.get("addressRegion"):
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
    pay = pay_from_tables(body)
    shown = closing_date(page) if "JobPosting" in page else None
    h1 = H1_RE.search(page)
    heading = plain(h1.group(1)) if h1 else ""  # not the title: it is rewritten later

    def block(m):
        try:
            node = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(node, dict):
            return m.group(0)
        before = json.dumps(node, sort_keys=True)
        kind = node.get("@type")
        for key in ("description", "text"):
            if isinstance(node.get(key), str) and filled_in(node[key]):
                node[key] = keep_proven(node[key], notification_figures(page)).strip() or heading
        if kind == "JobPosting":
            node, closed = fix_job(node, visible, heading, pay, shown, overview_facts(page), page)
            if closed:
                return '<!--TSJ_CLOSED "validThrough":"%s"-->\n' % closed
            if not node:
                return ""
        elif kind == "FAQPage":
            asked = [q for q in node.get("mainEntity") or []
                     if isinstance(q, dict) and squash(plain(str(q.get("name", "")))) in seen
                     # Google rejects a Question with an empty acceptedAnswer.text (SEO audit 2026-12-16)
                     and isinstance(q.get("acceptedAnswer"), dict)
                     and plain(str(q["acceptedAnswer"].get("text") or "")).strip()]
            figures = notification_figures(page)
            asked = [q for q in asked if not unproven(json.dumps(q, ensure_ascii=False), figures)]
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
AI_SPAN_RE = re.compile(r"(<!-- tsj-ai-enriched -->)(.*?)(<!-- tsj-ai-enriched -->)", re.S)
CARD_HTML = re.compile(r'<section class="sec-card">(?:(?!</section>).)*</section>', re.S)
FAQ_ITEM_RE = re.compile(r'<div class="faq-item"(?:(?!<div class="faq-item"|</section>|<!-- TSJ_AI_FAQ_END).)*', re.S)
FAQ_HEAD = re.compile(r"<h2[^>]*>[^<]*(?:FAQ|Frequently Asked)", re.I)
TEXT_RE = re.compile(r">([^<>]*\d[^<>]*)<")
SENTENCE_RE = re.compile(r"(?<=[.!?।])(?<!Rs\.)(?<!rs\.)(?<!RS\.)(?<!No\.)(?<!Dr\.)\s+")
SALARY_WORD = re.compile(r"salary|\bpay[\s-]*(?:scale|band|level|range)|stipend|remuneration|honorarium|package|वेतन", re.I)
PAY_RANGE = re.compile(r"(?<![\d,.])(\d{2,3},?\d{3}|\d,\d{2},\d{3})\D{1,45}?(\d{2,3},?\d{3}|\d,\d{2},\d{3})(?![\d,]*\d)")


def filled_in(text):
    """Ranges the generator filled in: a fixed default, or a top of 2 or 2.5 times the first figure."""
    found = []
    # Several scales in one text come from a notification (years and post counts are not scales).
    several = sum(int(n.replace(",", "")) >= 10000 for n in AMOUNT.findall(text)) >= 4
    for m in PAY_RANGE.finditer(text):
        low, high = (int(n.replace(",", "")) for n in m.groups())
        if (low, high) == (21700, 69100):
            # That is the real Level 3 scale; a text that names the level is genuine.
            if not several and not re.search(r"level|लेवल", text, re.I):
                found.append((low, high))
        elif (low, high) == (18000, 92300) or (low >= 10000 and not several and high in (low * 2, low * 2.5)):
            found.append((low, high))
    return found


def notification_figures(page):
    """Digits of the text that came from the notification: no AI sections, FAQ or intro."""
    body = AI_SPAN_RE.sub(" ", page[page.find("</head>") + 1:])
    cards = [c for c in CARD_HTML.findall(body) if not FAQ_HEAD.search(c)]
    heads = re.findall(r'<h1\b.*?</h1>|<div class="stat-val".*?</div>', body, re.S)
    return digits_of(plain(" ".join(cards + TABLE_RE.findall(body) + heads)))


# Vacancies, fee, age and dates: the AI text wrote "21-30 saal" or "fee Rs. 500" from habit.
FACT_WORD = re.compile(r"vacanc|\bposts?\b|\bfees?\b|\bage\b|years old|\bsaal\b|last date|deadline|apply by|\bdate\b|"
                       r"₹|\bRs\b|रिक्ति|शुल्क|आयु|तिथि|पद", re.I)
FACT_NUMBER = re.compile(r"(?<![\w.,/])\d[\d,]*(?![\w/%+]|\s*(?:%|percent|marks|minutes|questions|wpm))")


def made_up_fact(sentence, figures):
    """Does this sentence give a vacancy count, fee, age or date figure the notification does not?"""
    if not FACT_WORD.search(sentence):
        return False
    numbers = [int(n.replace(",", "")) for n in FACT_NUMBER.findall(sentence)]
    return any(n >= 10 and not 2015 <= n <= 2035 and not has_number(n, figures) for n in numbers)


def unproven(text, figures, any_amount=False):
    """Does this text give a pay figure that the notification does not?"""
    if any(not has_number(n, figures) for pair in filled_in(text) for n in pair):
        return True
    if any_amount and any(made_up_fact(s, figures) for s in SENTENCE_RE.split(text)):
        return True
    if any_amount and SALARY_WORD.search(text):
        for amount in AMOUNT.findall(text):
            value = int(amount.replace(",", ""))
            if 3000 <= value <= 500000 and not 1990 <= value <= 2099 and not has_number(value, figures):
                return True
    return False


def keep_proven(text, figures, any_amount=False):
    """The text without the sentences that give an unproven pay figure."""
    if not unproven(text, figures, any_amount):
        return text
    return " ".join(s for s in SENTENCE_RE.split(text) if not unproven(s, figures, any_amount))


def drop_made_up_salary(page):
    """Remove pay figures that the AI text, FAQ, intro or description made up."""
    if 'class="detail-h1"' not in page:
        return page
    ai = "tsj-ai-enriched" in page
    if not ai and "Salary Insights" not in page and not PAY_RANGE.search(page):
        return page
    figures = notification_figures(page)

    def clean_text(m, any_amount=False):
        return ">" + html.escape(keep_proven(html.unescape(m.group(1)), figures, any_amount), quote=False) + "<" \
            if unproven(html.unescape(m.group(1)), figures, any_amount) else m.group(0)

    def card(m):
        new = TEXT_RE.sub(lambda t: clean_text(t, True), m.group(0))
        if new == m.group(0):
            return new
        # nothing left under the heading: drop the card
        return new if plain(re.sub(r"<h2.*?</h2>", " ", new, flags=re.S)) else ""

    page = SALARY_SECTION_RE.sub(lambda m: "" if unproven(plain(m.group(0)), figures, True) else m.group(0), page)
    def ai_text(m):
        # A question goes together with its answer; after that single sentences are checked.
        text = FAQ_ITEM_RE.sub(lambda q: closing_tags(q.group(0)) if unproven(plain(q.group(0)), figures, True)
                               else q.group(0), m.group(2))
        return m.group(1) + CARD_HTML.sub(card, text) + m.group(3)

    page = AI_SPAN_RE.sub(ai_text, page)
    page = FAQ_ITEM_RE.sub(lambda m: closing_tags(m.group(0)) if unproven(plain(m.group(0)), figures) else m.group(0), page)

    # Intro lines above the first section, and the description tags.
    start, first = page.find("</head>"), page.find('<section class="sec-card"')
    if start < first:
        page = page[:start] + TEXT_RE.sub(clean_text, page[start:first]) + page[first:]

    def meta(m):
        text = html.unescape(m.group(2))
        if not unproven(text, figures):
            return m.group(0)
        left = keep_proven(text, figures)
        h1 = H1_RE.search(page)
        if len(left) < 50 and h1:
            left = plain(h1.group(1)).rstrip(" .-–") + ". Eligibility, last date, selection process and official links."
        return m.group(1) + html.escape(left, quote=True) + m.group(3)

    return META_TEXT_RE.sub(meta, page)


META_TEXT_RE = re.compile(r'(<meta\s+(?:name|property)="(?:og:|twitter:)?description"\s+content=")([^"]*)(")')


def closing_tags(item):
    """What must stay when a FAQ item is removed: closing tags that belong to its parents."""
    extra = item.count("</div>") - item.count("<div")
    return "</div>" * max(0, extra)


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


def _forced_gone():
    out, on = set(), False
    try:
        for line in open("_gone_urls.txt", encoding="utf-8", errors="ignore"):
            line = line.strip()
            if line.startswith("# == GSC-cleared 410"):
                on = True
            elif not line:
                on = False
            elif on:
                out.add(line)
    except OSError:
        pass
    return out


FORCED_GONE = _forced_gone()


def exists(path):
    if path in FORCED_GONE or path.rstrip("/") + "/" in FORCED_GONE:
        return False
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


def shorten(text, limit):
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0]
        text = re.sub(r"(?:\s+(?:for|and|of|the|to|in|at|with|&|-|–))+$", "", text)
    return text.rstrip(" ,-–|:")


def words_of(text):
    return {w for w in re.split(r"\W+", text.lower()) if len(w) > 2}


PAGE_TYPES = ("admit card", "time table", "result", "answer key", "syllabus", "merit list", "cut off", "admission")
DANGLING_RE = re.compile(r"(?:\s+(?:for|and|of|the|to|in|on|at|by|with|apply|online|offline|&)|\s*[-–—:,(])\s*$", re.I)
APPLY_FOR_RE = re.compile(r"\s*[-–—:]\s*apply\s+(?:online|offline|now)?\s*for\s+", re.I)
APPLY_TAIL_RE = re.compile(r"\s*[-–—:]\s*(?:apply\s+(?:online|offline|now)|online form|walk[\s-]?in)\s*$", re.I)


def page_types(text):
    low = text.lower().replace("timetable", "time table").replace("cut-off", "cut off")
    return {t for t in PAGE_TYPES if t in low}


# First word of a two-word phrase ("Admit Card", "Answer Key"): a title must not end on it.
PHRASE_HEAD_RE = re.compile(r"\s+(?:admit|answer|last|merit|seat|score|cut|walk)\s*$", re.I)
NEWS_RE = re.compile(r"\b(?:admit card|result|answer key|exam|score|cut ?off|merit|interview|syllabus|counselling)\b", re.I)


def fit_title(text, limit=None):
    """SEO system (2026-12-16): keep a <title> within TITLE_MAX without a broken ending.
    Drops the site name, then "Recruitment" before the year on result/admit/answer-key pages,
    then cuts at a word and removes any dangling joiner or phrase head ("... 2026 Admit")."""
    limit = limit or TITLE_MAX
    if len(text) <= limit:
        return _trim_dangling(text)
    if text.endswith(BRAND):
        text = text[:-len(BRAND)]
    if len(text) > limit and NEWS_RE.search(text):
        text = re.sub(r"\s+Recruitment(?=\s+20\d\d\b)", "", text, 1)
    if len(text) <= limit:
        return _trim_dangling(text)
    return _trim_dangling(shorten(text, limit))


def _trim_dangling(text):
    """Drop a dangling joiner / phrase head at the end ("... Declared on", "... 2026 Admit").
    The site name suffix is kept as it is."""
    brand = text.endswith(BRAND)
    if brand:
        text = text[:-len(BRAND)]
    while " " in text and (DANGLING_RE.search(text) or PHRASE_HEAD_RE.search(text)):
        text = text.rsplit(" ", 1)[0].rstrip(" ,-–|:(")
    return text + BRAND if brand else text


# A cut-off title end: a joiner word / punctuation, or a phrase head (crawler warning + fix trigger).
CUT_END_RE = re.compile(r"(?:\s+(?:for|and|of|the|to|in|on|with|&|&amp;)|\s*[-–—:,(|])\s*$", re.I)


def weak_title(bare, heading):
    """A title cut short, ending mid-phrase, or naming another kind of page than the heading."""
    bare = " ".join(bare.split()).rstrip(" |")
    if not bare or not heading:
        return False
    if DANGLING_RE.search(bare) or PHRASE_HEAD_RE.search(bare):
        return True
    if page_types(heading) and page_types(bare) - page_types(heading):
        return True
    return heading.lower().startswith(bare.lower()) and len(heading) - len(bare) > 15 and len(bare) < 50


def title_from_heading(heading):
    """"X Recruitment 2026 – Apply Online for 10 Y Posts" -> "X Recruitment 2026: 10 Y Posts"."""
    text = APPLY_FOR_RE.sub(": ", heading, 1)
    text = APPLY_TAIL_RE.sub("", text)
    text = re.sub(r"\s+and\s+more\s+posts\b", " Posts", text, flags=re.I)
    return shorten(text, 75)


def fix_title(page):
    title = TITLE_RE.search(page)
    if not title:
        return page
    old = " ".join(html.unescape(title.group(2)).split())
    new = old
    h1 = H1_RE.search(page)
    if h1 and filled_in(old) and unproven(old, notification_figures(page)):
        new = shorten(plain(h1.group(1)), 70)
    # A job page whose title shares little with its heading carries a generic, repeated title.
    if h1 and 'class="detail-h1"' in page:
        heading = plain(h1.group(1))
        wanted = words_of(shorten(heading, 70))
        generic = re.match(r"Government of India\b.*Recruitment", old)
        if wanted and (generic or len(wanted & words_of(old)) < len(wanted) / 2):
            new = shorten(heading, 70)
            if len(new) + len(BRAND) <= 65:
                new += BRAND
    # Cut-off ("... 2026 – Apply") or wrong-type ("Admit Card" over a "Time Table" page) titles
    # take the heading instead; cut-off titles were also the main source of duplicate titles.
    if h1 and 'class="detail-h1"' in page and new == old:
        heading = plain(h1.group(1))
        if weak_title(old.replace(BRAND, ""), heading):
            new = title_from_heading(heading)
            if len(new) + len(BRAND) <= 65:
                new += BRAND
    # SEO_REPORT 2026-12-17: broken char ("\ufffd" from a bad en dash) or a dangling end
    # ("... Declared on", "... 2026,") on pages without the detail-h1 template: take the h1.
    bare = new[:-len(BRAND)] if new.endswith(BRAND) else new
    if h1 and new == old and ("\ufffd" in bare or DANGLING_RE.search(bare) or PHRASE_HEAD_RE.search(bare)):
        heading = plain(h1.group(1)).replace("\ufffd", "-").strip(" ,;:-–")
        if heading and "\ufffd" not in heading:
            new = fit_title(title_from_heading(heading))
            if len(new) + len(BRAND) <= 65:
                new += BRAND
    # Long titles: the site name is the part Google can do without.
    if len(new) > 65 and new.endswith(BRAND):
        new = new[:-len(BRAND)]
    # SEO system (2026-12-16): hard length limit, cut at a word (no dangling "for"/"&").
    if len(new) > TITLE_MAX:
        new = fit_title(new)
    if new == old:
        return page
    return page[:title.start(2)] + html.escape(new, quote=False) + page[title.end(2):]


TITLE_MAX = 70   # SEO system: <title> length limit
DESC_MAX = 160   # SEO system: meta description length limit
DESC_RE = re.compile(r'(<meta\s+name="description"\s+content=")([^"]*)(")')
TAIL = "apply links on Top Sarkari Jobs."


def stat(page, label):
    m = re.search(r'<div class="stat-val"[^>]*>([^<]*)</div>\s*<div class="stat-lbl">%s</div>' % label, page)
    value = plain(m.group(1)) if m else ""
    return "" if value in ("", "—", "-") else value


def fix_description(page):
    desc = DESC_RE.search(page)
    h1 = H1_RE.search(page)
    title = TITLE_RE.search(page)
    if not desc and h1 and title and 'name="description"' not in page:
        # SEO system (2026-12-16): missing description is built from the page's own heading
        text = shorten(plain(h1.group(1)).rstrip(" .-–") + ". Eligibility, last date, fee, selection process and official links.", DESC_MAX)
        return page[:title.end()] + '\n<meta name="description" content="%s">' % html.escape(text, quote=True) + page[title.end():]
    if not desc or not h1:
        return page
    old = html.unescape(desc.group(2)).strip()
    heading = plain(h1.group(1))
    # SEO system (2026-12-16): any page, description over the limit is cut at a word.
    if len(old) > DESC_MAX:
        cut = shorten(old, DESC_MAX - 1).rstrip(" ,;:") + "."
        return page[:desc.start(2)] + html.escape(cut, quote=True) + page[desc.end(2):]
    if 'class="detail-h1"' in page:
        if len(old) >= 110 and not old.startswith("The official notification does not"):
            return page
        new = heading.rstrip(" .-–") + "."
        for label, text in (("Vacancies", "Vacancies"), ("Last Date", "Last date")):
            if stat(page, label):
                new += " %s: %s." % (text, stat(page, label))
        new += " Eligibility, age limit, fee, selection process and official links."
    else:
        if len(old) >= 110 or TAIL in old:
            return page
        new = "%s Latest %s updates with last date, eligibility and %s" % (old, heading, TAIL)
        new = new.strip()
    new = shorten(new, 170)
    if new == old:
        return page
    return page[:desc.start(2)] + html.escape(new, quote=True) + page[desc.end(2):]


EXTRA_H1_RE = re.compile(r"<h1\b([^>]*)>(.*?)</h1>", re.S)


def one_h1(page):
    """SEO system (2026-12-16): a page keeps its first <h1>; later ones become <h2>."""
    if page.count("<h1") < 2:
        return page
    seen = []

    def demote(m):
        if not seen:
            seen.append(1)
            return m.group(0)
        return "<h2%s>%s</h2>" % (m.group(1), m.group(2))
    return EXTRA_H1_RE.sub(demote, page)


def fix_head(page):
    """hreflang must name the canonical address; every indexable page needs one H1."""
    page = one_h1(page)
    canon = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', page)
    if canon:
        page = re.sub(r'(<link[^>]*\bhreflang="[^"]*"[^>]*\bhref=")[^"]*(")',
                      lambda m: m.group(1) + canon.group(1) + m.group(2), page)
    title = TITLE_RE.search(page)
    if title and "<h1" not in page and 'content="noindex' not in page and '<main id="main">' in page:
        name = plain(title.group(2)).replace(BRAND.strip(), "").rstrip(" |")
        page = page.replace('<main id="main">', '<main id="main">\n<h1 style="font-size:1.15rem;margin:12px 16px">'
                            "%s</h1>" % html.escape(name, quote=False), 1)
    return page


FACTS_FILE = "data/job-facts.json"
FACTS_RE = re.compile(r"<!--TSJ_FACTS-->.*?<!--/TSJ_FACTS-->", re.S)
JOB_URL_RE = re.compile(r'"@type": "JobPosting".*?"url": "[^"]*/jobs/([^"/]+)/"', re.S)


def load_facts():
    try:
        with open(FACTS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


FACTS = load_facts()


# Details a job page should give: (row title, question, how the page or the notification says it).
# [^#] keeps a match inside one section of own_text().
DETAILS = {
    "age": ("Age Limit", "What is the age limit?",
            re.compile(r"\bage\b[^#]{0,120}?(?:\d\d|(?:twenty|thirty|forty|fifty|sixty)\b)|\d\d\s*(?:years?|yrs)[^#]{0,40}\bage\b|no (?:upper )?age|\bage limit\W{0,4}(?:is )?(?:not applicable|as per)|आयु[^#]{0,80}\d\d", re.I)),
    "fee": ("Application Fee", "What is the application fee?",
            re.compile(r"\bfees?\b(?! online, if)[^#]{0,120}?(?:\d{2,}|\bnil\b|\bno\b|exempt|\bfree\b)|\bno (?:application |exam\w* )?fee|शुल्क[^#]{0,80}\d", re.I)),
    "qualification": ("Qualification", "What qualification is required?",
                      re.compile(r"qualification|\bdegree\b|diploma|\bpass(?:ed)?\b|graduat|matric|\bM\.?\s?Sc|\bB\.?\s?Tech|"
                                 r"\bMBBS|\bMD\b|\bPh\.?\s?D|\bITI\b|योग्यता|उत्तीर्ण", re.I)),
    "selection": ("Selection Process", "How will candidates be selected?",
                  re.compile(r"interview|written (?:test|exam)|\bmerit\b|shortlist|skill test|selected (?:through|on|based|via)|"
                             r"computer based test|scrutiny|screening|physical (?:test|efficiency|standard)|medical (?:fitness )?exam|साक्षात्कार|मेरिट|लिखित परीक्षा", re.I)),
}
NOT_GIVEN = re.compile(r"(?:does|do) not (?:specify|mention|give|print|state)[^.#]*", re.I)


def own_text(page):
    """What the page says itself: no AI sections, no FAQ, no box from the PDF. Sections are split by #."""
    body = FACTS_RE.sub(" ", AI_SPAN_RE.sub(" ", HIDDEN_RE.sub(" ", page[page.find("</head>") + 1:])))
    return " # ".join(plain(c).replace("#", " ") for c in CARD_HTML.findall(body) if not FAQ_HEAD.search(c))


def missing_details(page):
    """Details this page does not give. "The notification does not specify the fee" counts as given."""
    text = own_text(page)
    silent = " ".join(NOT_GIVEN.findall(text)).lower()
    return [k for k, (_, _, says) in DETAILS.items() if k not in silent and not says.search(text)]


def rupees(amount):
    """25500 -> Rs. 25,500 (Indian grouping)."""
    digits = str(amount)
    head, tail = digits[:-3], digits[-3:]
    head = re.sub(r"(?<=\d)(?=(?:\d\d)+$)", ",", head)
    return "Rs. " + (head + "," if head else "") + tail


def show_facts(page):
    """Put salary and address read from the official PDF on the page, so the schema matches it."""
    job = JOB_URL_RE.search(page)
    facts = FACTS.get(job.group(1)) if job else None
    if not facts or not any(facts.get(k) for k in ("salary", "address", "lines")):
        return page
    bare = FACTS_RE.sub("", page)
    rows = []
    # A salary table already on the page wins over the PDF reading.
    if facts.get("salary") and not pay_from_tables(bare):
        low, high = facts["salary"]
        amount = rupees(low) if low == high else "%s - %s" % (rupees(low), rupees(high))
        rows.append(("Pay Scale", amount + " per month"))
    address = facts.get("address")
    if address:
        parts = [address["street"], address.get("city"), address.get("state")]
        rows.append(("Office Address", ", ".join(x for x in parts if x) + " - " + address["pin"]))
    questions = {"Pay Scale": "What is the monthly pay for this recruitment?",
                 "Office Address": "What is the address of the recruiting office?"}
    lines = facts.get("lines") or {}
    for key in missing_details(bare) if lines else ():
        if lines.get(key):
            rows.append((DETAILS[key][0], lines[key]))
            questions[DETAILS[key][0]] = DETAILS[key][1]
    if not rows:
        return page
    faqs = "".join('<p style="padding:8px 14px 0;margin:0"><strong>%s</strong><br>%s, as written in the official '
                   "notification.</p>" % (questions[k], html.escape(v.rstrip(" .;"), quote=False)) for k, v in rows)
    box = ('<!--TSJ_FACTS--><section class="sec-card"><div class="sec-head"><h2>From the Official Notification</h2></div>'
           '<div class="sec-body"><table class="kv-table">%s</table>%s<p style="padding:8px 14px;margin:0">'
           '<a href="%s" target="_blank" rel="noopener noreferrer">Official notification (PDF)</a></p></div></section>'
           "<!--/TSJ_FACTS-->") % (
        "".join("<tr><th>%s</th><td>%s</td></tr>" % (k, html.escape(v, quote=False)) for k, v in rows),
        faqs, html.escape(facts["pdf"], quote=True))
    if FACTS_RE.search(page):
        return FACTS_RE.sub(lambda m: box, page, count=1)
    return page.replace('<section class="sec-card"', box + '<section class="sec-card"', 1)


def add_address(page):
    """Copy the shown office address into JobPosting."""
    shown = FACTS_RE.search(page)
    job = JOB_URL_RE.search(page)
    address = (FACTS.get(job.group(1)) or {}).get("address") if job else None
    if not shown or not address or "Office Address" not in shown.group(0):
        return page

    def block(m):
        try:
            node = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(node, dict) or node.get("@type") != "JobPosting":
            return m.group(0)
        place = node.get("jobLocation")
        if not isinstance(place, dict):
            return m.group(0)
        target = place.setdefault("address", {"@type": "PostalAddress", "addressCountry": "IN"})
        target.update({"streetAddress": address["street"], "postalCode": address["pin"]})
        if address.get("city"):
            target["addressLocality"] = address["city"]
        if address.get("state"):
            target["addressRegion"] = address["state"]
        place["address"] = dict(sorted(target.items()))  # same order on every run
        text =json.dumps(node, ensure_ascii=False).replace("</", "<\\/")
        return '<script type="application/ld+json">%s</script>\n' % text

    return LD_RE.sub(block, page)


AI_MARKER = "<!-- tsj-ai-enriched -->"
AI_NOTE = ('<p class="ai-note" style="margin:10px 14px 4px;font-size:.82rem;color:#475569">Neeche ki jaankari AI ki '
           "madad se likhi gayi hai. Apply karne se pehle official notification zaroor dekhein.</p>\n")


def label_ai_text(page):
    """One visible line above the first AI-written section."""
    bare = page.replace(AI_NOTE, "")
    at = bare.find(AI_MARKER)
    span = AI_SPAN_RE.search(bare)
    if at < 0 or not span or not plain(span.group(2)):
        return bare
    return bare[:at] + AI_NOTE + bare[at:]


MODE_RE = re.compile(r'(<div class="stat-val"[^>]*>)\s*Online\s*(</div>\s*<div class="stat-lbl">Apply Mode</div>)')


def fix_apply_mode(page):
    """"Online" was the default in the Apply Mode box, also on pages headed "Apply Offline"."""
    h1 = H1_RE.search(page)
    heading = plain(h1.group(1)) if h1 else ""
    if re.search(r"\bonline\b", heading, re.I):
        return page
    mode = "Offline" if re.search(r"\bapply offline\b", heading, re.I) else \
        "Walk-in" if re.search(r"\bwalk[\s-]?in\b", heading, re.I) else ""
    return MODE_RE.sub(r"\g<1>%s\2" % mode, page) if mode else page


# Claims nobody can check ("No.1", "100% verified", "bumper") in headings, schema and share texts.
CLAIMS = [(old, new) for a, b in (
    ("💡 100% Daily Verified Updates & Bumper Recruitment Notices", "💡 Roz naye updates"),
    ("Various Posts (Bumper Bharti)", "Various Posts"),
    ("Vacancies: Bumper Openings (Various Posts)", "Vacancies: Various Posts"),
    ("Vacancies: Bumper Openings", "Vacancies: Various Posts"),
    ("India's No.1 Sarkari Jobs Portal", "Sarkari Jobs Information Portal"),
    ("compiling verified government-job updates", "compiling government-job updates"),
) for old, new in ((a, b), (html.escape(a, quote=False), b), (html.escape(a), b), (quote(a, safe=""), quote(b, safe="")))]


def drop_claims(page):
    for old, new in CLAIMS:
        if old in page:
            page = page.replace(old, new)
    return page


def fix(page):
    page = label_ai_text(drop_made_up_salary(show_facts(fix_apply_mode(drop_claims(page)))))
    page = fix_links(fix_schema(page))
    page = add_address(page)
    return fix_description(fix_title(fix_head(page)))
