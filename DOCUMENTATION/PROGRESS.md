# PROGRESS: documentation kaam kahan tak pahuncha

Naya AI: "continue" bole to yahin se shuru karo. Pehla `todo` ya `doing` module uthao.
Status: `todo` / `doing` / `done`. Har module ke baad ye file update karo.

## Phase status

| Phase | Kaam | Status |
|---|---|---|
| 0 | Inspect, module list | done |
| 1 | Top files, DOCUMENTATION folder, scripts | done |
| 2 | Module docs, ek-ek karke | done (neeche dekho) |
| 3 | CLAUDE.md sync section, check script, Stop hook | done (Stop hook 15 Dec 2026 ko laga) |
| 4 | validate_docs.py, coverage report | done |

## Modules

| # | Module doc | Files | Status | Gehraai |
|---|---|---|---|---|
| 1 | [scrapers](MODULES/scrapers.md) | `scraper/`, `scraper_sarkari.py` | done | file + key functions |
| 2 | [generator](MODULES/generator.md) | `generate_all.py` + index/map builders | done | file + key functions |
| 3 | [page-fixers](MODULES/page-fixers.md) | `scripts/clean_pages.py`, `scripts/seo_pages.py` aur saathi | done | file + key functions |
| 4 | [ai-facts](MODULES/ai-facts.md) | `scripts/extract_facts.py`, AI scripts | done | file + key functions |
| 5 | [seo-guardian-checks](MODULES/seo-guardian-checks.md) | `seo_guardian.py`, `checks/`, validators | done | file + key functions |
| 6 | [sitemaps-indexing](MODULES/sitemaps-indexing.md) | sitemaps, Google/IndexNow, GSC reports | done | file + key functions |
| 7 | [workflows](MODULES/workflows.md) | `.github/workflows/*.yml` | done | har workflow |
| 8 | [vercel-server](MODULES/vercel-server.md) | `middleware.js`, `api/`, `vercel.json` | done | file + key functions |
| 9 | [frontend-js](MODULES/frontend-js.md) | browser JS, service worker | done | file level |
| 10 | [tools](MODULES/tools.md) | `tools/` | done | file level |
| 11 | [vle-supabase](MODULES/vle-supabase.md) | `vle/`, `supabase/` | done | file + tables |
| 12 | [social-notifications](MODULES/social-notifications.md) | Telegram, FCM push | done | file level |
| 13 | [legacy-unused](MODULES/legacy-unused.md) | koi nahi chalata | done | file level |
| 14 | [docs-tooling](MODULES/docs-tooling.md) | is docs system ki scripts | done | poora |

## Function level (sach)

- Har function (Python `ast`, JS regex) `FUNCTION_INDEX.md` me hai: naam, file:line, params,
  logic size, calls/called-by, side effects, errors, safe-to-modify, tests. Ye auto bana hai.
- "purpose" sirf wahan hai jahan code me docstring/comment tha. Baaki ke liye module doc ki
  file-level line hi hai. Asli numbers `DOCUMENTATION_COVERAGE_REPORT.md` me.
- Hand-written gehri detail sirf "key functions" ki hai (har module doc me table).

## Agla kaam (agar koi chahe)

1. `generate_all.py` ke bade functions (`build_detail_page()`, `build_listing_page()`,
   `build_schemas()`) ka hand-written walk-through. Status: todo.
2. `scraper_sarkari.py` ke 3 site parsers (shine_, sr_, sn_) ka alag doc. Status: todo.
3. Bina docstring wale functions ka purpose likhna (code me docstring jodna = code badlaav,
   owner se poochh kar). Status: todo.

## Log

- 2026-12-15: system bana. Saare 14 module docs, scripts, report.
- 2026-12-15: owner ki haan ke baad Stop hook `.claude/settings.json` me laga.
