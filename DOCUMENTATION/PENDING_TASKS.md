# PENDING_TASKS

Kaam ho jaye to "[x]" karo aur tareekh likho. Line mat mitao.

## Docs system

- [x] Stop hook (`scripts/validate_docs.py --hook`) `.claude/settings.json` me lagaya: 2026-12-15, owner ki haan ke baad.
- [ ] Pre-commit warning hook lagana (`python scripts/check_docs_sync.py --install`): owner chahe to.
- [ ] `generate_all.py` ke bade functions ka hand-written walk-through (PROGRESS #1).
- [ ] `scraper_sarkari.py` ke 3 site parsers ka alag doc (PROGRESS #2).
- [ ] Bina docstring wale functions par docstring (code badlaav: owner se poochh kar).

## Code (KNOWN_ISSUES se)

- [ ] `scripts/validate.py` ka slug check `jobs-index.json` dict ke hisaab se theek karna.
- [ ] Bekaar steps (`patch_generator.py`, `patch_ai_html.py`) hatana: owner se poochh kar.
- [ ] Legacy files mitana: owner se poochh kar ([legacy-unused](MODULES/legacy-unused.md)).
- [ ] `dailyupdates.json` / `Qualification_Wise_Jobs.json` commit hote hain ya nahi, jaanchna.
