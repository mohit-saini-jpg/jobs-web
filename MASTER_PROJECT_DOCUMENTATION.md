# MASTER_PROJECT_DOCUMENTATION (Level 2)

Index + har hisse ka saar. Sirf woh section padho jisme kaam hai, phir uska module doc (L3).
Pehle `AI_HANDOVER.md` (L1).

## Index

1. [Architecture](#1-architecture)
2. [Data aur database](#2-data-aur-database)
3. [Scrapers](#3-scrapers)
4. [Generator](#4-generator)
5. [Page fixers](#5-page-fixers)
6. [AI facts](#6-ai-facts)
7. [SEO guardian aur checks](#7-seo-guardian-aur-checks)
8. [Sitemaps aur indexing](#8-sitemaps-aur-indexing)
9. [Workflows](#9-workflows)
10. [Vercel server](#10-vercel-server)
11. [Frontend JS, tools, VLE, notifications](#11-frontend-js-tools-vle-notifications)
12. [Security, testing, deployment](#12-security-testing-deployment)
13. [Issues, pending, decisions, history](#13-issues-pending-decisions-history)
14. [Docs system](#14-docs-system)

## 1. Architecture

Static site: scrape -> merge -> generate -> fix -> commit -> Vercel. Vercel par build nahi.
Doc: [DOCUMENTATION/ARCHITECTURE.md](DOCUMENTATION/ARCHITECTURE.md), [CODEBASE_INDEX](DOCUMENTATION/CODEBASE_INDEX.md).

## 2. Data aur database

Saara job data ek JSON (`Complete_Jobs_Full_Data.json`). URL pakka rakhne wali registry files.
VLE aur leads Supabase me. Doc: [DATABASE_DOCUMENTATION.md](DOCUMENTATION/DATABASE_DOCUMENTATION.md).

## 3. Scrapers

FreeJobAlert + education GitHub par roz; 3 sarkari sites owner ke PC par (IP block). Sab
`scraper/scraper_merge.py` se ek file me. Doc: [MODULES/scrapers.md](DOCUMENTATION/MODULES/scrapers.md).

## 4. Generator

`generate_all.py` (11k lines, import mana) saare page, index, `_redirects`, registry banata hai.
Redirect/gone maps, search/chat index alag scripts. Doc: [MODULES/generator.md](DOCUMENTATION/MODULES/generator.md).

## 5. Page fixers

Generator ke baad ~15 scripts HTML sudhaarti hain; mukhya `scripts/clean_pages.py` + `scripts/seo_pages.py`.
Noindex switches yahin. Doc: [MODULES/page-fixers.md](DOCUMENTATION/MODULES/page-fixers.md).

## 6. AI facts

Khuli job ka miss tathya official PDF se (Groq). Purana AI enricher band. Doc:
[MODULES/ai-facts.md](DOCUMENTATION/MODULES/ai-facts.md).

## 7. SEO guardian aur checks

`seo_guardian.py` `checks/` plugins chalata hai; `scripts/validate.py`, `scripts/verify_seo.py`
report dete hain. Doc: [MODULES/seo-guardian-checks.md](DOCUMENTATION/MODULES/seo-guardian-checks.md).

## 8. Sitemaps aur indexing

`scripts/build_sitemaps.py` disk se sitemap; Google Indexing API, GSC, IndexNow. Doc:
[MODULES/sitemaps-indexing.md](DOCUMENTATION/MODULES/sitemaps-indexing.md).

## 9. Workflows

22 GitHub Actions; roz ki kadi scraper -> auto-update -> AI -> guardian -> indexing. Doc:
[MODULES/workflows.md](DOCUMENTATION/MODULES/workflows.md), chart `WORKFLOWS.md`.

## 10. Vercel server

`middleware.js` + `api/old-url.js` purane URL ko 301/410; `api/` me chat, leads, VLE media, cron.
Doc: [MODULES/vercel-server.md](DOCUMENTATION/MODULES/vercel-server.md), [API_INTEGRATIONS](DOCUMENTATION/API_INTEGRATIONS.md).

## 11. Frontend JS, tools, VLE, notifications

Browser JS (header, menu, search, chat, cache), tools pages, VLE notice board, Telegram/push.
Docs: [frontend-js](DOCUMENTATION/MODULES/frontend-js.md), [tools](DOCUMENTATION/MODULES/tools.md),
[vle-supabase](DOCUMENTATION/MODULES/vle-supabase.md), [social-notifications](DOCUMENTATION/MODULES/social-notifications.md),
[UI_DASHBOARD](DOCUMENTATION/UI_DASHBOARD_DOCUMENTATION.md).

## 12. Security, testing, deployment

Secrets sirf naam se; repo public. Unit tests nahi; jaanch scripts. Push sirf owner ke kehne par.
Docs: [SECURITY](DOCUMENTATION/SECURITY.md), [TESTING](DOCUMENTATION/TESTING.md), [DEPLOYMENT](DOCUMENTATION/DEPLOYMENT.md).

## 13. Issues, pending, decisions, history

[KNOWN_ISSUES](DOCUMENTATION/KNOWN_ISSUES.md), [PENDING_TASKS](DOCUMENTATION/PENDING_TASKS.md),
[DECISIONS](DOCUMENTATION/DECISIONS.md), [CHANGELOG](DOCUMENTATION/CHANGELOG.md),
[DEVELOPMENT_HISTORY](DOCUMENTATION/DEVELOPMENT_HISTORY.md). Legacy code:
[legacy-unused](DOCUMENTATION/MODULES/legacy-unused.md).

## 14. Docs system

Niyam [PROJECT_DOCUMENTATION_RULES.md](PROJECT_DOCUMENTATION_RULES.md); tools
[docs-tooling](DOCUMENTATION/MODULES/docs-tooling.md); kaam ki sthiti [PROGRESS](DOCUMENTATION/PROGRESS.md);
sach ki report [DOCUMENTATION_COVERAGE_REPORT.md](DOCUMENTATION_COVERAGE_REPORT.md).
