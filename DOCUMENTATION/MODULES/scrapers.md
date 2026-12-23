# Module: scrapers (data lana)

Kaam: job sites se data laakar ek file `Complete_Jobs_Full_Data.json` me jodna.
Line numbers ke liye `DOCUMENTATION/FUNCTION_INDEX.md` me file ka naam grep karo.

## Do raaste

1. **GitHub par (roz 00:07 UTC)**: workflow `scraper-fja-education` chalata hai
   `scraper/scraper_unified_fja.py` aur `scraper/scraper_education.py`.
2. **Owner ke PC par**: `scraper_sarkari.py` (3 sarkari sites). GitHub ka IP ye sites block
   karti hain, isliye PC par. Ye `merged_sarkari_data.json` banata hai; owner use push karta hai,
   phir workflow `merge-sr` `scraper/merge_sr_upload.py` chalata hai.

Dono ke baad `scraper/scraper_merge.py` sab ek file me jodta hai, phir `auto-update-jobs` site banata hai.

## Files

| File | Kaam | Input -> Output | Kaun chalata | Safe to modify |
|---|---|---|---|---|
| `scraper/scraper_unified_fja.py` | FreeJobAlert ka ek scraper (category + district ek saath) | website -> `scraper/_temp_unified_fja.json`, merge | scraper-fja-education | CRITICAL (35+ min run) |
| `scraper/scraper_fja.py` | category scraper, ab library | unified import karta hai | unified | careful |
| `scraper/scraper_district.py` | district scraper, ab library | unified import karta hai | unified | careful |
| `scraper/scraper_education.py` | education notices | website -> `scraper/Education_Jobs.json`, merge | scraper-fja-education | careful |
| `scraper/fja_parse_helpers.py` | common parsing (dates, tables, junk) | HTML -> fields | upar ke scrapers, `scraper_sarkari.py` | careful: sab scrapers par asar |
| `scripts/scraper_coverage_check.py` | PC scraper ko saved HTML samples par offline chala ke coverage % (data miss) batata hai | samples -> report | owner/AI, jab source layout badle | safe (sirf padhta hai) |
| `scraper/scraper_merge.py` | sab temp data ek file me | temp files -> `Complete_Jobs_Full_Data.json` (backup ke saath) | har scraper, merge-sr | **CRITICAL: poora data** |
| `scraper/merge_sr_upload.py` | PC upload ko main data me jodna | `merged_sarkari_data.json` -> main data | merge-sr | CRITICAL |
| `scraper/keep_latest_sr.py` | scrape ke dauran aaya SR upload bachana | scraper copy + repo copy -> main data | scraper-fja-education | careful |
| `scraper_sarkari.py` | 3 sarkari sites ka scraper (prefix `shine_`, `sr_`, `sn_`) | websites -> `merged_sarkari_data.json`, sr_cache.json (sirf PC par) | owner ka PC | CRITICAL (10k lines, poora mat padho; parser map: [scraper-sarkari](scraper-sarkari.md)) |

## Key functions

Columns: naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `run()` | `scraper/scraper_unified_fja.py` | poora FJA scrape: URL jama, har page scrape, dedupe, save | () -> None | source list -> `scrape_unique_urls()` -> `title_dedup_merge()` -> `save_output()` | `make_session()`, `build_index()` / `__main__` | network, file likhta hai | network errors pakadta hai, job skip | CRITICAL | workflow run log |
| `save_output()` | `scraper/scraper_unified_fja.py` | temp JSON likhna, promo saaf (`clean_data()`), merge bulana | jobs -> None | junk hatao, sort by recency, likho | `_drop_junk_jobs()`, `merge_into_json()` / `run()` | file likhta hai | - | CRITICAL | `python scripts/validate.py` |
| `title_dedup_merge()` | `scraper/scraper_unified_fja.py` | ek hi title ke do URL ko ek karna | jobs -> jobs | title key se group | `_job_title_key()` / `run()` | - | - | careful | sample check |
| `merge_into_json()` | `scraper/scraper_merge.py` | saari temp files ko main data me milana | (source...) -> None | backup, phir FJA/sections/sarkari sync | `_create_backup()`, `_sync_unified_fja()`, `_sync_sarkari()` / scrapers, merge-sr | main data file likhta hai, backup banata hai | internet na ho to `wait_for_internet()` | **CRITICAL** | job count compare (`_count_fja()`) |
| `_sync_sarkari()` | `scraper/scraper_merge.py` | SR (sarkari) data jodna | data -> data | `_job_key()` se match | / `merge_into_json()` | - | - | CRITICAL | count compare |
| `scrape_education()` | `scraper/scraper_education.py` | education list + detail scrape | () -> jobs | har row -> `scrape_detail()` | `parse_table()`, `process_row()` / `__main__` | network, file | row skip on error | careful | workflow log |
| `is_junk_job()` | `scraper/fja_parse_helpers.py` | bekaar/patla job pehchaanna | job -> bool | title + fields check | `is_thin_title()` / scrapers | - | - | careful | - |
| `parse_table_matrix()` | `scraper/fja_parse_helpers.py` | HTML table ko rows me | table -> rows | rowspan/colspan sambhalta hai | / scrapers | - | - | careful | - |
| `sr_scrape_detail()` | `scraper_sarkari.py` | ek sarkari job page ka poora data | url -> dict | bahut saare `sr_extract_*` | `sr_deep_extract()` / main block | network | page skip | CRITICAL | PC run |
| `shine_scrape_job()` | `scraper_sarkari.py` | doosri site ka job page | url -> dict | `shine_extract_*` | / main block | network | skip | CRITICAL | PC run |

