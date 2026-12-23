# CODE_MAP: topsarkarijobs.com

Bana: 8 December 2026, branch `seo-audit` ke code se. Workflow ka roz wala chart: `WORKFLOWS.md`.

**Bharosa kitna karein.** Har file poori line-by-line nahi padhi gayi. Zyadatar jaankari
file ke header, likhe/padhe jaane wale file naam aur "kaun chalata hai" ki script jaanch se hai.
Kya poora padha aur kya nahi, aakhri section me hai. Badalne se pehle asli code padhein.

## 1. Asli flow (aapke andaze me sudhaar)

```
GitHub Actions: scraper/scraper_unified_fja.py + scraper/scraper_education.py ─┐
Aapka PC: scraper_sarkari.py -> merged_sarkari_data.json -> push -> merge-sr ──┤
                                                    (scraper/scraper_merge.py) ▼
                                              Complete_Jobs_Full_Data.json
                                                                               ▼
                       auto-update-jobs.yml: generate_all.py + ~20 sudhaar script
                                                                               ▼
                                     commit "Auto v..." main par -> Vercel deploy
                                                                               ▼
     Uske baad bhi HTML badalta hai: ai_html_enricher.py,
     scripts/extract_facts.py, seo_guardian.py
```

Aapka andaza sahi hai, par do baatein jodni hain:

- `generate_all.py` aakhri likhne wala nahi hai. Uske baad kai script wahi HTML badalti hain.
- Vercel par koi build nahi hota. Repo ki files jaisi hain waisi serve hoti hain.
  Vercel pehle file dhoondta hai. File na ho to `api/old-url.js` chalta hai: `middleware.js` ke rule se 301/410, warna 404. `api/` ke functions alag chalte hain.

## 2. Pipeline order

Samay UTC me. IST = UTC + 5:30. GitHub schedule aksar der se chalta hai.

| UTC | Workflow | Chalata hai | Likhta/commit karta hai |
|---|---|---|---|
| 00:07 | scraper-fja-education | `scraper_unified_fja.py`, `scraper_education.py`, phir auto-update | `Complete_Jobs_Full_Data.json` |
| push | merge-sr (`merged_sarkari_data.json`) | `scraper/merge_sr_upload.py`, phir auto-update | `Complete_Jobs_Full_Data.json` |
| 01:30, push, dispatch | auto-update-jobs | neeche ki list | saare pages, sitemap, index, `version.json`, `sw.js` |
| auto-update ke baad, 03:30 | check-broken-links | `.github/workflows/check_broken_links.py` | `_redirects` |
| 03:30 | seo-health | `scripts/seo_health_check.py` (live site) | kuch nahi |
| 04:00 | ai-nightly | `scripts/extract_facts.py` | `jobs/`, `data/job-facts.json` |
| nightly ke baad, 07:30 | ai-patch-html | `scripts/extract_facts.py` | `jobs/`, `data/job-facts.json` |
| 08:00 | seo-guardian-fullscan | `seo_guardian.py --full-scan`, `scripts/clean_pages.py` | `git add -A` |
| 08:30 | google-index-daily | `google-index-submit.js`, `save-google-index-state.js` | `data/google_index_state.json` |
| 09:00 | gsc-index-check | `gsc_check_index_status.js`, `save-gsc-index-state.js` | `data/gsc_index_state.json` |
| har 3 ghante | social-autopost | `run_social_autopost.py` | `posted_jobs.txt` |
| 04-17 har 10 min | auto-job-notifications | workflow ke andar likha JS | kuch nahi |
| 00-09 har 5 min | punctual-dispatch | `punctual_dispatcher.py`: chhoota rozana kaam shuru karta hai | kuch nahi |
| data push | send-push-notification | `send-fcm.js` | kuch nahi |

Sirf haath se: generate-static-pages (poori regen, minified JS bhi), delete-old-pages,
rebuild-section-data, fix-duplicates-onetime, google-index-manual, google-index-diagnose, lighthouse.
`api/cron/trigger.js` bahar ki cron service se upar ke 7 rozana workflow shuru kar sakta hai.

### auto-update-jobs ke andar ka kram

