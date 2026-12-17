"""
social_autopost.py
-------------------
Free auto-posting module for Telegram.

(X/Twitter posting was removed — as of Feb 2026, X's API has no free tier;
every post costs money via their pay-per-use pricing. Telegram remains
100% free, so that's the only channel this module posts to.)

Install deps (one time):
    pip install requests

Usage:
    from social_autopost import autopost_new_jobs
    autopost_new_jobs(all_jobs)   # all_jobs = list of job dicts

Each job dict is expected to have at least:
    job["_canonical_slug"] (or "slug")  -> used to build OUR OWN site URL
    job["title"]                        -> job title / post name

NOTE: We never post job["url"] / job["sourceUrl"] etc. — on this project those
point to the official/source site, not topsarkarijobs.com. The link that gets
posted is always built as: https://www.topsarkarijobs.com/jobs/{slug}/
See get_own_site_url() below.
"""

import os
import json
import time
import html
import re
import requests


# =============================================================================
# CONFIG — fill these in (env vars recommended over hardcoding)
# =============================================================================

# ---- Telegram ----
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN")

# Can be either:
#   - a public channel username, e.g. "@TopSarkariJobs" (channel must be Public)
#   - a numeric chat ID, e.g. "-1001234567890" (works for Public AND Private
#     channels — get this via https://api.telegram.org/bot<TOKEN>/getUpdates
#     after posting a message in the channel). Numeric ID is the more reliable option.
TELEGRAM_CHANNEL_USERNAME = os.environ.get("TELEGRAM_CHANNEL_USERNAME", "@TopSarkariJobs")

# ---- Dedup tracking file ----
POSTED_JOBS_FILE = "posted_jobs.txt"

# ---- Field name for the job title in your job dict ----
JOB_TITLE_FIELD = "title"

# ---- YOUR site's base URL (must match BASE_URL in generate_all.py) ----
SITE_BASE_URL = "https://www.topsarkarijobs.com"

# Fields that might hold a source/official-site link. We NEVER post these directly —
# they're only checked so we can warn you if a job is missing a usable slug.
_SOURCE_LEAK_FIELDS = ("url", "sourceUrl", "source_url", "apply_link", "official_link")

# ---- Behavior ----
SITE_NAME = "TopSarkariJobs"
DELAY_BETWEEN_POSTS_SECONDS = 2   # be gentle with rate limits when posting many jobs at once
MAX_JOBS_PER_RUN = 20             # safety cap so a huge new-jobs batch doesn't spam-post everything at once


# =============================================================================
# Own-site URL builder
# =============================================================================
#
# IMPORTANT: We deliberately build the link ourselves from the job's slug
# instead of trusting any "url" field in the JSON — on this project, job['url']
# / job['sourceUrl'] etc. point to the OFFICIAL/source site (e.g. sarkariresult.com,
# esb.mp.gov.in), not to our own pages. Posting those would send readers straight
# to the source and give topsarkarijobs.com zero traffic.
#
# This mirrors get_canonical_slug() in generate_all.py:
#   Priority 1: job['_canonical_slug']  (scraper-set, permanent — same as site)
#   Priority 2: job['slug']             (raw scraper slug)
#   Priority 3: job['filename']         (fallback, if present)
# If none of these exist, the job is skipped (never falls back to a source URL).

def _norm_slug(s):
    """Mirrors _norm_slug() in generate_all.py EXACTLY — must stay in sync.
    Lowercases, converts spaces/underscores to dashes, collapses repeated
    dashes, strips leading/trailing dashes, and truncates to 80 chars (the
    same limit generate_all.py uses when writing /jobs/{slug}/ folders)."""
    if not s:
        return ""
    s = str(s).strip().lower()
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")[:80].strip("-")


def get_own_site_url(job):
    """
    Build the canonical topsarkarijobs.com detail-page URL for a job,
    matching the /jobs/{slug}/ pattern used by generate_all.py.
    Returns None if no usable slug can be found (job is skipped, not posted).
    """
    raw_slug = (
        str(job.get("_canonical_slug") or "").strip()
        or str(job.get("slug") or "").strip()
        or str(job.get("filename") or "").strip()
    )
    if not raw_slug:
        return None

    # Strip SR category prefix (sr_result-, sr_admit_card-, etc.) and a
    # trailing hex hash — same cleanup generate_all.py applies to raw slugs
    # (only relevant for Priority-2/3 fallback; _canonical_slug is already clean).
    if not job.get("_canonical_slug"):
        raw_slug = re.sub(r"^sr_[a-z_]+-", "", raw_slug)
        _tail = re.search(r"-([0-9a-f]{6,8})$", raw_slug)
        if _tail and not _tail.group(1).isdigit():
            raw_slug = raw_slug[: -len(_tail.group(0))]

    slug = _norm_slug(raw_slug)
    if not slug:
        return None

    return f"{SITE_BASE_URL}/jobs/{slug}/"


