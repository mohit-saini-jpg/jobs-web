# DOCUMENTATION_COVERAGE_REPORT

Tareekh: 2026-12-15. Jaanch: `python scripts/validate_docs.py` -> **0 errors, 0 warnings**.
Ye report sach batati hai: kya poora hai, kya nahi. **Function level par 100% nahi hai.**

## Saar

| Cheez | Kitna | Sach |
|---|---|---|
| Code files (.py .js .yml .sql, bane hue maps chhod kar) kisi module doc me naam se | 181 / 181 | 100%, validator jaanchta hai |
| Functions jo auto-index me hain (`DOCUMENTATION/FUNCTION_INDEX.md`) | 1996 | Python 100% (ast), sirf `scripts/fix_seo.py` chhoota (SyntaxError, 3 functions) |
| Functions jinka purpose code ke docstring/comment se aaya | 714 / 1996 (~36%) | baaki 1282 ka purpose `-`; unka file-level kaam module doc me hai |
| Functions ki hand-written detail (key functions tables, saare 10 column) | 89 | sirf zaroori entry points; baaki auto columns |
| Module docs | 14 / 14 | `DOCUMENTATION/PROGRESS.md` |
| Paths, function naam, links, secrets docs me | 0 galti | validator |

## Auto index ke column kitne bharose layak

| Column | Kaise | Bharosa |
|---|---|---|
| name, file:line, params | Python `ast` / JS regex | pakka (Python), achha (JS) |
| return | annotation ya `return value` dikha | moota: "value" / "None" |
| logic | lines, loops, ifs ginti | sirf size ka andaza |
| calls / called-by | naam se match poore repo me | andaza: same naam ke alag functions mil jaate hain |
| side effects | `open('w')`, write/dump, network module, subprocess, DOM, storage | achha, par sab nahi pakadta |
| errors | raise / except / throw / catch | achha |
| safe-to-modify | file ki list (CRITICAL / unused / careful) | haath se tay, CLAUDE.md se |
| tests | file type se command | repo me unit tests nahi; ye jaanch command hai |

## Kya chhoot sakta hai (JS)

Regex ye pakadta hai: `function x(`, `const x = (...) =>`, `const x = function`, `x: function(`.
Ye nahi pakadta: class methods, object shorthand methods (`x() {`), bina naam ke callbacks.
Isliye kuch JS functions index me nahi honge. Ginti jaanchi nahi.

## Kya padha, kya nahi (is kaam me)

- Padha: `CLAUDE.md`, `CODE_MAP.md`, `WORKFLOWS.md`, har code file ka header/docstring, workflow
  triggers, secret/env ke naam, Supabase `create table` lines, sab function naam.
- Poora nahi padha: `generate_all.py`, `scraper_sarkari.py` aur baaki badi files ka body. Key functions
  ka purpose naam, header aur `CODE_MAP.md` se likha hai; badalne se pehle asli code padho.
- Nahi padha: generated HTML, badi JSON, CSS, root HTML pages.

## Agla kaam coverage badhane ke liye

`DOCUMENTATION/PROGRESS.md` ka "Agla kaam" section.
