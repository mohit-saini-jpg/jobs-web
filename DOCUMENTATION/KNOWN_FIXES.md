# KNOWN_FIXES (bug -> pakka fix)

Bug par pehle: `grep -ri "<error/keyword>" DOCUMENTATION/KNOWN_FIXES.md`. Naya fix neeche jodo, max 5 lines.
Issue dobara aaye to entry update karo (purana fix adhura tha). Sirf pakki baat; andaza nahi.
Source: `CHANGELOG.md`, `DECISIONS.md`, `KNOWN_ISSUES.md`, git log, purane AI session notes.

Template:
```
### <title> [YYYY-MM-DD]
- Symptom: <error text / kya dikha>
- Root cause: <asli wajah>
- Fix: <file:symbol>
- Verify: <command/check> | Prevent: <guard/test/niyam>
```

### Icons galat (hamburger/search ki jagah ulte icon) [2026-07-05]
- Symptom: har page par header icons galat glyph, mobile par sabse zyada.
- Root cause: `fonts/fa/all.min.css` ki jagah 36 KB "subset" build, class->codepoint mapping ulti.
- Fix: `fonts/fa/all.min.css` full ~102 KB build (`.bak` se) + pages par `?v=` bump + `sw.js` `SW_VERSION` bump.
- Verify: `fa-bars` = `\f0c9`, `fa-magnifying-glass` = `\f002` | Prevent: FA CSS kabhi subset/minify mat karo.

### Mobile par text bahut chota [2026-07-25]
- Symptom: phone par poora page zoom-out, text ~61% size.
- Root cause: `TSJ-WIDE-VIEWPORT` script (generator `VP_SNIPPET` + static pages) viewport 640-820px force karta tha.
- Fix: script site-wide hataya; sirf normal `<meta name="viewport" content="width=device-width,...">`.
- Verify: mobile emulation me `scrollWidth` = viewport | Prevent: JS viewport hack wapas mat lao; overflow wale ek element ko fix karo.

### Downstream workflow kabhi nahi chala (workflow_run) [2026-07-11]
- Symptom: `ai-patch-html.yml`, `check-broken-links.yml` upstream ke baad fire nahi hue.
- Root cause: is repo me `workflow_run` trigger reliable nahi (YAML sahi tha).
- Fix: har `workflow_run` workflow me `schedule: cron` bhi; scraper cron `'7 0 * * *'` (top-of-hour queue se bachne ko).
- Verify: commit history me downstream ke commits dekho | Prevent: naya chain = cron fallback + off-the-hour minute.

### Rebase/checkout atka: merged_sarkari_data.json modified [2026-09-05]
- Symptom: `merged_sarkari_data.json` hamesha modified dikhe, checkout/rebase ruke.
- Root cause: committed blob me CRLF, `*.json eol=lf` + autocrlf ke saath takrav.
- Fix: local `printf 'merged_sarkari_data.json -text\n' >> .git/info/attributes`, `git checkout --` file, rebase, attributes hatao.
- Verify: `git status` clean | Prevent: source aur bulk-content commits alag; rebase ke baad bulk script dobara chalao.

### AI ne galat yogyata/tathya likhe [2026-12-08]
- Symptom: job pages par bina source ke galat eligibility/facts.
- Root cause: `ai_html_enricher.py` bina official PDF ke likhta tha.
- Fix: `ai_html_enricher.py` band; tathya sirf `scripts/extract_facts.py` (official PDF) se.
- Verify: naye pages par facts PDF se match | Prevent: nakli data niyam (`CLAUDE.md`), `drop_made_up_salary()`.

### Vercel Hobby storage limit [2026-12-13]
- Symptom: Vercel 10 GB storage limit ke paas.
- Root cause: purane deployments jama ho rahe the.
- Fix: `scripts/vercel_cleanup.py` + `.github/workflows/vercel-cleanup.yml` (sirf naye 3 deploy).
- Verify: `vercel ls` | Prevent: cleanup workflow chalu rakho.

### Purane URL 301/410 nahi ho rahe [purana]
- Symptom: `_redirects` ke rules Vercel par kaam nahi karte.
- Root cause: Vercel `_redirects` nahi padhta.
- Fix: `middleware.js` (Edge) 301/410 karta hai; `_gone_urls.txt` 410 list.
- Verify: `curl -sI <purana-url>` | Prevent: redirect `middleware.js`/`vercel.json` me hi daalo.

