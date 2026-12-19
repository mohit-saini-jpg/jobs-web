# Module: page-fixers (bane HTML ko sudhaarna)

Kaam: `generate_all.py` ke baad bane pages ko saaf karna: filler, tables, schema, title,
closed jobs, noindex. Ye scripts dobara chalane par kuch nahi bigadti (idempotent).
Ek page ko kai script likhti hain: ek ka fix doosra mita sakta hai. Fix wahan karo jahan HTML
paida hota hai.

## Files

| File | Kaam | Kaun chalata | Safe to modify |
|---|---|---|---|
| `scripts/clean_pages.py` | filler hatana, tables, `page-design.css`, noindex niyam, share image, `.vercelignore` ki list | auto-update, regen, guardian, extract_facts | **CRITICAL: har page** |
| `scripts/seo_pages.py` | schema sirf wahi jo page par dikhe; title/description; PDF facts box | `clean_pages.py` import, `checks/seo_policy.py`, `dedupe_canonical.py` | **CRITICAL** |
| `scripts/strip_source_promo.py` | source site ka promo, quiz box, source naam hatana (HTML + JSON-LD + scraper data) | `clean_pages.py`, `scraper_unified_fja.py` | CRITICAL |
| `page_text.py` | detail page text safai (AI commentary cards, boilerplate) | `generate_all.py`, `scripts/inject_dynamic_headings.py` | careful |
| `scripts/fix_tables.py` | scraped tables padhne layak | `clean_pages.py` import | careful |
| `scripts/hub_summary.py` | list pages ka summary paragraph | `clean_pages.py` | careful |
| `scripts/repair_titles.py` | beech me kate `<title>` | auto-update | careful |
| `scripts/dedupe_canonical.py` | dohre job page: canonical + 301 merge copy->original, maps rebuild (key: h1 + Last Date + Vacancies; Location sirf saaf alag ho to; chhoti h1 + title; jobs/state/education; "Not specified" = khaali; purana template (bina stat box) sirf `jobs/` + h1 >= 30 + title) | auto-update, regen | careful: galat page index se bahar |
| `scripts/fix_ai_duplication.py` | dohra AI block hatana | auto-update, regen | careful |
| `scripts/inject_dynamic_headings.py` | generic `<h2>` ko job wali heading | auto-update, regen | careful |
| `expire_jobs.py` | last date nikalne par page par "closed" (schema nahi chhoota) | auto-update, guardian | careful |
| `fix_education_schema.py` | `education/` me JobPosting ki jagah NewsArticle | auto-update, regen | careful |
| `fix_schema_dates.py` | schema date ISO + IST | auto-update, regen, guardian | careful |
| `heal_jobposting_schema.py` | purane JobPosting ka address/region theek | guardian (adapter) | careful |
| `fix_duplicate_overview_faq.py` | ek baar wali safai | manual workflow fix-duplicates-onetime | careful |
| `scripts/delete_old_pages.py` | purane job pages **mitata** hai | sirf manual workflow delete-old-pages | **CRITICAL: bina pooche mat chalao** |

## Switches (`scripts/clean_pages.py`)

