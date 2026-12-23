# DEVELOPMENT_HISTORY

Append-only: har AI session ke baad neeche ek entry jodo. Purani entry kabhi mat badlo.
Format: `## YYYY-MM-DD: <kaam>`, phir: kya kiya, kyun, kya bacha, kaunsi files.

## Pehle (git history se, saar)

- Site static generator ke roop me bani; kai purane generators (`generate_website.py`,
  `generate_jobs.py`, ...) ab nahi chalte, `generate_all.py` ne jagah li.
- Scraper ek kiya: `scraper/scraper_unified_fja.py` (FJA category + district).
- SEO Guardian aur `checks/` plugins jode.
- Detail: `git log`. Purana naksha: `CODE_MAP.md`.

## 2026-12-08: CODE_MAP

- Poore repo ka file-by-file naksha `CODE_MAP.md`, workflow chart `WORKFLOWS.md`.
- AI enricher band (galat tathya), PDF-based `scripts/extract_facts.py` chalu.

## 2026-12-13: indexing audit + Vercel storage

- Noindex niyam, schema page se, source promo safai, Vercel cleanup. (CHANGELOG dekho.)

## 2026-12-15: AI handover + docs auto-sync

- Kya: `DOCUMENTATION/` system, function index generator, docs validator, sync check, CLAUDE.md sync niyam.
- Kyun: owner developer nahi; doosre account / naye AI ko kam token me poora context mile.
- Bacha: Stop hook (owner ki haan), pre-commit hook install (optional), `generate_all.py` walk-through.
- Site code nahi chhua. Koi file delete nahi.

## 2026-12-15: Stop hook

- Owner ki haan ke baad `.claude/settings.json` me Stop hook laga. Docs me galti ho to AI ko ek baar rokta hai.

## 2026-12-15: Smart working mode + plugins

- Kya: CLAUDE.md SMART WORKING MODE, KNOWN_FIXES.md, deny list, context-optimizer plugin. Site code nahi chhua.
- Token baseline (CCO audit, 30 din): $118, 6 sessions, avg context 211K/request, fixed overhead 40%.
- Bacha: claude-mem owner install kare; 1-2 hafte baad `/cco audit` se after-number.

## 2026-12-15: Scraper coverage + source link leak

- Samples (`html scrap site`) par offline test: sarkarinetwork ~97%, shine ~80% (baaki unka junk), sarkariresult 45-60%.
- SR fix: `sr_coverage_complete()`; ab samples me numeric data miss 0 (category/subject/physical tables, eligibility).
- Live par ~400 pages me source PDF mirror/CDN links mile; host-pattern guard + validate check lagaya.
- Bacha: FJA data vs samples compare (data file deny-list me); job page compact layout; generator text human tone.
- FJA samples vs data: 146 haal ki jobs gayab mili. Wajah naya "at a Glance" template + `_is_empty_job`. Fix laga;
  4 gayab pages offline test me ab parse. 31 jobs title-slug dedup se merge hoti hain (alag vacancy ho sakti hai): abhi nahi chheda.
- Coverage pass 2: FJA 98 state+education article pages par missing text 0 (pehle intro/h3/"Advertisement No." chhoot-te the).
  SR age/dates lossless. Live ~24k pages par source promo rows mile; cleaner fix, pipeline clean_pages poori site saaf karega.
- Live detail pages (11 content types) ka mobile analysis: pehli screen ~600px header/badges me; fact box type-wise nahi.
  Analysis + 2 next-chat prompts: `DOCUMENTATION/NEXT_CHAT_PROMPTS.md`.
- Detail page compact layout (NEXT_CHAT_PROMPTS Prompt 1): 10 page types, har type ke 4 facts + pehla button mobile ki
  pehli screen me (10 sample screenshot 375px). Badge/share ek line, notice header ke neeche, result/admit/answer key me
  links card upar, 2-col table label 34%. URL/slug/schema/title nahi chhede. Scheme/CSC (_du_page) is me shaamil nahi.
- Title bug: result/admission/education pages ke `<title>` me org/course/state + "Posts" aata tha. Ab asli post count; JSON-LD 10 samples me same.
- 2026-12-16 SEO audit: ~24.8k local pages crawler se jaanche. Sitemap saaf (koi noindex/redirect/404 nahi), expired JobPosting 0.
  Theek kiye: menu ke 35 state links (301/404), galat Results/Answer Key menu, 28 redirect chains, khaali FAQ answer,
  adhoore titles, 1,190 purane pages par source badge/profile link/khaali AI marker. validate.py 0 errors.
  Owner faisla baaki: 1,201 redirect-to-home, 2,780 orphan indexable job pages, kachre root HTML/sitemap files (docs/SEO_AUDIT.md).
