# AIOS prompt: topsarkarijobs social + blog department (2026-12-18)

Doosre PC par AIOS (Claude Code) me bhejna hai. Part A ek baar AIOS ke `CLAUDE.md` me jodo. Part B task prompt hai:
har phase ke liye nayi chat, ya ek chat me ek phase, phir `/clear`.

## Site facts (AIOS ke liye, yahi sach hai)

- Site static hai: GitHub repo mohit-saini-jpg/jobs-web -> Python generator `generate_all.py` -> Vercel.
  **WordPress nahi hai.** Koi blog section abhi nahi hai.
- Public data (read-only, sirf ye use karo):
  - `https://www.topsarkarijobs.com/sections-index.json`: har section ki list (slug, name, date, dl).
  - Job page: `https://www.topsarkarijobs.com/jobs/<slug>/` (JobPosting schema, official links).
  - `https://www.topsarkarijobs.com/sitemap-index.xml`.
  - `Complete_Jobs_Full_Data.json` bahut bada hai. Roz mat kheencho; ETag/If-Modified-Since cache ke saath hi.
- Pehle se chal raha hai (GitHub Actions, inhe dobara mat banao):
  - Telegram + Bluesky + Mastodon auto-post (`social_autopost.py`, `posted_jobs.txt`).
  - IndexNow ping (`INDEXNOW_KEY`), Google Indexing (JobPosting pages), GSC index-status check, sitemaps.
- Brand: naam "Top Sarkari Jobs", site https://www.topsarkarijobs.com, logo/banners repo ke `brand/` folder me.
  Profiles: repo `data/social-profiles.json`.

## A) AIOS CLAUDE.md me jodo (ek baar)

```
TSJ Social + Blog Department – standing rules
- Autonomy: full permission. Code, files, DB migrations, deps, tests, scheduler, refactor, docs bina poochhe.
  Sirf owner-only step par ruko (OAuth consent, app password, platform app review, 2FA/OTP):
  `BLOCKED: owner action` + exact steps likho, baaki kaam chalta rahe.
- Safety: har destructive change se pehle snapshot. Migrations reversible. Secrets sirf env/encrypted store;
  log/commit/output/prompt me kabhi nahi. `KILL_SWITCH` + `DRY_RUN` flags (default DRY_RUN=1 jab tak
  owner live na bole). Live posts bulk edit/delete sirf rollback ke saath.
- Reuse: pehle existing AIOS (DB, scheduler, agents, publishers, dashboard, LLM wrapper) padho. Naya infra nahi.
- Site repo mohit-saini-jpg/jobs-web ke rules uske `CLAUDE.md` me hain: us repo me kaam karo to wahi maano
  (generator/source badlo, bana HTML haath se nahi; `data/slug-registry.json` mat chhedo; push se pehle
  `origin/main` merge; bot din me kai commit karta hai).
- Tokens: grep/offset se padho, file dobara mat padho, output `head`/`tail`. Bulk reading Explore subagent me.
  Phase ke baad `/clear`, handover file se resume. Routine kaam (drafting, captions, classify) sasta model
  (Haiku/Sonnet); planning/fact-verify bada model sirf jahan zaroori.
- Flow: plan (<=15 lines) -> test pehle -> chhota change -> run + evidence -> next. Phase ke baad 3 lines:
  done / evidence / next.
- Truth: date, vacancy, salary, fee, link, search volume kabhi invent nahi. Site data ya official source se;
  na mile to "unknown" ya section skip. Mock ko verified mat bolo.
- Done = real evidence (log, URL, screenshot path). Handover + docs update.
```

## B) Task prompt

