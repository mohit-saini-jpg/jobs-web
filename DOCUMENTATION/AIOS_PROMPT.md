# AIOS prompt: topsarkarijobs blog department (2026-12-18)

Doosre PC par AIOS (Claude Code) me bhejna hai. AIOS social media par pehle se post karta hai; ye prompt
**sirf blog** ke liye hai. Part A ek baar AIOS ke `CLAUDE.md` me jodo. Part B task prompt hai: ek chat me
ek phase, phase ke baad `/clear`.

## Site facts (AIOS ke liye, yahi sach hai)

- Site static hai: GitHub repo mohit-saini-jpg/jobs-web -> Python generator `generate_all.py` -> Vercel.
  **WordPress nahi hai.** Blog section abhi nahi hai: banana hai.
- Public data (read-only):
  - `https://www.topsarkarijobs.com/sections-index.json`: har section ki list (slug, name, date, dl).
  - Job page: `https://www.topsarkarijobs.com/jobs/<slug>/` (JobPosting schema, official links).
  - `https://www.topsarkarijobs.com/sitemap-index.xml`.
  - `Complete_Jobs_Full_Data.json` bahut bada hai: sirf ETag/If-Modified-Since cache ke saath.
- Pehle se chal raha hai, dobara mat banao: social auto-post (AIOS + repo ka `social_autopost.py`),
  IndexNow (`INDEXNOW_KEY`), Google Indexing (sirf JobPosting pages), GSC index-status, sitemaps.
- Brand: "Top Sarkari Jobs", https://www.topsarkarijobs.com, logo repo ke `brand/` folder me.

## A) AIOS CLAUDE.md me jodo (ek baar)

```
TSJ Blog Department – standing rules
- Autonomy: full permission. Code, files, DB, deps, tests, scheduler, docs bina poochhe. Sirf owner-only
  step par ruko (GSC access, GitHub token): `BLOCKED: owner action` + exact steps, baaki kaam chalta rahe.
- Safety: destructive change se pehle snapshot. Secrets sirf env/encrypted store; log/commit/output me
  kabhi nahi. `KILL_SWITCH` + `DRY_RUN` (default DRY_RUN=1 jab tak owner "live" na bole).
  Live blog posts bulk edit/delete sirf rollback ke saath.
- Reuse: existing AIOS (DB, scheduler, agents, LLM wrapper, dashboard) pehle padho. Naya infra nahi.
- jobs-web repo me kaam karo to uska `CLAUDE.md` maano: generator/source badlo, bana HTML haath se nahi;
  `data/slug-registry.json` mat chhedo; purane URL mat todo; push se pehle `origin/main` merge
  (bot din me kai commit karta hai).
- Tokens: grep/offset se padho, file dobara mat padho, output `head`/`tail`. Drafting/classify sasta model
  (Haiku/Sonnet); fact-verify + planning bada model sirf jahan zaroori. Phase ke baad `/clear`.
- Flow: plan (<=15 lines) -> test pehle -> chhota change -> run + evidence -> next. Phase ke baad 3 lines:
  done / evidence / next.
- Truth: date, vacancy, salary, fee, link, search volume kabhi invent nahi. Site data ya official source;
  na mile to "unknown" ya section skip. Mock ko verified mat bolo.
```

## B) Task prompt