1. `data/Complete_Jobs_Full_Data.json` ko root par copy
2. `.github/workflows/generate_version.js`
3. `generate_all.py`, phir `scripts/build_blog.py` (`content/blog/*.md` -> `/blog/`)
4. `fix_education_schema.py`, `fix_schema_dates.py`
6. `build_redirect_map.py`, `build_gone_map.py`, `build_search_index.py`, `build_unindexed_feed.py`
7. `scripts/repair_titles.py`, `scripts/dedupe_canonical.py`, `scripts/build_job_index.py`
8. `scripts/build_sitemaps.py` (`sitemap-blog.xml` ho to index me)
9. `scripts/fix_ai_duplication.py --apply`, `scripts/inject_dynamic_headings.py --apply`
10. `expire_jobs.py --fix`, `lang` hi-IN se en-IN (sed)
11. workflow ke andar ka Python (section data), `update_sections_index.py`
12. `scripts/build_chat_index.py`
13. `seo_guardian.py --changed-only`, `scripts/clean_pages.py`
14. SEO system: `scripts/build_sitemaps.py` (final HTML par dobara), `scripts/build_rss.py` (feed.xml), `scripts/seo_crawl.py --fix --report`
    (auto-fix + `docs/SEO_REPORT.md`), `scripts/verify_seo.py`, `scripts/validate.py` (report)
15. commit (+ `$RUNNER_TEMP/changed-files.txt`), push, sitemap ping, `indexnow-ping.js` (sirf badle URL)
16. `scripts/validate.py --fail` (SEO gate: deploy ke baad, galti par run laal)

Local par yahi kram: `python scripts/local_pipeline.py`.

Dhyaan: `scripts/validate.py` 13 Dec 2026 se roz ki pipeline me `verify_seo.py` ke baad chalta hai
(sirf report, pipeline nahi rokta). Manual full regen aur SEO Guardian bhi ise chalate hain.

## 3. Har file

"Toot sakta hai" = is file me galti ka asar.

### 3.1 Data lana (scrapers)

| File | Kaam | Input -> Output | Kaun chalata / kise bulata | Toot sakta hai |
|---|---|---|---|---|
| `scraper/scraper_unified_fja.py` | FreeJobAlert ka ek scraper | website -> `_temp_unified_fja.json`, merge | workflow; `scraper_fja`, `scraper_district`, `scraper_merge`, helpers | category/state/district data khali; 35 min+ lagta hai |
| `scraper/scraper_fja.py` | category scraper (ab library) | website -> `_temp_fja.json` | unified import karta hai | unified |
| `scraper/scraper_district.py` | district scraper (ab library) | website -> `_temp_district.json` | unified import karta hai | district pages |
| `scraper/scraper_education.py` | education notices | website -> `Education_Jobs.json`, merge | workflow | education pages |
| `scraper/fja_parse_helpers.py` | common parsing | HTML -> fields | upar ke scrapers, `scraper_sarkari.py` | sabhi FJA field galat |
| `scraper/date_labels.py` | "extended" date ka label | label -> last date hai ya nahi | `fja_parse_helpers.py`, `generate_all.py` | khuli bharti par "Closed" |
| `scraper/scraper_merge.py` | sab data ek file me | temp files -> `Complete_Jobs_Full_Data.json` | har scraper, merge-sr | **poora data** mit ya dohra sakta hai |
| `scraper/merge_sr_upload.py` | PC upload merge | `merged_sarkari_data.json` -> main data | merge-sr | SR jobs gayab |
| `scraper/recruitment_key.py` | SR=FJA ek bharti ki key (org alias + advt/vacancy + last date) | JSON record -> facts/key, quality gate | `job_ledger`, `scripts/source_dedupe_report.py` | galat merge / duplicate page |
| `scraper/job_ledger.py` | ledger `data/job-ledger.json`, change hash, expired hatao | master JSON -> `rec["_ledger"]`, ledger, `data/changed-jobs.json` | `scraper_merge`, `job_ledger_run.py` | naya/badla job galat, page gayab |
| `scraper/keep_latest_sr.py` | scraper ke dauran aaya SR upload bachata hai | scraper ki copy + repo ki copy -> main data | scraper workflow | SR jobs purane ho sakte hain |
| `scraper_sarkari.py` | 3 sarkari sites ka scraper, **aapke PC par** | websites -> `merged_sarkari_data.json`, `sr_cache.json` | aap khud; repo ke kisi workflow se nahi | SR data |