## Dhyaan

- Scraper text me source site ka promo aata hai; `scripts/strip_source_promo.py` ka `clean_text()` use hatata hai.
- `scraper/` ke temp aur cache files git me nahi jaate (`.gitignore`).
- Scraper run 150 minute limit tak jata hai. 60 minute par fail hota tha (WORKFLOWS.md).
- `scraper_sarkari.py` ka last step `sr_coverage_complete()` (2026-12-15): page ka jo table/list data structured parsers se
  chhoot gaya use `dataTables`/`textSections` me jodta hai; `meta.coverage` % likhta hai, <85% par `[COVERAGE]` log.
- Coverage check (offline, samples par): `python scripts/scraper_coverage_check.py sr|sn|shine` (env `SCRAPER_PY`, `SAMPLES_DIR`).
- Section -> source: Latest Jobs/Result/Admit Card/Answer Key = sarkariresult; Admission, Upcoming Jobs = sarkarinetwork;
  Offline Form, Latest Jobs New = sarkariresultshine; FJA categories, Latest Notifications, Last Date Reminder,
  `/state/`, `/education/` = freejobalert (GitHub); Govt Scheme, ImportantCSC PDF/link, Today Updates = self.
- FJA naya template ("at a Glance" table): `scraper_unified_fja.py` ka `_promote_glance()` facts ko structured fields me daalta hai;
  `_is_empty_job()` title + body wali page ko job maanta hai; har drop `[skip-empty]` log hota hai (2026-12-15).
- FJA detail completer: `scraper_district.py` ka `_fja_coverage_complete()` jo article text kisi field me nahi aaya use h2 section me jodta hai;
  `fja_parse_helpers._AD_TEXT_RE` ab sirf akela "Advertisement"/"Sponsored" label ko ad maanta hai.
- SR lossless guard: `scraper_sarkari.py` ka `sr_lossless_kv()` Dates/Age/Fee ki har "Label : value" line output me rakhta hai (2026-12-15).
- FJA dedup: `merge_url_maps` ab title-slug se merge nahi karta; `title_dedup_merge` me `_facts_conflict()` alag job pehchaanta hai,
  `_disambiguate_title()` nayi job ko apna title/slug deta hai (2026-12-15).

## Education scraper: box aur admission (2026-12-20)
- `parse_new_updates()` + `build_new_updates()`: page ke upar wala "New Edu Updates" box, source order, section `new-edu-updates` (`boxTitle` = box ka title).
- `keep_extra_admission_row()`: top 50 ke baad 180 din tak ki admission rows.
- `education_filter.last_apply_date()`: detail table ki "Last Date" row; `/section/admissions/` me active upar.
- Test: `scripts/test_education_box.py` (box order, extra admission rows, last date).
- Source dedupe (SR=FJA key, ledger, Shine band): [source-dedupe](source-dedupe.md).

## Extended last date ka label (2026-12-23)
- `scraper/date_labels.py`: notice/corrigendum/form shuru/tenure ki tareekh `extended_last_date` nahi banti. `generate_all.py` load par purana galat data bhi theek karta hai. Test: `scripts/test_date_labels.py`.
