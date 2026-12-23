# AI_HANDOVER: topsarkarijobs.com

Naye AI ke liye pehli file (Level 1). 5 minute me poora context. Zyada chahiye to
`MASTER_PROJECT_DOCUMENTATION.md` (L2) -> `DOCUMENTATION/MODULES/<x>.md` (L3) -> source (L4).
Niyam: `CLAUDE.md`. Docs niyam: `PROJECT_DOCUMENTATION_RULES.md`.

## 1. Project ek line me

Sarkari naukri ki static website (topsarkarijobs.com). Python scripts job sites se data laati hain,
HTML pages banati hain, GitHub Actions roz chalata hai, Vercel (Hobby) serve karta hai.
Owner developer nahi hai: jawab simple Hinglish me, short, pehle answer.

## 2. Flow (yaad rakho)

```
Scrape (GitHub: scraper/scraper_unified_fja.py, scraper/scraper_education.py)
  + PC upload (scraper_sarkari.py -> merged_sarkari_data.json -> merge-sr)
      -> scraper/scraper_merge.py -> Complete_Jobs_Full_Data.json
      -> auto-update-jobs.yml: generate_all.py + ~20 page-fixer scripts + sitemap
      -> commit "Auto v..." on main -> Vercel deploy (vercel-ignore.js decide karta hai)
      -> baad me: scripts/extract_facts.py (PDF facts), seo_guardian.py, Google indexing
```

Detail: `DOCUMENTATION/ARCHITECTURE.md`, pipeline order `CODE_MAP.md` section 2.

## 3. Modules (L3 docs)

| Module | Doc | Ek line |
|---|---|---|
| scrapers | `DOCUMENTATION/MODULES/scrapers.md` | data lana; FJA GitHub par, sarkari PC par |
| source-dedupe | `DOCUMENTATION/MODULES/source-dedupe.md` | SR=FJA recruitment key, ledger, change-only |
| generator | `DOCUMENTATION/MODULES/generator.md` | `generate_all.py` saare pages; maps, index |
| page-fixers | `DOCUMENTATION/MODULES/page-fixers.md` | bane HTML ki safai, schema, noindex |
| ai-facts | `DOCUMENTATION/MODULES/ai-facts.md` | official PDF se tathya (Groq) |
| seo-guardian-checks | `DOCUMENTATION/MODULES/seo-guardian-checks.md` | jaanch + auto-fix plugins |
| sitemaps-indexing | `DOCUMENTATION/MODULES/sitemaps-indexing.md` | sitemap, Google/IndexNow |
| workflows | `DOCUMENTATION/MODULES/workflows.md` | 22 GitHub Actions, samay |
| vercel-server | `DOCUMENTATION/MODULES/vercel-server.md` | 301/410 middleware, `api/` |
| frontend-js | `DOCUMENTATION/MODULES/frontend-js.md` | browser JS, cache, chat, search |
| tools | `DOCUMENTATION/MODULES/tools.md` | free tools pages |
| vle-supabase | `DOCUMENTATION/MODULES/vle-supabase.md` | VLE notice board, Supabase |
| social-notifications | `DOCUMENTATION/MODULES/social-notifications.md` | Telegram, push |
| legacy-unused | `DOCUMENTATION/MODULES/legacy-unused.md` | purana code, koi nahi chalata |
| docs-tooling | `DOCUMENTATION/MODULES/docs-tooling.md` | ye docs system |
| blog | `DOCUMENTATION/MODULES/blog.md` | `content/blog/*.md` -> `/blog/` |

Function dhoondhna: `DOCUMENTATION/FUNCTION_INDEX.md` me grep (auto-generated, ~2000 functions).

## 4. Sabse zaroori niyam (CLAUDE.md se)

