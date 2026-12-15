# DECISIONS (kyun aisa hai)

Naya faisla neeche jodo: tareekh, faisla, kyun. Purana faisla badle to naya likho, purana mat mitao.

| Tareekh | Faisla | Kyun |
|---|---|---|
| purana | Static site + Vercel Hobby, koi server DB pages ke liye nahi | free, tez, simple |
| purana | `scraper_sarkari.py` owner ke PC par | sarkari sites GitHub IP block karti hain |
| purana | `generate_all.py` import nahi hota | import par poori site ban jati hai |
| purana | Slug registry + first-seen file | URL aur tareekh kabhi na badlein (SEO) |
| purana | Purane URL par 301/410 Edge middleware se | Vercel `_redirects` nahi padhta |
| 8 Dec 2026 | `ai_html_enricher.py` band | bina PDF galat yogyata likh deta tha |
| 8 Dec 2026 | Tathya sirf official PDF se (`scripts/extract_facts.py`) | nakli data nahi |
| 13 Dec 2026 | 90 din purani band job noindex,follow; `/state/` copy noindex | indexing audit |
| 13 Dec 2026 | Vercel ke sirf naye 3 deploy rakho | Hobby 10 GB limit |
| 15 Dec 2026 | Docs system: `AI_HANDOVER.md` + `DOCUMENTATION/` + auto FUNCTION_INDEX | naya AI kam token me shuru kare |
| 15 Dec 2026 | Line numbers sirf auto `FUNCTION_INDEX.md` me; module docs me sirf naam | haath wale line numbers jaldi purane ho jaate |
| 15 Dec 2026 | "purpose" sirf code ke docstring se; nahi hai to `-` | andaza likhna nakli doc hota |
| 15 Dec 2026 | `CODE_MAP.md` rakha, mitaya nahi | purana file-by-file naksha abhi bhi sahi aur kaam ka |
