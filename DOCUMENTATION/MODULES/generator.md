# Module: generator (pages banana)

Kaam: `Complete_Jobs_Full_Data.json` se saari static HTML site banana.
`generate_all.py` ~11k lines ka hai. **Poora mat padho, import mat karo** (import hote hi poori
site ban jati hai). `grep -n "def " generate_all.py` ya FUNCTION_INDEX use karo.
Isme `main()` nahi hai: code file ke top level par chalta hai.

## Files

| File | Kaam | Input -> Output | Kaun chalata | Safe to modify |
|---|---|---|---|---|
| `generate_all.py` | mukhya generator | main data, `dailyupdates.json`, registry -> `jobs/`, `education/`, `state/`, `district/`, `category/`, `qualification/`, `section/`, `state-jobs/`, `vle/`, `index.html` cards, `jobs-index.json`, `sections-index.json`, `_redirects`, `version.json`, `data/slug-registry.json`, `data/job-first-seen.json` | auto-update, full regen | **CRITICAL; never import** |
| `update_sections_index.py` | homepage lists dobara | main data -> `sections-index.json`, `index.html` | auto-update | careful |
| `build_search_index.py` | homepage search index | `jobs-index.json` -> `search-index.json` | auto-update, regen | careful |
| `home_active.py` | home active cards + last-date page | `jobs/*/index.html` last date, `data/job-first-seen.json` -> cards HTML | `generate_all.py` | careful |
| `build_unindexed_feed.py` | homepage "Just Added" box | job pages, GSC state -> `data/unindexed_feed.json` | auto-update, regen | careful |
| `build_redirect_map.py` | 301 map | `_redirects` -> `redirect-map.js`, `redirect-map-query.js` | auto-update, regen | **CRITICAL: purane URL** |
| `build_gone_map.py` | 410 map | `_gone_urls.txt` -> `gone-map.js` | auto-update, regen | **CRITICAL** |
| `scripts/build_job_index.py` | `/all-jobs/` list pages, `llms-full.txt` | job pages -> `all-jobs/`, `data/seo-quality-report.json` | auto-update | careful |
| `scripts/build_chat_index.py` | chat ka search index (type, last date, post date, qualification, location; source naam hata kar) | data -> `chat-search-index.json` | auto-update | careful |
| `.github/workflows/generate_version.js` | cache version bump | -> `version.json`, `sw.js` | auto-update, regen | careful: users ko purana cache |

## Key functions (`generate_all.py`)

| naam | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|
| `canonical_job_slug()` | title se pakka slug (URL) | title, job -> slug | registry me ho to wahi, warna naya register | `registered_slug()`, `_register_title_slug()` / page builders | registry badalti hai | - | **CRITICAL: URL badal jayenge** | `scripts/validate.py` |
| `get_date_posted()` | pehli baar dekha date | slug, job -> date | `data/job-first-seen.json` se | / `build_schemas()` | first-seen me likhta hai | - | CRITICAL | - |
| `build_detail_page()` | ek job ka poora HTML | job, slug, url, breadcrumbs -> html | `build_all_sections()` + `build_schemas()` + template string | / main code | - | - | CRITICAL | sample page dekho + validate |
| `_dp_content_type()` / `_dp_facts()` / `_dp_ctas_html()` | compact header: page type (10), 4 facts, pehla button | job, title, ... -> type / [(label, value, chip)] / html | type-wise table (`NEXT_CHAT_PROMPTS.md` A); khaali fact skip; dates `_dp_date()` -> DD-MM-YYYY; `_dp_ld_chip()` "X din baaki"/"Closed" | / `build_detail_page()` | - | - | careful: `stat-lbl "Last Date"` (seo_pages.py) aur `class="apply-cta"` (expire_jobs.py) format mat badlo | `scripts/render_detail_samples.py` |
| `_dp_links_first()` / `_dp_strip_th_icons()` | result/admit/answer key/education me Important Links card upar; table label icons hatao | html -> html | heading ka ' : ' ke baad wala hissa match | / `build_detail_page()` | - | - | careful | sample page |
| `build_all_sections()` | job ke saare section cards | job -> html | `render_*` functions | `render_dates()`, `render_fee()`, `render_links()` / `build_detail_page()` | - | - | careful | sample page |
| `build_schemas()` | JSON-LD (JobPosting, Breadcrumb, FAQ) | job, url, ... -> html | `parse_salary()` aadi | / `build_detail_page()` | - | - | CRITICAL (Google) | `checks/jsonld_valid.py` |
| `build_listing_page()` | list pages (state, category, ...) | title, jobs, url, ..., hub_grid -> html | cards + `_seo_listing_content()`; `hub_grid=True` = region card grid | / main code | - | - | careful | sample page |
| `write()` | HTML file likhna, AI block bachana | path, html -> None | purana HTML ho to `_preserve_ai_blocks()` | / sab builders | **disk likhta hai** | - | careful | - |
| `prune_duplicate_pages()` | dohre pages hatana | () -> None | slug groups | / main code | **files mitata hai** | - | CRITICAL | validate |
| `validate_and_heal_redirects()` | `_redirects` ke tootey rule theek | () -> None | disk vs rules | / main code | `_redirects` likhta hai | - | CRITICAL | `build_redirect_map.py` |

