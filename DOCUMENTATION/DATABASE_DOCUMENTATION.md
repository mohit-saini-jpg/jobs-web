# DATABASE_DOCUMENTATION

Site ka "database" do tarah ka hai: repo me JSON files, aur Supabase (VLE + leads).
**Badi JSON files mat padho** (`.claude/settings.json` me Read deny hai). Ek field chahiye to
`python -c` se nikalo.

## 1. JSON files (repo)

| File | Kya rakhta | Likhne wala | Padhne wala | Mitana? |
|---|---|---|---|---|
| `Complete_Jobs_Full_Data.json` | **saara job data** (~40 MB) | `scraper/scraper_merge.py` | `generate_all.py`, scripts | kabhi nahi |
| `data/Complete_Jobs_Full_Data.json` | upar ki copy | `generate_all.py` | auto-update (root par copy) | nahi |
| `merged_sarkari_data.json` | PC scraper ka upload | `scraper_sarkari.py` (PC) | `scraper/merge_sr_upload.py` | nahi |
| `data/slug-registry.json` | title -> slug (URL pakka) | `generate_all.py` | generator | **kabhi nahi: URL badal jayenge** |
| `data/job-first-seen.json` | slug -> pehli tareekh | `generate_all.py` | generator, `scripts/delete_old_pages.py` | **kabhi nahi** |
| `data/job-facts.json` | PDF se nikle tathya | `scripts/extract_facts.py` | `scripts/seo_pages.py` | nahi |
| `jobs-index.json` | slug -> job summary (dict) | `generate_all.py` | search, `scripts/validate.py` | generated |
| `sections-index.json` | homepage sections | `generate_all.py`, `update_sections_index.py` | `script.js` | generated |
| `search-index.json` | homepage search | `build_search_index.py` | `smart-search.js` | generated |
| `chat-search-index.json` | chat search | `scripts/build_chat_index.py` | `tsj-chat.js` | generated |
| `dailyupdates.json`, `Qualification_Wise_Jobs.json` | daily updates, qualification lists | `generate_all.py` | generator, pages | generated |
| `data/google_index_state.json`, `data/gsc_index_state.json` | indexing state | Google/GSC JS | wahi | nahi |
| `data/unindexed_feed.json` | "Just Added" box | `build_unindexed_feed.py` | homepage | generated |
| `version.json` | cache version | `generate_version.js` (workflows wali) | `tsj-version.js` | generated |
| `_redirects`, `_gone_urls.txt` | 301 / 410 rules | generator, `check_broken_links.py` | `build_redirect_map.py`, `build_gone_map.py` | **kabhi nahi** |
| `posted_jobs.txt` | Telegram par post hue | `social_autopost.py` | wahi | nahi (dohra post) |
| `jobs/data/` | per-job JSON | purane scripts | - | mat padho |

Job record ke fields: `scraper/fja_parse_helpers.py` aur `generate_all.py` ke `render_*` functions
dekho (jaise `render_dates()`, `render_fee()`). Ek sample: `python -c` se ek job ke keys print karo.

## 2. Supabase (Postgres)

SQL files `supabase/` me; Supabase dashboard me haath se ek baar chalaye gaye.

| Table | SQL file | Kaam | Kaun likhta |
|---|---|---|---|
| `vle_profiles` | `supabase/vle_schema.sql` (+ state, slot, approval migrations) | VLE centre profile | `vle/vle-signup.js` |
| `vle_posts` | `supabase/vle_schema.sql` | district notice posts | `vle/vle-dashboard.js` |
| `admin_users` | `supabase/vle_schema.sql` | admin list | haath se |
| `job_form_requests` | `supabase/job_form_requests.sql` | form filling leads | `api/submit-lead.js`, `api/submit-custom-request.js` |
| `site_settings` | `supabase/site_settings_migration.sql` | widget on/off | `vle/vle-admin.js`, padhta `api/jfw-status.js` |
| `daily_updates` | `supabase/daily_updates_migration.sql` | homepage 4 manual sections: naya item (active) / hide (inactive), key = section + url | `vle/vle-admin.js`; padhte `daily-updates-live.js`, `scripts/sync_daily_updates.py` |

Access: browser anon key + Row Level Security (SQL files me policies). Service key repo me nahi.
