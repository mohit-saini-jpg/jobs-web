#!/usr/bin/env python3
"""
apply_gsc_410.py: gsc-410-report.json ke "clear" URL -> `_gone_urls.txt` (410) apne block me. Haath se, report dekh kar.
Chalao: python scripts/apply_gsc_410.py reports/gsc-410-report.json [--yes]   (--yes ke bina sirf ginti dikhata hai)
Page file repo me rehti hai; build_gone_map.py is block ko 'live page' hone par bhi 410 rakhta hai, clean_pages
deploy se hata deta hai, seo_pages.fix_links internal link hata deta hai. Sitemap me servable() se apne aap nahi.
Kabhi nahi: report me na ho to, ya data/slug-registry.json.
"""
import json
import re
import sys

MARK = "# == GSC-cleared 410 (scripts/apply_gsc_410.py): file repo me, deploy se bahar =="
BASE = "https://www.topsarkarijobs.com"


def main():
    rep = json.load(open(sys.argv[1], encoding="utf-8"))
    paths = sorted({u.replace(BASE, "") for u in rep.get("clear", []) if re.fullmatch(re.escape(BASE) + r"/jobs/[^/]+/", u)})
    print("clear:", len(paths), "| samples:", paths[:10])
    if "--yes" not in sys.argv:
        print("dry: --yes ke bina kuch nahi likha")
        return
    lines = open("_gone_urls.txt", encoding="utf-8").read().splitlines()
    out, skip = [], False
    for l in lines:
        if l == MARK:
            skip = True
            continue
        if skip and not l.strip():
            skip = False
            continue
        if not skip:
            out.append(l)
    out += ["", MARK] + paths + [""]
    open("_gone_urls.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("written", len(paths))


if __name__ == "__main__":
    main()
