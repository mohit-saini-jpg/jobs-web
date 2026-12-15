# Module: workflows (GitHub Actions)

Kaam: roz ka scrape, build, deploy commit, AI, indexing, notifications. Samay UTC (IST = +5:30).
GitHub schedule aksar der se chalta hai; `punctual-dispatch` chhoote rozana kaam shuru karta hai.
Chart: `WORKFLOWS.md` (IST me). Pipeline order: `CODE_MAP.md` section 2.

## Workflows

| File | Trigger | Kaam | Likhta / commit | Safe to modify |
|---|---|---|---|---|
| `.github/workflows/scraper-fja-education.yml` | 00:07, manual | FJA + education scrape, phir auto-update | `Complete_Jobs_Full_Data.json` | careful |
| `.github/workflows/merge-sr.yml` | push (`merged_sarkari_data.json`), manual | PC upload merge (`scraper/merge_sr_upload.py`) | main data | careful |
| `.github/workflows/auto-update-jobs.yml` | 01:30, push, manual | **roz ki pipeline**: generate + ~20 sudhaar script + commit "Auto v..." | saare pages, sitemap, index | **CRITICAL** |
| `.github/workflows/check-broken-links.yml` | 03:30, auto-update ke baad | gayab slug par 301 | `_redirects` | careful |
| `.github/workflows/seo-health.yml` | 03:30 | live site jaanch | kuch nahi | yes |
| `.github/workflows/ai-nightly.yml` | 04:00, after-run | `scripts/extract_facts.py` | `jobs/`, `data/job-facts.json` | careful |
| `.github/workflows/ai-patch-html.yml` | 07:30, after-run | `patch_ai_html.py` + extract_facts | `jobs/` | careful |
| `.github/workflows/seo-guardian-fullscan.yml` | 08:00 | `seo_guardian.py --full-scan`, clean_pages | `git add -A` | careful |
| `.github/workflows/google-index-daily.yml` | 08:30 | Google Indexing API | `data/google_index_state.json` | careful |
| `.github/workflows/gsc-index-check.yml` | 09:00 | URL inspection | `data/gsc_index_state.json` | careful |
| `.github/workflows/social-autopost.yml` | har 3 ghante | Telegram post | `posted_jobs.txt` | careful |
| `.github/workflows/auto-job-notifications.yml` | har 10 min, 04-17 UTC | workflow ke andar JS se notification | kuch nahi | careful |
| `.github/workflows/punctual-dispatch.yml` | har 5 min, 00-09 UTC | `.github/workflows/punctual_dispatcher.py` | kuch nahi | careful |
| `.github/workflows/send-push-notification.yml` | push (data), manual | `.github/workflows/send-fcm.js` | kuch nahi | careful |
| `.github/workflows/vercel-cleanup.yml` | har 4 ghante | `scripts/vercel_cleanup.py` (naye 3 deploy rakho) | kuch nahi | careful |
| `.github/workflows/generate-static-pages.yml` | manual | poori regen, `.min.js` bhi | sab | careful |
| `.github/workflows/delete-old-pages.yml` | manual | `scripts/delete_old_pages.py` | **pages mitata hai** | CRITICAL |
| `.github/workflows/rebuild-section-data.yml` | manual | section data emergency | `sections-index.json` | careful |
| `.github/workflows/fix-duplicates-onetime.yml` | manual | `fix_duplicate_overview_faq.py` | `jobs/` | careful |
| `.github/workflows/google-index-manual.yml` | manual | Google submit test | state | yes |
| `.github/workflows/google-index-diagnose.yml` | manual | `google-index-diagnose.js` | kuch nahi | yes |
| `.github/workflows/lighthouse.yml` | manual | Lighthouse + `.github/workflows/lh-summary.js` | report | yes |
| `.github/actions/skip-daily-duplicate/action.yml` | daily workflows use karte | ek din me dohra run rokna | - | careful |

Secrets (sirf naam): `GITHUB_TOKEN`, `GROQ_API_KEY`, `GROQ_API_KEY_FACTS`,
`GOOGLE_INDEXING_SA_JSON`, `FIREBASE_SERVICE_ACCOUNT_JSON`, `TELEGRAM_BOT_TOKEN`,
`TELEGRAM_CHANNEL_USERNAME`, `INDEXNOW_KEY`, `VERCEL_TOKEN`.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `main()` | `.github/workflows/punctual_dispatcher.py` | rozana workflow ka samay nikla aur aaj run nahi hua to shuru karo | () -> None | har workflow: `last_run_time()` vs target | `run()` / punctual-dispatch | `gh workflow run` (command) | - | careful | run log |
| `main()` | `.github/workflows/lh-summary.js` | Lighthouse scoreboard | () -> None | parse results | `writeSummary()` / lighthouse | step summary | - | yes | - |

## Dhyaan

- Bot ke push se doosre workflow shuru nahi hote (GitHub niyam). Isliye `workflow_run` aur dispatcher.
- `api/cron/trigger.js` bahar ki cron service se rozana workflow shuru kar sakta hai.
- `scripts/validate.py` auto-update me `scripts/verify_seo.py` ke baad chalta hai (sirf report).