Other builders:

| naam | file | purpose | params -> return | side effects | safe |
|---|---|---|---|---|---|
| `main()` | `build_redirect_map.py` | `_redirects` -> JS maps | () -> None | 2 JS files likhta hai | CRITICAL |
| `query_key()` | `build_redirect_map.py` | query wale rule ki key (middleware.js ka `queryKey()` isi jaisa) | path, query -> str | - | CRITICAL: dono ek jaise rehne chahiye |
| chain collapse (`main()` andar `final()`) | `build_redirect_map.py` | A->B->C ko A->C; `vercel.json` exact rules bhi follow | map -> map | loop par ruk jata | CRITICAL |
| `smart_title_cut()` | `generate_all.py` | `<title>` word par kaatna; aakhri joiner (&, for, how...) aur khula "(" hatana | text, limit -> str | - | careful |
| `main()` | `build_gone_map.py` | `_gone_urls.txt` -> `gone-map.js`; zinda page ko 410 nahi | () -> None | file likhta hai | CRITICAL |
| `canonical_slug()` | `update_sections_index.py` | generator jaisa slug | job -> slug | - | careful: `generate_all.py` se match rehna chahiye |

## Dhyaan

- Slug logic kai jagah dohra hai (`generate_all.py`, `update_sections_index.py`,
  `scripts/build_chat_index.py`, `smart-search.js`). Ek badlo to sab dekho.
- Page template alag file me nahi; `generate_all.py` ke andar string hai.
- Generator ke baad bhi page badalte hain (`page-fixers` module). Fix wahin karo jahan HTML banta hai.

## Compact detail header (2026-12-15)

- `build_detail_page()` header: H1 -> (type badge, asli location badge, chhote share icons) -> chhoti byline ->
  4 facts (`.stats-bar.dp-facts`) -> pehla button (+ doosra: Notification PDF / Raise Objection) -> notice.
- Types: job, admit, result, answer_key, admission, offline, upcoming, education, scheme, update (`_dp_content_type()`).
  Govt Scheme / CSC / Today Updates (dailyupdates.json) ke pages `_du_page()` se bante hain: ye header unpe nahi
  (unme pehle se badge + H1 + button pehli screen me; data me date/benefit nahi, isliye fact box nahi).
- `<title>`, meta description, share text me post count `_dp_posts` se (swap se pehle wala); result/admission
  me `vacancies` org/course se badal jata hai, wo title me "(UPESSC Posts)" bana deta tha.
- `class="apply-cta"` sirf job/offline/admission/scheme par (expire_jobs.py closed job me ise hatata hai);
  baaki types `apply-cta-link`.
- Test bina poora build: `python scripts/render_detail_samples.py <out_dir>` (repo me kuch nahi likhta).

## Hub links (2026-12-16)

`build_detail_page()` me `_hub_links_html(job_obj, bd, title)`: job ki category (`category_pages.classify`),
state (`_HUB_STATE_RE`, `state-jobs/<slug>/`) aur qualification (`_HUB_QUALS` FJA lists se) pages ke links,
sirf jinka page maujood ho. stdout/stderr UTF-8 (Windows cp1252 crash fix).
`[redirect-guard]`: mara target = rule hatao + `_gone_urls.txt` (410), `/` par kabhi nahi. `_PERMANENT_REDIRECTS` target page na ho to skip.

## `category_pages.py`

`/category/<slug>/` (55) + `/category/` hub: `CATEGORIES` (slug, naam, regex, SEO text), `classify()` (title/org/post se), `build_category_pages()` (generate_all.py bulata hai; khaali category par bhi guide text, job aate hi list bharti hai). `HOME_BAR` home category bar ki ginti. Hub links (`_hub_links_html`, `clean_pages.add_hub_links`) bhi `classify()` use karte hain.

Walk-through (upar se neeche, header-wise): `DOCUMENTATION/GENERATE_ALL_WALKTHROUGH.md`.

## Upcoming section (2026-12-18)

