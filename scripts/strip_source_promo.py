#!/usr/bin/env python3
"""
Remove text that the scrapers copy from the source sites but that is not job information:
their own promotions, quiz boxes, "save this job" widgets, "more jobs for you" lists,
disclaimers that name the source site, and links to the source site's profile pages.
Also drops a few generic AI filler sentences that repeat on hundreds of pages.

The job facts themselves (dates, posts, fees, links to official sites) are not touched.
Safe to run again and again. Called from clean_pages.py; can also run alone:

  python3 scripts/strip_source_promo.py FILE...     (prints how many pages changed)
"""
import html
import json
import re
import sys

# Names of the source sites. A sentence that names one of them is not about the job.
BRANDS_RE = re.compile(r"free\s*job\s*alert|sarkari\s*result\s*shine|sarkari\s*network|sarkariresults?\.|"
                       r"sarkari\s*result\s*®|sarkari\.network|"
                       r"sarkari\s*result\s+(?:telegram|whatsapp|channel|mobile|android|ios|app)\b", re.I)

# What a scraper leaves after it cut a source name out of a sentence
# ("always visit , the official website for in India ().") — the rest says nothing.
RESIDUE_RE = re.compile(r"always\s+visit\s*,|official\s+website\s+(?:for|of)\s+(?:in\s+india|®|for\s+the)|"
                        r"\(\s*since\s+20\d\d\s*\)|\(\s*\)\s*[.–-]*\s*$", re.I)

# Everything from one of these to the end of the same text is a copied site widget.
CUT_RE = re.compile(
    r"Save this job and get a last-date reminder"
    r"|FREEJOBALERT\s*DAILY\s*QUIZ"
    r"|Never Miss an Update from FreeJobAlert"
    r"|Have a question about this job\? Ask about"
    r"|Preparing for this exam\? Practise free on FreeJobAlert", re.I)

# Generic AI sentences seen on hundreds of pages; they say nothing about the job.
FILLER_RE = re.compile(
    r"^(?:reading the official document is important to ensure"
    r"|the notification also includes important dates and selection process details"
    r"|the notification contains complete details about vacancy distribution)", re.I)

SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
TEXT_RE = re.compile(r">([^<>]+)<")
SCRIPT_RE = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>)", re.S | re.I)
# Links that point at a source site or its PDF mirror / CDN. Host-based, so a new
# mirror of the same brand (doc.sarkariresults.org.in, sarkariresultshine.b-cdn.net)
# is caught too. Same pattern as generate_all.py _BLOCKED_HOST_RE.
SOURCE_HOST = (r"(?:https?://(?:[^/?#\"'\s]*[.@])?(?:[a-z0-9-]*(?:sarkariresult|freejobalert|sarkarinetwork)"
               r"[a-z0-9-]*\.[a-z0-9.-]+|sarkari\.network)(?=[:/?#\"'\s]|$)"
               # a source brand's social profile (profile.google.com/@freejobalertupdates, t.me/...)
               r"|https?://[^/?#\"'\s]+/@?(?:freejobalert|sarkariresult|sarkarinetwork)[a-z0-9_.-]*)")
SOURCE_HOST_RE = re.compile(SOURCE_HOST, re.I)
_SRC_KEYS = ("sarkari", "freejobalert", "free job alert")
# a whole link button / row that points at a source host
SOURCE_BTN_RE = re.compile(
    r'<a\b[^>]*href="' + SOURCE_HOST + r'[^"]*"[^>]*class="[^"]*(?:lnk-btn|apply-cta-link)[^"]*"[^>]*>.*?</a>'
    r'|<a\b[^>]*class="[^"]*(?:lnk-btn|apply-cta-link)[^"]*"[^>]*href="' + SOURCE_HOST + r'[^"]*"[^>]*>.*?</a>', re.S | re.I)
# any other anchor to a source host: keep the visible text, drop the link
SOURCE_A_RE = re.compile(r'<a\b[^>]*href="' + SOURCE_HOST + r'[^"]*"[^>]*>(.*?)</a>', re.S | re.I)
LINK_ROW_RE = re.compile(
    r'<div class="lk-row"><span class="lk-label">([^<]*)</span><a href="([^"]*)"[^>]*>.*?</a></div>\n?', re.S)
EMPTY_RE = re.compile(
    r'<div class="inst-box"><i[^>]*></i><span>\s*</span></div>'
    r'|<div style="margin:10px 14px;[^"]*">\s*</div>'
    r'|<p>\s*</p>|<li>\s*</li>')
