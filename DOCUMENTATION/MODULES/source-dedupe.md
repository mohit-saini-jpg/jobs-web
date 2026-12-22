# Module: source-dedupe (recruitment key + job ledger)

Files: `offline_filter.py`, `scripts/test_offline_filter.py`, `scraper/recruitment_key.py`, `scraper/job_ledger.py`, `scraper/job_ledger_run.py`, `data/org-aliases.json`,
`data/job-ledger.json` (ledger), `data/changed-jobs.json` (is run ke new/changed), `data/source-dup-map.json` + `data/changed-urls.json`
(generator likhta hai), `scripts/source_dedupe_report.py` (dry-run), `scripts/test_source_dedupe.py` (test).
Line numbers: `DOCUMENTATION/FUNCTION_INDEX.md` grep.

## Kyun
SR (sarkariresult) aur FJA (freejobalert) ek hi bharti alag title se dete hain ("MDL Mazagon Dock Apprentice" vs "Mazagon Dock Apprentice") =
2 page. Pehle sirf HTML ke baad `dedupe_canonical.py` (exact heading) pakadta tha. Ab DATA stage par (HTML se pehle) key se roka jata hai.

## Key (scraper/recruitment_key.py)
- `facts(rec)`: org (alias table `data/org-aliases.json`: MDL = Mazagon Dock, BOB = Bank of Baroda ...), advt no (FJA `notification_number`; SR title/text me
  "Advt No ..."), last date (ISO), vacancy count, post tokens.
- Key = org + advt + last date (`adv|...`). Fallback = org + post + vacancy + last date (`fb|...`). `same_recruitment(a,b)`: last date barabar zaroori; org match
  (alias / subset / acronym / title me); phir advt barabar, ya vacancy barabar (>=5), ya vacancy kam (1-4) ho to post naam bhi, ya vacancy ek taraf nahi to post naam Jaccard >= 0.6.
- Naya short naam: `data/org-aliases.json` me jodo. `python scripts/source_dedupe_report.py` pairs dikhata hai.

## Ledger (scraper/job_ledger.py `process`)
`scraper_merge.merge_into_json` (aur workflows me `scraper/job_ledger_run.py`) ke baad chalta hai; har record par `rec["_ledger"]` (underscore: page card nahi banta, page hash me nahi).
- Entry: key, urls (source article URL = pakki pehchan: title/date/vacancy badle to bhi wahi entry), src {sr/fja: first_seen, last_seen}, h (field hash per source), sf (chhote facts), last, status, changed_on/change_note.
- Pehli run = baseline (sab "same", koi naya/badla nahi). Naya sirf wahi jo ledger me nahi tha aur ACTIVE hai.
- Hash sirf dates, posts/vacancy, fee, age, official links par (raw HTML par nahi). Change check sirf ACTIVE job par (last date aaj/aage, ya bina date ho to 30 din).
- Role: `primary` (SR, FJA bhi hai) | `secondary` (FJA, SR hai: page nahi) | `solo` | `list_only` (FJA-only: last date + eligibility + apply link teeno nahi) | `nodate` (hub/bina date: purana behaviour).
- SR primary par FJA ki qualification (`eligibility`) aur advt no (`advtNo`) jud jata hai agar SR par nahi tha.
- Full JSON: SR job last date + 30 din ke baad hat'ti hai (`EXPIRE_GRACE_DAYS`); ledger me status expired + chhota history 400 din.

## Generator (generate_all.py, `_apply_source_dedupe()`)
- `secondary` FJA: page nahi. Original URL = purana page (`data/job-first-seen.json`), warna SR slug. SR content usi URL par aata hai (`_canonical_slug`), doosra page (disk par ho to)
  `data/source-dup-map.json` me -> `scripts/dedupe_canonical.py apply_source_map()` canonical lagata hai (301 nahi: GSC traffic dekh kar haath se).
- `list_only` FJA: naya page nahi (purana page chalta rehta hai); lists me `_listing_url` = official apply/website link.
- Badla job: page par "Updated <date> - <kya badla>" (editorial byline) + JSON-LD `dateModified` (`_UPDATE_NOTES`). `data/changed-urls.json`: sirf badle URL (IndexNow/Google script ke liye).
- `_find_fja_canonical` (purana title-fuzzy check) ab bhi chalta hai, par `primary` par nahi. `dedupe_canonical.py` heading-based aakhri safety net.

## Dhyaan
- `scraper_sarkari.py` PC par chalta hai. Shine (sarkariresultshine) band: purane Shine items bina fetch carry forward. SR Offline box `gb-container-e623eef5` ab normal `SR_Latest_Jobs` item hai.

## Offline Form = filter (`offline_filter.py`)
Dedicated list nahi. `offline_filter.classify(job)` -> offline/online/unknown (apply mode field, title "apply offline"/"offline form", how-to text; walk-in akela nahi). `generate_all.py::_offline_pool()`: SR + FJA + `data/offline-form.json`, sirf ACTIVE (last date aaj/aage), disk par page, ek recruitment ek baar (slug/title/ledger key). Home card (20), `/section/offline-form/`, `sections_index['OFFLINE_FORM']` teeno isi pool se. Test: `python scripts/test_offline_filter.py [--data]`.
- Ledger/changed files `git add` hote hain: `merge-sr.yml`, `scraper-fja-education.yml` (reset --hard ke baad `scraper/job_ledger_run.py`).