```
Mission: topsarkarijobs.com ke liye AIOS me self-running "Social + Blog Department". Loop:
Site data -> GSC/Trends -> Topic score -> Write (text/image/video) -> Fact-verify -> Quality gate ->
Publish (social + site blog) -> Index -> Learn -> Refresh. Daily 9:30 IST + breaking fast-lane.
Dashboard band ho tab bhi chale (existing scheduler). Site facts: is prompt ke upar wala section.

Phase 0 – Inspect (code se pehle, 10-line map): DB schema, scheduler, publishers, agents, dashboard,
secret store, LLM wrapper. Reuse vs naya. Phir bina poochhe Phase 1.

Phase 1 – Site data layer
- Adapter: sections-index.json + job pages se structured items (title, slug, URL, category, dates,
  official link). ETag/hash cache; sirf naye/badle items process.
- Dedupe key = site slug. `posted_jobs.txt` (repo) padho: Telegram/Bluesky/Mastodon par jo jaa chuka,
  AIOS un platforms par dobara post na kare.

Phase 2 – GSC + trends
- GSC: sabse aasaan raasta service account: repo ka Google service account (owner se email lo) ko GSC
  property me "Restricted user" jodo (owner step), scope webmasters.readonly. Warna OAuth2 + encrypted
  refresh token. Property: sc-domain:topsarkarijobs.com ya https://www.topsarkarijobs.com/ (auto-detect).
- query/page/country/device/date x clicks/impr/CTR/position; daily snapshot; 7/28/90 delta;
  retry/backoff, quota, 2-3 din data delay handle; sync_status + missing_data log.
- Signals: rising queries, high-impr low-CTR, position 8-20, decaying pages, cannibalization.
- Trends: Google Trends RSS (India), official sites RSS/PDF hash diff (SSC, UPSC, RRB, IBPS, NTA,
  state PSC, universities). Har adapter ka health score; ek fail ho to baaki chalein.

Phase 3 – Topic engine
- Score = GSC opportunity + trend growth + freshness + intent fit + source-verified
  + low cannibalization + past performance. Volume/difficulty invent nahi.
- Types: (a) job/result/admit card quick post (har naya item), (b) explainer blog: "X Recruitment 2026
  kaise apply karein", "X Result kaise dekhein", syllabus/eligibility/state-wise/qualification-wise
  roundups, last-date-this-week list. Pillar + supporting clusters; internal links site ke job/section
  pages par (jo URL sach me hai, 200 check).
- Fast-lane: naya result/admit card/notification turant (daily cap ke andar). Default 3 blog/din.

Phase 4 – Content engine (Hindi/Hinglish, user intent ke hisaab se)
- Blog: answer-first box (last date, vacancy, fee), H2/H3, eligibility, fee, selection, how to apply,
  official links, FAQ, related site links, "last updated" + source. Tables/checklists/documents-required;
  har intro original, template-spam nahi.
- Image: branded card (logo + title + key dates), 1080x1350 (IG/FB), 1000x1500 (Pinterest),
  1200x630 (OG). Alt text. Copyrighted image nahi.
- Video: 15-30s vertical 1080x1920 (Shorts/Reels): 3-5 slides (title, last date, eligibility, apply
  link), ffmpeg se, optional TTS Hindi voice-over, captions burned-in, royalty-free/no music.
- Fact-verify agent: har claim site data/official source se match; mismatch = section hatao ya hold.
- Quality gate: factual, uniqueness vs purane posts, readability, keyword stuffing, links 200,
  title <=60, meta 120-155 chars. Fail = 2 auto-fix retry, phir needs_review (publish nahi).

Phase 5 – Publish
- Site blog (WordPress nahi): jobs-web repo me `content/blog/<slug>.md` (front-matter: title, meta,
  date, updated, sources, schema type, image) + ek renderer script jo /blog/<slug>/ + /blog/ index +
  sitemap-blog.xml banaye (Article/NewsArticle + FAQPage + BreadcrumbList; JobPosting nahi). Renderer
  jobs-web ke CLAUDE.md rules se, auto-update workflow me hook. Fine-grained GitHub token, sirf us repo
  par contents:write (owner banayega). Publish ke baad IndexNow ping (existing key).
- Social (sirf jo pehle se auto nahi): Facebook Page + Instagram (Meta Graph API, Page token),
  YouTube Shorts (YouTube Data API upload), X (API keys, free tier limit dhyaan), LinkedIn
  (w_member_social), Pinterest (board, API), Threads. Har platform adapter config se on/off, rate limit,
  per-platform format (caption length, hashtags 3-5, link placement). UTM:
  ?utm_source=<platform>&utm_medium=social&utm_campaign=aios.
- Duplicate/same-intent check pehle; behtar ho to purana post update.

Phase 6 – Learn + refresh
- Blog 7/28/90 din clicks/impr/CTR/position (GSC); social reach/clicks (platform insights jahan free).
- CTR optimizer: low-CTR high-impr blog ke title/meta variants, winner rakho.
- Refresh: last date nikli / result / admit card aaya -> blog auto-update + status badge.
- Learned weights topic score me. Ranking/traffic ka claim nahi.

Phase 7 – Reliability
- Idempotent runs, retry/backoff, dead-letter queue, failure alert (dashboard + Telegram owner chat).
- Daily LLM token/cost budget + usage log; fetch cache; kill switch; DRY_RUN; last batch rollback.

Phase 8 – Dashboard (existing UI)
GSC status/last sync, topics, generated, published (per platform), needs_review, failures, source
health, token/cost, per-post performance, refresh queue, cannibalization, Sync Now, Run Now
(dry/live), kill switch.

Tests: har phase ke unit tests (external APIs mocked) + 1 integration test (DRY_RUN end-to-end).

Definition of Done (real evidence):
1. Site data adapter real data laya. 2. GSC real data (ya BLOCKED + steps). 3. 9:30 IST scheduled run
sach me chala. 4. Ek blog draft -> quality gate -> jobs-web me DRY_RUN render (live sirf owner "live"
bole). 5. Ek image + ek video bana (file path). 6. Kam se kam ek social platform par test post
(ya BLOCKED + exact token steps).
Final report: phase table (status / evidence / blocked), max 25 lines. Owner ke kaam alag list me.
```
