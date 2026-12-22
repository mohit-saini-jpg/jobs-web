# -*- coding: utf-8 -*-
"""
job_ledger.py - chhota ledger (data/job-ledger.json) + change-only pipeline ka DATA stage.

scraper_merge.merge_into_json() har merge ke baad process() chalata hai:
  1. Har ACTIVE job (SR + FJA) ki recruitment key (scraper/recruitment_key.py).
  2. Ek key = ek page: SR + FJA dono ho to SR primary, FJA secondary (page nahi).
  3. FJA-only job: last date + eligibility + apply link teeno ho tabhi page; warna 'list_only'.
  4. Ledger: key, sources + first_seen, field hash (sirf zaroori fields), last_date, status.
     Change check sirf ACTIVE job par; badla to changed_on + "kya badla" note (generator "Updated: ..." dikhata hai).
  5. 30 din se purani expired SR job full JSON se hat'ti hai; ledger me chhota history rehta hai.
Record par sirf ek key judti hai: rec["_ledger"] (underscore: page cards me nahi aata).

Ledger sirf SCRAPER ke naye data se bharta hai; generator use sirf padhta hai (rec["_ledger"] se).
Koi network nahi. Fail ho to merge ko mat roko (merge_sr/scraper_merge try/except me bulate hain).
"""
import hashlib
import json
import os
import re
from datetime import date, datetime, timedelta

import recruitment_key as rk

_HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER_PATH = os.path.join(_HERE, "..", "data", "job-ledger.json")
CHANGED_PATH = os.path.join(_HERE, "..", "data", "changed-jobs.json")

SR_CATS = ("SR_Latest_Jobs", "OFFLINE_FORM", "LATEST_JOBS NEW", "UPCOMING_JOBS")
EXPIRE_GRACE_DAYS = 30          # last date ke itne din baad full JSON se bahar (ledger me history)
NODATE_ACTIVE_DAYS = 30         # last date nahi: first_seen se itne din active maano
HISTORY_KEEP_DAYS = 400         # expired entry itne din ledger me
_JUNK_DATE_KEYS = {"event", "date"}


# ── field hash: sirf zaroori fields (dates, posts, fee, age, official links) ───────────────
def _flat(v, out, prefix=""):
    if isinstance(v, dict):
        for k in sorted(v):
            if str(k).startswith("_"):
                continue
            _flat(v[k], out, f"{prefix}{k}.")
    elif isinstance(v, list):
        for i, x in enumerate(v):
            _flat(x, out, f"{prefix}{i}.")
    elif v not in (None, ""):
        s = re.sub(r"\s+", " ", str(v)).strip().lower()
        if s:
            out[prefix.rstrip(".")] = s


def _links(rec, src):
    urls = set()
    if src == "fja":
        il = rec.get("important_links") or {}
        for k, v in il.items():
            if k != "_labels" and isinstance(v, str) and v.startswith("http"):
                urls.add(v.strip().rstrip("/").lower())
    else:
        il = rec.get("importantLinks") or rec.get("important_links") or []
        if isinstance(il, dict):
            il = [{"url": v} for k, v in il.items() if k != "_labels"]
        for r in il if isinstance(il, list) else []:
            u = (r or {}).get("url") if isinstance(r, dict) else None
            if isinstance(u, str) and u.startswith("http"):
                urls.add(u.strip().rstrip("/").lower())
    return sorted(urls)


