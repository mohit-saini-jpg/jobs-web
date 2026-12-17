# generate_all.py walk-through (2026-12-17)

`generate_all.py` (~11.8k lines) upar se neeche ek baar chalta hai: koi `main()` nahi, top-level code.
Isliye **import mat karo** (poori site ban jati hai). Line number badalte rehte hain: header text grep karo
(`grep -n "── <naam>" generate_all.py`). Function ki line: `DOCUMENTATION/FUNCTION_INDEX.md`.

## Hissa 1: setup aur helpers (~line 1-1500)

| Header (grep) | Kya karta hai |
|---|---|
| `── Config` | BASE_URL, YEAR, `_ORG_SCHEMA_SHARED` (Organization + `sameAs`), WebSite schema |
| `── Garbage title filter` / `── Date parsing` | kachra title hatana, date sort |
| `── C1 FIX: Stable per-slug first-seen` | `data/job-first-seen.json`: datePosted build-date nahi |
| `── SLUG REGISTRY` / `── CANONICAL SLUG RESOLVER` | `data/slug-registry.json` (kabhi mat chhedo): title badle to URL wahi |
| `── DYNAMIC PAGE INTENT CLASSIFIER` | job / result / admit card / admission pehchaan |
| `── SLUG-BASED STATE MAP`, `── Qualification maps` | state aur qualification tagging |
| `── JUNK-SLUG GUARD` | kachra /jobs/ page banne se pehle rokta hai |
| `── TEMPLATE_VERSION` | layout badle to version bump: purane pages dobara bante hain |

## Hissa 2: page ka HTML (~line 1700-7600)

| Header | Kya |
|---|---|
| `── Cell extractor`, `── Smart table renderer`, `── Section card builder` | data tables -> HTML |
| `── Sarkari sections processor`, `── Build all sections from job object` | SR (sarkari) job ke sections |
| `── FJA content_sections renderer` | FreeJobAlert job ke sections; JobPosting schema (validThrough, salary) yahin |
| `── CSS`, `── Page builder`, `── Compact detail header` | detail page ka dhancha (title, meta, h1, facts) |
| `── Listing page builder`, `── STATE-WISE RICH SEO CONTENT` | section/state listing pages |
| `── Smart card date + post count` | listing + homepage cards ki tareekh/post count |

## Hissa 3: data load aur dedupe (~line 7600-9500)

| Header | Kya |
|---|---|
| `LOAD JSON DATA` | `Complete_Jobs_Full_Data.json` padhna |
| `── SLUG NORMALIZATION`, `── UNIFIED FALLBACK` | slug saaf, sources ek format me |
| `── SEO HUB LINKS` | job page -> category/state/qualification links |
| `── PERMANENT PAGE SYSTEM` | disk par bane pages "seen": purane URL nahi tootte |
| `── One Job = One URL`, `── VERSION-AWARE DUPLICATE LOGIC`, `── CROSS-SOURCE DEDUP*` | duplicate jobs ek URL; SARK->FJA 301 |
| `── PERMANENT REDIRECT RULES` | `_redirects` me zaroori 301 |
| `── UPCOMING_JOBS + ADMISSIONS DETAIL PAGES`, `── District mapping` | extra page types |

## Hissa 4: pages likhna aur index (~line 9500-11000)

| Header | Kya |
|---|---|
| `── UNIFIED JOBS: SLUG DERIVE KARO` | har job ka slug, phir `/jobs/<slug>/index.html` likhna |
| `── DU loop` | DU (data-unified) sections ke pages |
| `UPDATE JSON INDEXES` | `jobs-index.json`, `sections-index.json`, `data/*.json` |
| `── OFFLINE_FORM / LATEST_JOBS NEW: FALLBACK` | sections-index me khaali section bharna (homepage par "Latest Jobs New" card nahi) |
| `── RECONCILE sections-index slugs` | index me sirf disk par bane pages |
| `── HOMEPAGE SR-SECTION CARDS` | `_HOMEPAGE_SECS`: homepage static cards (index.html grid) |
| `── SARKARI JOBS BY CATEGORY` | `/category/<slug>/` pages |
| `── "Fresh & New" homepage card` | homepage "Just Added" card |

## Hissa 5: safai guards (~line 11100-end)

| Header | Kya |
|---|---|
| `── One HTML = One URL: prune`, `── ORPHAN PAGE REMOVAL` | duplicate/orphan pages hatana (301 ke saath) |
| `── ONE-JOB-ONE-URL-ONE-HTML VERIFICATION` | jaanch |
| `── PERMANENT GUARD: heal every dead-end redirect` | 301 ka target 404 na ho |
| `── PERMANENT GUARD: auto-merge exact-fingerprint duplicate` | same content = ek page |

## Iske baad

`generate_all.py` ke baad CI ~20 fixer scripts chalata hai (clean_pages, seo_crawl, sitemaps...): order
`CODE_MAP.md` section 2. Bane HTML ki galti pehle in fixers me dhoondho, phir yahan.
