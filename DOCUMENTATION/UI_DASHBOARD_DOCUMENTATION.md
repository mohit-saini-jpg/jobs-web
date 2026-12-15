# UI_DASHBOARD_DOCUMENTATION

## Page types

| Folder | Kitne (8 Dec 2026) | Banata | Note |
|---|---|---|---|
| `jobs/` | ~17.9k | `generate_all.py` + page-fixers | JobPosting, AI/facts box, form widget |
| `education/` | ~1.9k | `generate_all.py` | NewsArticle |
| `state/` | ~790 | `generate_all.py` | purani copy pages noindex |
| `district/` | ~700 | `generate_all.py` | list |
| `vle/` | ~700 | `generate_all.py` | khali shell, data Supabase se |
| `category/`, `qualification/`, `section/`, `state-jobs/` | ~300 | `generate_all.py` | list pages |
| `all-jobs/` | ~49 | `scripts/build_job_index.py` | seedhi link list |
| `tools/` | ~48 | haath se | [tools](MODULES/tools.md) |

Root haath wale pages: `index.html` (kuch hissa generator bharta hai), `about/`, `contact/`,
`privacy/`, `terms/`, `search/`, `404.html`, tools pages, `resume-maker/`, `govt-services/`, `helpdesk/`.

## Layout

- Header/footer: `header.html`, `footer.html`, `tsj-init.js` aur `tsj-footer-init.js` se lagte hain.
- Padhne wala layout: `page-design.css` (`scripts/clean_pages.py` hash ke saath jodta hai).
- Page HTML template `generate_all.py` ke andar string hai.

## Widgets

| Widget | File | Backend |
|---|---|---|
| Search | `smart-search.js` | `search-index.json` |
| AI chat | `tsj-chat.js` | `api/chat.js` |
| Form filling request | `job-form-widget.js` | `api/submit-lead.js`, switch `api/jfw-status.js` |
| Push bell | `tsj-push.js` | Firebase |
| PWA install | `pwa-install.js` | - |
| Update toast | `tsj-version.js` | `version.json` |

## Dashboards

| Dashboard | Kahan | Kaun |
|---|---|---|
| VLE dashboard | `vle/` dashboard page, `vle/vle-dashboard.js` | VLE login (Supabase) |
| VLE admin | `vle/vle-admin.js` | `admin_users` table wale |
| SEO dashboard | `reports/seo_dashboard.html` (git me nahi) | `scripts/build_dashboard.py`, owner local |
| Workflow summaries | GitHub Actions run page | validate, guardian, lighthouse |
