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
| `build_unindexed_feed.py` | homepage "Just Added" box | job pages, GSC state -> `data/unindexed_feed.json` | auto-update, regen | careful |
| `build_redirect_map.py` | 301 map | `_redirects` -> `redirect-map.js`, `redirect-map-query.js` | auto-update, regen | **CRITICAL: purane URL** |
| `build_gone_map.py` | 410 map | `_gone_urls.txt` -> `gone-map.js` | auto-update, regen | **CRITICAL** |
| `scripts/build_job_index.py` | `/all-jobs/` list pages, `llms-full.txt` | job pages -> `all-jobs/`, `data/seo-quality-report.json` | auto-update | careful |
| `scripts/build_chat_index.py` | chat widget ka search index | data -> `chat-search-index.json` | auto-update | careful |
| `.github/workflows/generate_version.js` | cache version bump | -> `version.json`, `sw.js` | auto-update, regen | careful: users ko purana cache |
| `.github/workflows/patch_generator.py` | purani NameError ka patch; ab kuch nahi badalta | `generate_all.py` | auto-update, regen | careful |

## Key functions (`generate_all.py`)

| naam | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|
| `canonical_job_slug()` | title se pakka slug (URL) | title, job -> slug | registry me ho to wahi, warna naya register | `registered_slug()`, `_register_title_slug()` / page builders | registry badalti hai | - | **CRITICAL: URL badal jayenge** | `scripts/validate.py` |
| `get_date_posted()` | pehli baar dekha date | slug, job -> date | `data/job-first-seen.json` se | / `build_schemas()` | first-seen me likhta hai | - | CRITICAL | - |
| `build_detail_page()` | ek job ka poora HTML | job, slug, url, breadcrumbs -> html | `build_all_sections()` + `build_schemas()` + template string | / main code | - | - | CRITICAL | sample page dekho + validate |
| `build_all_sections()` | job ke saare section cards | job -> html | `render_*` functions | `render_dates()`, `render_fee()`, `render_links()` / `build_detail_page()` | - | - | careful | sample page |
| `build_schemas()` | JSON-LD (JobPosting, Breadcrumb, FAQ) | job, url, ... -> html | `parse_salary()` aadi | / `build_detail_page()` | - | - | CRITICAL (Google) | `checks/jsonld_valid.py` |
| `build_listing_page()` | list pages (state, category, ...) | title, jobs, url -> html | cards + `_seo_listing_content()` | / main code | - | - | careful | sample page |
| `write()` | HTML file likhna, AI block bachana | path, html -> None | purana HTML ho to `_preserve_ai_blocks()` | / sab builders | **disk likhta hai** | - | careful | - |
| `prune_duplicate_pages()` | dohre pages hatana | () -> None | slug groups | / main code | **files mitata hai** | - | CRITICAL | validate |
| `validate_and_heal_redirects()` | `_redirects` ke tootey rule theek | () -> None | disk vs rules | / main code | `_redirects` likhta hai | - | CRITICAL | `build_redirect_map.py` |

Other builders:

| naam | file | purpose | params -> return | side effects | safe |
|---|---|---|---|---|---|
| `main()` | `build_redirect_map.py` | `_redirects` -> JS maps | () -> None | 2 JS files likhta hai | CRITICAL |
| `query_key()` | `build_redirect_map.py` | query wale rule ki key (middleware.js ka `queryKey()` isi jaisa) | path, query -> str | - | CRITICAL: dono ek jaise rehne chahiye |
| `main()` | `build_gone_map.py` | `_gone_urls.txt` -> `gone-map.js`; zinda page ko 410 nahi | () -> None | file likhta hai | CRITICAL |
| `canonical_slug()` | `update_sections_index.py` | generator jaisa slug | job -> slug | - | careful: `generate_all.py` se match rehna chahiye |

## Dhyaan

- Slug logic kai jagah dohra hai (`generate_all.py`, `update_sections_index.py`,
  `scripts/build_chat_index.py`, `smart-search.js`). Ek badlo to sab dekho.
- Page template alag file me nahi; `generate_all.py` ke andar string hai.
- Generator ke baad bhi page badalte hain (`page-fixers` module). Fix wahin karo jahan HTML banta hai.
