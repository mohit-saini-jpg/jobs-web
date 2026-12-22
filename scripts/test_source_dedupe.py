# -*- coding: utf-8 -*-
"""Source dedupe (recruitment key) + job ledger ka test. Run: python scripts/test_source_dedupe.py
Network nahi, repo ka data/job-ledger.json nahi chhuta (temp file)."""
import copy
import os
import sys
import tempfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scraper"))
import job_ledger as L  # noqa: E402
import recruitment_key as rk  # noqa: E402

FAILS = []


def check(name, cond):
    if not cond:
        FAILS.append(name)
        print("FAIL:", name)


def sr(title, org, vac, last, **kw):
    r = {"category": "SR_Latest_Jobs", "title": title, "organization": org, "totalPost": vac,
         "importantDates": {"lastDateApplyOnline": last}, "importantLinks": [{"label": "Apply", "url": "https://x.gov.in/a"}],
         "meta": {"sourceUrl": "https://sr/" + title[:12].replace(" ", "-")}}
    r.update(kw)
    return r


def fja(title, org, vac, last, **kw):
    r = {"basic_details": {"job_title": title, "organization_name": org, "total_vacancies": vac},
         "important_dates": {"last_date_to_apply": last}, "qualification": {"education_qualification": "Graduate"},
         "important_links": {"apply_online": "https://x.gov.in/a"}, "slug": "slug-" + title[:10].lower().replace(" ", "-"),
         "_scraped_from": "https://f/" + title[:8]}
    r.update(kw)
    return r


def master(srs, fjas):
    return {"sarkari_data": {"jobs": srs, "total": len(srs), "category_counts": {}},
            "freejobalert_unified": {"deduped_jobs": fjas}}


# ── org alias ──────────────────────────────────────────────────────────────
check("alias MDL = Mazagon Dock", rk.org_canon("MDL") == rk.org_canon("Mazagon Dock Shipbuilders Limited"))
check("alias BOB = Bank of Baroda", rk.org_canon("BOB") == rk.org_canon("Bank of Baroda"))
check("different org differ", rk.org_canon("SBI") != rk.org_canon("PNB"))

# ── dates / numbers ────────────────────────────────────────────────────────
check("date dmy", rk.parse_date("31/12/2026 upto 05 PM Only.") == "2026-12-31")
check("date words", rk.parse_date("31 December 2026") == "2026-12-31")
check("date dash", rk.parse_date("31-01-2027") == "2027-01-31")
check("date none", rk.parse_date("Notify Soon") is None)

# ── cross-source match (task example) ─────────────────────────────────────
a = rk.facts(sr("MDL Mazagon Recruitment 2026 Apply Online Dock Apprentice 200 Post", "MDL", "200", "06/01/2027"), "sr")
b = rk.facts(fja("Mazagon Dock Apprentice Recruitment 2026-27 - Apply for 200 Posts", "", "200", "06 January 2027"), "fja")
check("MDL SR = Mazagon Dock FJA", rk.same_recruitment(a, b)[0])
# alag last date = alag recruitment
c = rk.facts(fja("Mazagon Dock Apprentice Recruitment", "", "200", "07 January 2027"), "fja")
check("different last date not same", not rk.same_recruitment(a, c)[0])
# alag org same vacancy+date = alag
d = rk.facts(fja("Kerala High Court Assistant Recruitment", "", "200", "06 January 2027"), "fja")
check("different org not same", not rk.same_recruitment(a, d)[0])
# kam vacancy (1-4): ek org ki alag posts ek hi date par -> merge nahi
p1 = rk.facts(fja("CNLU Patna Programme Coordinator Recruitment 2026", "CNLU Patna", "1", "20 January 2027"), "fja")
p2 = rk.facts(fja("CNLU Patna Accountant Recruitment 2026", "CNLU Patna", "1", "20 January 2027"), "fja")
check("small vacancy different posts not merged", not rk.same_recruitment(p1, p2)[0])
# advt same -> match even if vacancy differs
e1 = rk.facts(sr("UPSC NDA Recruitment", "UPSC", "394", "22/12/2026", advtNo="Advt No 10/2026"), "sr")
e2 = rk.facts(fja("UPSC NDA 2027", "", "400", "22 December 2026", basic_details=None) | {
    "basic_details": {"job_title": "UPSC NDA 2027", "notification_number": "10/2026", "total_vacancies": "400"}}, "fja")
check("advt match (vacancy differs)", e1["advt"] and e1["advt"] == e2["advt"] and rk.same_recruitment(e1, e2)[0])

# ── quality gate ───────────────────────────────────────────────────────────
ok, miss = rk.quality_gate(fja("Good Recruitment", "ABC Board", "50", "30 December 2026"))
check("gate pass", ok and not miss)
bad = fja("Thin Recruitment", "ABC Board", "50", "30 December 2026", qualification={})
ok, miss = rk.quality_gate(bad)
check("gate fail eligibility", (not ok) and miss == ["eligibility"])
nolink = fja("NoLink Recruitment", "ABC Board", "50", "30 December 2026", important_links={})
check("gate fail apply_link", rk.quality_gate(nolink) == (False, ["apply_link"]))
nodate = fja("NoDate Recruitment", "ABC Board", "50", "")
check("gate fail last_date", "last_date" in rk.quality_gate(nodate)[1])

