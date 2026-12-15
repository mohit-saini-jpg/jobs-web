# Module: legacy-unused (koi chalata nahi dikha)

Jaanch: workflow commands, Python import, JS import, HTML `src`. Dynamic load ya PC se chalana
is jaanch me nahi dikhta. **Mitane se pehle owner se poochho.** Kabhi import mat karo:
kai generators import par hi chal padte hain.

## Purane generators

| File | Kya tha | Note |
|---|---|---|
| `generate_all_pages.py` | 16-section detail page generator | `.github/workflows/generate_all_pages.py` ki copy (alag) |
| `.github/workflows/generate_all_pages.py` | same | - |
| `generate_jobs.py` | job pages generator | `.github/workflows/generate_jobs.py` ki copy (alag) |
| `.github/workflows/generate_jobs.py` | same | - |
| `.github/workflows/generate_jobs_root.py` | same ka variant | - |
| `generate_website.py` | JSON-driven poora generator | **import mat karo** |
| `.github/workflows/generate_website.py` | copy | **import mat karo** |
| `scripts/generate_pages.py` | static HTML generator | - |

## Copies aur purane JS

| File | Note |
|---|---|
| `generate_version.js` | root copy; asli `.github/workflows/generate_version.js` |
| `.github/workflows/faq-init.js` | `faq-init.js` ki copy |
| `.github/workflows/universal-renderer.js` | `universal-renderer.js` ki copy |
| `script-patch.js` | `script.js` ka purana patch |
| `job-table-fixer.js` | purana table fixer |
| `perf-boost.js` | purana performance script |
| `seo-meta.js` | purana meta injector |

## Ek baar wale / utility

| File | Note |
|---|---|
| `fix_jobposting_schema.py` | GSC warnings ka ek baar patch |
| `patch_link_labels.py` | important links backfill |
| `scripts/merge_duplicate_jobs.py` | duplicate fix part 1 |
| `scripts/merge_sark_hex_duplicates.py` | duplicate fix part 2 (`_redirects` likhta hai) |
| `scripts/sanitize_short_info.py` | part 3c safai |
| `scripts/rebuild_sections_index.py` | sections index dobara |
| `scripts/fix_seo.py` | **toota hua (SyntaxError). Mat chalao.** |

Baaki shayad bekaar files (naam se andaza): `CODE_MAP.md` section 4.3.

## Key functions

Inke functions sirf `DOCUMENTATION/FUNCTION_INDEX.md` me hain (auto). Hand-written detail nahi:
ye code chalta nahi. Example: `build_page_html()` (`generate_all_pages.py`), `generate_html()`
(`scripts/generate_pages.py`), `buildRedirectUrl()` (`script-patch.js`).
