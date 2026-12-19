# Module: seo-guardian-checks (jaanch aur auto-fix)

Kaam: bane pages ko jaanchna. Kuch galti khud theek karta hai, kuch sirf report.

## Files

| File | Kaam | Kaun chalata | Safe to modify |
|---|---|---|---|
| `seo_guardian.py` | `checks/` ke plugins dhoondh kar chalana, safe fix likhna | auto-update (`--changed-only`), seo-guardian-fullscan (`--full-scan`) | careful: bade paimane par badlaav |
| `checks/__init__.py` | package marker | - | yes |
| `checks/_base.py` | plugin ka niyam (contract) + helpers | sab checks | careful |
| `checks/adapter_broken_links.py` | `check_broken_links.py` ko lapetna | guardian | careful |
| `checks/adapter_build_sitemaps.py` | `scripts/build_sitemaps.py` ko lapetna (check nahi, helper) | guardian | careful |
| `checks/adapter_expired_job.py` | `expire_jobs.py` ko lapetna | guardian | careful |
| `checks/adapter_jobposting_schema.py` | `heal_jobposting_schema.py` ko lapetna | guardian | careful |
| `checks/adapter_schema_dates.py` | `fix_schema_dates.py` ko lapetna | guardian | careful |
| `checks/adapter_slug_validate.py` | `scripts/validate.py` ko lapetna | guardian | careful |
| `checks/ai_marker_integrity.py` | AI block ke markers jode me | guardian | careful |
| `checks/heading_h1.py` | H1 gayab/dohra (sirf report) | guardian | yes |
| `checks/img_alt.py` | img alt (alt="" lagata hai) | guardian | yes |
| `checks/job_facts.py` | page par sirf asli tathya (report) | guardian | careful |
| `checks/jsonld_valid.py` | JSON-LD parse hota hai | guardian | yes |
| `checks/lang_hreflang.py` | `lang` aur hreflang | guardian | careful |
| `checks/meta_head.py` | title/description/canonical gayab ya dohra | guardian | careful |
| `checks/seo_policy.py` | schema page se match (fix `scripts/seo_pages.py` se) | guardian | careful |
| `checks/sitemap_sync.py` | sitemap vs disk | guardian | careful |
| `scripts/validate.py` | link, slug, blocked domain, page quality guard, shared files ke 301 links `[nav-redirect-links]` (sirf report) | auto-update, regen, guardian | careful |
| `scripts/seo_crawl.py` | **SEO system**: har indexable page (title/desc/canonical/ek h1/JSON-LD/expired JobPosting/301-404 links/orphan job/thin/dup title). `--fix` clean_pages chalata hai + dup title h1 se; `--report` -> `docs/SEO_REPORT.md` + `reports/seo_crawl.json` (validate.py padhta hai); `--fail` | auto-update (clean_pages ke baad), local_pipeline | **CRITICAL** |
| `scripts/home_redirects_to_gone.py` | `_redirects` ke `/jobs/x/ -> /` (soft-404) ko successor 301 ya `_gone_urls.txt` 410 banata hai; idempotent, `--dry-run` | haath se (validate.py error deta hai to) | careful |
| `scripts/local_pipeline.py` | CI ke build steps local par same kram me (scraper/push/ping nahi); `--no-gen` | haath se | yes |
| `scripts/verify_seo.py` | pipeline ki aakhri niyam jaanch | auto-update (soft) | yes |
| `scripts/seo_health_check.py` | live site jaanch; galti par run fail (email) | seo-health | yes |
| `.github/workflows/check_broken_links.py` | gayab slug par 301 likhna | check-broken-links | careful: `_redirects` likhta hai |
| `check_internal_links.py` | site-wide internal link jaanch | koi nahi (manual) | unused |

## Plugin contract (`checks/_base.py`)

Har `checks/<name>.py` me: `detect()` (page -> issues) aur `fix()` (page -> naya HTML ya None).
Global checks: `detect_global()` / `fix_global()`. `checks/` me nayi file turant chalne lagti hai.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `main()` | `seo_guardian.py` | files chuno, detect, heal, report | () -> None | `--changed-only` ya `--full-scan` | `discover_checks()`, `detect_all()`, `heal_file()` / workflows | pages, `seo_guardian_report.json` likhta hai | plugin error pakadta hai | careful | workflow summary |
| `discover_checks()` | `seo_guardian.py` | `checks/` ke modules load | () -> list | import by name | / `main()` | - | bad plugin skip | careful | - |
| `_safe_write()` | `seo_guardian.py` | fix sirf tab likho jab structure theek | path, html -> bool | `structural_ok()` | / `heal_file()` | disk | - | careful | - |
| `detect_global()` | `checks/sitemap_sync.py` | sitemap me bina page wala URL | () -> issues | disk walk | `_should_be_sitemapped()` / guardian | - | - | careful | - |
| `page_problem()` | `scripts/seo_health_check.py` | live page ki galti | url, html -> str | status, canonical, noindex | / `main()` | network | exit 1 | yes | seo-health run |
| `problems()` | `scripts/verify_seo.py` | page ke niyam toote? | html -> list | regex | / `main()` | - | - | yes | - |

## Dhyaan

- `scripts/validate.py` ka pehla check khali chalta hai (`jobs-index.json` dict hai, list maanta hai). KNOWN_ISSUES me.

## SEO system (2026-12-16)

Roz: `clean_pages.py` -> `build_sitemaps.py` -> `seo_crawl.py --fix --report` -> `validate.py` (report) -> commit -> IndexNow
(sirf badle URL) -> `validate.py --fail` (SEO gate, deploy ke baad; galti par run laal).
- CRITICAL (validate error): title/desc/canonical gayab, h1 != 1, JSON-LD invalid, expired JobPosting indexable,
  internal link 301/404, indexable job page orphan. Warning: title > 70, desc > 165, dup title, thin (< 250 shabd).
- Auto-fix: `seo_pages.fix_links` (301 -> final, mara link -> text), `fix_title` (TITLE_MAX 70), `fix_description`
  (DESC_MAX 160), `one_h1`; crawler `fix_dup_titles` (har page ka apna h1).
- validate.py `[seo-system]`: crawl critical, `/jobs/` -> homepage 301, ek source ke 2 redirect target.

### seo_crawl.py update (2026-12-17)
- Title length `html.unescape` ke baad (`&amp;` = 1 akshar).
- `tail_titles()`: duplicate title jinke h1 sirf aakhir me alag ("... Pre Exam Date"/"... Postponed"): shared hissa chhota, ant rakha.
- `fix_thin()`: thin job page (< 250 shabd) par `noindex,follow` + `<!--TSJ_THIN-->`; page bada ho to marker meta wapas hat jata hai.
- `jp_no_validthrough`: jin pages par notice me pakki last date nahi ("within 30 days") unpar validThrough nahi banta (nakli data nahi); warning info hai.

- 2026-12-19: `seo_guardian.py` per-file loop ab `_check_one()` + fork Pool (env `GUARDIAN_WORKERS`, 1 = single core); global checks pehle jaise ek process me.