### 3.2 Pages banana

| File | Kaam | Input -> Output | Kaun chalata | Toot sakta hai |
|---|---|---|---|---|
| `generate_all.py` | **mukhya generator** | main data, `dailyupdates.json`, registry -> job/section/category/state/district/qualification/vle pages, `index.html` cards, `jobs-index.json`, `sections-index.json`, `Qualification_Wise_Jobs.json`, `dailyupdates.json`, `_redirects`, `version.json`, `data/slug-registry.json`, `data/job-first-seen.json` | auto-update, full regen | poori site, URL (slug) badal sakte hain. **Import mat karna**: import hote hi chal padta hai |
| `.github/workflows/patch_generator.py` | purani NameError ka patch | `generate_all.py` -> wahi | auto-update, full regen | generator source badal sakta hai |
| `.github/workflows/generate_version.js` | cache version | -> `version.json`, `sw.js` | auto-update, full regen, rebuild-section | users ko purana cache |
| `update_sections_index.py` | homepage list dobara | main data -> `sections-index.json`, `index.html` | auto-update | homepage lists |
| `upcoming_filter.py` | upcoming job pehchaan (apply start future / Coming Soon) | job record -> upcoming/open/expired | `generate_all.py` (`_upcoming_pool`) | Upcoming card + `/section/upcoming-jobs/` |
| `education_filter.py` | education title keyword -> category (admission, result, ...) | title -> slug | `generate_all.py` (`_EDU_CAT_ITEMS`, `_admission_pool`) | `/education/category/*`, Admission card + `/section/admissions/` |
| `scripts/build_job_index.py` | `/all-jobs/` pages | job pages -> `all-jobs/`, `data/seo-quality-report.json` | auto-update | internal linking |
| `scripts/build_chat_index.py` | chat search index | data -> `chat-search-index.json` | auto-update | chat widget |
| `build_search_index.py` | homepage search index | `jobs-index.json` -> `search-index.json` | auto-update, regen | search |
| `home_active.py` | home ke active cards + `/section/last-date-reminder/` body | `jobs/*/index.html` last date -> HTML | `generate_all.py` | home lists, last-date page |
| `build_unindexed_feed.py` | homepage ka "Just Added" box: nayi, khuli jobs | job pages, GSC state -> `data/unindexed_feed.json` | auto-update, regen | wo box |
| `build_redirect_map.py` | 301 map | `_redirects` -> `redirect-map.js`, `redirect-map-query.js` | auto-update, regen | **sab purane URL** |
| `build_gone_map.py` | 410 map | `_gone_urls.txt` -> `gone-map.js` | auto-update, regen | zinda page 410 ho sakta hai |
| `scripts/build_sitemaps.py` | **mukhya sitemap** | disk ke pages -> `sitemap*.xml` | auto-update, delete-old | Google indexing |
| `.github/workflows/build_sitemaps.py` | purani sitemap copy | same | sirf full regen | scripts wale se alag nateeja |
| `.github/workflows/generate_sitemap.js` | job sitemap | `jobs-index.json` -> `sitemap-jobs.xml` | sirf full regen | wahi |
| `sitemap-generator.js` | sitemap | main data -> `sitemap*.xml` | sirf delete-old | wahi |

### 3.3 Bane hue HTML ko sudhaarne wale

