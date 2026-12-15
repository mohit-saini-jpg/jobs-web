# topsarkarijobs.com

Static job site: Python generator, GitHub Actions, Vercel Hobby. Owner developer nahi: simple Hinglish.
Naksha: `AI_HANDOVER.md` -> `DOCUMENTATION/`; file map `CODE_MAP.md` (grep karo); chart `WORKFLOWS.md`.

## DOCUMENTATION SYNC (MANDATORY)

Kaam se pehle `AI_HANDOVER.md` padho. Reading levels: L1 `AI_HANDOVER.md` -> L2
`MASTER_PROJECT_DOCUMENTATION.md` ka ek section -> L3 `DOCUMENTATION/MODULES/<x>.md` -> L4 sirf zaroori source.
Kaam ke baad (code badla ho to):
1. `DOCUMENTATION/MODULES/` ka module doc update karo.
2. `python scripts/gen_function_index.py`, phir `DOCUMENTATION/CODEBASE_INDEX.md` update.
3. `DOCUMENTATION/CHANGELOG.md` aur `DOCUMENTATION/DEVELOPMENT_HISTORY.md` me neeche jodo (purani entries kabhi mat badlo).
4. `AI_HANDOVER.md` ke "Latest update", "Pending", "Known bugs" update.
5. `python scripts/validate_docs.py` (0 errors chahiye).
Docs updated hue bina task complete mat bolo. Last reply me `Docs updated: <files>` line zaroor likho.

## Token bachao

- Pehle Grep, phir sirf zaroori line range. `generate_all.py` (11k lines) poora mat padho: `grep -n "def "`.
- Function ki line: `DOCUMENTATION/FUNCTION_INDEX.md` me grep (poora mat padho).
- Generated HTML (`jobs/`, `education/`, `state/`, `district/`, `vle/`, `category/`, `qualification/`) aur badi data
  (`*.json` index, `Complete_Jobs_Full_Data.json`, `jobs/data/`) mat padho; ek field `python -c` se.
- Run: `python generate_all.py`. Check: `python scripts/validate.py`. Syntax: `python -m py_compile`, `node --check`.

## Kaam karne ka tareeka

- Bar bar permission mat lo. Root cause aur plan short me batao, bina ruke kaam poora karo.
- Sirf inse pehle poochho: file/data delete (page noindex ya prune bhi), git push ya deploy, secrets badalna, bada rewrite.
- Sirf targeted fix. Bana hua HTML haath se fix mat karo: generator ya source script me fix karo.
- Fix ke baad: test, sample pages, `python scripts/validate.py`. Structure/flow badle to `CODE_MAP.md` + module doc.
- Aakhir me batao: kya badla, kaunsi files, test ka result.

## Pakke niyam

- `generate_all.py` aur `generate_website.py` ko import mat karo: poori site dobara ban jati hai.
- API key, token, password kisi file, command ya jawab me mat likho. Sirf naam. Owner khud daalta hai.
- Purane URL mat todo. URL badle to 301.
- Nakli data, review, rating nahi. Salary/PIN/address sirf official source se. Keyword stuffing aur
  doorway page nahi. Jo verify na ho use "andaza" likho.
- Push sirf owner ke "push karo" kehne par.

## Critical files (badalne se pehle do baar socho)

| File | Kyun |
|---|---|
| `generate_all.py` | saare pages aur URL |
| `scraper/scraper_merge.py`, `Complete_Jobs_Full_Data.json` | poora data |
| `data/slug-registry.json`, `data/job-first-seen.json` | URL aur tareekh stable |
| `_redirects`, `_gone_urls.txt`, `middleware.js`, `vercel.json` | purane URL |
| `.github/workflows/auto-update-jobs.yml` | roz ki pipeline |
| `vercel-ignore.js` | kaunsa commit deploy hota hai |
| `scripts/clean_pages.py`, `scripts/seo_pages.py` | har page ka layout aur schema |
| `scripts/delete_old_pages.py` | pages mitata hai |

## Dhyaan

- `script.js`, `smart-search.js`, `seo-engine.js` badlo to `.min.js` bhi banana padega.
- `tools/tool-ui.css` ya `.js` badlo to tool pages par `?v=` badhao.
- Bot din me kai commit `main` par karta hai. Push se pehle `origin/main` merge karo.
