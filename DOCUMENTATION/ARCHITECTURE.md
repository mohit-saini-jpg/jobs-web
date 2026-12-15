# ARCHITECTURE

Static job site. Koi server-side database page nahi banata: Python script HTML files banati hain,
GitHub par commit hoti hain, Vercel unhe waise hi serve karta hai.

## Data se page tak

```
GitHub Actions 00:07 UTC: scraper/scraper_unified_fja.py + scraper/scraper_education.py --+
Owner ka PC: scraper_sarkari.py -> merged_sarkari_data.json -> push -> merge-sr ----------+
                                                         scraper/scraper_merge.py          v
                                                   Complete_Jobs_Full_Data.json
                                                              v
          auto-update-jobs.yml: generate_all.py + ~20 sudhaar scripts (page-fixers, sitemap)
                                                              v
                             commit "Auto v..." on main -> Vercel deploy (vercel-ignore.js decides)
                                                              v
   baad me bhi HTML badalta hai: scripts/extract_facts.py, patch_ai_html.py, seo_guardian.py
```

Detail order: `CODE_MAP.md` section 2. Module detail: [MODULES/](MODULES/).

## Teen hisse

1. **Build (Python, GitHub Actions)**: [scrapers](MODULES/scrapers.md) -> [generator](MODULES/generator.md)
   -> [page-fixers](MODULES/page-fixers.md) -> [seo-guardian-checks](MODULES/seo-guardian-checks.md)
   -> [sitemaps-indexing](MODULES/sitemaps-indexing.md). Schedule: [workflows](MODULES/workflows.md).
2. **Serve (Vercel)**: static files + [vercel-server](MODULES/vercel-server.md) (`middleware.js` 301/410, `api/` functions).
3. **Browser**: [frontend-js](MODULES/frontend-js.md), [tools](MODULES/tools.md),
   [vle-supabase](MODULES/vle-supabase.md), [social-notifications](MODULES/social-notifications.md).

## Pakki baatein (architecture)

- URL stable: `data/slug-registry.json` aur `data/job-first-seen.json` slug aur date pakke rakhte hain.
- Purane URL: `_redirects` (301) aur `_gone_urls.txt` (410) -> JS maps -> `middleware.js`.
- Ek page ko kai scripts likhti hain (CODE_MAP 4.1). Aakhri likhne wala jeetta hai.
- Vercel par build nahi; isliye `.min.js` aur maps repo me bane hue commit hote hain.
- Repo public hai: data, reports, secrets repo me nahi.
