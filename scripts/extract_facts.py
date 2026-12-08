#!/usr/bin/env python3
"""
Read salary and office address from the official notification PDF of open jobs.

The AI only points at the text; nothing is accepted unless the line it quotes really is in
the PDF and contains the same figures. Results go to data/job-facts.json (each job is read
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
    """Open jobs that miss salary or address and link an official PDF, newest first."""
    found = []
    for path in glob.glob("jobs/*/index.html"):
        slug = path.replace("\\", "/").split("/")[1]
        old = done.get(slug)
        # A site that was down is tried again on later days, three times at most.
        if old and not (old.get("error") and old.get("tries", 1) < 3 and old.get("checked") != S.TODAY):
            continue
        with open(path, encoding="utf-8", errors="ignore") as f:
            page = f.read()
        last = S.last_date_shown(page)
        if '"JobPosting"' not in page or not last or last < S.TODAY:
            continue
        url = official_pdf(page)
        if url:
            posted = re.search(r'"datePosted": "(\d{4}-\d{2}-\d{2})', page)
            found.append((posted.group(1) if posted else "", slug, url))
    return [(slug, url) for _, slug, url in sorted(found, reverse=True)]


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


def ask(extract, key, retry=3):
    import requests
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=60,
                      headers={"Authorization": "Bearer " + key},
                      json={"model": MODEL, "temperature": 0, "max_tokens": 900, "reasoning_effort": "low",
                            "response_format": {"type": "json_object"},
                            "messages": [{"role": "user", "content": PROMPT + extract}]})
    if r.status_code in (401, 403):
        sys.exit("Groq rejected the key (HTTP %d); update the GitHub secret" % r.status_code)
    if r.status_code == 429:
        # a per-minute limit clears by itself; a long wait means today's tokens are used up
        wait = float(r.headers.get("retry-after") or 999)
        if wait > 120 or not retry:
            return None
        time.sleep(wait + 1)
        return ask(extract, key, retry - 1)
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
        if not (entry.get("salary") or entry.get("address")) or not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as f:
            page = f.read()
        new = C.clean(page, "jobs", link)
        if new != page:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
            changed += 1
    print("Pages updated with salary/address: %d" % changed)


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
    read = salary = address = 0
    for slug, url in candidates(facts):
        if read >= limit or (time.time() > stop_at and not preview):
            break
        read += 1
        print("%d/%d %s" % (read, limit, slug[:60]), flush=True)
        entry = {"pdf": url, "checked": S.TODAY}
        try:
            extract = relevant_lines(pdf_text(url))
            if extract:
                answer = ask(extract, key)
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
                if preview:
                    print("\n%s\n  PDF: %s" % (slug, url))
                    print("  salary : %s | line: %s" % (entry.get("salary"), answer.get("salary_quote")))
                    print("  address: %s | line: %s" % (entry.get("address"), answer.get("address_quote")))
                time.sleep(8)  # free tier: stay under the per-minute token limit
        except Exception as error:  # one bad PDF must not stop the run
            entry["error"] = str(error)[:120]
            entry["tries"] = (facts.get(slug) or {}).get("tries", 0) + 1
        if preview and (entry.get("error") or len(entry) == 2):
            print("\n%s\n  %s" % (slug, entry.get("error") or "nothing accepted (or the PDF has no readable text)"))
        facts[slug] = entry
        if not preview and read % 10 == 0:
            save(facts)  # a time limit must not throw away what was read
    if preview:
        print("\nPreview only, nothing saved. Read %d: salary %d, address %d" % (read, salary, address))
        return
    save(facts)
    print("Read %d notifications: salary found %d, address found %d" % (read, salary, address))
    apply_to_pages(facts)


if __name__ == "__main__":
    main()