| File | Kaam | Input -> Output | Kaun chalata | Toot sakta hai |
|---|---|---|---|---|
| `scripts/clean_pages.py` | filler hatana, tables, `page-design.css`, vle noindex, share image ka seedha link | pages -> pages, `.vercelignore` | auto-update, regen, guardian, `extract_facts` | saare pages ka layout |
| `scripts/strip_source_promo.py` | source site ka promo hatana: quiz box, "save this job" widget, "more jobs" list, source ka naam wala vaakya, `@freejobalertupdates` link, 3 AI filler vaakya | pages -> pages; `clean_text` scraper data ke liye | `clean_pages` import, `scraper_unified_fja.save_output` | job text ka hissa kat jaye |
| `scripts/fix_tables.py` | scraped tables | HTML -> HTML | `clean_pages` import | job tables |
| `scripts/seo_pages.py` | schema sirf wahi jo page par dikhe; PDF facts box | page, `data/job-facts.json` -> page | `clean_pages`, `checks/seo_policy`, `dedupe_canonical` | JobPosting, FAQ schema, salary |
| `scripts/extract_facts.py` | har khuli job me kya miss hai (`seo_pages.missing_details`), wo official PDF se: umar, fees, yogyata, selection, salary, address (Groq) | PDF -> `data/job-facts.json`, job pages | ai-nightly, ai-patch-html | galat salary/address |
| `ai_html_enricher.py` | live dikhne wale AI section aur FAQ | job page + Groq -> job page | koi nahi (8 Dec 2026 se band) | AI text, token limit, galat tathya |
| `patch_ai_html.py` | data file se AI block lagana | main data -> job page | ai-patch-html | abhi 0 page badalta hai (data me AI field nahi) |
| `scripts/fix_ai_duplication.py` | dohra AI block hatana | job pages | auto-update, regen | AI section |
| `scripts/inject_dynamic_headings.py` | headings | job pages | auto-update, regen | headings |
| `scripts/repair_titles.py` | kate `<title>` | job pages | auto-update | titles |
| `scripts/dedupe_canonical.py` | dohre page ko canonical | job pages | auto-update, regen | galat page index se bahar |
| `expire_jobs.py` | last date nikalne par "closed" | job pages | auto-update, guardian | khula job band dikhe |
| `fix_education_schema.py` | education me NewsArticle | `education/` | auto-update, regen | schema |
| `fix_schema_dates.py` | schema date + IST | sab pages | auto-update, regen, guardian | schema |
| `heal_jobposting_schema.py` | purana JobPosting theek | job pages, `state_pincode_map.json` | guardian (adapter) | schema |
| `fix_duplicate_overview_faq.py` | ek baar wali safai | job pages | manual workflow | AI section |
| `seo_guardian.py` + `checks/` | jaanch aur auto-fix | pages -> pages, `seo_guardian_report.json` | auto-update, fullscan | bade paimane par page badlaav |
| `scripts/verify_seo.py` | aakhri niyam jaanch | job pages -> report | auto-update (soft) | sirf report |
| `scripts/validate.py` | link, slug, blocked domain, dohra AI block, **page quality guard** (Dec 2026 audit ke niyam: Quick Overview, walk-in heading, default employer, 90 din purani band job index me, `/state/` copy index me) | pages -> report, `GITHUB_STEP_SUMMARY` | auto-update, full regen, guardian | sirf report |

`checks/` plugins: `_base.py` (niyam), `adapter_*` (upar ki scripts ko lapetne wale: broken links,
sitemaps, expired, jobposting, schema dates, slug validate), `ai_marker_integrity`, `heading_h1`,
`img_alt`, `jsonld_valid`, `lang_hreflang`, `meta_head`, `seo_policy`, `sitemap_sync`.
Guardian inhe khud dhoondhta hai, isliye `checks/` me nayi file turant chalne lagti hai.

### 3.4 Delete, social, jaanch