1. `generate_all.py` **import mat karo**; `generate_all.py` poora mat padho.
2. Generated HTML (`jobs/` etc.) aur badi JSON mat padho.
3. Secrets kabhi mat likho; sirf naam (`GROQ_API_KEY` jaise).
4. Purane URL mat todo; slug registry (`data/slug-registry.json`) kabhi mat chhedo.
5. Nakli data nahi; salary/address sirf official PDF se.
6. Delete (noindex/prune bhi), secrets, bada rewrite: pehle owner se poochho. Push: validate pass ke baad AI khud (owner ki ijazat, 15 Dec 2026).
7. Bana HTML haath se mat badlo; jo script use banati hai usme fix karo.
8. Kaam ke baad docs sync (CLAUDE.md ka "DOCUMENTATION SYNC" section).

## 5. Commands

```
python scripts/validate.py              # site pages jaanch (report)
python scripts/gen_function_index.py    # function index dobara
python scripts/validate_docs.py         # docs jaanch (0 errors chahiye)
python scripts/check_docs_sync.py --all # code badla, docs nahi? warning
python -m py_compile <file> ; node --check <file>
```

## 6. Kahan kya hai (jaldi)

- Live repo: is folder ka `origin`. Purana `Documents\GitHub\jobs-web` folder mat use karo.
- Data: `Complete_Jobs_Full_Data.json` (~40 MB). Tables: `DOCUMENTATION/DATABASE_DOCUMENTATION.md`.
- Bahar ki services aur secret naam: `DOCUMENTATION/API_INTEGRATIONS.md`.
- Deploy aur cache: `DOCUMENTATION/DEPLOYMENT.md`. Security: `DOCUMENTATION/SECURITY.md`.
- Testing: `DOCUMENTATION/TESTING.md` (unit tests nahi hain).

## 7. Latest update

