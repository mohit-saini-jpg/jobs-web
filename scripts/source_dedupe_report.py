#!/usr/bin/env python3
"""
Dry-run: SR (sarkariresult) aur FJA (freejobalert) me kitni recruitment duplicate hain (data stage key),
aur kitni FJA-only jobs quality gate (last date + eligibility + apply link) me fail.
Kuch bhi likhta nahi. Run (repo root):  python scripts/source_dedupe_report.py [--pairs N] [--json out.json]
"""
import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scraper"))
import recruitment_key as rk  # noqa: E402

SR_CATS = ("SR_Latest_Jobs", "OFFLINE_FORM", "LATEST_JOBS NEW", "UPCOMING_JOBS")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect(master):
    sr = [j for j in (master.get("sarkari_data") or {}).get("jobs", []) if j.get("category") in SR_CATS]
    fja = (master.get("freejobalert_unified") or {}).get("deduped_jobs", []) or []
    return sr, fja


def analyse(master):
    sr_recs, fja_recs = collect(master)
    sr_f = [(r, rk.facts(r, "sr")) for r in sr_recs]
    fja_f = [(r, rk.facts(r, "fja")) for r in fja_recs]
    sr_dated = [f for _, f in sr_f if f["last"]]
    fja_dated = [(r, f) for r, f in fja_f if f["last"]]
    pairs = rk.find_pairs(sr_dated, [f for _, f in fja_dated])
    paired_fja = {id(fj) for _, fj, _ in pairs}
    fja_only = [(r, f) for r, f in fja_dated if id(f) not in paired_fja]
    gate = collections.Counter()
    fail = 0
    for r, _ in fja_only:
        ok, miss = rk.quality_gate(r)
        if not ok:
            fail += 1
            for m in miss:
                gate[m] += 1
    fja_groups = rk.group_same([f for _, f in fja_dated])
    # last date hi nahi: hub/listing page hain ya adhure record
    nodate = [(r, f) for r, f in fja_f if not f["last"]]
    return {
        "sr_total": len(sr_recs), "sr_dated": len(sr_dated),
        "fja_total": len(fja_recs), "fja_dated": len(fja_dated), "fja_nodate": len(nodate),
        "pairs": pairs, "fja_only": len(fja_only), "gate_fail": fail, "gate_missing": dict(gate),
        "fja_groups": fja_groups, "fja_only_recs": fja_only, "nodate": nodate,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "Complete_Jobs_Full_Data.json"))
    ap.add_argument("--pairs", type=int, default=10)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    r = analyse(load(a.data))
    print(f"SR records (latest/offline/upcoming): {r['sr_total']}  (last date mili: {r['sr_dated']})")
    print(f"FJA records: {r['fja_total']}  (last date mili: {r['fja_dated']}, bina date/hub: {r['fja_nodate']})")
    print(f"CROSS-SOURCE DUPLICATE (SR = FJA): {len(r['pairs'])}")
    how = collections.Counter(w.split("+")[0] if w.startswith("advt") else "org+vac/posts" for _, _, w in r["pairs"])
    print("  tareeka:", dict(how))
    for i, (s, fj, why) in enumerate(r["pairs"][: a.pairs], 1):
        print(f"  [{i}] {why}  last={s['last']}")
        print(f"       SR : {s['title'][:90]}")
        print(f"       FJA: {fj['title'][:90]}")
    print(f"FJA ke andar duplicate group (same recruitment 2+ baar): {len(r['fja_groups'])}  (extra pages: {sum(len(g)-1 for g in r['fja_groups'])})")
    for g in r["fja_groups"][:3]:
        print("   FJA group:", " || ".join(x["title"][:50] for x in g[:3]))
    print(f"FJA-only (dated): {r['fja_only']}  -> quality gate FAIL (page nahi, sirf list): {r['gate_fail']}")
    print(f"  kya missing (ek job me kai): {r['gate_missing']}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in r.items() if k in ("sr_total", "sr_dated", "fja_total", "fja_dated", "fja_nodate",
                       "fja_only", "gate_fail", "gate_missing")}
                      | {"pairs": [{"why": w, "sr": s["title"], "fja": fj["title"], "last": s["last"]}
                                   for s, fj, w in r["pairs"]]}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
