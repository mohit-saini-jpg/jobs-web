# -*- coding: utf-8 -*-
"""
recruitment_key.py - DATA-stage recruitment identity (HTML se pehle).

Ek recruitment = ek key = ek page. SR (sarkariresult) aur FJA (freejobalert) ke titles alag hote hain
("MDL Mazagon Dock Apprentice" vs "Mazagon Dock Apprentice"), isliye title nahi, tathya milate hain:
  key          = org (alias table) + advt number + last date
  fallback key = org + post + vacancy count + last date
Alias table: data/org-aliases.json (naya short naam wahi jodo).

Public:
  facts(rec)               -> dict (source, title, org candidates, last date, vacancy, advt, posts, ...)
  key_of(f)                -> (key, kind) kind = 'advt' | 'fallback'
  same_recruitment(a, b)   -> (bool, why)   tolerant match of two facts dicts
  find_pairs(sr_facts, fja_facts) -> list of (sr_f, fja_f, why)
  quality_gate(rec)        -> (ok, [missing...]) FJA-only page ke liye: last date + eligibility + apply link
Koi network/HTML nahi; sirf JSON dicts.
"""
import json
import os
import re
from datetime import date

_HERE = os.path.dirname(os.path.abspath(__file__))
ALIAS_FILE = os.path.join(_HERE, "..", "data", "org-aliases.json")

_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}

# org naam me jo shabd pehchan nahi badhate
_ORG_STOP = {
    "limited", "ltd", "pvt", "private", "recruitment", "board", "the", "of", "and", "for", "govt",
    "government", "department", "dept", "office", "authority", "organisation", "organization",
    "corporation", "corp", "commission", "services", "service", "society", "company", "co",
    "india", "indian", "state", "national", "central", "various", "district", "zilla", "new",
}
# akela ye shabd org match ka saboot nahi (bahut common)
_ORG_GENERIC = _ORG_STOP | {
    "up", "mp", "uttar", "pradesh", "bihar", "rajasthan", "haryana", "punjab", "gujarat", "delhi",
    "maharashtra", "karnataka", "kerala", "odisha", "jharkhand", "assam", "bengal", "west", "tamil",
    "nadu", "telangana", "andhra", "madhya", "chhattisgarh", "uttarakhand", "himachal", "jammu",
    "kashmir", "railway", "railways", "bank", "university", "college", "school", "court", "police",
    "iti", "high", "supreme", "municipal", "nagar", "panchayat", "health", "mission", "public",
}
_POST_STOP = {
    "the", "of", "and", "for", "in", "at", "post", "posts", "various", "recruitment", "vacancy",
    "vacancies", "apply", "online", "offline", "form", "2025", "2026", "2027", "2028", "notification",
    "more", "other", "others", "etc", "advt", "no",
}

_alias_phrase = None   # normalized alias/canonical phrase -> canonical
_alias_token = None    # single-token alias -> canonical