```
Mission: topsarkarijobs.com ke liye AIOS me self-running Blog Department. Loop:
Site data + GSC + trends -> Topic score -> Write -> Fact-verify -> Quality gate -> jobs-web me publish
-> IndexNow -> Learn -> Refresh. Daily 9:30 IST + breaking fast-lane, existing scheduler se.
Site facts is prompt ke upar likhe hain. Social posting mat chhedo: wo pehle se chal rahi hai.

Phase 0 – Inspect (10-line map, code se pehle): AIOS DB, scheduler, LLM wrapper, dashboard, secret store;
jobs-web repo me `generate_all.py` ka sitemap + listing function grep se (poora mat padho).

Phase 1 – Site renderer (jobs-web repo, ek baar)
- `content/blog/<slug>.md` (front-matter: title, meta, date, updated, sources[], schema, image, tags,
  related_jobs[]) -> naya script `scripts/build_blog.py`: `/blog/<slug>/`, `/blog/` index (newest
  first, pagination), category pages, `sitemap-blog.xml` (sitemap-index me jodo).
- Site ka header/footer/CSS reuse. Schema: Article (news ke liye NewsArticle) + FAQPage + BreadcrumbList.
  JobPosting nahi. canonical, og tags, "last updated", source links.
- `auto-update-jobs.yml` me generate ke baad `build_blog.py` hook. Test + `scripts/validate.py --fail`
  0 errors, `scripts/seo_crawl.py` 0 critical. jobs-web docs sync (uska CLAUDE.md).

Phase 2 – Data + GSC + trends
- Site adapter: sections-index.json + job pages -> items (title, slug, URL, category, dates, official
  link). Hash cache; sirf naya/badla.
- GSC: repo ke Google service account ko GSC property me "Restricted user" jodo (owner step), scope
  webmasters.readonly; warna OAuth2 + encrypted refresh token. query/page x clicks/impr/CTR/position,
  daily snapshot, 7/28/90 delta, 2-3 din data delay, retry/backoff, sync_status log.
- Signals: rising queries, high-impr low-CTR, position 8-20, decaying pages, cannibalization.
- Trends: Google Trends RSS (India) + official sites (SSC, UPSC, RRB, IBPS, NTA, state PSC) RSS/hash
  diff. Har source ka health score; ek fail ho to baaki chalein.

Phase 3 – Topic engine
- Score = GSC opportunity + trend + freshness + intent fit + source verified + low cannibalization
  + past performance. Volume invent nahi.
- Blog types (job page ki copy nahi, us se aage ka value):
  "X Recruitment 2026: kaise apply karein (step by step)", "X Result/Admit Card kaise download karein",
  syllabus + exam pattern, eligibility/age/fee explainer, "is hafte last date wali jobs",
  state-wise / qualification-wise roundup (10th, 12th, graduate), exam calendar, documents checklist.
- Cluster: pillar + supporting; har blog site ke job/section pages ko link kare (sirf jo URL 200 de).
- Cannibalization: site ke job page ka title/keyword blog na churaye; blog "kaise/kya/kab" intent le.
- Fast-lane: bada naya result/notification turant. Default 3 blog/din (config).

Phase 4 – Writing + quality
- Hindi/Hinglish (query ki bhasha ke hisaab se). Answer-first box (last date, vacancy, fee, official
  link), H2/H3, table, steps, documents, common mistakes, FAQ (4-6, asli sawal: GSC queries se),
  related site links, sources. Har intro original; template-spam nahi; 900-1800 words, padding nahi.
- Featured image: branded 1200x630 (logo + title + key date), alt text. Copyrighted image nahi.
- Fact-verify: har number/date/link site data ya official source se match; mismatch = hatao ya hold.
- Quality gate: factual, uniqueness vs purane blog + job pages, readability, keyword stuffing, links 200,
  title <=60, meta 120-155. Fail = 2 auto-fix, phir needs_review (publish nahi).

Phase 5 – Publish
- Fine-grained GitHub token (sirf jobs-web, contents:write; owner banayega, secret store me).
  `content/blog/<slug>.md` + image commit, `git fetch` + rebase/merge `origin/main`, push.
  Duplicate/same-intent blog ho to naya mat banao, purana update karo.
- Deploy ke baad URL 200 check, phir IndexNow ping (existing key file).

Phase 6 – Learn + refresh
- Har blog ka 7/28/90 din clicks/impr/CTR/position (GSC).
- Low-CTR high-impr blog: title/meta variant, 14 din baad winner rakho.
- Refresh: last date nikli / result / admit card aaya -> blog update + "Updated" badge + `updated` date.
- Learned weights topic score me. Ranking/traffic ka vaada nahi.

Phase 7 – Reliability + dashboard
- Idempotent runs, retry, dead-letter, failure alert (dashboard + Telegram owner chat), daily token/cost
  budget + usage log, kill switch, DRY_RUN, last batch rollback (git revert).
- Dashboard (existing UI): GSC sync, topics, drafted, published, needs_review, failures, source health,
  token/cost, per-blog performance, refresh queue, Run Now (dry/live).

Tests: har phase unit tests (APIs mocked) + 1 DRY_RUN end-to-end.
Definition of Done (real evidence): 1. Renderer se ek test blog local build me bana, validate pass.
2. GSC real data (ya BLOCKED + steps). 3. 9:30 IST run sach me chala. 4. Ek real topic: draft ->
fact-verify -> quality gate pass. 5. Owner "live" bole tab pehla blog live URL 200 + IndexNow.
Final report: phase table (status / evidence / blocked), max 20 lines; owner ke kaam alag list.
```
