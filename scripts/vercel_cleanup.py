"""Keep Vercel Hobby storage under the 10 GB limit.

Every READY deployment stores a full copy of the site (~1.2 GB). Vercel's
retention policy always keeps the 10 newest production deployments, so
10 copies fill Deployment Storage and Functions Storage. This script deletes
older READY deployments and keeps only the newest KEEP ones, plus the one
the live domain points to.

Needs the repo secret VERCEL_TOKEN (the owner adds it in GitHub:
Settings > Secrets and variables > Actions). Without it, the script prints a
note and exits 0, so the pipeline never fails because of it.

Run by hand:  VERCEL_TOKEN=... python scripts/vercel_cleanup.py [--dry-run]
"""
import json
import os
import sys
import urllib.request

TEAM_ID = "team_svbxjIXp2TxKo5WI8YvZEpZD"
PROJECT_ID = "prj_y8g12tBBkrXqyYwt980p6sAYXOQd"
KEEP = 3  # newest READY deployments kept, for quick rollback
API = "https://api.vercel.com"


def call(method, path, token):
    sep = "&" if "?" in path else "?"
    req = urllib.request.Request(
        f"{API}{path}{sep}teamId={TEAM_ID}", method=method,
        headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    return json.loads(body) if body else {}


def main():
    token = os.environ.get("VERCEL_TOKEN", "").strip()
    dry = "--dry-run" in sys.argv
    if not token:
        print("VERCEL_TOKEN not set: skipping Vercel cleanup.")
        return 0
    live = call("GET", f"/v9/projects/{PROJECT_ID}", token)["targets"]["production"]["id"]
    ready, until = [], ""
    for _ in range(10):
        q = f"/v6/deployments?projectId={PROJECT_ID}&state=READY&limit=100" + (f"&until={until}" if until else "")
        page = call("GET", q, token)
        ready += page.get("deployments", [])
        until = (page.get("pagination") or {}).get("next")
        if not until:
            break
    ready.sort(key=lambda d: d["created"], reverse=True)
    keep = {d["uid"] for d in ready[:KEEP]} | {live}
    old = [d for d in ready if d["uid"] not in keep]
    print(f"READY deployments: {len(ready)}, keeping {len(keep)} (live {live}), deleting {len(old)}")
    for d in old:
        if dry:
            print("  would delete", d["uid"])
            continue
        try:
            call("DELETE", f"/v13/deployments/{d['uid']}", token)
            print("  deleted", d["uid"])
        except Exception as e:  # one failure must not stop the rest
            print("  could not delete", d["uid"], e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
