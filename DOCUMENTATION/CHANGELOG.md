# CHANGELOG

Append-only: naya entry sabse neeche jodo. Purani line kabhi mat badlo ya mitao
(`scripts/validate_docs.py` jaanchta hai). Format: `## YYYY-MM-DD` phir bullets: kya badla, files.

## 2026-12-08

- `CODE_MAP.md` aur `WORKFLOWS.md` bane. `ai_html_enricher.py` band.

## 2026-12-13

- Indexing audit fixes: `scripts/clean_pages.py` (STATE_COPY_NOINDEX, OLD_CLOSED_NOINDEX_DAYS),
  `scripts/seo_pages.py` (employer/title from page), `generate_all.py`, `scraper/scraper_education.py`.
- `scripts/strip_source_promo.py` JSON-LD aur meta se bhi source naam hatata hai.
- `scripts/vercel_cleanup.py` + `.github/workflows/vercel-cleanup.yml` jode.

## 2026-12-15

- Docs system bana: `AI_HANDOVER.md`, `MASTER_PROJECT_DOCUMENTATION.md`,
  `PROJECT_DOCUMENTATION_RULES.md`, `DOCUMENTATION_COVERAGE_REPORT.md`, `DOCUMENTATION/` (14 module docs).
- Nayi scripts: `scripts/gen_function_index.py`, `scripts/validate_docs.py`, `scripts/check_docs_sync.py`.
- `CLAUDE.md` me "DOCUMENTATION SYNC (MANDATORY)" section. Site code nahi badla.

- Stop hook `.claude/settings.json` me joda (`python scripts/validate_docs.py --hook`), owner ki haan ke baad.

- `CLAUDE.md`: SMART WORKING MODE section (issue memory, tokens, plugins, push). `DOCUMENTATION/KNOWN_FIXES.md` bana (8 pakke fixes).
- `.claude/settings.json`: Read deny list badhi (generated HTML dirs, badi JSON, logs, .env/secrets); plugin `context-optimizer@cco` 5.1.1 enabled.

- Source link leak fix: `generate_all.py` `_BLOCKED_HOST_RE`/`is_blocked()`, `scripts/strip_source_promo.py` (`SOURCE_HOST_RE`,
  `RESIDUE_RE`, `source_traces()`), `scripts/validate.py` source-trace check. Live pages bhi saaf kiye.
- Naya `scripts/scraper_coverage_check.py`. PC `scraper_sarkari.py` me `sr_coverage_complete()` (repo ke bahar).
- `scraper/scraper_unified_fja.py`: `_promote_glance()`, naya `_is_empty_job()`, `[skip-empty]` log (FJA ~14% jobs drop fix).
- FJA `_fja_coverage_complete()`, `_AD_TEXT_RE` false-positive fix; SR `sr_lossless_kv()` + dummyAdmitCardDate; `strip_source_promo` promo rows cleaner.
- FJA same-title alag jobs ab alag (`_facts_conflict`, `_disambiguate_title`); badge se SR_ prefix hataya; `DOCUMENTATION/NEXT_CHAT_PROMPTS.md` (layout + human text analysis/prompts).
- Detail page compact layout: `generate_all.py` `_dp_*` helpers + `build_detail_page()` header (type-wise 4 facts, pehla button, last date chip, links upar, chhote tables); `TEMPLATE_VERSION` `20261215.1-compact`; naya `scripts/render_detail_samples.py`.
- `build_detail_page()`: title/meta/share me asli post count (`_dp_posts`); "(Course Name Posts)" title bug fix.
- SEO audit (`docs/SEO_AUDIT.md`, naya `scripts/seo_crawl.py`): header/homepage/tools/resume-maker ke 301/404 internal links seedhe; `build_redirect_map.py` redirect chains collapse + `vercel.json` 4 chains; `seo_pages.py` khaali FAQ answer hatao; `generate_all.py` `smart_title_cut()` adhoore joiner shabd + `_BLOCKED_PROFILE_RE`; `strip_source_promo.py` badge source code + source profile link; `clean_pages.py` `drop_empty_ai_markers()`; `validate.py` `[nav-redirect-links]` check.
- SEO audit faisle A-H + permanent SEO system: `scripts/home_redirects_to_gone.py` (`/jobs/`->`/` 301: 174 successor 301, 1,023 -> `_gone_urls.txt` 410); `clean_pages.OLD_CLOSED_NOINDEX_DAYS` 0 (expired noindex); `build_sitemaps.MAX_AGE_DAYS` None + lastmod `dateModified` + `quality_job_urls(keep_thin)`; `/jobs/`->`/all-jobs/` 301 (`vercel.json`, `_redirects`); 12 junk files delete (410); `_redirects` 5 conflict saaf; `seo_crawl.py` rewrite (`--fix --report --fail`, `fix_dup_titles`); `seo_pages` TITLE_MAX/DESC_MAX/`one_h1`; `validate.py [seo-system]`; `generate_all.py` `_hub_links_html()` + UTF-8 stdout + TEMPLATE_VERSION `20261216.2-hublinks`; `indexnow-ping.js` badle URL + key file; workflow SEO steps + SEO gate; naya `scripts/local_pipeline.py`.

