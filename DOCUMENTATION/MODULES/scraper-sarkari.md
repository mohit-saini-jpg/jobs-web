# Module: scraper-sarkari (3 site parsers)

File: `scraper_sarkari.py` (repo root, ~10.7k lines). Sirf owner ke PC par chalta hai: ye sites GitHub ka IP block karti hain.
Run: `python scraper_sarkari.py` -> `merged_sarkari_data.json` (+ sr_cache.json (PC par)) -> push -> workflow `merge-sr`
(`scraper/merge_sr_upload.py`) -> `Complete_Jobs_Full_Data.json`. Poora flow: [scrapers](scrapers.md).
Line numbers: `DOCUMENTATION/FUNCTION_INDEX.md` me `scraper_sarkari.py` grep karo. Poori file mat padho.

Entry: `sarkari_main()`. Teen parser, har ek ka apna prefix:

## 1. `shine_*`: sarkariresultshine.com

| Kya | Detail |
|---|---|
| Config | `SHINE_CATEGORY_URLS` (offline form), `SHINE_LATEST_JOBS_URLS`, `SHINE_MAX_THREADS` = 25, `SHINE_USER_AGENTS` |
| Listing | `shine_get_job_links()`, `shine_get_latest_job_links()`: page order me `{date, href, title}` |
| Detail | `shine_scrape_job()` (offline form), `shine_scrape_latest_job()` (latest job) |
| Output category | `OFFLINE_FORM` (top 30), `LATEST_JOBS NEW` (top 100) |
| Incremental | pichhle `merged_sarkari_data.json` me jo `_scraped_from` URL hai, wo dobara fetch nahi hota (carry forward) |

## 2. `sr_*`: sarkariresult.com

| Kya | Detail |
|---|---|
| Config | `SR_HOMEPAGE_URL`, `SR_SECTION_MAP`, `SR_GB_CONTAINER_MAP`, `SR_CATEGORIES`, `SR_BLOCK_WORDS`, `SR_HARD_BLOCK` |
| Listing | `sr_get_homepage_sections()`: homepage ke sections 5 strategy se (`_strategy_gb_containers`, `_strategy_heading_text`, `_strategy_old_center_tables`, `_strategy_url_anchor_scan`, `_strategy_proximity_scan`) |
| Limit | `SR_Latest_Jobs` 80, `SR_Admit_Card` 25, `SR_Result` 25, `SR_Answer_Key` 20 |
| Detail | `sr_scrape_detail(category, url)` -> `sr_deep_extract()` + `sr_extract_*` (dates, fee, age, vacancy, links, FAQ, tables) |
| Guard | `sr_lossless_kv()` (har "Label : value" line rakhta hai), `sr_coverage_complete()` (structured parser se chhoota table/list data), `sr_scrub_*` / `sr_final_brand_clean()` (source site ka naam/brand hatao) |
| Cache | site fail ho to sr_cache.json (PC par) ka pichhla data use hota hai (khaali output nahi) |
| Category | `sr_resolve_category()`: hamesha 5 valid SR categories me se ek |

## 3. `sn_*`: sarkarinetwork.com

| Kya | Detail |
|---|---|
| Config | `SN_UPCOMING_URL`, `SN_ADMISSION_URL` (`SN_STATE_JOB_URL`, `SN_CENTRAL_JOB_URL` retired), `SN_FIELD_MAP`, `SN_LINK_LABEL_MAP`, `SN_NEW_BLOCK_DOMAINS` |
| Listing | `sn_scrape_listing(page_url, category, limit, existing_items)`: limit 50, incremental. Ab sirf Admissions ke liye chalta hai |
| Detail | `sn_new_scrape_detail()` (chalu); `sn_scrape_job()` purana, ab kahin se call nahi hota; table: `sn_parse_vacancy_table()` |
| Output category | `ADMISSIONS` (fetch); `UPCOMING_JOBS` sirf carry forward |
| Upcoming (2026-12-18) | `SN_UPCOMING_URL` scrape band. Pichhli `merged_sarkari_data.json` ke `UPCOMING_JOBS` items bina fetch aage jaate hain, taaki bane pages/URL zinda rahein. Upcoming section `generate_all.py` + `upcoming_filter.py` banata hai |

## Output order

`SR_Latest_Jobs` -> `SR_Result` -> `SR_Admit_Card` -> `SR_Answer_Key` -> baaki. Retired: `STATE_JOBS`, `CENTRAL_JOBS`, `SR_Admission`.

## Dhyaan

- Site ka HTML badle to sirf us site ka prefix wala parser badlo. `scraper/fja_parse_helpers.py` common hai: sab par asar.
- Source site ka naam/logo output me na aaye: naye field me bhi `sr_scrub_text()` lagao.
- Official link sirf `sr_link_is_official()` se pass hua ho.
