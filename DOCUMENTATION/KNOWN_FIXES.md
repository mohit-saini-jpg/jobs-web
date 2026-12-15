# KNOWN_FIXES (bug -> pakka fix)

Bug par pehle: `grep -ri "<error/keyword>" DOCUMENTATION/KNOWN_FIXES.md`. Naya fix neeche jodo, max 5 lines.
Issue dobara aaye to entry update karo (purana fix adhura tha). Sirf pakki baat; andaza nahi.
Source: `CHANGELOG.md`, `DECISIONS.md`, `KNOWN_ISSUES.md`, git log, purane AI session notes.

Template:
```
### <title> [YYYY-MM-DD]
- Symptom: <error text / kya dikha>
- Root cause: <asli wajah>
- Fix: <file:symbol>
- Verify: <command/check> | Prevent: <guard/test/niyam>
```

### Icons galat (hamburger/search ki jagah ulte icon) [2026-07-05]
- Symptom: har page par header icons galat glyph, mobile par sabse zyada.
- Root cause: `fonts/fa/all.min.css` ki jagah 36 KB "subset" build, class->codepoint mapping ulti.
- Fix: `fonts/fa/all.min.css` full ~102 KB build (`.bak` se) + pages par `?v=` bump + `sw.js` `SW_VERSION` bump.
- Verify: `fa-bars` = `\f0c9`, `fa-magnifying-glass` = `\f002` | Prevent: FA CSS kabhi subset/minify mat karo.

### Mobile par text bahut chota [2026-07-25]
- Symptom: phone par poora page zoom-out, text ~61% size.
- Root cause: `TSJ-WIDE-VIEWPORT` script (generator `VP_SNIPPET` + static pages) viewport 640-820px force karta tha.
- Fix: script site-wide hataya; sirf normal `<meta name="viewport" content="width=device-width,...">`.
- Verify: mobile emulation me `scrollWidth` = viewport | Prevent: JS viewport hack wapas mat lao; overflow wale ek element ko fix karo.

### Downstream workflow kabhi nahi chala (workflow_run) [2026-07-11]
- Symptom: `ai-patch-html.yml`, `check-broken-links.yml` upstream ke baad fire nahi hue.
- Root cause: is repo me `workflow_run` trigger reliable nahi (YAML sahi tha).
- Fix: har `workflow_run` workflow me `schedule: cron` bhi; scraper cron `'7 0 * * *'` (top-of-hour queue se bachne ko).
- Verify: commit history me downstream ke commits dekho | Prevent: naya chain = cron fallback + off-the-hour minute.

### Rebase/checkout atka: merged_sarkari_data.json modified [2026-09-05]
- Symptom: `merged_sarkari_data.json` hamesha modified dikhe, checkout/rebase ruke.
- Root cause: committed blob me CRLF, `*.json eol=lf` + autocrlf ke saath takrav.
- Fix: local `printf 'merged_sarkari_data.json -text\n' >> .git/info/attributes`, `git checkout --` file, rebase, attributes hatao.
- Verify: `git status` clean | Prevent: source aur bulk-content commits alag; rebase ke baad bulk script dobara chalao.

### AI ne galat yogyata/tathya likhe [2026-12-08]
- Symptom: job pages par bina source ke galat eligibility/facts.
- Root cause: `ai_html_enricher.py` bina official PDF ke likhta tha.
- Fix: `ai_html_enricher.py` band; tathya sirf `scripts/extract_facts.py` (official PDF) se.
- Verify: naye pages par facts PDF se match | Prevent: nakli data niyam (`CLAUDE.md`), `drop_made_up_salary()`.

### Vercel Hobby storage limit [2026-12-13]
- Symptom: Vercel 10 GB storage limit ke paas.
- Root cause: purane deployments jama ho rahe the.
- Fix: `scripts/vercel_cleanup.py` + `.github/workflows/vercel-cleanup.yml` (sirf naye 3 deploy).
- Verify: `vercel ls` | Prevent: cleanup workflow chalu rakho.

### Purane URL 301/410 nahi ho rahe [purana]
- Symptom: `_redirects` ke rules Vercel par kaam nahi karte.
- Root cause: Vercel `_redirects` nahi padhta.
- Fix: `middleware.js` (Edge) 301/410 karta hai; `_gone_urls.txt` 410 list.
- Verify: `curl -sI <purana-url>` | Prevent: redirect `middleware.js`/`vercel.json` me hi daalo.

### Sarkari site scrape GitHub par fail [purana]
- Symptom: GitHub Actions se sarkari sites block/timeout.
- Root cause: wo sites GitHub IP block karti hain.
- Fix: `scraper_sarkari.py` owner ke PC par; upload -> `merge-sr`.
- Verify: `Merge SR upload` commit aata hai | Prevent: SR scraper GitHub par shift mat karo.