### Sarkari site scrape GitHub par fail [purana]
- Symptom: GitHub Actions se sarkari sites block/timeout.
- Root cause: wo sites GitHub IP block karti hain.
- Fix: `scraper_sarkari.py` owner ke PC par; upload -> `merge-sr`.
- Verify: `Merge SR upload` commit aata hai | Prevent: SR scraper GitHub par shift mat karo.

### Source site links/naam live page par (doc.sarkariresults.org.in, b-cdn, sarkarinetwork) [2026-12-15]
- Symptom: ~400 job pages par source ke PDF mirror / CDN / page links; scrape ka pata chalta tha.
- Root cause: `is_blocked()` aur `strip_source_promo` sirf 4 exact domain dekhte the; mirrors/CDN chhoot jaate; validate nofollow ko chhod deta tha.
- Fix: host-pattern `generate_all.py:_BLOCKED_HOST_RE`, `scripts/strip_source_promo.py:SOURCE_HOST_RE` (row/button hatao, baaki link unwrap), `RESIDUE_RE`.
- Verify: `python scripts/validate.py` (source trace check) | Prevent: naya source jodo to dono regex me brand naam jodo.

### SR scraper data chhod raha tha (category-wise vacancy, physical, subject tables, eligibility) [2026-12-15]
- Symptom: sarkariresult page ke tables/list ka ~40-50% data JSON me nahi.
- Root cause: heuristics tables ko "already structured" maan ke skip karte the; chhote numbers substring se "present" lagte the.
- Fix: PC `scraper_sarkari.py:sr_coverage_complete` (last step; missing tables -> dataTables, items -> textSections, `meta.coverage`).
- Verify: offline harness (samples) numeric miss 0 | Prevent: `[COVERAGE] <85%` log line dekho.

### FJA jobs chupchap drop (~14% har run, naya "at a Glance" template) [2026-12-15]
- Symptom: FJA listing ki ~20% jobs data me nahi; log me 2290 scrape, ~1960 valid, koi error nahi.
- Root cause: naye FJA pages me facts sirf "<Org> at a Glance" table me; `_is_empty_job()` ko <2 fields mile -> junk maana.
- Fix: `scraper/scraper_unified_fja.py:_promote_glance` (glance -> basic_details/dates/age/pay) + naya `_is_empty_job` (title + body = job) + `[skip-empty]` log.
- Verify: run log me `[skip-empty]` ginti kam; `valid` ~= scraped | Prevent: har drop ab log hota hai.

### FJA detail content chhoot-ta tha (intro, h3, "Advertisement No." lines) [2026-12-15]
- Symptom: education/state article ka 2nd intro paragraph, h3 sub-heading, "Advertisement No. ..." / "Centrally Sponsored" wali lines data me nahi.
- Root cause: parser sirf h2 sections ka 1st intro leta tha; `is_ad_text()` har "advertisement"/"sponsored" shabd ko ad maan ke hataata tha.
- Fix: `scraper/scraper_district.py:_fja_coverage_complete` (bacha text apne h2 section me) + `scraper/fja_parse_helpers.py:_AD_TEXT_RE` (sirf akela "Advertisement"/"Sponsored" label).
- Verify: 98 FJA state+education sample pages par missing text 0 | Prevent: completer har run me chalta hai.

### Source promo rows live par ("Join WhatsApp / Join Telegram / Download App") [2026-12-15]
- Symptom: ~24k job pages par Important Links me source site ki promo rows (link hata tha, text bacha tha).
- Fix: `scripts/strip_source_promo.py` PROMO_LABEL_RE / PROMO_HTML_RE / PROMO_RUN_RE: data (`clean_data`) + HTML (`clean_html`) dono se hatao; `source_traces` ab inhe bhi report karta hai (validate.py guard).
- Verify: pipeline ka `clean_pages.py` push ke baad poori site saaf karta hai.

