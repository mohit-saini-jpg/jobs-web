# Module: scraper-sarkari (3 site parsers)

File: `scraper_sarkari.py` (repo root, ~10.7k lines). Sirf owner ke PC par chalta hai: ye sites GitHub ka IP block karti hain.
Run: `python scraper_sarkari.py` -> `merged_sarkari_data.json` (+ sr_cache.json (PC par)) -> push -> workflow `merge-sr`
(`scraper/merge_sr_upload.py`) -> `Complete_Jobs_Full_Data.json`. Poora flow: [scrapers](scrapers.md).
Line numbers: `DOCUMENTATION/FUNCTION_INDEX.md` me `scraper_sarkari.py` grep karo. Poori file mat padho.

Entry: `sarkari_main()`. Do parser, har ek ka apna prefix:

## 1. `shine_*`: sarkariresultshine.com: BAND (2026-12-22)

Owner decision: Shine scrape band. `SHINE_CATEGORY_URLS` / `SHINE_LATEST_JOBS_URLS` hata diye, `sarkari_main()` Shine se kuch fetch nahi karta. Purane `OFFLINE_FORM` / `LATEST_JOBS NEW` items (`_scraped_from` = sarkariresultshine) bina fetch carry forward (bane pages zinda). Offline box (`gb-container-e623eef5`, ~10 items) ab normal SR_Latest_Jobs; Offline Form section `offline_filter.py` se (saari jobs par filter). `shine_*` helper functions file me bache hain (koi call nahi). Neeche ki table purani hai.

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

## 3. sarkarinetwork.com: scrape BAND (2026-12-18)

`sn_*` scraper poora hata diya. `sarkari_main()` ab sarkarinetwork se kuch fetch nahi karta. Pichhli `merged_sarkari_data.json` ke
`UPCOMING_JOBS` aur `ADMISSIONS` items bina fetch aage jaate hain, taaki bane `/jobs/<slug>/` pages zinda rahein. Upcoming section:
`generate_all.py` + `upcoming_filter.py`. Admission section: `generate_all.py` + `education_filter.py` (FJA education data).
`scripts/scraper_coverage_check.py` ab sirf `sr|shine`.

## Output order

`SR_Latest_Jobs` -> `SR_Result` -> `SR_Admit_Card` -> `SR_Answer_Key` -> baaki. Retired: `STATE_JOBS`, `CENTRAL_JOBS`, `SR_Admission`.

## Dhyaan

- Site ka HTML badle to sirf us site ka prefix wala parser badlo. `scraper/fja_parse_helpers.py` common hai: sab par asar.
- Source site ka naam/logo output me na aaye: naye field me bhi `sr_scrub_text()` lagao.
- Official link sirf `sr_link_is_official()` se pass hua ho.
