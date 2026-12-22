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
| 15 Dec 2026 | Plugin `context-optimizer@cco` v5.1.1 (egorfedorov/claude-context-optimizer, MIT) project scope | token kharch naapna; hooks local, koi network call nahi |
| 15 Dec 2026 | claude-mem (thedotmack, Apache-2.0) owner khud install kare | setup me provider/cloud choice owner ki; har tool call par observer model tokens khata hai |
| 15 Dec 2026 | microsoft/TokenEconomizer abhi nahi | asli + maintained, par CCO jaisa hi kaam; ek saath do lagaye to bachat naap nahi sakte |
| 15 Dec 2026 | `DOCUMENTATION/KNOWN_FIXES.md` + CLAUDE.md SMART WORKING MODE; AI khud push kare | owner ka nirdesh; bug dobara na aaye |
| 20 Dec 2026 | OG images Playwright se, `og-images` branch me (main/Vercel deploy me nahi), playwright==1.58.0 (Apache-2.0) | Pillow me Hindi shaping nahi; purana edge function (api og) Hobby CPU limit par hataya tha; deploy storage bachani hai |
- 2026-12-21: Chat me Tavily web search aur general-knowledge jawab band (owner: sirf site ke facts). LLM APIs: Groq, Gemini, Cerebras, Mistral, OpenRouter, SiliconFlow; ek key per provider, naya package nahi.
- 2026-12-22: Home cards + Last Date Reminder job page ki apni last date (`seo_pages.closing_date`) se, scrape/`sections-index` se nahi (scrape dates galat/khaali; expire links home par nahi chahiye).
- 2026-12-22: Dono source rakhe (SR + FJA), Shine band. Duplicate data stage par: org alias + advt/vacancy + last date key, SR primary. FJA-only bina last date/eligibility/apply link = sirf list. Ledger `data/job-ledger.json`; GitHub-hosted runner hi (self-hosted nahi). Duplicate par abhi canonical, 301 traffic dekh kar.
- 2026-12-22: Offline Form dedicated scrape/list nahi, saari jobs par filter (`offline_filter.py`), Upcoming/Admission jaisa (owner).
