# TESTING

Repo me unit tests (tests folder) **nahi hain**. Jaanch scripts aur sample pages se hoti hai.

## Badlaav ke baad kya chalayein

| Badla | Chalao |
|---|---|
| koi `.py` | `python -m py_compile <file>` |
| koi `.js` | `node --check <file>` |
| page banana / page-fixers | `python scripts/validate.py`, `python scripts/verify_seo.py`, 2-3 sample pages kholo |
| schema | `checks/jsonld_valid.py` (guardian ke through), Google Rich Results test |
| redirects | `python build_redirect_map.py`, phir `curl -sI` purane URL |
| sitemap | `python scripts/build_sitemaps.py`, `checks/sitemap_sync.py` |
| docs | `python scripts/gen_function_index.py`, `python scripts/validate_docs.py` |
| live site | `python scripts/seo_health_check.py` |

`python generate_all.py` poori site banata hai (lamba). Sirf zaroorat par.
**Kabhi `generate_all.py` import mat karo.**

## Pipeline ke andar ki jaanch

- `scripts/validate.py` (auto-update, report only), `scripts/verify_seo.py` (soft),
  `seo_guardian.py` (`checks/` plugins), seo-health workflow (live, fail = email).

## Pata hai ki kamzor hai

- `scripts/validate.py` ka pehla slug check khali chalta hai (KNOWN_ISSUES).
- Scrapers ki koi offline test nahi; sirf workflow run log.
