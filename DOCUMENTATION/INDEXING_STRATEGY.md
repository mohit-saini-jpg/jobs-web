# Indexing strategy: pehle ACTIVE pages (2026-12-22)

## Kyun
Job site tabhi kamata hai jab job page last date se PEHLE index ho. GSC (22 Dec 2026): indexed 1.84K, not indexed 7.12K
(discovered-not-indexed 4,634; crawled-not-indexed 1,040; 404 = 842; noindex 371; redirect 129). Site ~25.6K page,
magar sirf ~2.1K khuli JobPosting + ~600 taaza result/admit card/answer key/admission + 47 scheme/yojana "active" hain.
Google ka crawl budget purane, expired, duplicate aur 404 URL par barbad ho raha tha. Isliye: active pehle, baaki shaant.

## Kya roz chalta hai (auto-update-jobs.yml)
1. `scripts/fix_orphan_urls.py`: jo purane URL ab 404 dete the -> 301 (pakka match) ya 410. (GSC 404 ka root cause: slug badla/page hata, redirect nahi bana.)
2. `build_redirect_map.py` + `build_gone_map.py`: `_redirects` / `_gone_urls.txt` -> edge middleware.
3. `scripts/canonical_overview_dups.py`: "Quick Overview" saathi page -> canonical original par (sirf canonical).
4. `scripts/build_sitemaps.py` (do baar: generate ke baad, final HTML par) -> `sitemap-priority.xml` (`scripts/build_priority_sitemap.py`) + baaki sitemaps.
5. `scripts/check_sitemap_urls.py` (validate.py `[sitemap-urls]`): har sitemap URL 200 + indexable, warna run laal.
6. IndexNow (`.github/workflows/indexnow-ping.js`): badle ACTIVE pages -> priority list (3 din me badli lastmod) -> hubs. 301/410 URL nahi.
7. Google Indexing API (`google-index-daily.yml`, 200/din): sirf khuli JobPosting; order = is run ke badle -> naye (posted_jobs) ->
   `data/priority-urls.json` (naya lastmod pehle) -> baaki naye first-seen se. Expired/noindex/301/410 kabhi nahi, ek URL din me ek baar.

## Priority sitemap me kya
- Khuli job (JobPosting, validThrough aaj/aage), taaza result/admit card/answer key (30 din), admission (60 din), scheme/yojana (umar ki seema nahi).
- 10 hub page (latest jobs, results, admit card, answer key, admissions, schemes, last-date, upcoming, today).
- lastmod = asli badlav (first-seen ya JSON-LD dateModified), build date kabhi nahi. Naya lastmod pehle.
- Expired job: page online, noindex,follow, "closed" banner + similar jobs (clean_pages), sitemap me nahi.
- 90 din se purane result/admit card/answer key/admission `sitemap-jobs.xml` se bahar (page online + indexable, delete/noindex nahi).

## Numbers (local build, 2026-12-22)
| | pehle | baad me |
|---|---|---|
| sitemap-jobs + jobs-new | 6,805 | 4,799 (2,219 + 2,580) |
| sitemap-priority (naya) | - | 2,756 (job 2,154, result 344, admission 118, admit 77, answer key 16, scheme 47) + 10 hub |
| purane notice pages sitemap se bahar | 0 | 1,824 |
| 404 slug (bina 301/410) | 1,036 | 0 (63 -> 301, 973 -> 410) |
| sitemap URL jo 404/301/410/noindex | 0 (live sample 7,427/7,445 = 200, baaki 18 timeout) | 0 |

## Crawled-not-indexed (1,040): kya dikha
GSC URL list API se aati hai (credentials chahiye), isliye local proxy: thin page pehle se `noindex,follow` (seo_crawl; bacha 1).
Duplicate heading: 1,031 job pages, par 814 pehle se canonical/redirect se kisi aur page par; asli duplicate 217 me se 20 "Quick Overview"
jode ab canonical par. Sabse bada bojh purane result/admit card/answer key ("About ABVMU Result 2026" jaise evergreen stub, 1.8K) tha jo
sitemap me crawl maang rahe the: ab sitemap se bahar. Agle export (`scripts/export_google_data.js`) ke baad type-wise phir naapo.

## Haath se
Agar GSC me "Not found" phir aaye: `python scripts/fix_orphan_urls.py --dry` (kitne naye), phir bina `--dry`; `python scripts/check_sitemap_urls.py`.

## 410 safai (GSC-clear par hi)
1. `.github/workflows/gsc-keep-list.yml` (haath se, Actions): `scripts/gsc_candidates.py` (old-source + last date 30+ din purani) -> `scripts/gsc_keep_list.js`: 16 mahine me koi impression/click = KEEP; baaki par URL Inspection, sirf "unknown to Google / crawled|discovered - currently not indexed" clear. Artifact `gsc-410-report` (ginti + 10 sample).
2. Owner report dekhe, phir `python scripts/apply_gsc_410.py reports/gsc-410-report.json --yes`: `_gone_urls.txt` block, pipeline 410 + deploy se bahar + internal link hata + sitemap se bahar. File repo me.
3. Backlinks GSC API me nahi: check nahi hote (report note). GSC data na mile to kuch clear nahi.