# ── ledger ─────────────────────────────────────────────────────────────────
T = date(2026, 12, 22)
with tempfile.TemporaryDirectory() as tmp:
    lp = os.path.join(tmp, "job-ledger.json")
    L.CHANGED_PATH = os.path.join(tmp, "changed-jobs.json")
    m1 = master([sr("MDL Mazagon Dock Apprentice 200 Post", "MDL", "200", "06/01/2027")],
                [fja("Mazagon Dock Apprentice Recruitment 2026-27", "", "200", "06 January 2027"),
                 fja("Solo Recruitment", "SOLO Board", "30", "10 January 2027"),
                 fja("Thin Recruitment", "Thin Board", "30", "10 January 2027", qualification={})])
    r1 = L.process(copy.deepcopy(m1), today=T, ledger_path=lp)
    check("baseline run: nothing new", r1["bootstrap"] and not r1["new"] and not r1["changed"])
    check("one pair", r1["pairs"] == 1 and r1["secondary"] == 1 and r1["list_only"] == 1)
    # dubara wahi data -> koi change nahi
    m2 = copy.deepcopy(m1)
    r2 = L.process(m2, today=T, ledger_path=lp)
    check("same data: no change/new", not r2["new"] and not r2["changed"])
    roles = {(x.get("_ledger") or {}).get("role") for x in m2["freejobalert_unified"]["deduped_jobs"]}
    check("roles set", roles == {"secondary", "solo", "list_only"})
    check("SR primary", m2["sarkari_data"]["jobs"][0]["_ledger"]["role"] == "primary")
    # naya job -> new (ek hi page)
    m3 = copy.deepcopy(m1)
    m3["freejobalert_unified"]["deduped_jobs"].append(fja("Brand New Recruitment", "NEW Board", "12", "15 January 2027"))
    r3 = L.process(m3, today=T, ledger_path=lp)
    check("new job detected once", len(r3["new"]) == 1)
    r3b = L.process(copy.deepcopy(m3), today=T, ledger_path=lp)
    check("seen again: not new", not r3b["new"])
    # last date badli -> changed + note
    m4 = copy.deepcopy(m3)
    m4["sarkari_data"]["jobs"][0]["importantDates"]["lastDateApplyOnline"] = "06/01/2027"
    m4["sarkari_data"]["jobs"][0]["totalPost"] = "250"
    r4 = L.process(m4, today=T, ledger_path=lp)
    check("vacancy change detected", len(r4["changed"]) == 1 and "Vacancies" in r4["changed"][0]["what"])
    lg = m4["sarkari_data"]["jobs"][0]["_ledger"]
    check("updated note on record", lg.get("updated_on") == "2026-12-22" and "Vacancies" in lg.get("updated_what", ""))
    # raw noise (extra unimportant field) -> change nahi
    m5 = copy.deepcopy(m4)
    m5["sarkari_data"]["jobs"][0]["shortInfo"] = "kuch bhi naya text"
    r5 = L.process(m5, today=T, ledger_path=lp)
    check("unimportant field: no change", not r5["changed"])
    # expired job: change check nahi, 30 din baad full JSON se bahar
    old = master([sr("Old Job 10 Post Recruitment", "OLDORG", "10", "01/11/2026")], [])
    r6 = L.process(old, today=T, ledger_path=lp)
    check("expired >30d dropped from JSON", r6["expired_dropped"] == 1 and not old["sarkari_data"]["jobs"])
    exp = master([sr("Expired Job Recruitment 10 Post", "EXPORG", "10", "15/12/2026")], [])
    L.process(copy.deepcopy(exp), today=T, ledger_path=lp)
    exp2 = copy.deepcopy(exp)
    exp2["sarkari_data"]["jobs"][0]["totalPost"] = "99"
    r7 = L.process(exp2, today=T, ledger_path=lp)
    check("expired job: no change check", not r7["changed"] and len(exp2["sarkari_data"]["jobs"]) == 1)

# ── scraper_sarkari: Shine band, SR Offline box ───────────────────────────
src = open(os.path.join(ROOT, "scraper_sarkari.py"), encoding="utf-8").read()
check("no SHINE_CATEGORY_URLS list", "SHINE_CATEGORY_URLS = [" not in src)
check("no SHINE_LATEST_JOBS_URLS list", "SHINE_LATEST_JOBS_URLS = [" not in src)
check("no shine fetch in main", "shine_get_job_links(" not in src.split("def sarkari_main")[1])
check("offline box = normal SR job (filter makes Offline Form)", "\"gb-container-e623eef5\": \"SR_Latest_Jobs\"" in src)

if FAILS:
    print(f"\n{len(FAILS)} FAILED")
    sys.exit(1)
print("OK - source dedupe + ledger tests pass")
