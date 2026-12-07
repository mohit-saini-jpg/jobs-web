#!/usr/bin/env python3
"""
Last check of the pipeline: does any built job page break the rules again?

Run from repo root, after clean_pages.py:  python3 scripts/verify_seo.py [FILE...]
Prints a count per problem with examples and exits 1 when something is wrong.
"""
import collections
import glob
import json
import re
import sys

from seo_pages import LD_RE, TODAY

REQUIRED = ("title", "description", "datePosted", "hiringOrganization", "jobLocation")


def problems(page):
    for block in LD_RE.findall(page):
        try:
            node = json.loads(block)
        except ValueError:
            yield "broken JSON-LD"
            continue
        if not isinstance(node, dict) or node.get("@type") != "JobPosting":
            continue
        for key in REQUIRED:
            if not node.get(key):
                yield "JobPosting without " + key
        if str(node.get("datePosted") or "")[:10] > TODAY:
            yield "datePosted in the future"
        if node.get("validThrough") and str(node["validThrough"])[:10] < TODAY:
            yield "JobPosting on a closed job"
        if re.search(r'"streetAddress"', block) and "Office Address" not in page:
            yield "street address that the page does not show"


def main():
    paths = sys.argv[1:] or glob.glob("jobs/*/index.html") + glob.glob("state/**/index.html", recursive=True)
    found = collections.defaultdict(list)
    for path in paths:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for problem in problems(f.read()):
                found[problem].append(path)
    print("Checked %d pages, %d kinds of problem" % (len(paths), len(found)))
    for problem, where in sorted(found.items()):
        print("- %s: %d pages, e.g. %s" % (problem, len(where), where[0]))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