### SR age/dates adhoore ("37 Male", "42 Female" gayab; Dummy Admit Card date admit card me) [2026-12-15]
- Root cause: number cleaning + date-label map collision ("dummy admit card" -> admitCardDate).
- Fix: `scraper_sarkari.py:sr_lossless_kv` (Dates/Age/Fee ki har line output me) + `sr_map_date_label` me dummyAdmitCardDate.
- Verify: `python scripts/scraper_coverage_check.py sr` me age/date lines miss nahi.

### FJA alag jobs same title-slug par merge ho jaati thi [2026-12-15]
- Symptom: Dr. YSRHU Plant Pathology vs Entomology, NPC Bengaluru vs Gujarat jaisi alag vacancies site par ek hi job.
- Root cause: `merge_url_maps` URL ka title-slug same dekh ke scrape se pehle hi merge karta tha (14 me se 12 pairs alag jobs thi).
- Fix: `scraper/scraper_unified_fja.py`: har URL scrape; `title_dedup_merge` + `_facts_conflict` (advt no/post/city alag = alag job)
  + `_disambiguate_title` (nayi job ke title me jagah/post, taaki page overwrite na ho; purani job ka URL same).
- Verify: 28 pair pages -> 26 jobs (sirf date-update + identical page merge).

### Badge me source code "SR Result / SR Latest Jobs" [2026-12-15]
- Fix: `generate_all.py:build_detail_page` cat_badge se SR_/SN_/SHINE_/FJA_ prefix hatao; guard `strip_source_promo.SRC_CODE_RE` (source_traces).

### Title me "(Course Name Posts)" / "(UPESSC Posts)" [2026-12-15]
- Symptom: result/admission/education pages ke `<title>`, meta description, share text me org/course/state + "Posts".
- Root cause: `build_detail_page` me khaali vacancies ko fact box ke liye org/course se badla jata tha; wahi variable title me gaya.
- Fix: post count `_dp_posts` (swap se pehle) se title/meta/share. Guard: `scripts/render_detail_samples.py` old vs new title compare.

### Internal link 301 se ghoomta hai / menu link 404 [2026-12-16]
- Symptom: header/homepage ke state links `/state/x/` (301 -> `/state-jobs/x/`), 5 state 404; "Results" menu admissions par.
- Root cause: `header.html`/`index.html` me purane URL; redirect baad me bane, links nahi badle.
- Fix: links seedhe final URL par. Guard: `scripts/validate.py` `[nav-redirect-links]` (shared files ke 301 links gin-ta hai).

### Redirect chain A -> B -> C [2026-12-16]
- Root cause: `_redirects` me naya rule purane target ko phir redirect karta tha; `vercel.json` ke kuch target bhi `_redirects` me redirect.
- Fix: `build_redirect_map.py` har target ko final tak le jata hai (vercel.json exact rules bhi). vercel.json me 4 destination seedhe.

### Badge "SR Answer Key" / source profile "Direct Link" purane pages par [2026-12-16]
- Root cause: generator fix (2026-12-15) sirf naye pages par; purane pages `skip_if_exists` se dobara nahi bante. "Direct Link" `profile.google.com/@freejobalertupdates` host-based block se bach jata tha.
- Fix: `strip_source_promo.clean_html()` me `SRC_BADGE_RE` + `SOURCE_HOST` me source brand profile path; `generate_all.py` `_BLOCKED_PROFILE_RE` in `is_blocked()`. Guard: `validate.py` source trace.

### FAQPage khaali answer [2026-12-16]
- Fix: `scripts/seo_pages.py:fix_schema` khaali `acceptedAnswer.text` wala question hatata hai.

### SEO system: galtiyan wapas na aayein [2026-12-16]
- Root cause: SEO jaanch sirf haath se (audit) hoti thi; har run naye 301 links, adhoore/lambe title, expired index pages,
  orphan pages, homepage 301 (soft-404) chupchap wapas aa sakte the. Sitemap 90 din se purani active jobs chhod deta tha.
- Fix: `scripts/seo_crawl.py --fix --report` roz CI me (clean_pages ke baad): auto-fix (`seo_pages` fix_links/fix_title/
  fix_description/one_h1 + dup title h1 se), baaki `docs/SEO_REPORT.md`. Sitemap final HTML par dobara; expired noindex (0 din);
  `/all-jobs/` thin pages bhi link; job page par category/state/qualification hub links; IndexNow sirf badle URL.
