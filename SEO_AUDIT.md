# SEO + AI search audit: topsarkarijobs.com (7 December 2026)

**How this was measured.** All 22,457 built HTML pages in the repository were scanned (22,257 indexable), plus
spot checks on the live site. **Not measured:** Google Search Console, Bing Webmaster, PageSpeed field data
(the GSC Wizard trial has ended). Anything about ranking effect is an **assumption**, not a measured fact.

## Critical items

1. Structured data stated things that are not true: default salary, PIN code, street address, last date.
2. Expired jobs still carried `JobPosting`.
3. FAQ schema listed questions that are not on the page.
4. AI-written "Salary Insights" boxes showed a default salary figure as fact to visitors.

These can lead to a Google structured-data manual action (assumption: none has been checked in GSC).

## Top 20 fixes by impact ÷ effort

| # | Severity | Fix | Pages | Status |
|---|----------|-----|-------|--------|
| 1 | Critical | Remove `JobPosting` after the last date | 8,595+ | Fixed |
| 2 | Critical | Drop default `baseSalary` | most of 14,108 | Fixed |
| 3 | Critical | Drop made-up PIN code and street address | 14,108 | Fixed |
| 4 | Critical | Drop FAQ schema not visible on page | 6,369 | Fixed |
| 5 | Critical | Remove AI salary boxes with default figures | about 1 in 4 job pages (sample: 427 of 1,500) | Fixed |
| 6 | High | Drop year-end (31 Dec) last date; use the date the page shows | 4,489 | Fixed |
| 7 | High | `SpecialAnnouncement` (retired by Google) and `Course` to `Article` | 2,034 | Fixed |
| 8 | High | Dead internal links (789 targets) and links through redirects (86 targets) | about 3,100 links | Fixed |
| 9 | High | 696 `/vle/` pages: about 8 words (thin) | 696 | Fixed: `noindex` for now (your choice) |
| 10 | High | List pages of 1 to 4 MB | 41 | Fixed: 100 full cards, rest one line each (largest about 1 MB) |
| 11 | High | Scraper stopped by its 60 minute limit (697 district listings take about 45) | freshness | Fixed: limit 150 minutes (confirm on next run) |
| 12 | High | Duplicate titles (1,586 groups) | 3,702 | Fixed: generic titles replaced; 255 copied job pages point to one original |
| 13 | Medium | "Change language" blocked by the site's own Content Security Policy | all | Fixed (two Google Translate hosts allowed) |
| 14 | Medium | Duplicate meta descriptions (582 groups) | 1,698 | Mostly fixed on job pages; `/vle/` open |
| 15 | Medium | Titles over 65 characters | 3,687 | Partly: site name dropped from long ones |
| 16 | Medium | Descriptions under 110 characters | 765 | Fixed |
| 17 | Medium | `applicantLocationRequirements` on on-site jobs; `dateModified` set to build date | 14,108 / articles | Fixed |
| 18 | Medium | Sitemap pages no internal link reaches | 255 | Fixed: `/all-jobs/education/` lists them |
| 19 | Low | 10 sitemap URLs return 404 | 10 | Already handled: next sitemap build drops them |
| 20 | Low | `llms-full.txt` missing | 1 | Fixed: built by the pipeline |

## A. Crawl and index
- Good: one canonical per page, absolute `https://www`; non-www and http redirect (308, set by Vercel);
  unknown URLs return a real 404; job pages are full HTML (H1, tables, JSON-LD without JavaScript); IndexNow runs.
- `/jobs/<slug>` without the slash also returns 200; the canonical covers it (Low).
- `robots.txt`: the separate `Googlebot` and `Bingbot` groups contain only `Allow`, so those bots ignore every
  `Disallow` in the `*` group (Low). Not changed: blocking `/data/` for Googlebot could break page rendering.
- 1,655 `/education/` pages point their canonical to another page (intended de-duplication).
- 8,039 job pages are indexable but not in a sitemap (mostly expired, left out on purpose).
- 1,506 URLs are in both `sitemap-jobs.xml` and `sitemap-jobs-new.xml` (allowed, Low).

## B. On page
Counts are in the table. H1 missing: 721 (696 are `/vle/`). Images without `alt`: 7 tool pages.
"Last updated" line missing on 3,274 pages (mostly list, state, district pages).
Not verified: coverage of Hinglish queries (needs Search Console query data).

## C. Structured data
No JSON parse errors, no duplicate `BreadcrumbList`/`FAQPage`. `Organization` has logo and `sameAs`;
`WebSite` has `SearchAction`. `JobPosting.identifier` is missing on 789 `/state/` pages (Low).
Source of the wrong values: `generate_all.py` (`build_schemas`, `parse_salary`) and `fix_jobposting_schema.py`.

## D. Performance (lab only, one run, desktop PC, phone-sized window)
Home: LCP about 1.5 s, CLS 0.001, 69 requests. INP not measured. Third parties: Google Tag Manager, Google Translate.
CSS/JS are cached for a year; most links have no `?v=`, so changed files may not reach returning visitors.

## E. Internal linking
Sitemap pages by clicks from home: 2,745 at 2, 7,792 at 3, 6 at 4, 257 not reachable by links.

## F. Trust
About, Contact, Privacy, Disclaimer, Editorial, Fact-check and Correction pages exist.
Risk: content is aggregated and partly AI-written. AI text can add facts that are not in the notification
(salary was one proven case; other AI sections were **not** reviewed).

## G. AI search
`llms.txt` exists. `robots.txt` allows AI search and training bots through `User-agent: *`.
Whether to block training bots is your choice. Answer-first summary and tables exist on job pages (not measured
page by page).

## I. Language
`lang` is `en-IN` on almost all pages although much text is Hinglish/Hindi. `hreflang` on 227 pages, 11 point
somewhere other than the canonical (Low). There is no separate Hindi version.

## J. Security and hygiene
No mixed content. HSTS and CSP are set. The only key found in code is the Firebase web key in `tsj-push.js`,
which is meant to be public (check that Firebase rules and key restrictions are on: **not verified**).
External links were not checked in this audit.

## Later the same day: Search Console live test (UKSSSC 1694 posts)
The item was valid, but `datePosted` was a future date (application start), and salary, PIN code and street
address were default values. Fixed. `baseSalary` is now read from the pay rows of the notification tables and
left out when the notification gives none. `postalCode` and `streetAddress` are left out: they are optional
fields, so Search Console may list them as suggestions while the item stays valid.