- 2026-12-16 SEO system: owner ne audit A-H manzoor kiye. Homepage 301 wale purane job URL: sahi page mila to 301, warna 410.
  Expired job turant noindex,follow (pehle 90 din), har active job sitemap me, thin pages /all-jobs/ se jude. Junk files delete.
  Roz CI: sitemap final HTML par, `seo_crawl.py --fix --report` (docs/SEO_REPORT.md), IndexNow sirf badle URL, aakhir me
  `validate.py --fail` SEO gate (deploy nahi rukta, run laal hota hai). Job pages par category/state/qualification links.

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
- 2026-12-19: CI 60 min timeout fix: `clean_pages.py`, `inject_dynamic_headings.py`, `seo_guardian.py` ab multi-core Pool (KNOWN_FIXES). Admission ab FJA education ke asli source order me (`_rank` in generate_all `_EDU_CAT_ITEMS`, pehle category-wise group). Baaki sections ka order scraper JSON order se pehle se source jaisa (education scraper date-sort hata chuka, FJA recency = source, SR list order).
- 2026-12-20: Blog live: `scripts/build_blog.py` (`content/blog/<slug>.md` -> `/blog/`, `sitemap-blog.xml`), naya `build-blog.yml` (content/blog push par pages bana kar commit), `auto-update-jobs.yml`/`generate-static-pages.yml`/`local_pipeline.py` me step, `seo_crawl.py` `/blog/` bhi jaanchta hai. Pehli 3 posts: BPSC AEDO, CAPF SI LDCE, DLSA Narnaul PLV. Posts AIOS likhta hai.
- 2026-12-20: FJA education page ka "New Edu Updates" box ab scrape hota hai (`parse_new_updates`, section `new-edu-updates`; `/education/` par sabse upar, listings me pehle). Har state ki top 50 ke baad bhi 180 din tak ki admission/counselling/registration/form rows (admission items 158 -> 585). `/section/admissions/`: jinki last date baaki (`education_filter.last_apply_date`) wo upar, card par Last Date. Footer/menu me Blog link. Test: `scripts/test_education_box.py`.
- 2026-12-20: Har page ka apna share (OG) image: `scripts/og_images.py` + `og_template.py`, branch `og-images`, `/og/` rewrite, pipeline step "Share images". Doc: MODULES/og-images.md
- 2026-12-20: Har blog post me home page ka bold link (`HOME_LINK`, `scripts/build_blog.py`), test ke saath.
- 2026-12-20: OG image ke 30 presenters badle (owner ki 5x6 sheet se, haath poore), layout me unke liye chaudi jagah, TEMPLATE_VERSION 2
- 2026-12-20: OG images CI fix (ubuntu26.04 par Playwright), naya `og-images.yml`
- 2026-12-20: OG design v3 (bada text/logo/character), TEMPLATE_VERSION 3; sample approval baaki
- 2026-12-20: OG content type-wise (Result Declared/Admit Card Released/कुल पद/अंतिम तिथि, walk-in, syllabus, state hub, Page N) + status pages ke og/twitter title-description, og:image:type. TEMPLATE_VERSION 4. Approval baaki.
- 2026-12-21: Shared header/footer: partial `header.html`/`footer.html` home se port, sync script home + static/tool pages par lagata hai. `footer.html` fetch se `force-cache` hataya.
- 2026-12-21: TSJ AI upgrade: `tsj-query.js` retrieval, `api/_llm.js`, test `scripts/test_tsj_ai.js`.

- 2026-12-21: Release merge: header/footer + TSJ AI + origin/main. `git fetch` par GitHub "Your repository is disabled" (403).

- 2026-12-22: Home light + active-only (owner: expire jobs ke links crawl budget kha rahe the). `home_active.py` jobs pages ki last date padhta hai (poori site ~3 min), cards `_build_home_active()` me. Inline JS (TSJ9) hata di. Last Date Reminder scrape se hata ke apne data par.

- 2026-12-22: Index-priority session: GSC 4.6K discovered-not-indexed + 842 404 par crawl budget active pages par laga diya (priority sitemap, orphan 301/410, submit order). Details: DOCUMENTATION/INDEXING_STRATEGY.md

- 2026-12-22: Source dedupe session (owner: duplicate/thin pages kam, active jobs last date se pehle index). Shine band, data-stage recruitment key + ledger, FJA quality gate, change-only note. Dry-run current data: 18 SR=FJA duplicate, 469 FJA-only gate fail (eligibility 402, apply link 69). Details: DOCUMENTATION/MODULES/source-dedupe.md
- 2026-12-22: 410 for old-source + expired(30d) pages sirf GSC-clear par: report pehle, apply baad me. Local candidate ginti: expired 30d = 9,622; old-source pehchan 0 (`_scraped_from` host nahi mila). Doc: INDEXING_STRATEGY.md

## 2026-12-22 gsc_keep_list fix
Run 51005601639 showed utm_campaign impression rows not matching candidates (norm kept the query). Fixed, added unit test and a resumable inspection cache (only ~387 URLs were inspected in 40 min, sequentially).

## 2026-12-23 galat "Closed"
"Revised advertisement published" jaisi line extended last date ban rahi thi. Label ka rule alag file me, scraper aur generator dono use karte hain. 18 jobs badli.