| File | Kaam | Kaun chalata | Toot sakta hai |
|---|---|---|---|
| `scripts/delete_old_pages.py` | purane job pages **mitata** hai | sirf manual | traffic. Bina pooche mat chalana |
| `scripts/seo_health_check.py` | live site jaanch, galti par run fail | seo-health | sirf alert |
| `.github/workflows/check_broken_links.py` | gayab slug par 301 | check-broken-links | galat redirect |
| `.github/workflows/punctual_dispatcher.py` | chhoote workflow shuru | punctual-dispatch | dohre ya chhoote run |
| `.github/actions/skip-daily-duplicate/action.yml` | ek din me dohra run rokna | daily workflows | dohre run |
| `run_social_autopost.py`, `social_autopost.py` | Telegram post | social-autopost | dohra post (`posted_jobs.txt`) |
| `.github/workflows/google-index-submit.js`, `save-google-index-state.js` | Google Indexing API | daily, manual | quota |
| `.github/workflows/gsc_check_index_status.js`, `save-gsc-index-state.js` | index status | gsc-index-check | state file |
| `.github/workflows/google-index-diagnose.js` | ek baar jaanch | manual | kuch nahi |
| `.github/workflows/indexnow-ping.js` | Bing/Yandex ping | auto-update | ping |
| `.github/workflows/send-fcm.js` | push notification | send-push | notification |
| `.github/workflows/lh-summary.js` | Lighthouse report | lighthouse | report |

### 3.5 Server (Vercel)

| File | Kaam | Toot sakta hai |
|---|---|---|
| `vercel.json` | 133 redirects, headers, vle rewrite, `ignoreCommand` | URL, cache, deploy |
| `vercel-ignore.js` | kuch bot commit par deploy chhodna (commit subject se) | commit message badla to deploy ruk ya badh sakta hai |
| `middleware.js` | 301, 410, purane `/{state}/` URL ke rule; khud sirf `.html` aur `/education/{state}/` par chalta hai | **sab purane URL** |
| `api/old-url.js` | bina file wale URL: `middleware.js` ke rule, warna `404.html` (`vercel.json` ka aakhri rewrite) | **sab purane URL, 404** |
| `redirect-map.js`, `redirect-map-query.js`, `gone-map.js` | bani hui files, haath se mat badlein | middleware |
| `.vercelignore` | `.py`, `.md`, `scripts/`, `scraper/` deploy se bahar; neeche ki list (redirect hone wale pages) `clean_pages.py` likhta hai | site me chahiye file gayab |
| `api/chat.js` | chat proxy (Groq, Tavily) | chat widget |
| `api/submit-lead.js`, `api/submit-custom-request.js` | form lead: Supabase + Telegram | leads kho sakti hain |
| `api/jfw-status.js` | form widget on/off | widget |
| `api/vle-upload-signature.js`, `api/vle-delete-media.js` | Cloudinary upload/delete | VLE media |
| `api/cron/trigger.js` | bahar se workflow shuru | samay par run |

### 3.6 Browser JS

| File | Kaam | Kahan lagta | Toot sakta hai |
|---|---|---|---|
| `script.js` -> `script.min.js` | homepage aur purane listing pages | `index.html` **min** wali leta hai | homepage |
| `smart-search.js` -> `smart-search.min.js` | search | `index.html` min wali leta hai | search |
| `seo-engine.js` -> `seo-engine.min.js` | browser me SEO tags | kuch root pages | meta tags |
| `tsj-init.js`, `tsj-footer-init.js`, `tsj-config.js` | header/footer lagana | lagbhag saare bane pages | header, footer, chat |
| `tsj-menu.js` | menu | lagbhag saare pages | navigation |
| `faq-init.js` | FAQ kholna/band | detail pages | FAQ |
| `job-form-widget.js` + `.css` | form bharne ki request | job pages | leads |
| `tsj-chat.js` | AI chat widget | tools, kai pages | chat |
| `tsj-push.js` | push permission | kuch pages | notification |
| `tsj-version.js`, `sw.js`, `cache-manager.js`, `pwa-install.js` | cache, PWA | kai pages | **purana content atak sakta hai** |
| `analytics.js` | GA4 | root pages, all-jobs | tracking |
| `perf-ultra.js` | lazy load | 2 pages | speed |
| `universal-renderer.js`, `preferred-source-renderer.js` | browser me detail render | purane detail pages | wo pages |
| `scripts/google-crawler-secure-schema.js` | fallback JobPosting | 1 page | schema |
| `govt-services/script.js` | CSC services page | `govt-services/` | wo page |
| `site-mobile-zoom.js` | mobile zoom button | `tsj-menu.js` se | layout |
| `tools/tool-ui.js` + `.css` | har tool ka layout | 41 tool pages | **saare tools**; badlein to `?v=` badhayein |
| `tools/real-tools.js` | 5 tool ka asli kaam | 5 pages | wo tools |
| `tools/image/preset-picker.js` | size preset | 4 pages | preset |
| `tools-share.js` + `.css`, `tools-mobile-zoom.js` | share box, tool usability | 41 pages | saare tools |
| `vle/vle-auth.js`, `vle-signup.js`, `vle-dashboard.js`, `vle-district.js`, `vle-admin.js`, `vle.css` | district notice board (Supabase) | `vle/` pages | login, posts, approval |

