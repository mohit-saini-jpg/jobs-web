"""Scraper coverage check (offline). PC scraper (scraper_sarkari.py) ke detail
parsers ko saved HTML samples par chalata hai (network nahi) aur batata hai
page ka kitna data JSON me pahuncha. Source site ka layout badle to ise chalao.

  python scripts/scraper_coverage_check.py sr|sn|shine [limit]
  env SCRAPER_PY  = scraper_sarkari.py ka path (default: Desktop/New folder/scraper)
  env SAMPLES_DIR = samples folder (default: Documents/GitHub/html scrap site)
Har sample ki report OUT_DIR me (default ~/scraper_coverage_out, repo ke bahar).
"""
import sys, os, csv, json, re, io, contextlib, importlib.util
from bs4 import BeautifulSoup

SCR = os.environ.get("SCRAPER_PY", os.path.expanduser("~/Desktop/New folder/scraper/scraper_sarkari.py"))
SAMPLES = os.environ.get("SAMPLES_DIR", os.path.expanduser("~/Documents/GitHub/html scrap site"))
OUT = os.environ.get("OUT_DIR", os.path.join(os.path.expanduser("~"), "scraper_coverage_out"))
os.makedirs(OUT, exist_ok=True)
FOLDER = {"sr": "sarkariresult", "sn": "inetwork", "shine": "sarkariresultshine"}

site = sys.argv[1]; limit = int(sys.argv[2]) if len(sys.argv) > 2 else 999
folder = os.path.join(SAMPLES, FOLDER[site])
url2file = {}
for row in csv.DictReader(open(os.path.join(folder, "manifest.csv"), encoding="utf-8")):
    if row.get("status") == "ok":
        url2file[row["url"].rstrip("/")] = os.path.join(folder, row["file"])

def local_html(url):
    f = url2file.get(url.rstrip("/"))
    return open(f, encoding="utf-8", errors="ignore").read() if f else None

sys.path.insert(0, os.path.dirname(SCR))
spec = importlib.util.spec_from_file_location("scr", SCR)
scr = importlib.util.module_from_spec(spec)
class _Q(io.StringIO):
    def reconfigure(self,**k): pass
with contextlib.redirect_stdout(_Q()):
    spec.loader.exec_module(scr)

def soup_of(url):
    h = local_html(url)
    return BeautifulSoup(h, "html.parser") if h else None
scr.sr_load_page = soup_of
scr.sn_new_get_soup = soup_of
scr.sn_get_soup = soup_of
scr.shine_get_html = local_html
scr.time.sleep = lambda *a, **k: None

def run(url):
    with contextlib.redirect_stdout(_Q()):
        if site == "sr":
            return scr.sr_scrape_detail("Latest Jobs", url)
        if site == "sn":
            return scr.sn_new_scrape_detail(url, "Upcoming Jobs")
        return scr.shine_scrape_latest_job(url)

NORM = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())

def content_root(soup):
    for sel in ["div.entry-content", "div.content-area", "article", "div.post", "div#post", "main"]:
        el = soup.select_one(sel)
        if el and len(el.get_text(" ", strip=True)) > 500:
            return el
    return soup.body or soup

def facts(root):
    for t in root(["script", "style", "noscript", "iframe", "nav", "header", "footer", "form"]):
        t.decompose()
    items = set()
    for cell in root.find_all(["td", "th", "li", "p", "h2", "h3", "h4"]):
        if cell.find(["td", "li", "p", "table"]):
            continue
        txt = cell.get_text(" ", strip=True)
        if 3 <= len(txt) <= 300:
            items.add(txt)
    links = {a["href"] for a in root.find_all("a", href=True) if a["href"].startswith("http")}
    return items, links

summary = []
for url, f in list(url2file.items())[:limit]:
    if url.endswith(("/upcoming", "-jobs", "education")):
        continue
    try:
        data = run(url)
    except Exception as e:
        summary.append((url, "ERROR", repr(e)[:150])); continue
    if not data:
        summary.append((url, "NONE", "")); continue
    blob = NORM(json.dumps(data, ensure_ascii=False))
    raw = json.dumps(data, ensure_ascii=False)
    items, links = facts(content_root(BeautifulSoup(local_html(url), "html.parser")))
    miss = [i for i in items if NORM(i) and NORM(i) not in blob]
    lmiss = [l for l in links if l not in raw]
    name = re.sub(r"\W+", "_", url.split("/", 3)[-1])[:80]
    json.dump({"url": url, "fields": sorted(data.keys()) if isinstance(data, dict) else None,
               "missing_text": sorted(miss), "missing_links": sorted(lmiss), "data": data},
              open(os.path.join(OUT, f"{site}__{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pct = 100 * (1 - len(miss) / max(1, len(items)))
    summary.append((url, f"{pct:.0f}%", f"miss {len(miss)}/{len(items)} text, {len(lmiss)}/{len(links)} links"))

for s in summary:
    print(*s, sep=" | ")