- 2026-12-16: GSC 404 cleanup — middleware junk-tail 301 rule, 3 naye 301 + 8 naye 410; GSC Request indexing (/ , /category/), Rich Results 2 job pages pass.

- 2026-12-16: Ranking fixes — dedupe_canonical wider grouping (dup titles 721->324 local), dup title last-date fallback, broken-link fixer one-target-per-source, seo_crawl orphan self-heal.

- 2026-12-17: Duplicate pages 301 merge (dedupe_canonical), fast location split. Vercel "Account is blocked" = doosra Vercel account bhi repo se juda (site deploy theek).

- 2026-12-17: Social auto-post me Bluesky + Mastodon; RSS feed.xml (scripts/build_rss.py) CI me; homepage par RSS link.

- 2026-12-17: Yandex Webmaster verification file (yandex_b25f0e47d8c973d6.html) + sitemap; Bluesky profile + BLUESKY_HANDLE secret.

- 2026-12-17: build_job_index redirected (merged) pages skip karta hai (SEO gate link_301 fix).

- 2026-12-17: SEO warnings fix: title dangling-end/`&amp;` length (seo_pages, seo_crawl), dup title tail, thin job noindex,follow (seo_crawl.fix_thin); homepage JS fallback se "Latest Jobs New" card hataya; social profiles ek jagah `data/social-profiles.json` (+ Bluesky sameAs, `scripts/sync_social_profiles.py`); Instagram `?igsh=` tracking hataya; validate.py khaali slug-check guard; `DOCUMENTATION/GENERATE_ALL_WALKTHROUGH.md`.