# Source site's own promo rows in link tables ("Join WhatsApp | Click Here").
# Exact label only, so our own "Join WhatsApp Channel" button is not touched.
PROMO_LABEL = (r"(?:join\s+(?:our\s+)?(?:whatsapp|telegram)(?:\s+(?:group|channel))?"
               r"|download\s+(?:our\s+|the\s+)?(?:mobile\s+)?app|install\s+(?:the\s+)?app"
               r"|follow\s+us(?:\s+on\s+\w+)?)")
PROMO_LABEL_RE = re.compile(r"^\s*" + PROMO_LABEL + r"\s*:?\s*$", re.I)
PROMO_HTML_RE = re.compile(
    r"<li>\s*" + PROMO_LABEL + r"\s*</li>"
    r"|<tr>\s*<td[^>]*>\s*" + PROMO_LABEL + r"\s*</td>.*?</tr>"
    r'|<div class="lk-row"><span class="lk-label">\s*' + PROMO_LABEL + r"\s*</span>.*?</div>\n?",
    re.S | re.I)
# promo labels glued into a text run ("... Official Website Join WhatsApp Join Telegram Download App")
PROMO_RUN_RE = re.compile(r"(?:\s*\|?\s*(?:join\s+(?:whatsapp|telegram)|download\s+app)\b){2,}\s*"
                          r"|\s*\b(?:join\s+(?:whatsapp|telegram)|download\s+app)\s*$", re.I)
_PROMO_KEYS = ("join whatsapp", "join telegram", "download app", "join our", "follow us", "install app")
TAIL_JUNK_RE = re.compile(r"[^\w.,;:)!?\"'%]+$")  # arrows, emoji and spaces left before a cut


def clean_text(text):
    """Clean one piece of plain text (no tags). Returns it unchanged when nothing matches."""
    if PROMO_RUN_RE.search(text):
        text = PROMO_RUN_RE.sub(" ", text).rstrip()
    m = CUT_RE.search(text)
    if m:
        text = TAIL_JUNK_RE.sub("", text[:m.start()])
    if BRANDS_RE.search(text) or RESIDUE_RE.search(text) or _has_filler(text):
        parts = SENT_SPLIT_RE.split(text)
        kept = [p for p in parts if not BRANDS_RE.search(p) and not RESIDUE_RE.search(p)
                and not FILLER_RE.search(p.strip())]
        if len(kept) != len(parts):
            lead = text[:len(text) - len(text.lstrip())]
            text = lead + " ".join(kept) if kept else ""
    return text


def clean_data(obj):
    """Same cleaning for scraped JSON data. Keys starting with '_' (like _scraped_from) are
    metadata and stay as they are. Links stay too (the generator already blocks source-site
    links), except the source site's Google profile link. List items left empty are dropped."""
    if isinstance(obj, dict):
        return {k: (v if str(k).startswith("_") else clean_data(v)) for k, v in obj.items()
                if not PROMO_LABEL_RE.match(str(k).replace("_", " "))}
    if isinstance(obj, list):
        obj = [v for v in obj if not _is_promo_item(v)]
        out = [clean_data(v) for v in obj]
        return [v for v, old in zip(out, obj) if not (isinstance(old, str) and old.strip() and not v.strip())]
    if isinstance(obj, str):
        if obj.lstrip().lower().startswith(("http://", "https://", "www.")):
            return "" if "profile.google.com/@" in obj.lower() and BRANDS_RE.search(obj) else obj
        return clean_text(obj)
    return obj


def _is_promo_item(v):
    """A link-table row / list entry that is only the source site's promo."""
    if isinstance(v, str):
        return bool(PROMO_LABEL_RE.match(v))
    if isinstance(v, dict):
        first = next((x for x in v.values() if isinstance(x, str) and x.strip()), "")
        return bool(PROMO_LABEL_RE.match(first))
    return False


def _has_filler(text):
    return any(FILLER_RE.search(p.strip()) for p in SENT_SPLIT_RE.split(text))


def _drop_row(m):
    label, href = m.group(1), m.group(2)
    if BRANDS_RE.search(label) or SOURCE_HOST_RE.match(href):
        return ""
    return m.group(0)


def _text(m):
    return ">" + clean_text(m.group(1)) + "<"


META_DESC_RE = re.compile(
    r'(<meta\s+(?:name|property)="(?:description|og:description|twitter:description)"\s+content=")([^"]*)(")')


