#!/usr/bin/env python3
"""local_pipeline.py -- roz wali CI pipeline (auto-update-jobs.yml) ke build steps local par.

Scraper, git commit/push, Google/Bing/IndexNow ping NAHI chalte: sirf site banana + saaf karna
+ jaanchna, usi kram me jo workflow me hai. Isse local validate.py ka nateeja CI jaisa aata hai
(sirf `python generate_all.py` chalane par post-steps chhoot jaate hain aur galat errors dikhte hain).

Run:  python scripts/local_pipeline.py            (poora, generate_all.py ke saath ~25 min)
      python scripts/local_pipeline.py --no-gen   (generate_all.py chhod kar baaki steps)
Workflow badle to STEPS bhi badlo (same order).
"""
import os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
STEPS = [
    ('scripts/sync_daily_updates.py',),
    ('generate_all.py',),
    ('scripts/build_blog.py',),
    ('fix_education_schema.py',),
    ('fix_schema_dates.py',),
    ('build_redirect_map.py',),
    ('build_gone_map.py',),
    ('build_search_index.py',),
    ('build_unindexed_feed.py',),
    ('scripts/repair_titles.py',),
    ('scripts/dedupe_canonical.py',),
    ('scripts/build_job_index.py',),
    ('scripts/fix_ai_duplication.py', '--apply'),
    ('scripts/inject_dynamic_headings.py', '--apply'),
    ('expire_jobs.py', '--fix'),
    ('update_sections_index.py',),
    ('scripts/build_chat_index.py',),
    ('scripts/clean_pages.py',),
    # SEO system: clean_pages ke baad (final HTML), sitemap noindex/expired dekh kar banta hai
    ('scripts/build_sitemaps.py',),
    ('scripts/build_rss.py',),
    ('scripts/seo_crawl.py', '--fix'),
    ('scripts/validate.py',),
]


def main():
    skip_gen = '--no-gen' in sys.argv
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    for step in STEPS:
        if skip_gen and step[0] == 'generate_all.py':
            continue
        if not os.path.exists(os.path.join(ROOT, step[0])):
            print(f'[skip] {step[0]} (file nahi)')
            continue
        t = time.time()
        r = subprocess.run([PY, *step], cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        print(f'[{"ok" if r.returncode == 0 else "FAIL " + str(r.returncode)}] {" ".join(step)} '
              f'({time.time() - t:.0f}s)')
        for line in tail:
            print('     ', line[:200])


if __name__ == '__main__':
    main()