**Zaroori:** `script.js`, `smart-search.js`, `seo-engine.js` badalne se live site nahi badalti,
jab tak `.min.js` dobara na bane. Wo sirf manual full regen me banti hai (terser).

### 3.7 Templates, CSS, config, data

- Header/footer: `header.html`, `footer.html` (JS se har page me). Galti = har page par.
- CSS: `styles.css` (sab), `styles-detail.css` (detail/list), `page-design.css` (padhne wala layout,
  `clean_pages.py` hash ke saath jodta hai), `homepage.css`, `critical.css`, `fonts/fa/`.
- Page ka HTML template alag file me nahi hai. Wo `generate_all.py` ke andar string hai.
- Root ke haath wale pages: `index.html` (kuch hissa generator bharta hai), `about`, `contact`,
  `privacy`, `terms`, `search`, `404`, `offline`, `tools*.html`, `resume-maker.html`,
  `govt-services.html`, `helpdesk.html`, aur purane redirect pages (`job.html`, `view.html`,
  `category.html`, `state-jobs.html`, `education-detail.html`, `redirect.html`).
- Config: `config.json` (Supabase/site settings), `services.json`, `tools.json`,
  `header_links.json`, `manifest.json`, `robots.txt`, `llms.txt`, `package.json`, `lighthouserc.json`.
- Mukhya data: `Complete_Jobs_Full_Data.json`, `data/Complete_Jobs_Full_Data.json`,
  `merged_sarkari_data.json`, `dailyupdates.json`.
- Registry (mat mitana): `data/slug-registry.json`, `data/job-first-seen.json`, `_redirects`,
  `_gone_urls.txt`, `data/job-facts.json`, `posted_jobs.txt`.
- `supabase/*.sql`: database setup, Supabase me haath se ek baar chalane wale.

### 3.8 Page types (har ek ke 2 sample dekhe)

| Folder | Pages (disk) | Banata | Note |
|---|---|---|---|
| `jobs/` | 17936 | `generate_all.py` + sudhaar scripts | AI markers, JobPosting, form widget |
| `education/` | 1871 | `generate_all.py` | NewsArticle |
| `state/` | 790 | `generate_all.py` | state ke detail pages |
| `district/` | 698 | `generate_all.py` | list |
| `vle/` | 700 | `generate_all.py` (district file) | static khali shell, data Supabase se |
| `category/` | 128 | `generate_all.py` | kuch 700 KB tak |
| `qualification/` | 98 | `generate_all.py` | list |
| `all-jobs/` | 49 | `build_job_index.py` | seedhi link list |
| `tools/` | 48 | haath se likhe | generator nahi chhoota |
| `section/` | 44 | `generate_all.py` | list |
| `state-jobs/` | 40 | `generate_all.py` | list |

## 4. Dohre likhne wale, dohra logic, bekaar files

### 4.1 Ek hi file ko kai script likhti hain

