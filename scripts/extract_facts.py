#!/usr/bin/env python3
"""
Fill what an open job page is missing from its official notification PDF.

Every page is checked first (seo_pages.missing_details): age limit, fee, qualification,
selection process, salary. Only what that page lacks, and the office address, is looked for.

The AI only points at the text; nothing is accepted unless the line it quotes really is in
the PDF and contains the same figures. Age, fee, qualification and selection are shown in the
notification's own words, cut from the PDF text, never in the AI's words. Results go to data/job-facts.json (each job is read
once). scripts/seo_pages.py shows accepted facts on the page and puts them in JobPosting.

Needs GROQ_API_KEY and the pypdf package.  Run from repo root:
    python3 scripts/extract_facts.py [--limit 40]

Trial run that saves nothing and prints each value with the line it came from
(asks for the key with hidden typing when GROQ_API_KEY is not set):
    python scripts/extract_facts.py --preview --limit 5
"""
import getpass
import glob
import io
import json
import os
import re
import sys
import time
from urllib.parse import urlsplit

import seo_pages as S

FACTS_FILE = S.FACTS_FILE
MODEL = os.environ.get("FACTS_MODEL", "openai/gpt-oss-20b")
OFFICIAL = (".gov.in", ".nic.in", ".ac.in", ".edu.in", ".res.in")
MAX_PDF = 8 * 1024 * 1024
MAX_MINUTES = 60  # below the workflow's 75, so what was read always reaches the pages
KEYWORDS = re.compile(r"pay\s*scale|pay\s*level|pay\s*matrix|salary|remuneration|stipend|emolument|honorarium|"
                      r"consolidated|वेतन|मानदेय|pin\s*code|address|\b[1-8]\d{2}\s?\d{3}\b", re.I)
# Which lines of the PDF are about which detail.
TOPICS = {
    "age": re.compile(r"\bage\b|years of age|आयु", re.I),
    "fee": re.compile(r"\bfees?\b|शुल्क", re.I),
    "qualification": re.compile(r"qualification|eligib|essential|\bdegree\b|diploma|योग्यता", re.I),
    "selection": re.compile(r"selection|interview|written (?:test|exam)|shortlist|\bmerit\b|चयन|साक्षात्कार", re.I),
}
ASK = {
    "age": "age limit", "fee": "application fee (amount, nil or exemption)",
    "qualification": "essential educational qualification", "selection": "how candidates are selected",
}
MAX_LINE = 320
VERSION = 2  # entries read before the page check existed are read once more
COMMON_WORDS = set("recruitment notification apply online offline posts post vacancy vacancies various walkin walk "
                   "interview more government india with from form other jobs last date".split())
PROMPT = """From this extract of an Indian government job notification, copy facts. Never guess or calculate.
Return only JSON:
{"salary_min": number|null, "salary_max": number|null, "salary_period": "month"|"year"|"day"|"other"|null,
 "salary_quote": "the exact line(s) containing those figures"|null,
 "street": "office address of the recruiting organisation, without city, state, PIN"|null,
 "city": string|null, "state": string|null, "pin": "6 digits"|null,
 "address_quote": "the exact line(s) containing that address and PIN"|null}
Use null for anything not clearly written. Quotes must be copied character for character.

EXTRACT:
"""


def squash(text):
    return re.sub(r"[\W_]+", "", str(text or "").lower())


def accept_salary(answer, source):
    """(min, max) only when the quoted line is in the PDF and holds both monthly figures."""
    quote = str(answer.get("salary_quote") or "")
    low, high = answer.get("salary_min"), answer.get("salary_max") or answer.get("salary_min")
    if answer.get("salary_period") != "month" or not quote or low is None:
        return None
    if squash(quote) not in squash(source) or S.NOT_MONTHLY.search(quote):
        return None
    try:
        low, high = int(float(low)), int(float(high))
    except (TypeError, ValueError):
        return None
    figures = S.digits_of(quote)
    if not (3000 <= low <= high <= 500000 and S.has_number(low, figures) and S.has_number(high, figures)):
        return None
    return [low, high]


def accept_address(answer, source):
    """Address parts only when the quoted line is in the PDF and holds the PIN and the street."""
    quote = str(answer.get("address_quote") or "")
    pin = re.sub(r"\s", "", str(answer.get("pin") or ""))
    street = " ".join(str(answer.get("street") or "").split())
    if not quote or squash(quote) not in squash(source):
        return None
    if not re.fullmatch(r"[1-8]\d{5}", pin) or pin not in re.sub(r"\s", "", quote):
        return None
    if not 6 <= len(street) <= 160 or squash(street) not in squash(quote):
        return None
    found = {"street": street, "pin": pin}
    for key in ("city", "state"):
        value = " ".join(str(answer.get(key) or "").split())
        if value and squash(value) in squash(quote):
            found[key] = value
    return found


