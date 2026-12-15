# DOCUMENTATION folder

Ye folder topsarkarijobs.com ke code ka poora naksha hai, AI aur insaan dono ke liye.
Shuru yahan se mat karo: pehle `AI_HANDOVER.md` (repo root) padho.

## Padhne ke levels (token bachao)

| Level | File | Kab |
|---|---|---|
| L1 | `AI_HANDOVER.md` | hamesha, kaam se pehle |
| L2 | `MASTER_PROJECT_DOCUMENTATION.md` ka ek section | jis hisse me kaam hai |
| L3 | `MODULES/<module>.md` | us module ki files/functions |
| L4 | asli source, sirf zaroori line range | badlaav karte waqt |

Function ki line chahiye? `FUNCTION_INDEX.md` me grep karo (poora mat padho, bada hai).

## Files

| File | Kya hai |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | data flow, pipeline, hosting |
| [CODEBASE_INDEX.md](CODEBASE_INDEX.md) | folder -> module doc map |
| [FUNCTION_INDEX.md](FUNCTION_INDEX.md) | har function (auto-generated) |
| [DATABASE_DOCUMENTATION.md](DATABASE_DOCUMENTATION.md) | JSON data files + Supabase tables |
| [API_INTEGRATIONS.md](API_INTEGRATIONS.md) | bahar ki services |
| [UI_DASHBOARD_DOCUMENTATION.md](UI_DASHBOARD_DOCUMENTATION.md) | pages, widgets, VLE dashboard |
| [SECURITY.md](SECURITY.md) | secrets, public repo, auth |
| [TESTING.md](TESTING.md) | kya chalakar jaanchein |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Vercel, push, deploy rules |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | pata hai par theek nahi |
| [PENDING_TASKS.md](PENDING_TASKS.md) | baaki kaam |
| [DECISIONS.md](DECISIONS.md) | kyun aisa kiya |
| [CHANGELOG.md](CHANGELOG.md) | kya badla (append-only) |
| [DEVELOPMENT_HISTORY.md](DEVELOPMENT_HISTORY.md) | session-wise kahani (append-only) |
| [PROGRESS.md](PROGRESS.md) | docs ka kaam kahan tak |
| `MODULES/` | 14 module docs |

Niyam: `PROJECT_DOCUMENTATION_RULES.md`.
