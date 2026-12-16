# SEO Audit: topsarkarijobs.com (2026-12-16)

Kaise kiya: local `jobs-web-live` ke saare ~24,800 HTML pages par Python crawler (title, description,
canonical, robots, h1, hreflang, JSON-LD, links, head CSS/JS, img), har sitemap URL ki jaanch, aur
`_redirects` + `vercel.json` + `redirect-map.js` ki chain/loop jaanch. Pages haath se nahi padhe.

## Theek kiya (source me)

| # | Issue | Ginti | Fix | File |
|---|---|---|---|---|
| 1 | Header/homepage menu ke state links 301 se ghoomte the (`/state/x/` -> `/state-jobs/x/`); 5 link 404 the (Manipur, Puducherry, Lakshadweep, Daman, Dadra) | 35 links x har page, + 37 homepage | Seedha final URL | `header.html`, `index.html` |
| 2 | Menu me "Results" -> `/category/admissions/`, "Answer Key"/"Admit Card" -> `/category/admit-result/` (galat jagah + 301) | 4 files | Sahi section: `/section/results/`, `/section/answer-key/`, `/section/admit-card/`, `/section/admissions/` | `index.html`, `tools/index.html`, `resume-maker.html`, `resume-maker/index.html` |
| 3 | Baaki internal links jo 301 se jaate the (`/section/haryana-all-state-jobs/`, `/category/popular`, `/category/khabar` ...) | ~30 | Final URL | `tools/index.html`, `state-job-detail.html`, `script.js` + `.min.js`, `smart-search.js` + `.min.js`, `education-detail.html`, `generate_all.py` (Andaman link) |
| 4 | Tool pages ke 404 links (`image-convert.html`, `pdf-compress.html`), sitemap.html ka `/result/` | 3 | Asli file ka naam | `tools/av/audio-convert.html`, `tools/av/video-to-mp3.html`, `sitemap.html` |
| 5 | Redirect chain (A -> B -> C), Google ko 2 hop | 24 (map) + 4 (`vercel.json`) | Builder ab har rule ko final target tak le jata hai (vercel.json rules bhi follow); 4 vercel.json destinations seedhe | `build_redirect_map.py`, `vercel.json` |
| 6 | FAQPage me khaali answer (Google error) | 1 page | Khaali `acceptedAnswer.text` wala question schema se hatta hai | `scripts/seo_pages.py` |
| 7 | `<title>` "... Criteria & How", "... Apply Online for" jaise adhoore shabd par katta tha | ~23% job titles lambe | `smart_title_cut()` aakhri joiner shabd / khula "(" hatata hai | `generate_all.py` |
| 8 | Badge me source code "SR Answer Key" (purane pages) | 923 pages | `clean_html()` har run badge se SR_/SN_/FJA_ hatata hai | `scripts/strip_source_promo.py` |
| 9 | "Direct Link" button source ke social profile par (`profile.google.com/@freejobalertupdates`) | 143 pages | Source brand profile link block (generator + cleaner) | `generate_all.py` (`is_blocked`), `scripts/strip_source_promo.py` |
| 10 | Khaali AI marker joDe (11 tak) | 10 pages | `drop_empty_ai_markers()` | `scripts/clean_pages.py` |
| 11 | Guard: shared files ke links 301 par na jaayein | - | Naya check `[nav-redirect-links]` | `scripts/validate.py` |

8, 9, 10 ke affected 1,190 job pages par `scripts/clean_pages.py` chalaya (pipeline wala hi step).
`python scripts/validate.py`: Errors 0, Warnings 1 (1 page employer "Government of India", purana).

## Theek hai (koi kaam nahi)

| Check | Nateeja |
|---|---|
| Sitemap URLs (index ke 8 sitemaps, ~4,700 URL) | sab maujood, koi noindex/redirect/dusra canonical nahi |
| Expired JobPosting index me | 0 (purani jobs ka JobPosting hat jata hai) |
| JobPosting bina `validThrough` | 149, sab naye; page par last date nahi to date nahi banate (nakli data nahi) |
| JSON-LD invalid JSON | 0 |
| BreadcrumbList galat position | 0 |
| Canonical gayab (indexable pages) | 0 (sirf template/stub files) |
| Viewport | har asli page par |
| Font Awesome / detail CSS | async + `<noscript>`, block nahi karte |