| File | Likhne wale | Khatra |
|---|---|---|
| `jobs/*/index.html` | `generate_all`, `fix_schema_dates`, `repair_titles`, `dedupe_canonical`, `fix_ai_duplication`, `inject_dynamic_headings`, `expire_jobs`, `seo_guardian`+checks, `clean_pages`+`seo_pages`, `ai_html_enricher`, `patch_ai_html`, `extract_facts` | ek ka fix doosra mita de. Fix wahan karein jahan HTML paida hota hai |
| `_redirects` | `generate_all` (2-3 jagah), `check_broken_links`, `scripts/merge_sark_hex_duplicates` | rule ka kram badalna |
| `sections-index.json` | `generate_all`, auto-update ke andar ka Python, `update_sections_index`, rebuild-section workflow, `scripts/rebuild_sections_index`, merge scripts | aakhri likhne wala jeetta hai |
| `sitemap*.xml` | `scripts/build_sitemaps`, `.github/workflows/build_sitemaps`, `generate_sitemap.js`, `sitemap-generator.js`, `sitemap-jobs-generator.js` | workflow ke hisaab se alag sitemap |
| `index.html` | `generate_all`, `update_sections_index`, sed version bump | homepage cards |
| `version.json`, `sw.js` | `generate_version.js` (do copy), `generate_all` (`version.json`) | cache |
| `Complete_Jobs_Full_Data.json` | `scraper_merge` (3 raaste), `generate_all` (`data/` wali copy) | do push ek saath |
| AI section | `ai_html_enricher` | dohra block (isliye `fix_ai_duplication`) |

### 4.2 Dohra logic / do copy

- 2026-12-17: `.github/workflows/` ki purani copies (generators, `faq-init.js`, `universal-renderer.js`)
  aur root ka `generate_version.js` mita diye. Asli: `.github/workflows/generate_version.js`, root `faq-init.js`,
  root `universal-renderer.js`.
- `build_sitemaps.py`: `scripts/` aur `.github/workflows/`.
- `sw.js` aur `data/sw.js`.
- Slug, date aur title logic `generate_all.py`, scrapers aur sudhaar scripts me alag alag likha hai.
- Section data banane ka code: `generate_all.py`, auto-update ka inline Python, `update_sections_index.py`.

### 4.3 Koi chalata ya load karta nahi dikha

Jaanch: workflow ke command, Python import, JS import aur HTML ke `src`. Dynamic naam se load ya
aapke PC se chalana is jaanch me nahi dikhta. **Mitane se pehle poochhein.**

- 2026-12-17: 24 bekaar files mita di (list: `DOCUMENTATION/MODULES/legacy-unused.md`;
  wapas: git tag `pre-legacy-cleanup-2026-12-17`).
- Abhi bhi bina istemal dikhi (nahi mitayi): `check_internal_links.py`, `ai_quota_monitor.py`,
  `send-notification.js`, `sitemap-jobs-generator.js`
- Shayad bekaar (naam se andaza, jaanch nahi ki): `auto-update-jobs.yml.txt`, `gitignore`,
  `htaccess-config.htaccess`, `netlify.toml`, `DHFJH.png`, purane `*_REPORT.md`
  (SEO audit 16 Dec 2026: junk HTML, `sitemap-auto.js`, `tsj-quick-view.js`, purane sitemap
  delete hue; unke URL `_gone_urls.txt` me 410)

## 5. Dikhi hui baatein (abhi theek nahi ki)

- (hal 2026-12-17) `Qualification_Wise_Jobs.json` ab auto-update me stage hota hai. `dailyupdates.json`
  manual input hai; 2026-12-18 se `/vle/admin/` (Supabase `daily_updates`) ke items
  `scripts/sync_daily_updates.py` (generate_all se pehle) isme jodta/hide karta hai, aur auto-update ise commit karta hai.
- `vle/` noindex wala badlaav sirf `seo-audit` branch par hai; `origin/main` me nahi.
- `vle/` me slot number wale folder hain. Maujooda generator sirf district wali file likhta hai
  (andaza: purani files).

- `scripts/validate.py` ka pehla check khali chalta hai: wo `jobs-index.json` ko list maanta hai,
  par file dict hai (slug -> data). Isliye "all 0 index slugs" likh kar OK deta hai. Alag se
  jaancha: 17574 slug me 1 ka page nahi hai (`crcs-4156-9267`).

## 6. Kya poora nahi padha

**Poori padhi:** `middleware.js`, `vercel-ignore.js`, `api/cron/trigger.js`,
`punctual_dispatcher.py`, `scripts/validate.py`, `scripts/clean_pages.py`,
`scripts/extract_facts.py`.