- 2026-12-17: Social profiles check+fix (FB bio/links, Instagram bio, YouTube naam/description/banner/email/link, X naam/bio/website/banner, LinkedIn naam/headline/website/cover/URL, Pinterest, Quora, Medium, Bluesky banner); sameAs + footer me LinkedIn/Pinterest/Quora/Medium; `scripts/make_social_banners.py` (`brand/`).
- 2026-12-17: Facebook brand Page banaya ("Top Sarkari Jobs", id 61597633293253, News & media website, logo/cover/bio/website/email). Site footer + `sameAs` ab personal profile ki jagah Page par; `sync_social_profiles.py` dono id pehchanta hai.
- 2026-12-17: Pending safai: claude-mem 17.13.0 install (PC, telemetry off); pre-commit docs hook (warn); `Qualification_Wise_Jobs.json` ab auto-update me stage; patch_generator + patch_ai_html steps/files hataye (0 badlaav karte the); 24 legacy files mitayi (tag `pre-legacy-cleanup-2026-12-17`); naya doc MODULES/scraper-sarkari.md; validate_docs append-only history me path check skip; kuch docstrings.
- 2026-12-17: Facebook Page username `topsarkarijobs` set; site links/sameAs ab https://www.facebook.com/topsarkarijobs.
- 2026-12-18: Homepage manual sections (Govt Scheme, Today Updates, CSC PDF/Link) ab `/vle/admin/` form se: Supabase `daily_updates` (RLS: sab padhein, sirf admin likhe), homepage `daily-updates-live.js` turant dikhata hai, `scripts/sync_daily_updates.py` pipeline me `dailyupdates.json` me jodta/hide karta hai (fallback JSON, URL kabhi nahi tootta).
- 2026-12-18: sarkarinetwork Upcoming scrape band (purane UPCOMING_JOBS carry forward, pages/URL zinda). Upcoming card + `/section/upcoming-jobs/` ab saari jobs se date filter (`upcoming_filter.py`, `_upcoming_pool()`): apply start future / "Coming Soon" wali; start aa gaya to bahar (purane upcoming -> latest-jobs). Adhura data bhi card par (jo hai). Workflow + `update_sections_index.py` ab UPCOMING_JOBS/OFFLINE_FORM overwrite nahi karte. Test `scripts/test_upcoming_filter.py`.
- 2026-12-18: Password reset theek: Supabase Site URL `localhost:3000` tha (recovery/confirm mail link toot-ta tha) -> `https://www.topsarkarijobs.com` + redirect allow-list; naya page `/vle/reset-password/` (`vle/vle-reset.js`), admin login par "Password bhool gaye?".
- 2026-12-18: Upcoming duplicate fix: ek job jo SN/FJA/SR me alag title se aati thi (RRC ER 3304, KPTCL 1375, UKMSSB 30, HPRCA 232, JKSSB 178, SECR 46, CGSSB 215) ab ek card. `upcoming_filter.group_same_jobs()` + `posts_count()`; group me taaza source (SR/FJA) ki date purane SN record se upar. Test `scripts/test_upcoming_filter.py` (group 5 cases).
- 2026-12-18: Duplicate title fix: listing alias pages (qualification = category/study, latest-* aliases, jk/daman-diu, important-csc-*) ka canonical main page par (`_listing_canonical`). `dedupe_canonical.py`: "Not specified" = khaali, purane template ke job copies bhi merge. /category/study/ cards: ek size chips, count pill, mobile 2-col, group text sr-only (Prompt 7).
- 2026-12-18: `/state/` aur `/education/` landing ab card grid (mobile 2, tablet 3, desktop 4 column): bada state naam, asli ginti ("55 jobs" / "50 updates", pehle "Posts" galat tha), "Dekho ->". Education me "Other All India Entrance/Exams" alag group "All India Exams & Entrance". `build_listing_page(hub_grid=True)`; H1, link href/text, schema wahi.
- 2026-12-18: CSC alias 301 ke baad header/home/tools links seedhe `/section/importantcsc-pdf|link/` par (seo_crawl link_301 on `/`).
- 2026-12-18: Admission ab sarkarinetwork se nahi. `scraper_sarkari.py` ka poora sn_* scraper hata diya (Upcoming + Admission dono band; purane UPCOMING_JOBS/ADMISSIONS items carry forward, bane pages zinda). Admission card + `/section/admissions/` ab FJA education data se title-keyword filter (`education_filter.py`: admission/counselling/registration/application form). `/education/` par category groups + naye pages `/education/category/<slug>/` (0 item wali page nahi banti). Purane `/education/<state>/` same. Test: `scripts/test_education_filter.py`.
- 2026-12-18: `DOCUMENTATION/AIOS_PROMPT.md`: doosre PC ke AIOS ke liye social + blog department prompt (site facts ke saath). Docs fix: FUNCTION_INDEX regen, test_education_filter doc.
- 2026-12-19: CI 60 min timeout fix: `clean_pages.py`, `inject_dynamic_headings.py`, `seo_guardian.py` ab multi-core Pool (KNOWN_FIXES). Admission ab FJA education ke asli source order me (`_rank` in generate_all `_EDU_CAT_ITEMS`, pehle category-wise group). Baaki sections ka order scraper JSON order se pehle se source jaisa (education scraper date-sort hata chuka, FJA recency = source, SR list order).
- 2026-12-20: Blog live: `scripts/build_blog.py` (`content/blog/<slug>.md` -> `/blog/`, `sitemap-blog.xml`), naya `build-blog.yml` (content/blog push par pages bana kar commit), `auto-update-jobs.yml`/`generate-static-pages.yml`/`local_pipeline.py` me step, `seo_crawl.py` `/blog/` bhi jaanchta hai. Pehli 3 posts: BPSC AEDO, CAPF SI LDCE, DLSA Narnaul PLV. Posts AIOS likhta hai.
- 2026-12-20: FJA education page ka "New Edu Updates" box ab scrape hota hai (`parse_new_updates`, section `new-edu-updates`; `/education/` par sabse upar, listings me pehle). Har state ki top 50 ke baad bhi 180 din tak ki admission/counselling/registration/form rows (admission items 158 -> 585). `/section/admissions/`: jinki last date baaki (`education_filter.last_apply_date`) wo upar, card par Last Date. Footer/menu me Blog link. Test: `scripts/test_education_box.py`.
- 2026-12-20: Har page ka apna share (OG) image: `scripts/og_images.py` + `og_template.py`, branch `og-images`, `/og/` rewrite, pipeline step "Share images". Doc: MODULES/og-images.md
- 2026-12-20: Har blog post me home page ka bold link (`HOME_LINK`, `scripts/build_blog.py`), test ke saath.
- 2026-12-20: OG image ke 30 presenters badle (owner ki 5x6 sheet se, haath poore), layout me unke liye chaudi jagah, TEMPLATE_VERSION 2
- 2026-12-20: OG images CI fix (ubuntu26.04 par Playwright), naya `og-images.yml`
- 2026-12-20: OG design v3 (bada text/logo/character), TEMPLATE_VERSION 3; sample approval baaki
- 2026-12-20: OG content type-wise (Result Declared/Admit Card Released/कुल पद/अंतिम तिथि, walk-in, syllabus, state hub, Page N) + status pages ke og/twitter title-description, og:image:type. TEMPLATE_VERSION 4. Approval baaki.
- 2026-12-21: Header, mobile menu, footer ab poori site par home wale (`scripts/sync_header_footer.py`, test `scripts/test_header_footer.py`). Mobile footer ek column, TSJ AI button ke neeche jagah. Menu links theek: Results -> `/section/results/`, Answer Key -> `/section/answer-key/`. "Browse More" ke 2 repeat buttons hataye.
- 2026-12-21: TSJ AI: list sawal index se (poori list, bina AI), jawab sirf site data se, free-tier provider fallback (`api/_llm.js`), Tavily web search hataya, rate limit + SSRF fix.