def _meta(m):
    text = clean_text(html.unescape(m.group(2))).strip(" .?!-")
    text = re.sub(r"^[\s.?!]+", "", text)
    return m.group(1) + html.escape(text, quote=True) + m.group(3)


LD_SCRIPT_RE = re.compile(r"(<script[^>]*>)(.*)(</script>)", re.S)


def _clean_json_script(tag):
    m = LD_SCRIPT_RE.match(tag)
    if not m:
        return tag
    try:
        data = json.loads(m.group(2))
    except ValueError:
        return tag
    new = clean_data(data)
    if new == data:
        return tag
    return m.group(1) + json.dumps(new, ensure_ascii=False).replace("</", "<\\/") + m.group(3)


def clean_html(page):
    # Old pages (written once, skip_if_exists) still carry the scraper category code in
    # the badge ("SR Answer Key"); generate_all.py stopped writing it on 2026-12-15.
    page = SRC_BADGE_RE.sub(r"\1", page)
    low = page.lower()
    has_src = any(k in low for k in _SRC_KEYS)   # cheap pre-check before the host regex
    if not ((has_src and (BRANDS_RE.search(page) or SOURCE_HOST_RE.search(page)))
            or RESIDUE_RE.search(page) or CUT_RE.search(page)
            or (any(k in low for k in _PROMO_KEYS) and PROMO_HTML_RE.search(page))
            or "official document is important" in page
            or "also includes important dates" in page or "complete details about vacancy" in page):
        return page
    page = PROMO_HTML_RE.sub("", page)
    page = LINK_ROW_RE.sub(_drop_row, page)
    pieces = SCRIPT_RE.split(page)
    for i in range(0, len(pieces), 2):  # outside <script>/<style> only
        pieces[i] = SOURCE_BTN_RE.sub("", pieces[i])
        pieces[i] = SOURCE_A_RE.sub(lambda m: "" if BRANDS_RE.search(m.group(1)) else m.group(1), pieces[i])
    page = "".join(pieces)
    page = META_DESC_RE.sub(_meta, page)
    desc = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', page)
    if desc:  # a share description emptied above takes the page description
        page = re.sub(r'(<meta\s+(?:name|property)="(?:og|twitter):description"\s+content=")(")',
                      lambda m: m.group(1) + desc.group(1) + m.group(2), page)
    pieces = SCRIPT_RE.split(page)
    for i in range(0, len(pieces), 2):  # even pieces are outside <script>/<style>
        pieces[i] = TEXT_RE.sub(_text, pieces[i])
    for i in range(1, len(pieces), 2):  # structured data repeats the page text (FAQ answers)
        if "ld+json" in pieces[i][:80] and BRANDS_RE.search(pieces[i]):
            pieces[i] = _clean_json_script(pieces[i])
    page = "".join(pieces)
    return EMPTY_RE.sub("", page)


# internal category code shown as a label ("SR Result" badge) = source hint
SRC_BADGE_RE = re.compile(r'(<span class="badge badge-cat">(?:<i[^>]*></i>)?\s*)(?:SR|SN|SHINE|FJA)[ _](?=(?:Latest|Result|Admit|Answer|Upcoming|Admission))', re.I)
SRC_CODE_RE = re.compile(r">\s*(?:<i[^>]*></i>\s*)?(?:SR|SN|SHINE|FJA)[ _](?:Latest|Result|Admit|Answer|Upcoming|Admission)", re.I)


def source_traces(page):
    """Source-site link/naam jo page par abhi bhi dikhta hai (guard/report ke liye)."""
    low = page.lower()
    promo = ([m.group(0)[:40] for m in PROMO_HTML_RE.finditer(page)]
             if any(k in low for k in _PROMO_KEYS) else [])
    promo += [m.group(0)[-30:] for m in SRC_CODE_RE.finditer(page)]
    if not any(k in low for k in _SRC_KEYS):
        return promo
    body = SCRIPT_RE.sub(" ", page)
    return SOURCE_HOST_RE.findall(body) + [m.group(0) for m in BRANDS_RE.finditer(body)] + promo


def main():
    changed = 0
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            page = f.read()
        new = clean_html(page)
        if new != page:
            with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(new)
            changed += 1
    print("Removed source-site promo from %d of %d pages" % (changed, len(sys.argv[1:])))


if __name__ == "__main__":
    main()