def _warn_if_source_url_only(job):
    """Log a warning (does not raise) if a job has no slug but does have a
    source/official link — so you notice a job that would otherwise be silently
    skipped instead of accidentally posting the wrong link."""
    for field in _SOURCE_LEAK_FIELDS:
        if job.get(field):
            title = job.get(JOB_TITLE_FIELD, "Unknown job")
            print(f"[AutoPost] WARNING: '{title}' has no _canonical_slug/slug but "
                  f"has a '{field}' field pointing off-site. Skipping instead of "
                  f"posting a source-site link.")
            return


# =============================================================================
# Dedup helpers
# =============================================================================

def _load_posted_urls():
    """Return a set of job URLs that have already been posted."""
    if not os.path.exists(POSTED_JOBS_FILE):
        return set()
    with open(POSTED_JOBS_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())


def _mark_as_posted(url):
    """Append a URL to the posted-jobs tracking file."""
    with open(POSTED_JOBS_FILE, "a", encoding="utf-8") as f:
        f.write(url.strip() + "\n")


# =============================================================================
# Telegram posting
# =============================================================================

def post_to_telegram(title, url):
    """
    Post a single job update to a Telegram channel via the Bot API.
    Returns True on success, False on failure. Never raises.
    """
    if "YOUR_" in TELEGRAM_BOT_TOKEN:
        print("[Telegram] Bot token not configured — skipping Telegram posting.")
        return False

    api_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    # Telegram's HTML parse_mode requires <, >, & to be escaped or the whole
    # request is rejected with 400 Bad Request: can't parse entities.
    safe_title = html.escape(title)
    message = f"🚨 <b>{safe_title}</b>\n\nApply now: {url}"

    payload = {
        "chat_id": TELEGRAM_CHANNEL_USERNAME,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    try:
        response = requests.post(api_url, data=payload, timeout=15)
        if not response.ok:
            # Print Telegram's actual error description (e.g. "chat not found",
            # "bot was blocked", "not enough rights to post") — this is the
            # single most useful line for debugging a failed post.
            print(f"[Telegram] API error {response.status_code} for '{title}': {response.text}")
            return False
        result = response.json()
        if result.get("ok"):
            print(f"[Telegram] Posted: {title}")
            return True
        else:
            print(f"[Telegram] API returned failure for '{title}': {result}")
            return False
    except Exception as e:
        print(f"[Telegram] Failed to post '{title}': {e}")
        return False


# =============================================================================
# Extra free channels (2026-12-17): Bluesky + Mastodon. Each is skipped unless its
# GitHub secrets are set, so nothing breaks before the owner adds them.
#   BLUESKY_HANDLE, BLUESKY_APP_PASSWORD  (bsky.app > Settings > App passwords)
#   MASTODON_INSTANCE (e.g. https://mastodon.social), MASTODON_TOKEN
#     (instance > Preferences > Development > New application, scope write:statuses)
# =============================================================================

_BSKY = {}


def post_to_bluesky(title, url):
    handle = os.environ.get("BLUESKY_HANDLE", "").strip()
    password = os.environ.get("BLUESKY_APP_PASSWORD", "").strip()
    if not handle or not password:
        return False
    try:
        if "jwt" not in _BSKY:
            r = requests.post("https://bsky.social/xrpc/com.atproto.server.createSession",
                              json={"identifier": handle, "password": password}, timeout=15)
            if not r.ok:
                print(f"[Bluesky] login failed {r.status_code}: {r.text[:200]}")
                return False
            _BSKY.update(jwt=r.json()["accessJwt"], did=r.json()["did"])
        text = f"{title[:200]}\n\n{url}"
        start = len(text.encode("utf-8")) - len(url.encode("utf-8"))
        record = {
            "$type": "app.bsky.feed.post", "text": text,
            "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "facets": [{"index": {"byteStart": start, "byteEnd": start + len(url.encode("utf-8"))},
                        "features": [{"$type": "app.bsky.richtext.facet#link", "uri": url}]}],
            "embed": {"$type": "app.bsky.embed.external",
                      "external": {"uri": url, "title": title[:300], "description": "Top Sarkari Jobs"}},
        }
        r = requests.post("https://bsky.social/xrpc/com.atproto.repo.createRecord",
                          headers={"Authorization": "Bearer " + _BSKY["jwt"]},
                          json={"repo": _BSKY["did"], "collection": "app.bsky.feed.post", "record": record},
                          timeout=15)
        if r.ok:
            print(f"[Bluesky] Posted: {title}")
            return True
        print(f"[Bluesky] API error {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"[Bluesky] Failed '{title}': {e}")
    return False


def post_to_mastodon(title, url):
    instance = os.environ.get("MASTODON_INSTANCE", "").strip().rstrip("/")
    token = os.environ.get("MASTODON_TOKEN", "").strip()
    if not instance or not token:
        return False
    try:
        r = requests.post(instance + "/api/v1/statuses",
                          headers={"Authorization": "Bearer " + token, "Idempotency-Key": url},
                          data={"status": f"🚨 {title[:400]}\n\n{url}\n\n#SarkariNaukri #GovtJobs",
                                "visibility": "public"}, timeout=15)
        if r.ok:
            print(f"[Mastodon] Posted: {title}")
            return True
        print(f"[Mastodon] API error {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"[Mastodon] Failed '{title}': {e}")
    return False


# =============================================================================
# Main entry point
# =============================================================================

def autopost_new_jobs(jobs):
    """
    Main function to call from generate_all.py (or run_social_autopost.py).

    jobs: list of job dicts (e.g. loaded from Complete_Jobs_Full_Data.json)

    For every job not already in posted_jobs.txt, attempts to post to
    Telegram. On success, marks the job URL as posted.
    """
    if not jobs:
        print("[AutoPost] No jobs provided — nothing to post.")
        return

    posted_urls = _load_posted_urls()

    # Build (job, own_site_url) pairs, skipping jobs that have no usable slug
    # and jobs whose own-site URL has already been posted.
    candidates = []
    for j in jobs:
        own_url = get_own_site_url(j)
        if own_url is None:
            _warn_if_source_url_only(j)
            continue
        if own_url in posted_urls:
            continue
        candidates.append((j, own_url))

    if not candidates:
        print("[AutoPost] No new jobs to post — all already posted (or no slugs found).")
        return

    if len(candidates) > MAX_JOBS_PER_RUN:
        print(f"[AutoPost] {len(candidates)} new jobs found, capping this run to {MAX_JOBS_PER_RUN}.")
        candidates = candidates[:MAX_JOBS_PER_RUN]

    print(f"[AutoPost] Posting {len(candidates)} new job(s)...")

    for job, url in candidates:
        title = job.get(JOB_TITLE_FIELD, "New Sarkari Job Alert")

        tg_ok = False
        try:
            tg_ok = post_to_telegram(title, url)
        except Exception as e:
            print(f"[AutoPost] Unexpected Telegram error for '{title}': {e}")

        if tg_ok:
            # Extra channels: best effort, only for a job Telegram accepted (keeps one dedupe list).
            post_to_bluesky(title, url)
            post_to_mastodon(title, url)
            _mark_as_posted(url)
        else:
            print(f"[AutoPost] Telegram post failed for '{title}' — will retry next run.")

        time.sleep(DELAY_BETWEEN_POSTS_SECONDS)

    print("[AutoPost] Done.")


# =============================================================================
# Standalone test / manual run
# =============================================================================

if __name__ == "__main__":
    # Quick manual test using Complete_Jobs_Full_Data.json if present in the same folder
    data_file = "Complete_Jobs_Full_Data.json"
    if os.path.exists(data_file):
        with open(data_file, "r", encoding="utf-8") as f:
            all_jobs = json.load(f)
        # If your JSON is a dict of categories rather than a flat list, flatten it first, e.g.:
        # all_jobs = [job for category in all_jobs.values() for job in category]
        autopost_new_jobs(all_jobs)
    else:
        print(f"'{data_file}' not found. Run this from generate_all.py instead, "
              f"passing your jobs list directly to autopost_new_jobs().")