def cut_from(source, quote):
    """The piece of the PDF text that the quote stands for, exactly as the PDF has it, else None."""
    flat, at = [], []
    for i, ch in enumerate(source):
        for c in squash(ch):
            flat.append(c)
            at.append(i)
    wanted = squash(quote)
    start = "".join(flat).find(wanted) if wanted else -1
    if start < 0:
        return None
    end = at[start + len(wanted) - 1] + 1
    while end < len(source) and source[end] in ".)%/-":
        end += 1
    # A quote that starts or stops inside a word or number is not the whole statement.
    first = at[start]
    if (first and source[first - 1].isalnum()) or (end < len(source) and source[end].isalnum()):
        return None
    return " ".join(source[first:end].split())


# PDF lines break anywhere; only a finished statement is shown.
FINISHED = re.compile(r"(?:[.।;)]|/-|\b(?:\d+|years?|yrs|nil|interview|test|exam(?:ination)?|merit|applicable|degree|diploma))$", re.I)
# Says where to look, not what the rule is.
ONLY_POINTS = re.compile(r"detail|website|annexure|refer|reserves? the right|may be (?:seen|downloaded)", re.I)


def accept_lines(answer, source, missing):
    """Missing details in the notification's own words."""
    found = {}
    for key in missing:
        line = cut_from(source, str(answer.get(key + "_quote") or ""))
        if not line or not 12 <= len(line) <= MAX_LINE or line[0].islower() or not FINISHED.search(line) \
                or ONLY_POINTS.search(line):
            continue
        # The word "qualification" alone names no qualification.
        if S.DETAILS[key][2].search(re.sub(r"qualifications?", " ", line, flags=re.I) if key == "qualification" else line):
            found[key] = line
    return found


def same_job(heading, text):
    """Is this PDF about the job on the page? Some links lead to a form or another notice."""
    words = {w for w in re.findall(r"[a-z]{3,}", heading.lower()) if w not in COMMON_WORDS}
    have = set(re.findall(r"[a-z]{3,}", text.lower()))
    return len(words) > 0 and len(words & have) * 2 >= len(words)


def build_prompt(heading, missing):
    if not missing:
        return PROMPT
    extra = "".join(',\n "%s_quote": "the exact line(s) giving the %s"|null' % (k, ASK[k]) for k in missing)
    note = ("\nThe job page is: %s. Copy lines about that job only. If posts differ, copy the lines of all its posts. "
            "Each quote is one continuous piece of text, at most %d characters." % (heading, MAX_LINE - 20))
    return PROMPT.replace('PIN"|null}', 'PIN"|null' + extra + "}").replace("\n\nEXTRACT:", note + "\n\nEXTRACT:")


def topic_lines(text, missing, each=1500):
    """relevant_lines for salary and address, plus the lines about each missing detail."""
    lines = [" ".join(l.split()) for l in text.splitlines()]
    parts = [relevant_lines(text, 5000 if not missing else 3000)]
    for key in missing:
        keep = set()
        for i, line in enumerate(lines):
            if TOPICS[key].search(line):
                keep.update(range(i, min(len(lines), i + 4)))
        parts.append("\n".join(lines[i] for i in sorted(keep) if lines[i])[:each])
    return "\n\n".join(p for p in parts if p)


def relevant_lines(text, limit=5000):
    lines = [" ".join(l.split()) for l in text.splitlines()]
    keep = set()
    for i, line in enumerate(lines):
        if KEYWORDS.search(line):
            keep.update(range(max(0, i - 2), min(len(lines), i + 4)))
    return "\n".join(lines[i] for i in sorted(keep) if lines[i])[:limit]


def official_pdf(page):
    for url in re.findall(r'href="(https://[^"]+?\.pdf(?:\?[^"]*)?)"', page, re.I):
        if urlsplit(url).netloc.lower().endswith(OFFICIAL):
            return url.replace("&amp;", "&")
    return None


def candidates(done):
    """Open jobs with an official PDF that was not read yet; pages that miss something first,
    then the newest. Gives slug, url, heading, missing."""
    found = []
    for path in glob.glob("jobs/*/index.html"):
        slug = path.replace("\\", "/").split("/")[1]
        old = done.get(slug)
        # A site that was down is tried again on later days, three times at most.
        if old and old.get("error"):
            if old.get("tries", 1) >= 3 or old.get("checked") == S.TODAY:
                continue
        elif old and old.get("v") == VERSION:
            continue
        with open(path, encoding="utf-8", errors="ignore") as f:
            page = f.read()
        last = S.last_date_shown(page)
        if '"JobPosting"' not in page or not last or last < S.TODAY:
            continue
        url = official_pdf(page)
        missing = S.missing_details(page)
        if url and (missing or not old or old.get("error")):
            h1 = S.H1_RE.search(page)
            posted = re.search(r'"datePosted": "(\d{4}-\d{2}-\d{2})', page)
            found.append((bool(missing), posted.group(1) if posted else "", slug, url, S.plain(h1.group(1)) if h1 else "", missing))
    return [f[2:] for f in sorted(found, reverse=True)]