- Homepage "Upcoming Jobs" card + `/section/upcoming-jobs/`: `_upcoming_pool()` (generate_all.py, SARK_CAT_MAP loop se pehle).
- Source: purane upcoming records (`data/upcoming-jobs.json`, SARK `UPCOMING_JOBS`), SARK `SR_Latest_Jobs`, FJA `freejobalert_unified`. Sirf disk par bane pages.
- Niyam `upcoming_filter.classify()`: apply start date aaj ke baad, ya start field me "Coming Soon"/"To Be Announced" (date nahi), ya start field nahi aur last date/title "Coming Soon". Koi last date nikal gayi = bahar. Apply start aa gaya = bahar; purana upcoming record `/section/latest-jobs/` me jata hai.
- Duplicate: ek job alag sources/titles me ek group (`upcoming_filter.group_same_jobs`: post ginti barabar + khaas shabd jaise rrc/hprca). Group se ek card (sabse zyada asli data wala). Purane SN records update nahi hote: group me SR/FJA ho to faisla unki date se. Group me koi apply-shuru kehta hai to poora group upcoming se bahar.
- Card par jo asli hai wahi: Start date/text, last date, posts. Kuch nahi gadha jata. Test: `scripts/test_upcoming_filter.py` (`python scripts/test_upcoming_filter.py --data`).
- Education categories (2026-12-18): `education_filter.classify(title)` (pehla khaas keyword jeetta hai) -> 6 groups / 26 category. Generator `_EDU_CAT_ITEMS` banata hai (sirf jinka `/jobs/` page disk par hai, slug se dedupe), `/education/category/<slug>/` pages likhta hai (0 item = page nahi) aur `/education/` landing par group-wise hub cards (`hub_grid=True`). Admission card + `/section/admissions/` = `_admission_pool()` (categories admission, counselling, registration, application-form). Test: `scripts/test_education_filter.py` (`python scripts/test_education_filter.py`).
- `auto-update-jobs.yml` (sections-index step) aur `update_sections_index.py` ye list overwrite nahi karte (`UPCOMING_JOBS`, `OFFLINE_FORM` generate_all ke rakhe jaate hain).


## Listing canonical alias (2026-12-18)
- `_LISTING_CANON_ALIAS` + `_listing_canonical()` (upar `build_listing_page`): ek hi list do listing URL par thi (seo_crawl `dup_title` 239 me se ~220).
  `/qualification/<q>/` -> `/category/study/<q>/` (study page disk par ho tab), `latest-jobs-new|latest-govt-jobs|latest-notifications`, `/category/study/latest-jobs/`, `/qualification/latest-jobs/` -> `/section/latest-jobs/`, `important-csc-*` -> `importantcsc-*`, `/state-jobs/jk|daman-diu/` -> poora naam.
- Sirf `<link rel=canonical>`, `og:url`, schema `url`/breadcrumb badalte hain; dono URL live (301 nahi, kuch delete nahi), page ka baaki logic apna URL use karta hai.

## /category/study/ qualification cards (2026-12-18, Prompt 7)
- `QUAL_GROUPS` loop (~line 9950): chip = `.qg-chip` (min-height 34px, ek size) > `.qg-name` + `.qg-count` (rangeen pill, 0 jobs par nahi).
  Mobile (<=480px) chips 2-column grid. Group ka lamba text `.qg-desc.sr-only` (dikhta nahi, `display:none` nahi: Google/screen reader padhte hain).
## State / Education landing grid (2026-12-18)

- `/state/` aur `/education/` landing: `build_listing_page(..., hub_grid=True)`. Har row ek region hub: card grid
  (mobile 2, >=700px 3, >=1000px 4 column), CSS page ke andar `<style>` me (sirf in 2 pages par).
- Row keys: `_hub_name` (bada naam; title ka baaki hissa chhota, link text poora title hi rehta hai), `_hub_count`
  (asli `len(items)`), `_hub_unit` (`job`/`update`), `_hub_group` (education: "Other All India ..." ->
  "All India Exams & Entrance" alag heading). Group sirf render me; `jobs` order aur ItemList schema same.
- Card class `job-card hub-card`: `clean_pages.CARD_RE` (`class="job-card"` exact) ise nahi chhedta. Search box
  `.job-card` filter se kaam karta hai.

- 2026-12-19: Admission pool (`_admission_pool`) FJA education ke asli order me: `_EDU_CAT_ITEMS` items par `_rank` (source position), pool `_rank` se sort. Education category/state pages section order = source order.

## Home active-only (2026-12-22)
`generate_all.py:_build_home_active()` -> `index.html` (`<div id="sr-dynamic-wrap">` se `<!-- BROWSE JOBS BY CATEGORY` tak poora replace; har run safe). Cards: Latest 20, Result 5, Admit 10 (exam date nikli to hata), Answer Key 10, Admission 10, Upcoming 10, Offline 20, Kal Last Date 10, Fresh&New <=10 (sirf naye links). Hub cards (qualification/department/more) tools-box style. FAQ/SEO text ke dohre links plain text. `scan_pages` har job page padhta hai (~3 min). `/section/last-date-reminder/` = `last_date_page_html` (`render_cards=False`, date filter JS). Test: `scripts/test_home_active.py`.