- 2026-12-23: Khuli bharti par galat "Closed": `scraper/date_labels.py` (scraper + generate_all.py). Test `python scripts/test_date_labels.py`.
- 2026-12-22: Offline Form = filter `offline_filter.py` (`_offline_pool()` generate_all.py), active only, SR+FJA+old, dedupe. Test `python scripts/test_offline_filter.py`.
- 2026-12-22: Source dedupe (data stage): Shine scrape band, SR Offline box -> Offline Form; `scraper/recruitment_key.py` (org alias + advt/vacancy + last date) + `scraper/job_ledger.py` (`data/job-ledger.json`): SR=FJA ek page (SR primary), FJA-only bina last date/eligibility/apply link = sirf list, badla job par "Updated ..." + dateModified. Dry-run: `python scripts/source_dedupe_report.py`. Test `python scripts/test_source_dedupe.py`. Doc: MODULES/source-dedupe.md.
- 2026-12-22: Index-priority: `sitemap-priority.xml` (active-only) + `data/priority-urls.json`, orphan 404 -> 301/410 (`scripts/fix_orphan_urls.py`), submit order active-first, `scripts/check_sitemap_urls.py` guard. Doc: DOCUMENTATION/INDEXING_STRATEGY.md.
- 2026-12-22: Home page sirf active items + hub cards, ek href ek baar; `/section/last-date-reminder/` apne job data se (`home_active.py`, `_build_home_active()` generate_all.py). Test `python scripts/test_home_active.py` (generate ke baad). Doc: MODULES/generator.md
- 2026-12-21: header/footer + TSJ AI + `.vercelignore` hardening `main` me merge (local). Push baaki: GitHub ne repo "disabled" bataya (git 403).
- 2026-12-21: TSJ AI: list sawal index se (`tsj-query.js`), LLM fallback `api/_llm.js`, sirf site ke facts. Is session ki branch par commit, merge/push baaki. Test `node scripts/test_tsj_ai.js`.
- 2026-12-21: Poori site par home wala header/menu/footer (local commit, push baaki owner ki haan par). Source `header.html`/`footer.html`, phir `python scripts/sync_header_footer.py`. Doc: MODULES/frontend-js.md.
- 2026-12-20: Per-page OG share images ban gaye (local tests pass), push baaki. Branch `og-images` + `/og/` rewrite + pipeline step. Doc: MODULES/og-images.md
- 2026-12-20: FJA education page ka "New Edu Updates" box ab scrape hota hai (`parse_new_updates`, section `new-edu-updates`; `/education/` par sabse upar, listings me pehle). Har state ki top 50 ke baad bhi 180 din tak ki admission/counselling/registration/form rows (admission items 158 -> 585). `/section/admissions/`: jinki last date baaki (`education_filter.last_apply_date`) wo upar, card par Last Date. Footer/menu me Blog link. Test: `scripts/test_education_box.py`.
- 2026-12-20: Blog live: `scripts/build_blog.py` (`content/blog/<slug>.md` -> `/blog/`, `sitemap-blog.xml`), naya `build-blog.yml` (content/blog push par pages bana kar commit), `auto-update-jobs.yml`/`generate-static-pages.yml`/`local_pipeline.py` me step, `seo_crawl.py` `/blog/` bhi jaanchta hai. Pehli 3 posts: BPSC AEDO, CAPF SI LDCE, DLSA Narnaul PLV. Posts AIOS likhta hai.
- 2026-12-19: CI 60 min timeout fix: `clean_pages.py`, `inject_dynamic_headings.py`, `seo_guardian.py` ab multi-core Pool (KNOWN_FIXES). Admission ab FJA education ke asli source order me (`_rank` in generate_all `_EDU_CAT_ITEMS`, pehle category-wise group). Baaki sections ka order scraper JSON order se pehle se source jaisa (education scraper date-sort hata chuka, FJA recency = source, SR list order).
- 2026-12-18: Admission ab sarkarinetwork se nahi. `scraper_sarkari.py` ka poora sn_* scraper hata diya (Upcoming + Admission dono band; purane UPCOMING_JOBS/ADMISSIONS items carry forward, bane pages zinda). Admission card + `/section/admissions/` ab FJA education data se title-keyword filter (`education_filter.py`: admission/counselling/registration/application form). `/education/` par category groups + naye pages `/education/category/<slug>/` (0 item wali page nahi banti). Purane `/education/<state>/` same. Test: `scripts/test_education_filter.py`.
- 2026-12-18: dup_title 239 -> listing alias pages ka canonical main page par (generator `_listing_canonical`), `dedupe_canonical.py` placeholder + purana template. Baaki: NTPC 3 pages (h1 alag, title kat kar same). /category/study/ qualification cards theek (Prompt 7). Prompt 6 + 7 merge karke push (2026-12-18).
- 2026-12-18: `/state/` + `/education/` landing ab card grid (2/3/4 column), bada naam, "55 jobs"/"50 updates", "Dekho ->"; education me All India alag group. `build_listing_page(hub_grid=True)`. Doc: MODULES/generator.md.
- 2026-12-18: Password reset theek (Supabase Site URL localhost tha); `/vle/reset-password/` + admin "Password bhool gaye?". KNOWN_FIXES me entry.
- 2026-12-18: Homepage 4 manual sections ab `/vle/admin/` "Homepage Sections" form se, bina rebuild live (Supabase `daily_updates`, `daily-updates-live.js`, pipeline `scripts/sync_daily_updates.py`). Doc: MODULES/vle-supabase.md. Migration Supabase me chal chuki (2026-12-18).
- 2026-12-18: Upcoming duplicate fix: ek job jo SN/FJA/SR me alag title se aati thi (RRC ER 3304, KPTCL 1375, UKMSSB 30, HPRCA 232, JKSSB 178, SECR 46, CGSSB 215) ab ek card. `upcoming_filter.group_same_jobs()` + `posts_count()`; group me taaza source (SR/FJA) ki date purane SN record se upar. Test `scripts/test_upcoming_filter.py` (group 5 cases).
- 2026-12-18: Homepage 4 manual sections ab `/vle/admin/` "Homepage Sections" form se, bina rebuild live (Supabase `daily_updates`, `daily-updates-live.js`, pipeline `scripts/sync_daily_updates.py`). Doc: MODULES/vle-supabase.md.
- 2026-12-18: sarkarinetwork Upcoming scrape band (purane UPCOMING_JOBS carry forward, pages/URL zinda). Upcoming card + `/section/upcoming-jobs/` ab saari jobs se date filter (`upcoming_filter.py`, `_upcoming_pool()`): apply start future / "Coming Soon" wali; start aa gaya to bahar (purane upcoming -> latest-jobs). Adhura data bhi card par (jo hai). Workflow + `update_sections_index.py` ab UPCOMING_JOBS/OFFLINE_FORM overwrite nahi karte. Test `scripts/test_upcoming_filter.py`.
- 2026-12-17: Pending safai: 24 legacy + 2 bekaar patch files mitayi (tag `pre-legacy-cleanup-2026-12-17`), Qualification JSON ab commit, pre-commit hook, claude-mem install, scraper-sarkari doc.
- 2026-12-17: Facebook brand Page bana (id 61597633293253), site footer/sameAs usi par.
- 2026-12-17: Social profiles sab check/fix (naam "Top Sarkari Jobs", ek bio, website, banner `brand/`); sameAs 11 profiles + footer icons (LinkedIn/Pinterest/Quora/Medium).
- 2026-12-17: SEO warnings: title latakta ant / `&amp;` length, dup title tail (`seo_crawl.tail_titles`), thin job noindex,follow (`seo_crawl.fix_thin`); homepage JS se "Latest Jobs New" card hataya; `sameAs` ek jagah `data/social-profiles.json` (+Bluesky); `DOCUMENTATION/GENERATE_ALL_WALKTHROUGH.md`.
- 2026-12-17: Yandex Webmaster verified (`yandex_b25f0e47d8c973d6.html` root, mat hatao) + sitemap-index. Bluesky profile `topsarkarijobs.bsky.social`, secret `BLUESKY_HANDLE` set.
- 2026-12-17: Auto-share: Bluesky + Mastodon (secrets ke baad), RSS `feed.xml` roz. Bing Webmaster me site + sitemap-index pehle se OK.
- 2026-12-17: Duplicate job pages ab 301 se original me merge (`dedupe_canonical.py`), sirf canonical nahi.
- 2026-12-16: Ranking: duplicate pages ka canonical (dedupe_canonical wider), dup title last-date fallback, CI SEO gate ke 2 errors ki jad theek (check_broken_links ek source ek target; orphan self-heal).
- 2026-12-16: GSC 404 cleanup (middleware junk-tail 301, 3 naye 301, 8 naye 410). GSC: sitemap sirf index, `/` + `/category/` Request indexing, Rich Results 2 job pages valid. GSC: 504 indexed, 5,754 Discovered-not-indexed.
- 2026-12-16: SEO audit A-H done + permanent SEO system (roz `seo_crawl.py --fix --report` -> `docs/SEO_REPORT.md`, SEO gate `validate.py --fail`, IndexNow badle URL, job page hub links). Local CI jaisa run: `python scripts/local_pipeline.py`.
- 2026-12-16: SEO audit `docs/SEO_AUDIT.md` (crawler `scripts/seo_crawl.py`): menu 301/404 links, redirect chains, khaali FAQ answer, adhoore titles, source badge/profile link theek; validate 0 errors.
- 2026-12-15: detail page compact layout (type-wise 4 facts + pehla button, links upar, chhote tables); TEMPLATE_VERSION bump. Test: `scripts/render_detail_samples.py`.
- 2026-12-15: `<title>`/meta/share me "(Course Name Posts)" / "(Andhra Pradesh Posts)" bug fix (asli post count `_dp_posts`).
- 2026-12-15: FJA same-title alag jobs ab alag; badge "SR Result" fix; layout analysis -> NEXT_CHAT_PROMPTS.md.
- 2026-12-15: FJA detail completer (koi article text na chhoote), SR lossless dates/age, source promo rows (Join WhatsApp/Telegram) cleaner.
- 2026-12-15: FJA ~14% jobs/run chupchap drop hoti thi (naya "at a Glance" template); `_promote_glance()` fix.
- 2026-12-15: source PDF mirror/CDN links (~400 pages) ka leak band (host-pattern guard + validate check).
  PC scraper me `sr_coverage_complete()`; offline check `scripts/scraper_coverage_check.py`.