def pdf_text(url):
    import requests
    from pypdf import PdfReader
    with requests.get(url, timeout=30, stream=True, headers={"User-Agent": "Mozilla/5.0"}) as r:
        r.raise_for_status()
        data = b""
        for chunk in r.iter_content(65536):
            data += chunk
            if len(data) > MAX_PDF:
                raise ValueError("PDF too large")
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages[:12])


def ask(extract, key, prompt=PROMPT, retry=3):
    import requests
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=60,
                      headers={"Authorization": "Bearer " + key},
                      json={"model": MODEL, "temperature": 0, "max_tokens": 1800, "reasoning_effort": "low",
                            "response_format": {"type": "json_object"},
                            "messages": [{"role": "user", "content": prompt + extract}]})
    if r.status_code in (401, 403):
        sys.exit("Groq rejected the key (HTTP %d); update the GitHub secret" % r.status_code)
    if r.status_code == 429:
        # a per-minute limit clears by itself; a long wait means today's tokens are used up
        wait = float(r.headers.get("retry-after") or 999)
        if wait > 120 or not retry:
            return None
        time.sleep(wait + 1)
        return ask(extract, key, prompt, retry - 1)
    r.raise_for_status()
    return json.loads(r.json()["choices"][0]["message"]["content"])


def save(facts):
    os.makedirs(os.path.dirname(FACTS_FILE), exist_ok=True)
    with open(FACTS_FILE + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(facts, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(FACTS_FILE + ".tmp", FACTS_FILE)  # a killed run never leaves half a file


def apply_to_pages(facts):
    """Show every saved fact (table, questions, JobPosting) on its job page."""
    import clean_pages as C
    S.FACTS.clear()
    S.FACTS.update(facts)
    link, changed = C.design_link(), 0
    for slug, entry in facts.items():
        path = "jobs/%s/index.html" % slug
        if not any(entry.get(k) for k in ("salary", "address", "lines")) or not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as f:
            page = f.read()
        new = C.clean(page, "jobs", link)
        if new != page:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
            changed += 1
    print("Pages updated from official PDFs: %d" % changed)


def main():
    if "--apply-only" in sys.argv:
        return apply_to_pages(S.load_facts())
    import pypdf, requests  # noqa: F401,E401  missing packages must stop here, not fail every job
    preview = "--preview" in sys.argv
    stop_at = time.time() + MAX_MINUTES * 60
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key and (preview or sys.stdin.isatty()):  # a person is at the keyboard
        key = getpass.getpass("Groq API key (typing stays hidden), then Enter: ").strip()
    if not key and not preview:
        apply_to_pages(S.load_facts())
    if not key:
        print("GROQ_API_KEY not set; nothing to do")
        return
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 40
    facts = S.load_facts()
    read = salary = address = filled = 0
    for slug, url, heading, missing in candidates(facts):
        if read >= limit or (time.time() > stop_at and not preview):
            break
        read += 1
        print("%d/%d %s" % (read, limit, slug[:60]), flush=True)
        old = facts.get(slug) or {}
        # What an earlier run accepted stays.
        entry = {k: old[k] for k in ("salary", "address", "lines") if k in old}
        entry.update(pdf=url, checked=S.TODAY, v=VERSION)
        try:
            text = pdf_text(url)
            # A scanned PDF has no text; a Hindi one shares no words with the heading: both are left alone.
            extract = topic_lines(text, missing) if same_job(heading, text) else ""
            if extract:
                answer = ask(extract, key, build_prompt(heading, missing))
                if answer is None:
                    print("Daily AI limit reached; the rest continues next run")
                    break
                found = accept_salary(answer, extract)
                if found:
                    entry["salary"] = found
                    salary += 1
                found = accept_address(answer, extract)
                if found:
                    entry["address"] = found
                    address += 1
                found = accept_lines(answer, extract, missing)
                if found:
                    entry["lines"] = found
                    filled += 1
                if preview:
                    print("\n%s\n  PDF: %s" % (slug, url))
                    print("  salary : %s | line: %s" % (entry.get("salary"), answer.get("salary_quote")))
                    print("  address: %s | line: %s" % (entry.get("address"), answer.get("address_quote")))
                    for k in missing:
                        print("  %s: %s | line: %s" % (k, found.get(k), answer.get(k + "_quote")))
                time.sleep(8)  # free tier: stay under the per-minute token limit
        except Exception as error:  # one bad PDF must not stop the run
            entry["error"] = str(error)[:120]
            entry["tries"] = (facts.get(slug) or {}).get("tries", 0) + 1
        if preview and (entry.get("error") or len(entry) == 3):
            print("\n%s\n  %s" % (slug, entry.get("error") or "nothing accepted (or the PDF has no readable text)"))
        facts[slug] = entry
        if not preview and read % 10 == 0:
            save(facts)  # a time limit must not throw away what was read
    if preview:
        print("\nPreview only, nothing saved. Read %d: salary %d, address %d, other details %d"
              % (read, salary, address, filled))
        return
    save(facts)
    print("Read %d notifications: salary found %d, address found %d, other details %d"
          % (read, salary, address, filled))
    apply_to_pages(facts)


if __name__ == "__main__":
    main()
