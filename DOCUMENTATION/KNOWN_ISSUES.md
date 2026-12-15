# KNOWN_ISSUES (pata hai, abhi theek nahi)

Naya bug mile to yahan neeche jodo (tareekh ke saath). Theek ho jaye to "theek: <date>" likho, line mat mitao.

| # | Issue | Jagah | Asar | Mila |
|---|---|---|---|---|
| 1 | `scripts/validate.py` ka pehla check khali: `jobs-index.json` ko list maanta hai, par dict hai, "all 0 index slugs" OK deta hai | `scripts/validate.py` | slug->page gap nahi pakda jata (1 mila: `crcs-4156-9267`) | 8 Dec 2026 |
| 2 | `scripts/fix_seo.py` me SyntaxError | `scripts/fix_seo.py` | chalao mat | 8 Dec 2026 |
| 3 | `generate_all.py` `dailyupdates.json`, `Qualification_Wise_Jobs.json` likhta hai, auto-update ke `git add` me naam se nahi | auto-update | asar jaancha nahi | 8 Dec 2026 |
| 4 | `.github/workflows/patch_generator.py` chalta hai par ab kuch nahi badalta | auto-update | bekaar step | 8 Dec 2026 |
| 5 | `patch_ai_html.py` 0 page badalta hai (data me AI field nahi) | ai-patch-html | bekaar step | 8 Dec 2026 |
| 6 | Kai copies alag: `.github/workflows/` vs root (`generate_version.js`, `universal-renderer.js`, ...), do `build_sitemaps.py` | - | galat copy badal sakte ho | 8 Dec 2026 |
| 7 | Slug logic kai jagah dohra (generator, update_sections_index, chat index, smart-search) | - | URL mismatch | 8 Dec 2026 |
| 8 | Kuch pages par purani anuman wali salary (21700-69100) | job pages | `drop_made_up_salary()` hatata hai | 8 Dec 2026 |
| 9 | Groq free limit enrichment lagbhag poori le leta hai | ai-nightly | patcher ke liye alag key | 8 Dec 2026 |
| 10 | `vle/` me slot number wale purane folder | `vle/` | andaza: purani files | 8 Dec 2026 |
| 11 | 1263 functions ke paas code me docstring/comment nahi; FUNCTION_INDEX me purpose `-` | sab | AI ko module doc dekhna padta hai | 15 Dec 2026 |