- Guard: `validate.py [seo-system]` (crawl critical, `/jobs/`->`/` 301, redirect conflict) + workflow ka aakhri step
  `validate.py --fail` (run laal). Homepage 301 dobara dikhe: `python scripts/home_redirects_to_gone.py`.

### Windows par generate_all.py aakhri summary par UnicodeEncodeError [2026-12-16]
- Root cause: stdout pipe/file cp1252; box/emoji print. Fix: `generate_all.py` top par `sys.stdout.reconfigure(encoding='utf-8', errors='replace')`.
- Local poora CI jaisa check: `python scripts/local_pipeline.py` (sirf generate_all chalane par post-steps chhootte hain, galat errors dikhte hain).

### `/jobs/x/ -> /` 301 (soft-404) har run wapas aata tha [2026-12-16]
- Root cause: `generate_all.py` `[redirect-guard]` mare target wale rule ko `/` par mod deta tha; `_PERMANENT_REDIRECTS`
  wahi rule (mare `-f` target ke saath) har run top par dobara jodta tha -> har run ek naya `/` rule.
- Fix: redirect-guard ab rule hatata hai aur source `_gone_urls.txt` (410) me; permanent block target page na ho to rule nahi jodta.
  Purane rules: `scripts/home_redirects_to_gone.py`. Guard: `validate.py [seo-system]` (`/jobs/` -> `/` = error).


## GSC 404: page URL ke peeche icon-font kachra (`/section/upsc-jobs/%EE%85%8D...Jun`) (2026-12-16)
- Root cause: kisi purane page/scraper ne icon-font ke private-use chars (U+E000-F8FF) + text URL me jod diye; Google ne crawl kiye -> 404.
- Fix: `middleware.js` rule `00)`: path me `/%EE%..` ke baad ka hissa hata kar parent page par 301 (`api/old-url.js` bhi yahi middleware chalata hai).
- GSC 404 list (1,000 examples) check: 368 ab live, 155 pehle se 301, 406 pehle se 410; naye 3 -> 301, 8 -> 410.

## Duplicate titles 721 + "Google chose different canonical" (2026-12-16)
- Root cause: ek hi job ke do page (alag slug, `-quick-overview`, `/jobs/` + `/education/`). `dedupe_canonical.py` Location bhi key me rakhta tha ("Delhi" vs "New Delhi" -> alag), chhoti h1 (<20) skip, `education/` scan nahi.
- Fix: key = h1 + Last Date + Vacancies; Location sirf tab alag jab dono bhare aur ek doosre me na aayen; chhoti h1 ke saath `<title>` bhi key me; `education/*/*/` bhi. Local: 721 -> 324.
- Same h1 + alag job: `seo_crawl.py fix_dup_titles` title ke aakhir me `| Last Date <date>` (sirf jab sabki last date pata aur alag ho).

## SEO gate fail: `_redirects` source with 2+ targets (2026-12-16)
- Root cause: `.github/workflows/check_broken_links.py` poora rule text match karta tha; prefix-match ka target run-run badla to usi source ka doosra rule juda.
- Fix: source pe pehle se rule ho to naya nahi jodta. Orphan 1 (page job index ke baad badla): `seo_crawl.py --fix` orphan mile to `build_job_index.py` dobara chalata hai.

## Duplicate pages: canonical se 301 merge (owner faisla 2026-12-17)
- Owner: duplicate page alag na rahe, original me merge ho. `scripts/dedupe_canonical.py` ab har copy ke liye `_redirects` me `copy -> original 301` jodta hai (pehli baar ~2,310), phir `build_redirect_map.py` + `build_gone_map.py` khud chalata hai (CI me ye step map ke baad aata hai).
- Chain nahi: jo page pehle se redirect ka source hai woh original nahi banta; jo pehle se target hai wahi original rehta hai.
- File repo me rehti hai; `clean_pages.hide_redirected_pages()` use deploy se bahar rakhta hai; links `clean_pages`/`seo_crawl --fix` original par modte hain.
- Speed: location split ab har key ke andar (pehle O(n^2), >10 min) -> ~4 min local.

