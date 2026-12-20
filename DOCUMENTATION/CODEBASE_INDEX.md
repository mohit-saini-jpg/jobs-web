# CODEBASE_INDEX: kaunsi jagah, kaunsa module doc

Function ki line: [FUNCTION_INDEX.md](FUNCTION_INDEX.md). Purana file-by-file naksha: `CODE_MAP.md`.

## Code folders

| Jagah | Module doc |
|---|---|
| `scraper/`, `scraper_sarkari.py`, `scripts/scraper_coverage_check.py` | [scrapers](MODULES/scrapers.md) |
| `generate_all.py`, `update_sections_index.py`, `upcoming_filter.py` (+ `scripts/test_upcoming_filter.py`), `build_*.py` (root), `scripts/build_job_index.py`, `scripts/build_chat_index.py`, `scripts/render_detail_samples.py` | [generator](MODULES/generator.md) |
| `scripts/clean_pages.py`, `scripts/seo_pages.py`, `scripts/strip_source_promo.py`, `scripts/fix_tables.py`, root `fix_*.py`, `expire_jobs.py`, `heal_jobposting_schema.py` | [page-fixers](MODULES/page-fixers.md) |
| `scripts/extract_facts.py`, `ai_html_enricher.py` | [ai-facts](MODULES/ai-facts.md) |
| `seo_guardian.py`, `checks/`, `scripts/validate.py`, `scripts/seo_crawl.py` (roz SEO system), `scripts/home_redirects_to_gone.py`, `scripts/local_pipeline.py`, `scripts/verify_seo.py`, `scripts/seo_health_check.py` | [seo-guardian-checks](MODULES/seo-guardian-checks.md) |
| `scripts/build_blog.py`, `scripts/test_build_blog.py` | [blog](MODULES/blog.md) |
| `scripts/og_images.py`, `scripts/og_template.py`, `scripts/test_og_images.py` | [og-images](MODULES/og-images.md) |
| `scripts/build_sitemaps.py`, Google/IndexNow JS in `.github/workflows/`, `sitemap-*.js` | [sitemaps-indexing](MODULES/sitemaps-indexing.md) |
| `.github/workflows/*.yml`, `.github/actions/` | [workflows](MODULES/workflows.md) |
| `middleware.js`, `vercel.json`, `vercel-ignore.js`, `api/` | [vercel-server](MODULES/vercel-server.md) |
| root browser JS (`script.js`, `tsj-*.js`, `sw.js`, ...) | [frontend-js](MODULES/frontend-js.md) |
| `tools/`, `tools-*.js` | [tools](MODULES/tools.md) |
| `vle/`, `supabase/`, `daily-updates-live.js`, `scripts/sync_daily_updates.py` | [vle-supabase](MODULES/vle-supabase.md) |
| `social_autopost.py`, `run_social_autopost.py`, `tsj-push.js`, `scripts/sync_social_profiles.py` (+ `data/social-profiles.json`), `scripts/make_social_banners.py` (`brand/`) | [social-notifications](MODULES/social-notifications.md) |
| purane generators, copies, one-time scripts | [legacy-unused](MODULES/legacy-unused.md) |
| `scripts/gen_function_index.py`, `scripts/validate_docs.py`, `scripts/check_docs_sync.py` | [docs-tooling](MODULES/docs-tooling.md) |

## Bane hue (generated) folders: padhna mana, haath se edit mana

`jobs/`, `education/`, `state/`, `district/`, `vle/` (HTML shells), `category/`, `qualification/`,
`section/`, `state-jobs/`, `all-jobs/`, `sitemap/`. Ye `generate_all.py` aur scripts banati hain.

## Data aur config

Detail: [DATABASE_DOCUMENTATION.md](DATABASE_DOCUMENTATION.md). Config: `config.json`, `tools.json`,
`services.json`, `header_links.json`, `manifest.json`, `robots.txt`, `llms.txt`, `package.json`.

## Purane docs (abhi bhi kaam ke)

`CODE_MAP.md` (8 Dec 2026, file-by-file), `WORKFLOWS.md` (IST chart), `docs/QUICK_REFERENCE.md`,
`docs/SETUP_GUIDE.md`, `docs/WHAT_THIS_DOES_NOT_DO.md`, `README.md`.