`NOINDEX_EMPTY_LISTS` ON, `QUALIFICATION_CANONICAL` OFF, `STATE_COPY_NOINDEX` ON,
`OLD_CLOSED_NOINDEX_DAYS` 90.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `main()` | `scripts/clean_pages.py` | saare pages par `clean()` | () -> None | pages walk | `clean()`, `hide_redirected_pages()` / workflows | **pages likhta hai**, `.vercelignore` | - | CRITICAL | `scripts/verify_seo.py`, `scripts/validate.py` |
| `clean()` | `scripts/clean_pages.py` | ek page ki poori safai | html, path -> html | filler, tables, design link, noindex, wording | `fix_tables()`, `add_summary()`, `old_closed_noindex()`, `fix_page_wording()` / `main()` | - | - | CRITICAL | sample pages |
| `old_closed_noindex()` | `scripts/clean_pages.py` | 90 din purani band job noindex,follow; date badhe to wapas index | html -> html | marker `TSJ_OLD_CLOSED_NOINDEX` | / `clean()` | - | - | careful | validate guard |
| `fix()` | `scripts/seo_pages.py` | page ka schema, title, description, links theek | html, path -> html | `fix_schema()`, `fix_head()`, `fix_links()`, `show_facts()` | / `clean_pages.py` | - | - | CRITICAL | `checks/seo_policy.py` |
| `fix_job()` | `scripts/seo_pages.py` | JobPosting sirf page ke tathya se | data, html -> data | overview table + H1 se employer, title | `overview_facts()`, `job_organisation()` / `fix_schema()` | - | - | CRITICAL | Rich Results |
| `missing_details()` | `scripts/seo_pages.py` | page par kya miss hai (umar, fees...) | html -> list | text scan | / `scripts/extract_facts.py` | - | - | careful | - |
| `clean_html()` | `scripts/strip_source_promo.py` | HTML se promo hatana | html -> html | regex + JSON-LD/meta | `_clean_json_script()` / `clean_pages.py` | - | - | CRITICAL | grep source naam |
| `drop_empty_ai_markers()` | `scripts/clean_pages.py` | khaali `TSJ_AI_BLOCK` marker jode hatana (ek rakhta hai agar aur block nahi) | html -> html | - | / `clean()` | - | - | yes | `validate.py` sentinel |
| `SRC_BADGE_RE` / `SOURCE_HOST` | `scripts/strip_source_promo.py` | badge se SR_/FJA_ code; source brand ka social profile link (`/@freejobalert...`) bhi source link | regex | - | / `clean_html()` | - | - | CRITICAL | `validate.py` source trace |
| `clean_text()` | `scripts/strip_source_promo.py` | scraper text se promo | text -> text | regex | / `clean_data()` | - | - | CRITICAL | - |
| `fix_tables()` | `scripts/fix_tables.py` | tables ko saaf table/list | html -> html | `convert()` | / `clean_pages.py` | - | - | careful | sample page |
| `close_page()` | `expire_jobs.py` | page par closed banner | path -> bool | `is_expired_and_open()` | / `main()`, `checks/adapter_expired_job.py` | page likhta hai | - | careful | - |
| `heal_page()` | `heal_jobposting_schema.py` | JobPosting address theek | path -> bool | `find_source()`, `build_street()` | / adapter | page likhta hai | - | careful | `audit_page()` |

- `strip_source_promo.py` (2026-12-15): `SOURCE_HOST_RE` source host + mirror/CDN links hatata hai (lk-row, lnk-btn,
  baaki `<a>` unwrap); `RESIDUE_RE` brand-cut ke bache tukde; `source_traces()` guard jo `scripts/validate.py` use karta hai.
- `strip_source_promo.py`: source promo rows (Join WhatsApp/Telegram, Download App) `PROMO_LABEL_RE`/`PROMO_HTML_RE`/`PROMO_RUN_RE` se data aur HTML dono se hatte hain; `source_traces` inhe bhi report karta hai (2026-12-15).
- `strip_source_promo.SRC_CODE_RE`: "SR Result" jaisa source code label `source_traces` me report hota hai (2026-12-15).

## SEO auto-fix (2026-12-16)

`seo_pages.py`: `TITLE_MAX` 70 / `DESC_MAX` 160 (shabd par kaat), `one_h1()` (doosra h1 -> h2, `fix_head` me).
`clean_pages.py`: `OLD_CLOSED_NOINDEX_DAYS = 0` (expired job turant noindex,follow; date badhe to wapas index).
`clean_pages.add_hub_links()`: purane job pages (jo generator dobara nahi banata) par bhi category/state hub links (h1 se), `</body>` se pehle.
`fit_title()` ab chhote title ka bhi latakta ant hatata hai (`_trim_dangling`: "... Declared on", "... 2026,"); `fix_title()` toote akshar (U+FFFD) ya latakte ant wale title ko h1 se banata hai, detail-h1 na ho tab bhi (2026-12-17).

- 2026-12-19: `clean_pages.py` + `inject_dynamic_headings.py` multi-core (fork Pool; env `CLEAN_WORKERS`/`HEADINGS_WORKERS`, 1 = single core). Per-page kaam alag hai, isliye safe.