## SEO gate: 34 link_301 /all-jobs/ me (2026-12-17)
- Root cause: duplicate merge (301) ke baad bhi `build_job_index.py` copy pages list karta tha.
- Fix: `build_job_index.py` `seo_pages.moved()` wale URL list nahi karta.

## SEO_REPORT warnings: title_cut / title_long / dup_title / thin_job (2026-12-17)
- title_long: crawler `&amp;` ko 5 akshar ginta tha -> `seo_crawl` title `html.unescape` karke naapta hai.
- title_cut: `fit_title` latakta ant sirf lambe title par hatata tha; `fix_title` sirf `detail-h1` pages par h1 leta tha -> `_trim_dangling` hamesha; U+FFFD/latakte ant par h1 se title.
- dup_title: h1 alag par farq aakhri shabdon me, 70 par kat jata -> `seo_crawl.tail_titles()`.
- thin_job: `seo_crawl.fix_thin()` noindex,follow marker ke saath (content badhe to hat jata hai).
- jp_no_validthrough: data me pakki last date nahi (375 FJA jobs me se listing tables se sirf 3 match) -> validThrough nahi banate.

## Supabase mail link localhost:3000 par jaata hai (ERR_CONNECTION_REFUSED) (2026-12-18)
- Jad: Supabase Auth -> URL Configuration me Site URL default `http://localhost:3000` tha; site par reset page bhi nahi tha.
- Fix: Site URL `https://www.topsarkarijobs.com`, Redirect URLs `https://www.topsarkarijobs.com/**`; page `/vle/reset-password/` (`vle/vle-reset.js`).
- Guard: reset/confirm ke liye code me hamesha `redirectTo: location.origin + '/vle/...'`; naya path ho to allow-list me hona chahiye.

## CI "Auto Update Jobs" 60 min par cancel (2026-12-19)
- Symptom: runs 50432208595 / 50440495905 "operation was canceled" step "Clean pages and apply reading layout" par; job timeout 60 min. Pichli success 54 min thi (limit ke bahut paas).
- Jad: 3 steps har baar saari ~21.7k pages ek CPU core par scan karte the: `inject_dynamic_headings.py` 17->24 min, `seo_guardian.py --changed-only` 14->16 min (generator sab pages likhta hai to "changed" = sab), `clean_pages.py` 12->15+ min. /education/category/ pages se site badi hui, 3 min aur badhe, limit paar.
- Fix: teeno ab `multiprocessing` fork Pool (saare CPU core) use karte hain; har page alag hai. Env `CLEAN_WORKERS` / `HEADINGS_WORKERS` / `GUARDIAN_WORKERS=1` se purana single-core. Windows (no fork) par apne aap single-core.
- Guard: naya step jo saari pages par chale to Pool use karo; step ka time CI log (`gh run view --job <id> --log`, `##[group]Run` timestamps) me dekho. 45 min se upar jaye to naya optimisation.

## Admission list adhoori, New Edu Updates box gayab (2026-12-20)
- Symptom: `/section/admissions/` me source se bahut kam admission; page ke upar wala box site par nahi.
- Jad: `scraper_education.py` har state table se sirf `TOP_N_ROWS=50` leta tha; box `table.nutbl` container `lsntsdiv` ke bahar hai.
- Fix: 50 ke baad haal ki (180 din) admission rows bhi; box alag section `new-edu-updates`.
- Guard: `scripts/test_education_box.py`; scraper log me `New Edu Updates box: N items` (0 = source markup badla).

## OG images step CI me fail: "Playwright does not support chromium on ubuntu26.04-x64" (2026-12-20)
Root cause: `ubuntu-latest` Playwright 1.58 se naya. Fix: `PLAYWRIGHT_HOST_PLATFORM_OVERRIDE=ubuntu24.04-x64`, install fail ho to `og_images.py` system Chrome use karta hai. Step `continue-on-error` hai, isliye hara dikh kar bhi fail ho sakta hai: log dekho.