## Owner ke faisle: sab ho gaye (2026-12-16)

A: 174 successor 301 + 1,023 -> 410 (`scripts/home_redirects_to_gone.py`). B: expired noindex,follow (0 din), active jobs sitemap (umar seema hati),
thin pages `/all-jobs/` me linked. C: `/jobs/` -> `/all-jobs/` 301. D-F: 12 files delete, URL 410. G: 5 conflict saaf (validate guard).
H: `seo_crawl.py fix_dup_titles` (har page ka apna h1). Roz ki jaanch: `docs/SEO_REPORT.md`.

## Purani list (faisle se pehle)

| # | Issue | Ginti | Sujhav |
|---|---|---|---|
| A | 301 jo homepage `/` par bhejte hain (Google inhe soft-404 maanta hai) | 1,201 | Jinka koi successor nahi, unhe `_gone_urls.txt` (410) me daalo |
| B | Indexable job pages jo na sitemap me hain na kisi page se link (orphan) | 2,780 | (a) noindex, ya (b) `/all-jobs/` archive me link. Ye purane / thin pages hain jo quality gate ne sitemap se hataye |
| C | `/jobs/` (jobs/index.html) purana JS template: 2 h1, generic description | 1 | 301 `/jobs/` -> `/all-jobs/` |
| D | Kachre HTML files root par, public aur indexable (canonical/description nahi) | `seo-audit-report.html`, `seo-optimization-code.html`, `cache-dashboard.html`, `JOB_HTML_PATCH_INSTRUCTIONS.html`, `integration-snippet.html`, `og-template.html`, `preload_snippet.html` | Delete ya `.vercelignore` |
| E | Purane sitemap files, index me nahi, galat URL | `sitemap-admitcards.xml`, `sitemap-results.xml` | Delete |
| F | Unused asset | `resume-maker.tailwind.css`, `sitemap-auto.js` (koi nahi chalata) | Delete |
| G | `_redirects` me ek hi source ke 2 alag target (aakhri jeetta hai) | 9 sources | `analyze_redirects.py --fix` se ek chuno |
| H | Duplicate `<title>` (indexable) | 1,317 groups / 2,742 pages | Zyada tar education copy pages (canonical /jobs/ par, theek) aur ek hi org ki alag-alag department posts ("IIT Kharagpur Junior Research (1 Posts)" x9). Title me department jodna = bada change |

## Baad me (Core Web Vitals / chhota)

- `helpdesk/`, `apply-request/`, `tools/tools-*.html`: `@tailwindcss/browser` CDN script head me (render-blocking, browser me CSS banata hai). Build-time Tailwind CSS se badlo.
- 18 tool pages par `<img>` bina width/height (layout shift). 5 par `alt` nahi.
- `vle/` 696 pages bina h1 (noindex hain, abhi asar nahi).
- `<title>` > 65 akshar: ~4,600 job pages (Google kaat deta hai, galti nahi).
- Description > 165: 822 job pages.
- hreflang sirf ~200 pages par (sab same-language, Google ke liye zaroori nahi).

## Owner ko haath se (Search Console etc.)

1. Search Console > Sitemaps: sirf `https://www.topsarkarijobs.com/sitemap-index.xml` rakho; `sitemap-admitcards.xml` / `sitemap-results.xml` submitted hon to hatao.
2. Deploy ke baad Search Console > URL Inspection: `/` aur ek `/state-jobs/manipur/` "Request indexing".
3. Search Console > Pages > "Page with redirect" aur "Soft 404" list export karo (A ke liye).
4. Rich Results Test: `https://search.google.com/test/rich-results` par 2 job pages (FAQ fix check).
5. Upar A-H ka faisla batao; uske baad AI kaam karega.

Re-run: `python scripts/seo_crawl.py > reports/seo_crawl.txt` (~15 min, sirf padhta hai). Roz ka guard: `scripts/validate.py`.