- 2026-12-21: `.vercelignore` ab root `Complete_Jobs_Full_Data.json` + `data/gsc_index_state.json` serve nahi karta. TSJ AI branch `main` me merge, chat index dobara bana.

- 2026-12-22: Home page sirf active items: Latest 20, Result 5, Admit 10, Answer Key 10, Admission 10, Upcoming 10, Offline 20, "Kal Last Date" 10, Fresh&New max 10; lambi lists ki jagah hub cards; ek href ek baar. `/section/last-date-reminder/` ab apne job data se (grouped by date + filter). Naya `home_active.py`, `generate_all.py:_build_home_active()`, test `scripts/test_home_active.py`.

- 2026-12-22: Home 7 lists ab har row me title link + chhoti fact line (org / posts / location / last ya exam date), `home_active.fact()`; fact sirf saaf data se (lambi/toota text nahi). Test `test_home_active.py` fact-line check.
- 2026-12-22: Index-priority: `sitemap-priority.xml` (sirf active pages, `scripts/build_priority_sitemap.py`), purane notice pages (>90 din) sitemap-jobs se bahar, `scripts/fix_orphan_urls.py` (1,036 purane 404 -> 63 301 + 973 410), `scripts/canonical_overview_dups.py`, `scripts/check_sitemap_urls.py` + validate `[sitemap-urls]`, Google/IndexNow order active-first. Doc: INDEXING_STRATEGY.md

- 2026-12-22: Source dedupe: `scraper_sarkari.py` se Shine (sarkariresultshine) fetch band (purane items carry forward), SR Offline box (`gb-container-e623eef5`) -> `OFFLINE_FORM`. Naya `scraper/recruitment_key.py` + `scraper/job_ledger.py` (`data/job-ledger.json`, `data/org-aliases.json`): SR=FJA ek recruitment = ek page (SR primary), FJA-only quality gate (last date + eligibility + apply link), badle job par "Updated" + `dateModified`, `data/changed-urls.json`. `dedupe_canonical.py` `source-dup-map.json` padhta hai. Doc: MODULES/source-dedupe.md.
- 2026-12-22: 410 pipeline (abhi apply nahi): `scripts/gsc_candidates.py` + `scripts/gsc_keep_list.js` + workflow `gsc-keep-list.yml` (GSC impressions 16 mahine + URL Inspection -> report artifact), `scripts/apply_gsc_410.py` (haath se, `_gone_urls.txt` block; `build_gone_map.py`, `clean_pages.py`, `seo_pages.py` us block ko 410/deploy se bahar/link hata dete hain).

## 2026-12-22 gsc_keep_list: norm strips query/fragment, resumable inspection
- `scripts/gsc_keep_list.js`: `norm()` drops `?...` and `#...`; inspection state cached across runs; concurrency; per-URL speed in report. Test: `scripts/test_gsc_keep_list.js`. Workflow `.github/workflows/gsc-keep-list.yml` restores/saves the state cache.
- 2026-12-22: Home: "Fresh & New" list hata di (kaam 6 section cards me), Upcoming card 5 items, naya "Hot Right Now" featured tiles grid (12 tiles, 4 col desktop/2 mobile, plain CSS, bina JS; badi vacancy + nazdeek last date + top result/admit card; cards ke links dohrate nahi). `home_active.tiles_html`, `short_label`.

- 2026-12-22: Offline Form ab filter: `offline_filter.py` + `_offline_pool()` (SR + FJA + purane records, active only, dedupe). `_fja_offline_jobs` hata. SR Offline box wapas normal SR_Latest_Jobs.
- 2026-12-23: Khuli bhartiyon par galat "Closed" theek: `scraper/date_labels.py` (naya), `scraper/fja_parse_helpers.py`, `generate_all.py`; test `scripts/test_date_labels.py`.