### Inner pages ka header/footer home se alag (2026-12-21)
- Symptom: "SARKARI" orange nahi, alag subtitle, lamba/do-column footer, desktop par hamburger, footer edit ke baad bhi purana.
- Root cause: home ka markup `index.html` me alag copy, baaki pages `header.html`/`footer.html`; tool/policy pages ke apne footer; `styles.css` `.icon-btn`/`.site-header` override; footer fetch `force-cache`.
- Fix: ek source + `scripts/sync_header_footer.py`; guard `scripts/test_header_footer.py`.
- TSJ AI "10th pass" par sirf 1 job + bana hua pay/age: qualification tag sirf `sections-index.json` se aata tha, prompt general knowledge allow karta tha. Fix: builder me text se fallback tag, list sawal `tsj-query.js` se, prompt sirf site data. Guard: `node scripts/test_tsj_ai.js`.

### Home page par expire/purani links, JS-only lists, bhaari page [2026-12-22]
- Root cause: home cards `sections-index.json` (har section max 10, scrape wali dates) se bante the, last date check nahi tha;
  inline JS (TSJ9) 24 cards dobara render karta tha; Last Date Reminder scrape ka data tha; lambi qualification/department/
  scheme lists home ko bhaari + duplicate links se bharti thi (Google ko expire jobs ke links dikhte the).
- Fix: `home_active.py` har `jobs/<slug>/index.html` ki apni last date (`seo_pages.closing_date`) se active jobs nikalta hai;
  `generate_all.py:_build_home_active()` cards banata hai (Latest 20, Result 5, Admit 10, Answer Key 10, Admission 10,
  Upcoming 10, Offline 20, Kal Last Date 10, Fresh&New max 10, ek href ek baar) + hub cards (tools-box style). Inline JS hata di.
  `/section/last-date-reminder/` ab apne data se, last date ke hisaab se grouped + date filter.
- Guard: `scripts/test_home_active.py` (active-only, no duplicate href in main).

### GSC "Not found (404)" 842 / purane /jobs/ slug 404 (2026-12-22)
- Symptom: GSC 404 842; live `curl -sI` 404 un slug par jo `data/job-first-seen.json`/`posted_jobs.txt` me hain par `jobs/<slug>/` nahi.
- Root cause: slug badla / page hata (title se bana slug kata, "-latest-jobs" suffix), na 301 bana na 410. Sitemap/internal link saaf the (live 7,427/7,445 = 200).
- Fix: `scripts/fix_orphan_urls.py` roz: pakka match (kata slug / 0.85+ naam, same kism, same ginti) -> `_redirects` 301, baaki `_gone_urls.txt` 410 (apne marker blocks). 1,036 -> 63 + 973.
- Guard: `scripts/check_sitemap_urls.py` (validate `[sitemap-urls]`); CI step pehle `build_redirect_map.py`.

### SR aur FJA par ek hi bharti do page (alag title) [2026-12-22]
- Symptom: "MDL Mazagon Dock Apprentice" (SR) aur "Mazagon Dock Apprentice" (FJA) dono pages; GSC discovered/crawled-not-indexed.
- Root cause: cross-source guard sirf HTML ke baad `dedupe_canonical.py` (exact heading) aur title-fuzzy `_find_fja_canonical`; data stage par koi key nahi.
- Fix: `scraper/recruitment_key.py` + `scraper/job_ledger.py` (role primary/secondary), `generate_all.py::_apply_source_dedupe`, `data/org-aliases.json`.
- Verify: `python scripts/source_dedupe_report.py`, `python scripts/test_source_dedupe.py` | Prevent: naya org short naam `data/org-aliases.json` me; ledger test.

### Khuli bharti par "Closed" / galat last date [2026-12-23]
- Symptom: Chandur Railway Kotwal page par "16-12-2026 Closed", jabki form 31-12-2026 tak khula tha. Aise 18 jobs mile (17 "Closed", 1 par tenure ki tareekh).
- Root cause: `extended_date_field()` har "revised / corrigendum / extendable" label ko `extended_last_date` bana deta tha ("Revised advertisement published"), aur generator use asli last date se pehle maanta hai.
- Fix: `scraper/date_labels.py::is_deadline_label` (scraper me) + `drop_false_extension` (generate_all.py data load par, purane data ke liye).
- Verify: `python scripts/test_date_labels.py` | Prevent: naya label galat pakde to us test ki YES/NO list me jodo.
