# topsarkarijobs.com

Static job site: Python generator, GitHub Actions, Vercel Hobby. Owner developer nahi: simple Hinglish.
Naksha: `AI_HANDOVER.md` -> `DOCUMENTATION/`; file map `CODE_MAP.md` (grep karo); chart `WORKFLOWS.md`.

## SMART WORKING MODE

- FULL PERMISSION: edit, commands, packages/plugins, repo clone, config/hooks bina puche. Sirf real block par ruko
  (login/OTP, paid key, owner-only step) aur exact batao kya karna hai.
- Sirf ye poochho: file/data delete (page noindex/prune bhi), secrets badalna, bada rewrite.
- "Nahi ho sakta" mat bolo: workaround/alternative dhundo. Error padho, root cause pakdo, fix karke dobara chalao.
- ISSUE MEMORY: bug par pehle `grep -ri "<error/keyword>" DOCUMENTATION/KNOWN_FIXES.md`. Mila to wahi fix.
  Nahi mila: root cause fix (symptom mat chhupao) + guard/test/validation, phir KNOWN_FIXES me entry jodo.
  Issue dobara aaya = purana fix adhura: entry update karo, jad se hal karo, upar se patch mat chipkao.
- REPEAT kaam (scraper, build, deploy): script ya Makefile target banao.
- TOKENS: L1 `AI_HANDOVER.md` -> L3 sirf relevant `DOCUMENTATION/MODULES/<x>.md` -> L4 source grep + line range.
  Chhote edits, poori file dobara mat likho. Lamba output `| head`/`| tail`/`grep`. Bulk reading subagent me.
  Lecture nahi, seedha kaam. Context lamba ho to bolo: "/compact karo ya nayi chat kholo".
- PLUGIN/REPO: popular + maintained (stars, recent commit, license), version pin, install scripts padhe bina
  mat chalao, secrets/.env bahar nahi. `DOCUMENTATION/DECISIONS.md` + `CHANGELOG.md` me ek line.
- SAFETY: bade change se pehle git checkpoint (tag/commit). Existing features mat todo. Secrets docs/code me nahi.
- PUSH: owner ne push ki ijazat di hai. validate pass ke baad: `git fetch`, `origin/main` merge, phir push.
- REPLY: chhota Hinglish: kya kiya, files, kya test kiya (sirf jo sach me chalaya). Aakhir: `Docs updated: <files>`.
- Owner ko yaad dilao: bade kaam ke liye nayi chat, prompt me sirf step, ek chat me ek cheez.

## DOCUMENTATION SYNC (MANDATORY)

Kaam ke baad (code badla ho to): 1) `DOCUMENTATION/MODULES/` module doc. 2) `python scripts/gen_function_index.py`,
phir `DOCUMENTATION/CODEBASE_INDEX.md`. 3) `DOCUMENTATION/CHANGELOG.md` + `DEVELOPMENT_HISTORY.md` me neeche jodo
(purani entries mat badlo). 4) `AI_HANDOVER.md`: Latest update, Pending, Known bugs. 5) `python scripts/validate_docs.py`
(0 errors). Docs ke bina task complete mat bolo.

## Token bachao

- `generate_all.py` (11k lines) poora mat padho: `grep -n "def "`. Function line: `DOCUMENTATION/FUNCTION_INDEX.md` grep.
- Generated HTML (`jobs/`, `education/`, `state/`, `district/`, `vle/`, `category/`, `qualification/`) aur badi JSON
  mat padho (`.claude/settings.json` deny list); ek field `python -c` se.
- Run: `python generate_all.py`. Check: `python scripts/validate.py`. Syntax: `python -m py_compile`, `node --check`.
- Sirf targeted fix. Bana HTML haath se mat badlo: generator/source script me fix. Flow badle to `CODE_MAP.md`.

## Pakke niyam

- `generate_all.py` aur `generate_website.py` import mat karo: poori site dobara ban jati hai.
- API key/token/password kisi file, command ya jawab me nahi. Sirf naam. Owner khud daalta hai.
- Purane URL mat todo; URL badle to 301. `data/slug-registry.json` mat chhedo.
- Nakli data/review/rating nahi. Salary/PIN/address sirf official source se. Verify na ho to "andaza".

## Critical files (do baar socho)

`generate_all.py` (saare pages/URL); `scraper/scraper_merge.py` + `Complete_Jobs_Full_Data.json` (data);
`data/slug-registry.json`, `data/job-first-seen.json` (URL/tareekh); `_redirects`, `_gone_urls.txt`, `middleware.js`,
`vercel.json` (purane URL); `.github/workflows/auto-update-jobs.yml` (roz pipeline); `vercel-ignore.js` (deploy);
`scripts/clean_pages.py`, `scripts/seo_pages.py` (layout/schema); `scripts/delete_old_pages.py` (pages mitata hai).

## Dhyaan

- `script.js`, `smart-search.js`, `seo-engine.js` badlo to `.min.js` bhi. `tools/tool-ui.*` badlo to `?v=` badhao.
- Bot din me kai commit `main` par karta hai. Push se pehle `origin/main` merge.
- Social profile URL (schema `sameAs`): sirf `data/social-profiles.json`, phir `python scripts/sync_social_profiles.py`.
