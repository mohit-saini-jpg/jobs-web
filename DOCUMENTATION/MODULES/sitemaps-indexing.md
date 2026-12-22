# Module: sitemaps-indexing (Google tak pahunchana)

Kaam: sitemap banana, Google Indexing API / IndexNow ko naye URL bhejna, Search Console se
index status lena, aur SEO reports.

## Files

| File | Kaam | Input -> Output | Kaun chalata | Safe to modify |
|---|---|---|---|---|
| `scripts/build_sitemaps.py` | **mukhya sitemap** disk ke pages se | pages -> `sitemap*.xml`; `MAX_AGE_DAYS` None (har active job; expired bahar) | auto-update, delete-old | **CRITICAL** |
| `scripts/build_priority_sitemap.py` | `sitemap-priority.xml` = sirf ACTIVE pages + `data/priority-urls.json` (Google/IndexNow order); `collect()` purane notice pages bhi batata | pages -> sitemap | `build_sitemaps.py` ke andar | careful |
| `scripts/check_sitemap_urls.py` | har sitemap URL 200/indexable (404, 301, 410, noindex, canonical) | sitemaps -> exit 1 | validate.py `[sitemap-urls]` | safe |
| `scripts/fix_orphan_urls.py` | purane URL bina page -> 301/410 (marker blocks `_redirects`/`_gone_urls.txt`) | -> rules | auto-update (map se pehle) | careful |
| `scripts/canonical_overview_dups.py` | Quick Overview duplicate -> canonical original | pages | auto-update | careful |
| `scripts/build_rss.py` | `feed.xml` (RSS 2.0, naye 100 jobs, sitemap-jobs-new se; title/desc page ka apna) | sitemap -> `feed.xml`; homepage `<link rel="alternate">` | auto-update (sitemaps ke baad) | safe |
| `.github/workflows/build_sitemaps.py` | purani copy | same | sirf full regen | careful |
| `.github/workflows/generate_sitemap.js` | job sitemap | `jobs-index.json` -> `sitemap-jobs.xml` | full regen | careful |
| `sitemap-generator.js` | sitemap (purana) | main data -> sitemap | delete-old | careful |
| `sitemap-jobs-generator.js` | purana | - | koi nahi | unused |
| `.github/workflows/google-index-submit.js` | Google Indexing API (quota-safe) | naye job URL -> Google | google-index-daily, manual | careful: quota |
| `.github/workflows/save-google-index-state.js` | state file race-safe commit | -> `data/google_index_state.json` | google-index-daily | careful |
| `.github/workflows/gsc_check_index_status.js` | URL Inspection API | -> state | gsc-index-check | careful |
| `.github/workflows/save-gsc-index-state.js` | state commit | -> `data/gsc_index_state.json` | gsc-index-check | careful |
| `.github/workflows/google-index-diagnose.js` | ek baar jaanch | - | manual | yes |
| `.github/workflows/indexnow-ping.js` | Bing/Yandex ping | URLs -> IndexNow | auto-update | yes |
| `scripts/export_google_data.js` | GSC/GA4 data export (haath se) | -> `exports/` (git me nahi) | manual | yes |
| `scripts/analyze_gsc_export.py` | export padh kar kya karein | `exports/` -> print | manual | yes |
| `scripts/scan_site.py` | site ki ginti | pages -> `data/site-scan.json` | manual | yes |
| `scripts/build_dashboard.py` | SEO dashboard | data -> `reports/seo_dashboard.html` (git me nahi) | manual | yes |

Secrets (sirf naam): `GOOGLE_INDEXING_SA_JSON`, `INDEXNOW_KEY`.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `main()` | `scripts/build_sitemaps.py` | saare sitemap disk se | () -> None | `urls_from_dir()`, `quality_job_urls()` -> `write_urlset()`, `write_index()` | / workflows, adapter | sitemap files likhta hai | - | CRITICAL | `checks/sitemap_sync.py` |
| `servable()` | `scripts/build_sitemaps.py` | URL sitemap me jaane layak? | path -> bool | noindex, moved, expired | `_is_noindex()`, `_moved_paths()` / | - | - | careful | - |
| `collectCandidates()` | `.github/workflows/google-index-submit.js` | kaunse URL bhejein | () -> list | naye, khule, asli page | `isOpenJobPosting()`, `urlIsRealPage()` / | disk padhta hai | - | careful | run log |
| `publish()` | `.github/workflows/google-index-submit.js` | Google ko URL | url -> result | JWT token | `getAccessToken()` / | network | quota par rukta | careful | - |
| `mergeStates()` | `.github/workflows/save-google-index-state.js` | local + origin state milana (race) | a, b -> state | union | / `main()` | git push | retry | careful | - |
| `postIndexNow()` | `.github/workflows/indexnow-ping.js` | IndexNow POST | urls -> None | - | / | network | - | yes | - |

## SEO system (2026-12-16)

- Sitemap: har active (validThrough aage/nahi) job, umar ki seema nahi; expired = noindex (`clean_pages.OLD_CLOSED_NOINDEX_DAYS = 0`) aur bahar.
  lastmod = first-seen, ya JSON-LD `dateModified` (aaj se pehle aur naya ho to). Final HTML par dobara banta hai (workflow).
- `/all-jobs/`: `quality_job_urls(keep_thin=True)`: thin pages sitemap se bahar par link hote hain (orphan nahi).
- Category/section pages: `without_empty_lists()`: khaali list sitemap me nahi, job aate hi apne aap andar.
- IndexNow (`.github/workflows/indexnow-ping.js`): commit step `$RUNNER_TEMP/changed-files.txt` likhta hai; sirf naye/badle
  indexable pages (noindex nahi). Key: secret `INDEXNOW_KEY`, warna root ki key file `<32hex>.txt` (abhi `81ee32a562315ef5f3b03a8cf23bb1e2.txt`).
- `/jobs/` -> `/all-jobs/` 301 (`vercel.json` + `_redirects`).
- Verification files root me (mat hatao): `yandex_b25f0e47d8c973d6.html` (Yandex Webmaster).

## Index-priority (2026-12-22)
Strategy + numbers: `DOCUMENTATION/INDEXING_STRATEGY.md`. Google submit order: badle -> naye -> priority list -> baaki naye first-seen; IndexNow: badle -> priority (3 din) -> hubs.

## GSC 410 keep-list (2026-12-22)

Files: `scripts/gsc_candidates.py` (candidate list), `scripts/gsc_keep_list.js` (GSC check), `.github/workflows/gsc-keep-list.yml` (manual run), `scripts/apply_gsc_410.py` (apply, only with `--yes`), `scripts/test_gsc_keep_list.js` (norm test).

- `norm()` keeps only the path: host, `?query` (utm_campaign) and `#fragment` are dropped, so impression rows for `/jobs/x/?utm_campaign=..` match the real page.
- URL Inspection runs with concurrency 4 and is resumable: results are stored in gsc-inspect-state.json under data/ (actions/cache, key `gsc-inspect-state-<run_id>`, restore-keys prefix, also uploaded in the artifact). A repeat run skips URLs already inspected. The report shows `seconds_per_url`, `inspected_this_run`, `inspected_total`.
- Nothing is applied by the workflow. Apply is a separate manual step after the owner reads the report.