def small_facts(rec, src):
    """Hash + 'kya badla' ke liye chhote string facts: {label: value}."""
    out = {}
    if src == "fja":
        dates = rec.get("important_dates") or {}
        bd = rec.get("basic_details") or {}
        vac = bd.get("total_vacancies")
        posts = [(r.get("post_name") or r.get("post"), r.get("total_posts") or r.get("vacancies") or r.get("total"))
                 for r in (rec.get("vacancy_details") or []) if isinstance(r, dict)]
        fee, age = rec.get("application_fee") or {}, rec.get("age_limit") or {}
    else:
        dates = rec.get("importantDates") or rec.get("important_dates") or {}
        vac = rec.get("totalPost") or rec.get("total_post")
        posts = [(r.get("postName"), r.get("totalPost")) for r in (rec.get("vacancyDetails") or []) if isinstance(r, dict)]
        fee, age = rec.get("applicationFee") or {}, rec.get("ageLimit") or {}
    d = {}
    _flat({k: v for k, v in (dates or {}).items() if str(k).lower() not in _JUNK_DATE_KEYS}, d)
    for k, v in d.items():
        out["Date " + k] = v
    if vac not in (None, ""):
        out["Vacancies"] = re.sub(r"\s+", " ", str(vac)).strip().lower()
    pv = {}
    for n, c in posts:
        if n:
            pv[re.sub(r"\s+", " ", str(n)).strip().lower()[:60]] = str(c or "").strip().lower()
    for n in sorted(pv):
        out["Post " + n] = pv[n]
    for label, obj in (("Fee", fee), ("Age", age)):
        d = {}
        _flat(obj, d)
        for k, v in d.items():
            if k.lower() in ("details", "paymentmode", "payment_mode"):
                continue
            out[f"{label} {k}"] = v[:80]
    for i, u in enumerate(_links(rec, src)):
        out[f"Link {i}"] = u
    return out


def field_hash(sf):
    blob = json.dumps(sf, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def what_changed(old, new, limit=3):
    """Human line: 'Last date 25/12 -> 31/12; Vacancies 100 -> 120'."""
    parts = []
    for k in list(new):
        if k.startswith("Link "):
            continue
        if k not in old:
            parts.append(f"{_nice(k)}: {new[k][:30]}")
        elif old[k] != new[k]:
            parts.append(f"{_nice(k)}: {old[k][:20]} -> {new[k][:20]}")
    for k in old:
        if k not in new and not k.startswith("Link "):
            parts.append(f"{_nice(k)} hata")
    if not parts and ({k for k in old if k.startswith("Link ")} != {k for k in new if k.startswith("Link ")}
                      or any(old.get(k) != new.get(k) for k in new if k.startswith("Link "))):
        parts.append("Official links update")
    return "; ".join(parts[:limit]) + ("..." if len(parts) > limit else "")


def _nice(k):
    k = re.sub(r"^Date ", "", k)
    k = re.sub(r"([a-z])([A-Z])", r"\1 \2", k).replace("_", " ")
    return k[:1].upper() + k[1:]


# ── ledger I/O ──────────────────────────────────────────────────────────────────────────
def load_ledger(path=None):
    path = path or LEDGER_PATH
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("jobs"), dict):
            return d
    except Exception:
        pass
    return {"version": 1, "updated": "", "jobs": {}}


