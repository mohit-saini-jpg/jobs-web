# SEO changelog

## 7 December 2026 (branch `seo-audit`, local only, not pushed)

Nothing changes on the live site until this branch is merged into `main`, pushed, and the pipeline has run.

### Structured data and content honesty
- `scripts/seo_pages.py` (new), run by `scripts/clean_pages.py` on every built page:
  closed jobs lose `JobPosting`; salary stays only if a table on the page states it; default PIN, street,
  region and year-end last date are dropped; the page's "Last Date" box decides `validThrough`;
  invisible FAQ questions are dropped; `SpecialAnnouncement` and `Course` become `Article`;
  AI salary boxes with default figures are removed.
- `generate_all.py`: the same rules at the source.
- `heal_jobposting_schema.py` no longer re-adds a region to pages without one.
- `expire_jobs.py` also recognises the closed-job marker.
- Workflows: the "Backfill JobPosting schema" step is removed; the other page-building workflows run the cleaner.
- `checks/seo_policy.py` (new): SEO Guardian check for these rules, long titles and double canonicals.

### Links, titles, speed
- Redirected internal links point to the final page; dead job/section links become plain text.
- "Government of India ... Recruitment" titles take the page heading.
- Long job lists are drawn only where visible (`page-design.css`).

### Tested
- Dry run on 3,160 sample pages: valid JSON-LD everywhere, second run changes nothing.
- Job, admit card, result, category and tool page samples checked.
- `generate_all.py`: compiles; `build_schemas` tested on four sample inputs. **The full generator was not run.**

## 7 December 2026, second round
- Salary in `JobPosting` comes from the pay rows of the page's tables, or is left out.
- No future `datePosted`; `employmentType` for apprentice, part-time and contract posts; `identifier` added.
- Generic job titles take the page heading; weak descriptions are rebuilt; `hreflang` follows the canonical.
- `/vle/` pages get an H1; images on tool pages get `alt`.
- List pages are smaller; `/all-jobs/education/` and `llms-full.txt` are built.
- Scraper time limit 60 to 150 minutes.
- Content Security Policy allows `translate.googleapis.com` (script) and `www.gstatic.com` (style).
- `scripts/verify_seo.py` warns in the pipeline summary if an old problem returns.

## 7 December 2026, third round
- `/vle/` pages are `noindex,follow`.
- `scripts/dedupe_canonical.py`: job pages with the same heading, last date, vacancies and place name one canonical (255 copies).
- List pages show 100 full cards; older entries are one line each, still linked and searchable.

## 7 December 2026, salary and address from official notifications
- `scripts/extract_facts.py`: reads the official PDF of open jobs with Groq; a value is kept only if the quoted line is in the PDF and holds the same figures. 40 per pipeline run, stored in `data/job-facts.json`.
- Accepted values are shown on the page ("From the Official Notification") and used in `JobPosting`.
- Not yet run against real PDFs or the real AI.