def _norm(s):
    s = str(s or "").lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _load_alias():
    global _alias_phrase, _alias_token
    if _alias_phrase is not None:
        return
    _alias_phrase, _alias_token = {}, {}
    try:
        with open(ALIAS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    for canon, aliases in data.items():
        if canon.startswith("_") or not isinstance(aliases, list):
            continue
        c = _norm(canon)
        for a in [canon] + aliases:
            n = _norm(a)
            if not n:
                continue
            _alias_phrase[n] = c
            if " " not in n:
                _alias_token[n] = c


def org_canon(raw):
    """Org naam -> canonical string (alias table, warna bina stop-shabd ke tokens)."""
    _load_alias()
    n = _norm(raw)
    if not n:
        return ""
    if n in _alias_phrase:
        return _alias_phrase[n]
    toks = n.split()
    # lamba alias phrase naam ke andar ("indian coast guard icg" me "indian coast guard")
    best = ""
    for ph, c in _alias_phrase.items():
        if " " in ph and len(ph) > len(best) and re.search(r"(^| )" + re.escape(ph) + r"( |$)", n):
            best = ph
    if best:
        return _alias_phrase[best]
    # chhote naam me akela acronym token (<=3 shabd)
    if len(toks) <= 3:
        for t in toks:
            if t in _alias_token:
                return _alias_token[t]
    core = [t for t in toks if t not in _ORG_STOP]
    return " ".join(core) if core else n


def parse_date(raw):
    """Pehli date ISO me. '31/12/2026 upto 05 PM', '31 December 2026', 'Dec 31, 2026', '31-01-2027'."""
    s = str(raw or "")
    if not s.strip():
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return _iso(m.group(1), m.group(2), m.group(3))
    m = re.search(r"(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4})", s)
    if m:
        return _iso(m.group(3), m.group(2), m.group(1))
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?[\s,\-]+([A-Za-z]{3,9})[\s,\-]+(\d{4})", s)
    if m and m.group(2)[:3].lower() in _MONTHS:
        return _iso(m.group(3), _MONTHS[m.group(2)[:3].lower()], m.group(1))
    m = re.search(r"([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", s)
    if m and m.group(1)[:3].lower() in _MONTHS:
        return _iso(m.group(3), _MONTHS[m.group(1)[:3].lower()], m.group(2))
    return None


def _iso(y, mo, d):
    try:
        return date(int(y), int(mo), int(d)).isoformat()
    except Exception:
        return None


def _num(raw):
    """'1,375 Posts' -> 1375, '' -> None. Bahut bade ya 0 bhi None."""
    m = re.search(r"\d[\d,]*", str(raw or ""))
    if not m:
        return None
    try:
        v = int(m.group(0).replace(",", ""))
    except ValueError:
        return None
    return v if 0 < v < 1000000 else None


def advt_norm(raw):
    """Advt number saaf: lowercase, sirf a-z0-9. Bahut chhota/generic nahi (<4 akshar)."""
    s = str(raw or "").lower()
    s = re.sub(r"^\W*(?:advt|advertisement|notification|notice|ad)?\.?\s*(?:no|number|num)?\.?\s*[:\-]?\s*", "", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    return s if len(s) >= 4 and re.search(r"\d", s) else ""


_ADVT_RE = re.compile(
    r"(?:advt|advertisement|notification|notice|ad)\.?\s*(?:no|number|num)\.?\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9/\-\.\(\) ]{2,40})", re.I)


def _advt_from_text(text):
    m = _ADVT_RE.search(text or "")
    if not m:
        return ""
    cand = re.split(r"\s{2,}|\s(?:dated|date|for|posts?|apply|last)\b", m.group(1), maxsplit=1, flags=re.I)[0]
    return advt_norm(cand)


def _title_org(title):
    """Title ke shuru se org: 'KEA Recruitment 2026 - ...' -> 'KEA'. Warna ''."""
    t = re.sub(r"\s+", " ", str(title or "")).strip()
    m = re.match(r"^(.*?)\s+(?:recruitment|vacancy|vacancies|notification|online form|apply|bharti|admit|result|"
                 r"offline form|jobs?)\b", t, re.I)
    org = m.group(1) if m else ""
    org = re.sub(r"\b20\d\d(?:-\d\d)?\b", "", org).strip(" -–,|")
    return org if 2 <= len(org) <= 90 else ""


def _toks(s, stop):
    return [t for t in _norm(s).split() if t not in stop and len(t) > 1]


def _sr_dates(rec):
    d = rec.get("importantDates") or rec.get("important_dates") or {}
    return d if isinstance(d, dict) else {}


def facts(rec, source=None):
    """Record (SR sarkari_data item ya FJA deduped job) -> comparison facts. Kuch bhi missing ho sakta hai."""
    bd = rec.get("basic_details") if isinstance(rec.get("basic_details"), dict) else None
    src = source or ("fja" if bd is not None else "sr")
    f = {"source": src}
    if src == "fja":
        bd = bd or {}
        title = str(bd.get("job_title") or rec.get("title") or "")
        dates = rec.get("important_dates") if isinstance(rec.get("important_dates"), dict) else {}
        last = parse_date(dates.get("last_date_to_apply") or dates.get("last_date") or dates.get("last date"))
        vac = _num(bd.get("total_vacancies"))
        advt = advt_norm(bd.get("notification_number") or bd.get("advt_no") or bd.get("notification_no"))
        org_raw = [bd.get("organization_name"), bd.get("department"), _title_org(title)]
        posts_raw = [bd.get("post_name")]
        for r in (rec.get("vacancy_details") or []):
            if isinstance(r, dict):
                posts_raw.append(r.get("post_name") or r.get("post") or r.get("postName"))
    else:
        title = str(rec.get("title") or "")
        dates = _sr_dates(rec)
        last = parse_date(dates.get("lastDateApplyOnline") or dates.get("last_date") or dates.get("lastDate"))
        vac = _num(rec.get("totalPost") or rec.get("total_post"))
        blob = " ".join(str(x) for x in (title, rec.get("shortInfo") or "")) + " " + json.dumps(
            rec.get("additionalData") or "", ensure_ascii=False)
        advt = advt_norm(rec.get("advtNo") or rec.get("advt_no")) or _advt_from_text(blob)
        org_raw = [rec.get("organization"), _title_org(title)]
        posts_raw = []
        for r in (rec.get("vacancyDetails") or []):
            if isinstance(r, dict):
                posts_raw.append(r.get("postName") or r.get("post_name"))
    if vac is None and src == "sr":
        m = re.search(r"\bfor\s+([\d,]{1,7})\s+post", title, re.I)
        vac = _num(m.group(1)) if m else None
    org_c = []
    for o in org_raw:
        c = org_canon(o)
        if c and c not in org_c:
            org_c.append(c)
    post_toks = set()
    for p in posts_raw:
        post_toks.update(_toks(p, _POST_STOP))
    f.update({
        "title": title,
        "org": org_c,                      # canonical org candidates (pehla = sabse bharosemand)
        "last": last,
        "vac": vac,
        "advt": advt,
        "posts": sorted(post_toks),
        "title_toks": sorted(set(_toks(title, _POST_STOP))),
    })
    return f


def key_of(f):
    """(key, kind). Org canonical pehla candidate."""
    org = (f.get("org") or [""])[0].replace(" ", "-")
    last = f.get("last") or "nodate"
    if f.get("advt") and org:
        return f"adv|{org}|{f['advt']}|{last}", "advt"
    posts = "-".join(f.get("posts")[:4]) if f.get("posts") else "-"
    vac = f.get("vac") or "-"
    return f"fb|{org or '-'}|{posts}|{vac}|{last}", "fallback"


def _org_match(a, b):
    """Org candidates ka milan. Return reason ya ''."""
    for ca in a.get("org", []):
        for cb in b.get("org", []):
            if ca and ca == cb:
                return "org=" + ca
    for ca in a.get("org", []):
        for cb in b.get("org", []):
            ta = [t for t in ca.split() if t not in _ORG_STOP]
            tb = [t for t in cb.split() if t not in _ORG_STOP]
            if not ta or not tb:
                continue
            small, big = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
            if set(small) <= set(big):
                strong = [t for t in small if t not in _ORG_GENERIC]
                if strong and (len(small) >= 2 or len(strong[0]) >= 3):
                    return f"org~{ca}|{cb}"
            # acronym: lamba naam ke initials == chhota
            if len(small) == 1 and len(big) >= 2 and small[0] == "".join(t[0] for t in big) and len(small[0]) >= 3:
                return f"org-acronym {small[0]}"
    # org ke tokens doosre title me
    for x, y in ((a, b), (b, a)):
        ytok = set(y.get("title_toks", []))
        for cx in x.get("org", []):
            tx = [t for t in cx.split() if t not in _ORG_STOP]
            strong = [t for t in tx if t not in _ORG_GENERIC and len(t) >= 3]
            if tx and strong and set(tx) <= ytok:
                return f"org-in-title {cx}"
    return ""


def same_recruitment(a, b, strict=False):
    """Do facts dicts ek hi recruitment? (ok, why). Last date dono me hona zaroori aur barabar.
    strict=True: vacancy ya advt barabar hona zaroori (ek hi source ke andar grouping: ek org ki alag posts
    ek hi last date par aam hain, unhe mat jodo)."""
    if not a.get("last") or a.get("last") != b.get("last"):
        return False, ""
    org = _org_match(a, b)
    if a.get("advt") and a.get("advt") == b.get("advt") and (org or not a.get("org") or not b.get("org")):
        return True, "advt+last" + ("+" + org if org else "")
    if not org:
        return False, ""
    va, vb = a.get("vac"), b.get("vac")
    if va and vb:
        if va != vb:
            return False, ""
        if va >= 5:
            return True, f"{org}+vac={va}+last"
        # 1-4 post aam hain (ek org ki kai chhoti bharti ek hi date par): post naam bhi milao
        why = _post_overlap(a, b, org, need=1, jac=0.5)
        return (True, why + f"+vac={va}") if why else (False, "")
    if strict:
        return False, ""
    why = _post_overlap(a, b, org, need=2, jac=0.6)
    return (True, why) if why else (False, "")


def _post_overlap(a, b, org, need, jac):
    """Post naam (org shabd hata kar) kitne milte hain. Reason ya ''."""
    orgtok = {t for c in (a.get("org", []) + b.get("org", [])) for t in c.split()}
    pa = set(a.get("posts") or a.get("title_toks", [])) - orgtok
    pb = set(b.get("posts") or b.get("title_toks", [])) - orgtok
    if pa and pb and len(pa & pb) >= need:
        j = len(pa & pb) / len(pa | pb)
        if j >= jac:
            return f"{org}+posts~{j:.2f}+last"
    return ""


def find_pairs(sr_facts, fja_facts):
    """Blocking by last date. Har FJA record apne sabse acche SR se judta hai (kai FJA ek SR ko, jaise
    'MDL Recruitment' + 'Mazagon Dock Apprentice'). -> [(sr_f, fja_f, why)]"""
    by_last = {}
    for s in sr_facts:
        if s.get("last"):
            by_last.setdefault(s["last"], []).append(s)
    out = []
    for fj in fja_facts:
        best = None
        for s in by_last.get(fj.get("last"), []):
            ok, why = same_recruitment(s, fj)
            if ok and (best is None or (why.startswith("advt") and not best[1].startswith("advt"))):
                best = (s, why)
        if best:
            out.append((best[0], fj, best[1]))
    return out


def group_same(facts_list):
    """Ek hi source ke andar duplicate (FJA-FJA): last date se block, same_recruitment se jodo.
    -> list of groups (list of facts), sirf size>=2."""
    by_last = {}
    for f in facts_list:
        if f.get("last"):
            by_last.setdefault(f["last"], []).append(f)
    groups = []
    for items in by_last.values():
        parent = list(range(len(items)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if same_recruitment(items[i], items[j], strict=True)[0]:
                    parent[find(i)] = find(j)
        g = {}
        for i, f in enumerate(items):
            g.setdefault(find(i), []).append(f)
        groups.extend(v for v in g.values() if len(v) > 1)
    return groups


def _has_text(v):
    if isinstance(v, str):
        return len(v.strip()) >= 3 and v.strip().lower() not in ("na", "n/a", "not specified", "nil", "-")
    if isinstance(v, dict):
        return any(_has_text(x) for k, x in v.items() if not str(k).startswith("_"))
    if isinstance(v, list):
        return any(_has_text(x) for x in v)
    return False


def _url_ok(v):
    return isinstance(v, str) and v.strip().lower().startswith("http")


def quality_gate(rec):
    """FJA-only job ko apna page tab milta hai jab last date + eligibility + apply link teeno hon.
    Return (ok, missing list)."""
    missing = []
    f = facts(rec, "fja")
    if not f.get("last"):
        missing.append("last_date")
    q = rec.get("qualification")
    bd = rec.get("basic_details") or {}
    if not (_has_text(q) or _has_text(bd.get("qualification")) or _has_text(rec.get("eligibility"))
            or any(_has_text((r or {}).get("qualification") or (r or {}).get("eligibility"))
                   for r in (rec.get("vacancy_details") or []) if isinstance(r, dict))):
        missing.append("eligibility")
    il = rec.get("important_links") if isinstance(rec.get("important_links"), dict) else {}
    apply_keys = ("apply_online", "apply_link", "official_website", "application_form", "apply_offline")
    if not (any(_url_ok(il.get(k)) for k in apply_keys) or _url_ok(bd.get("official_website"))):
        missing.append("apply_link")
    return (not missing), missing
