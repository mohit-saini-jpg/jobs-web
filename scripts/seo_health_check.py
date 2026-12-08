#!/usr/bin/env python3
"""
Daily check of the LIVE site. Exits 1 on any problem, so the GitHub Actions run
fails and GitHub emails the repository owner.
"""
import random
import re
import sys
import urllib.error
import urllib.request

HOST = "topsarkarijobs.com"
BASE = f"https://www.{HOST}"
SAMPLE = 15


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def get(url, tries=3):
    """(status, headers, body). One lost connection is not a problem of the site."""
    for _ in range(tries):
        answer = get_once(url)
        if answer[0] and answer[0] < 500:
            break
    return answer


def get_once(url):
    req =urllib.request.Request(url, headers={"User-Agent": "tsj-seo-health/1.0"})
    try:
        with _OPENER.open(req, timeout=30) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, ""
    except Exception as e:  # DNS, TLS, timeout
        return 0, {}, str(e)


def locs(xml):
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def page_problem(url):
    status, headers, body = get(url)
    if status != 200:
        return f"status {status}"
    if "noindex" in (headers.get("X-Robots-Tag") or "") or re.search(
            r'<meta[^>]+name=["\']robots["\'][^>]+noindex', body, re.I):
        return "noindex"
    m = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', body, re.I)
    if m and m.group(1) != url:
        return f"canonical points to {m.group(1)}"
    return None


def main():
    problems = []

    status, headers, _ = get(f"https://{HOST}/")
    if status not in (301, 308) or not (headers.get("Location") or "").startswith(BASE):
        problems.append(f"https://{HOST}/ (without www) must redirect to www, got status {status}")

    for path in ("/", "/robots.txt", "/all-jobs/"):
        status = get(BASE + path)[0]
        if status != 200:
            problems.append(f"{path} status {status}")

    status, _, index = get(f"{BASE}/sitemap-index.xml")
    if status != 200 or not locs(index):
        problems.append(f"sitemap-index.xml status {status}")
    for sitemap in locs(index):
        urls = locs(get(sitemap)[2])
        if not urls:
            problems.append(f"{sitemap} is empty or unreachable")
        for url in random.sample(urls, min(SAMPLE, len(urls))):
            problem = page_problem(url)
            if problem:
                problems.append(f"{url}: {problem}")

    for p in problems:
        print(f"::error::{p}")
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