- 2026-12-15: CLAUDE.md "SMART WORKING MODE", bug memory `DOCUMENTATION/KNOWN_FIXES.md` (bug par pehle grep),
  deny list badhi, plugin `context-optimizer@cco` (`/cco audit`). Site code nahi badla.
- 2026-12-15: AI handover + docs auto-sync system bana (`DOCUMENTATION/`, 3 scripts, CLAUDE.md
  sync section). Site code nahi badla. Stop hook laga: har jawab se pehle
  `python scripts/validate_docs.py --hook` chalta hai; docs me galti ho to AI ko rokta hai.
- 2026-12-13: indexing audit fixes (noindex niyam, schema page se), Vercel cleanup workflow.
- 2026-12-08: `CODE_MAP.md`; `ai_html_enricher.py` band; PDF-based `scripts/extract_facts.py`.

## 8. Pending (top)

- Source dedupe: pehli workflow run ledger baseline banayegi (kuch "new/changed" nahi dikhega). Uske baad `data/source-dup-map.json` dekho; duplicate par traffic na ho to 301 (abhi sirf canonical). `data/changed-urls.json` ko indexnow/google script padhe (index-priority session).
- TSJ AI branch merge ke baad `python scripts/build_chat_index.py` chala kar `chat-search-index.json` commit karo (purane index me result/admit type nahi). Owner: Vercel me LLM keys daalo.
- Header/footer commit push karna (generated pages par crawl wala static footer nav agle regen me badlega).