def save_ledger(led, path=None):
    path = path or LEDGER_PATH
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(led, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _slug_of_fja(rec):
    s = str(rec.get("_canonical_slug") or rec.get("slug") or "").strip().lower()
    return re.sub(r"-+", "-", re.sub(r"[\s_]+", "-", s)).strip("-")[:80].strip("-")


def _is_active(entry_or_last, first_seen, today):
    last = entry_or_last
    if last:
        return last >= today.isoformat()
    try:
        return (today - date.fromisoformat(first_seen)).days <= NODATE_ACTIVE_DAYS
    except Exception:
        return True


def rec_url(rec, src):
    """Source article URL = record ki pakki pehchan (title/date badle to bhi wahi)."""
    if src == "fja":
        u = rec.get("_scraped_from")
    else:
        u = (rec.get("meta") or {}).get("sourceUrl") or rec.get("_scraped_from")
    return str(u).strip().rstrip("/") if isinstance(u, str) and u.startswith("http") else ""


def _find_entry(led_jobs, by_last, key, f):
    if key in led_jobs:
        return key
    for k in by_last.get(f.get("last"), []):
        m = led_jobs[k].get("m")
        if m and rk.same_recruitment(m, f)[0]:
            return k
    return None


def process(master, today=None, ledger_path=None, write=True, prune=True):
    """master = Complete_Jobs_Full_Data dict (jagah par badla jata hai). Return report dict."""
    today = today or date.today()
    ts = today.isoformat()
    led = load_ledger(ledger_path)
    jobs = led["jobs"]
    bootstrap = not jobs      # pehli run: sab "new" nahi, baseline hai (sitemap/index spam nahi)
    by_last = {}
    url_idx = {}
    for k, e in jobs.items():
        if e.get("last"):
            by_last.setdefault(e["last"], []).append(k)
        for u in e.get("urls", []):
            url_idx[u] = k

    sarkari = master.get("sarkari_data") if isinstance(master.get("sarkari_data"), dict) else {}
    sr_all = sarkari.get("jobs") or []
    sr_recs = [r for r in sr_all if r.get("category") in SR_CATS]
    unified = master.get("freejobalert_unified") if isinstance(master.get("freejobalert_unified"), dict) else {}
    fja_recs = unified.get("deduped_jobs") or []

    sr_f = [(r, rk.facts(r, "sr")) for r in sr_recs]
    fja_f = [(r, rk.facts(r, "fja")) for r in fja_recs]
    pairs = rk.find_pairs([f for _, f in sr_f if f["last"]], [f for _, f in fja_f if f["last"]])
    rep_pairs_extra = []
    sr_of_fja = {id(fj): s for s, fj, _ in pairs}      # fja facts -> sr facts
    why_of = {id(fj): w for _, fj, w in pairs}
    rec_of = {id(f): r for r, f in sr_f + fja_f}
    # Ledger yaad: pehle jude hue (same entry) records, tolerant match toot jaye (vacancy/date badli) to bhi jude rahein
    sr_by_entry = {}
    for r, f in sr_f:
        k = url_idx.get(rec_url(r, "sr"))
        if k:
            sr_by_entry.setdefault(k, f)
    for r, f in fja_f:
        if id(f) in sr_of_fja:
            continue
        k = url_idx.get(rec_url(r, "fja"))
        if k and k in sr_by_entry and jobs[k].get("paired"):
            sr_of_fja[id(f)] = sr_by_entry[k]
            why_of[id(f)] = "ledger"
            rep_pairs_extra.append(1)

    rep = {"new": [], "changed": [], "pairs": len(pairs) + len(rep_pairs_extra), "list_only": 0, "secondary": 0,
           "expired_dropped": 0, "gate_fail": 0}
    seen_keys = set()
    touched = set()      # (entry key, src): ek entry par ek source ka pehla record hi hash set karta hai
    group_primary = {}   # key -> primary facts id

    def touch(f, rec, src, primary_f=None, primary_rec=None, paired=False):
        """Ledger entry banao/update karo; rec["_ledger"] set karo."""
        pf = primary_f or f
        key, kind = rk.key_of(pf)
        my_url = rec_url(rec, src)
        pr_url = rec_url(primary_rec, "sr") if primary_rec is not None else ""
        ekey = url_idx.get(pr_url) or url_idx.get(my_url) or _find_entry(jobs, by_last, key, pf)
        sf = small_facts(rec, src)
        h = field_hash(sf)
        e = jobs.get(ekey) if ekey else None
        status = "same"
        if e is None:
            ekey = key
            e = {"first_seen": ts, "src": {}, "h": {}, "sf": {}}
            jobs[ekey] = e
            status = "new"
            by_last.setdefault(pf.get("last"), []).append(ekey)
        seen_keys.add(ekey)
        for u in (my_url, pr_url):
            if u:
                url_idx[u] = ekey
                if u not in e.setdefault("urls", []):
                    e["urls"].append(u)
        if paired:
            e["paired"] = True
        dup_in_run = (ekey, src) in touched
        touched.add((ekey, src))
        src_first = e["src"].setdefault(src, {"first_seen": ts})
        src_first["last_seen"] = ts
        active = _is_active(pf.get("last"), e["first_seen"], today)
        if dup_in_run:
            status = "same"
        elif status != "new" and active and e["h"].get(src) and e["h"][src] != h:
            note = what_changed(e["sf"].get(src, {}), sf) or "Details update"
            e["changed_on"], e["change_note"] = ts, note
            status = "changed"
        if not dup_in_run:
            e["h"][src] = h
            e["sf"][src] = sf if active else {}
        e["title"] = (pf.get("title") or "")[:140]
        e["last"] = pf.get("last")
        e["m"] = {k: pf.get(k) for k in ("org", "last", "vac", "advt", "posts", "title_toks")}
        e["kind"] = kind
        e["status"] = "active" if active else "expired"
        slug = _slug_of_fja(rec) if src == "fja" else ""
        if slug and not e.get("slug"):
            e["slug"] = slug
        if status == "new" and (bootstrap or not active):
            status = "same"
        if status == "new":
            rep["new"].append({"key": ekey, "title": e["title"], "src": src})
        elif status == "changed":
            rep["changed"].append({"key": ekey, "title": e["title"], "what": e["change_note"]})
        lg = {"key": ekey, "src": src, "status": status, "first_seen": e["first_seen"]}
        if e.get("changed_on") and active:
            lg["updated_on"], lg["updated_what"] = e["changed_on"], e.get("change_note", "")
        if e.get("slug"):
            lg["slug"] = e["slug"]
        rec["_ledger"] = lg
        return ekey

    # 1) SR (primary). Jis SR ke saath FJA juda hai, uske FJA records ko secondary mark karenge.
    fja_by_sr = {}
    for fj_id, s in sr_of_fja.items():
        fja_by_sr.setdefault(id(s), []).append(fj_id)
    for r, f in sr_f:
        k = touch(f, r, "sr", paired=id(f) in fja_by_sr)
        r["_ledger"]["role"] = "primary" if id(f) in fja_by_sr else "solo"
        group_primary[id(f)] = k
        if id(f) in fja_by_sr:
            r["_ledger"]["fja_dups"] = len(fja_by_sr[id(f)])
    # 2) FJA
    for r, f in fja_f:
        s = sr_of_fja.get(id(f))
        if s is not None:
            sr_rec = rec_of[id(s)]
            k = touch(f, r, "fja", primary_f=s, primary_rec=sr_rec, paired=True)
            r["_ledger"].update({"role": "secondary", "primary_key": group_primary[id(s)], "match": why_of[id(f)]})
            if not (sr_rec.get("eligibility") or sr_rec.get("eligibilitySection")) and r.get("qualification"):
                sr_rec["eligibility"] = r["qualification"]       # FJA qualification SR page me jodta hai
            bd = r.get("basic_details") or {}
            if bd.get("notification_number") and not sr_rec.get("advtNo"):
                sr_rec["advtNo"] = bd["notification_number"]
            rep["secondary"] += 1
            continue
        k = touch(f, r, "fja")
        if f["last"]:
            ok, miss = rk.quality_gate(r)
            if not ok:
                r["_ledger"]["role"] = "list_only"
                r["_ledger"]["missing"] = miss
                rep["list_only"] += 1
                rep["gate_fail"] += 1
            else:
                r["_ledger"]["role"] = "solo"
        else:
            r["_ledger"]["role"] = "nodate"       # hub / bina date: purana behaviour (page jaisa tha waisa)

    # 3) Ledger me jo is run me nahi dikhe: expired ya hat gaye -> status expired, purane hatao
    cutoff = (today - timedelta(days=HISTORY_KEEP_DAYS)).isoformat()
    for k in list(jobs):
        e = jobs[k]
        if k not in seen_keys:
            if _is_active(e.get("last"), e.get("first_seen", ts), today) is False:
                e["status"] = "expired"
                e["sf"] = {}
            if (e.get("last") or e.get("first_seen", ts)) < cutoff:
                del jobs[k]

    # 4) Full JSON me sirf active (SR): last date + grace se purani SR job bahar (history ledger me)
    if prune and sr_all:
        lim = (today - timedelta(days=EXPIRE_GRACE_DAYS)).isoformat()
        keep, dropped = [], 0
        for r in sr_all:
            lg = r.get("_ledger") or {}
            if r.get("category") in SR_CATS:
                e = jobs.get(lg.get("key") or "")
                last = e.get("last") if e else None
                if last and last < lim:
                    dropped += 1
                    continue
            keep.append(r)
        if dropped:
            sarkari["jobs"] = keep
            sarkari["total"] = len(keep)
            cc = {}
            for r in keep:
                cc[r.get("category", "UNKNOWN")] = cc.get(r.get("category", "UNKNOWN"), 0) + 1
            sarkari["category_counts"] = cc
        rep["expired_dropped"] = dropped

    led["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rep["ledger_size"] = len(jobs)
    rep["bootstrap"] = bootstrap
    if write:
        save_ledger(led, ledger_path)
        os.makedirs(os.path.dirname(os.path.abspath(CHANGED_PATH)), exist_ok=True)
        with open(CHANGED_PATH, "w", encoding="utf-8") as f:
            json.dump({"date": ts, "new": rep["new"], "changed": rep["changed"]}, f, ensure_ascii=False, indent=1)
    return rep
