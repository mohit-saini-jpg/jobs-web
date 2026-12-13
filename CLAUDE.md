# topsarkarijobs.com

Static job site. Python generator, GitHub Actions, Vercel Hobby. Owner developer nahi hai:
simple Hinglish me jawab do.

File kahan hai: `CODE_MAP.md` me grep karo (poora mat padho). Workflow chart: `WORKFLOWS.md`.

## Token bachao

- Poori file ke bajaye pehle Grep karo, phir sirf zaroori line range padho.
- `generate_all.py` (11k lines) kabhi poora mat padho: `grep -n "def "` se function dhoondo.
- Generated HTML (`jobs/`, `education/`, `state/`, `district/`, `vle/`, `category/`, `qualification/`) aur badi data files (`*.json` index, `Complete_Jobs_Full_Data.json`, `jobs/data/`) mat padho. Zaroorat ho to grep ya `python -c` se ek field nikalo.
- Run: `python generate_all.py` (poori site). Check: `python scripts/validate.py`. Syntax: `python -m py_compile <file>`, `node --check <file>`.

## Kaam karne ka tareeka

- Bar bar permission mat lo. Root cause aur plan short me batao, bina ruke kaam poora karo.
- Sirf inse pehle poochho: file/data delete (page noindex ya prune bhi), git push ya deploy,
  secrets badalna, bada rewrite.
- Sirf targeted fix.
- Bana hua HTML haath se fix mat karo. Generator ya source script me fix karo.
- Fix ke baad: test chalao, sample pages dekho, `python scripts/validate.py` chalao.
- File structure ya flow badle to `CODE_MAP.md` update karo.
- Aakhir me batao: kya badla, kaunsi files, test ka result.

## Pakke niyam

- `generate_all.py` aur `generate_website.py` ko import mat karo: poori site dobara ban jati hai.
- API key, token, password kisi file, command ya jawab me mat likho. Owner khud daalta hai.
- Purane URL mat todo. URL badle to 301.
- Nakli data, review, rating nahi. Salary/PIN/address sirf official source se. Keyword stuffing
  aur doorway page nahi. Jo verify na ho use "andaza" likho.
- Push sirf owner ke "push karo" kehne par.

## Critical files (badalne se pehle do baar socho)

| File | Kyun |
|---|---|
| `generate_all.py` | saare pages aur URL |
| `scraper/scraper_merge.py`, `Complete_Jobs_Full_Data.json` | poora data |
| `data/slug-registry.json`, `data/job-first-seen.json` | URL aur tareekh stable rakhte hain |
| `_redirects`, `_gone_urls.txt`, `middleware.js`, `vercel.json` | purane URL |
| `.github/workflows/auto-update-jobs.yml` | roz ki pipeline |
| `vercel-ignore.js` | kaunsa commit deploy hota hai |
| `scripts/clean_pages.py`, `scripts/seo_pages.py` | har page ka layout aur schema |
| `scripts/delete_old_pages.py` | pages mitata hai |

## Dhyaan

- `script.js`, `smart-search.js`, `seo-engine.js` badlo to `.min.js` bhi banana padega.
- `tools/tool-ui.css` ya `.js` badlo to tool pages par `?v=` badhao.
- Bot din me kai commit `main` par karta hai. Push se pehle `origin/main` merge karo.