**Kuch hissa padha:** `generate_all.py` (10931 lines; sirf section, functions ke naam, likhne wali
jagah), `ai_html_enricher.py`, `scripts/seo_pages.py`, workflows (triggers, commands, `git add`),
`tools/tool-ui.js`, `tools/tool-ui.css`, `vercel.json`.

**Sirf header aur input/output scan:** baaki saari `.py` aur `.js`, jisme `scraper_sarkari.py`,
`scraper/*.py`, `script.js`, `smart-search.js`, `universal-renderer.js`,
`tsj-chat.js`, `api/chat.js`, `vle/*.js`, `checks/*`.

**Nahi padhi:** `supabase/*.sql` (sirf header), CSS files, `docs/*.md`, tool pages ka andar ka JS,
root HTML pages, JSON data ka content, `.min.js`, `.claude/settings.json`, `downloads/*.apk`.

**Samajh nahi aaya / pakka nahi:**
- `scraper_sarkari.py` aap PC se kaise aur kab chalate hain.
- `api/cron/trigger.js` ko bahar ki cron service abhi bula rahi hai ya nahi.
- `netlify.toml`, `_headers` kisi hosting par lagte hain ya nahi (Vercel `vercel.json` leta hai).
- `app/`, `apply-request/` folders ka istemaal.

## 8 December 2026 ke naye hisse

| File | Kaam |
|---|---|
| `scripts/hub_summary.py` | list pages ka summary, `clean_pages.py` se chalta hai |
| `checks/job_facts.py` | job page ke facts ki jaanch, sirf report |
| `scripts/scan_site.py`, `scripts/build_dashboard.py` | site ki ginti -> `data/site-scan.json`, `reports/seo_dashboard.html` |
| `scripts/export_google_data.js`, `scripts/analyze_gsc_export.py` | GSC/GA4 data -> `exports/` (haath se) |

- `reports/` aur `exports/` git me nahi jaate: repo public hai.
- `view.html`, `education-detail.html`, `job.html` ke rule `vercel.json` me mat daalo, warna `middleware.js` ke rule chhup jaate hain.
- Switch: `NOINDEX_EMPTY_LISTS` ON, `QUALIFICATION_CANONICAL` OFF (`clean_pages.py`), `MAX_AGE_DAYS` 90 (`build_sitemaps.py`).

## 13 December 2026: indexing audit ke fix

- `clean_pages.py`: `STATE_COPY_NOINDEX` ON (`/state/<state>/<job>/` purani copy pages noindex,follow),
  `OLD_CLOSED_NOINDEX_DAYS` 90 (last date 90 din pehle nikli to noindex,follow; date aage badhe to
  `<!--TSJ_OLD_CLOSED_NOINDEX-->` marker dekh kar index wapas). `fix_page_wording`: "Quick Overview",
  walk-in/offline par "How to Apply Online", khali "notification does not specify" intro, title me "2026 2026".
- `seo_pages.py`: JobPosting ka employer, title, description aur jagah page ke "Job Overview" table aur
  H1 se (pehle "Government of India" default); kata hua ya galat type wala `<title>` H1 se.
- `generate_all.py`: khali gap-note `short_information` nahi dikhata; list page title me "Apply Online"
  sirf job list par; meta description me saal do baar nahi.
- `scraper/scraper_education.py`: title se "Quick Overview" hatata hai.
- Baad me (13 Dec): `strip_source_promo.py` JSON-LD aur meta/og description se bhi source naam hatata hai;
  `generate_all.py` bina page wale slug `jobs-index.json` me nahi likhta; guard ka source-naam niyam
  `<script>` ke andar ka code nahi ginta.

## Vercel storage (13 Dec 2026)

- `scripts/vercel_cleanup.py` + `.github/workflows/vercel-cleanup.yml` (har 4 ghante): purane
  Vercel deployment mitata hai, naye 3 aur live wala rakhta hai. Har deploy ~1.2 GB ka hai aur
  Hobby limit 10 GB hai. Secret `VERCEL_TOKEN` owner daalta hai; bina secret ke step chupchap skip.
- Share image: `scripts/og_images.py` (HTML -> image + meta), `scripts/og_template.py`, test `scripts/test_og_images.py`; doc `DOCUMENTATION/MODULES/og-images.md`