Poori list: `DOCUMENTATION/PENDING_TASKS.md`. Agli chat: `DOCUMENTATION/NEXT_CHAT_PROMPTS.md` Prompt 3.
- OG images: push ke baad pipeline chale, phir live `/og/` 200 + image/jpeg aur FB/LinkedIn/Telegram preview check.
- Owner: Search Console me `/blog/` aur 4 posts par "Request indexing" dabao.
- Owner: doosra Vercel account (har commit par "Account is blocked." status) me login karke uske `jobs-web` project ka Git disconnect/delete.
- GSC 404 report me 'Validate fix' ek baar aur dabao jab naya deploy live ho.
- `docs/SEO_REPORT.md` ke warnings (dup titles, thin pages) dekhte rehna.
- Detail page human text: `DOCUMENTATION/NEXT_CHAT_PROMPTS.md` Prompt 2 naye chat me (Prompt 1 layout ho gaya).
- claude-mem install ho gaya (2026-12-17, worker port 37737). 1-2 hafte baad `/cco audit` se token bachat naapo.
- Mastodon (mstdn.social): account bana, staff approval pending. Secret `MASTODON_INSTANCE` daal diya (2026-12-17). Approval mail ke baad: profile setup, app token -> owner secret `MASTODON_TOKEN` daale, URL `data/social-profiles.json`.

- Owner (optional): LinkedIn Company Page (abhi personal profile).

## 9. Known bugs (top)

- `scripts/inject_dynamic_headings.py` ~24 min leta hai (local); `clean_pages.py` ~20 min.
Poori list: `DOCUMENTATION/KNOWN_ISSUES.md`.
- Kai file copies alag-alag (`.github/workflows/` vs root): sahi copy badlo.
- Scraper lamba chalta hai (150 min limit).

## 10. Naya session kaise shuru karein

1. Ye file padho. 2. `DOCUMENTATION/PROGRESS.md` dekho (docs ka adhoora kaam).
3. Jis module me kaam hai uska L3 doc padho. 4. Source sirf grep + line range.
5. Kaam ke baad docs sync, `python scripts/validate_docs.py`, last line `Docs updated: <files>`.
