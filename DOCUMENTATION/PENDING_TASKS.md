# PENDING_TASKS

Kaam ho jaye to "[x]" karo aur tareekh likho. Line mat mitao.

## Docs system

- [x] Stop hook (`scripts/validate_docs.py --hook`) `.claude/settings.json` me lagaya: 2026-12-15, owner ki haan ke baad.
- [x] Pre-commit warning hook lagaya (`python scripts/check_docs_sync.py --install`, sirf warn): 2026-12-17.
- [x] `generate_all.py` walk-through: `DOCUMENTATION/GENERATE_ALL_WALKTHROUGH.md` (2026-12-17).
- [x] `scraper_sarkari.py` ke 3 site parsers ka doc: [scraper-sarkari](MODULES/scraper-sarkari.md) (2026-12-17).
- [ ] Bina docstring wale functions par docstring: ~588 baaki (2026-12-17: seo_crawl, sync_social_profiles, make_social_banners, check_docs_sync ho gaye). Comment se auto-docstring try kiya: section headers aate the, isliye nahi lagaya. Ek file ek baar, padh kar likho.

## Code (KNOWN_ISSUES se)

- [x] `scripts/validate.py` slug check dict format (2026-12-13) + khaali-check guard (2026-12-17).
- [x] Bekaar steps (patch_generator, patch_ai_html) workflows aur repo se hataye: 2026-12-17 (owner ki haan).
- [x] Legacy files (24) mitaye: 2026-12-17, owner ki haan; wapas: git tag `pre-legacy-cleanup-2026-12-17` ([legacy-unused](MODULES/legacy-unused.md)).
- [x] `dailyupdates.json` manual input (koi script nahi likhta), commit hota hai. `Qualification_Wise_Jobs.json` roz banta tha par auto-update stage nahi karta tha: ab karta hai (2026-12-17).
