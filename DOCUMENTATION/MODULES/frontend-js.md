# Module: frontend-js (browser me chalne wala JS)

Page HTML static hai; ye JS header/footer, menu, search, cache, chat, form lagata hai.
**Zaroori:** `script.js`, `smart-search.js`, `seo-engine.js` badlo to `.min.js` dobara banana
padta hai (sirf manual full regen me terser se). `index.html` min wali file leta hai.

## Files

| File | Kaam | Kahan lagta | Safe to modify |
|---|---|---|---|
| `script.js` (-> `script.min.js`) | homepage + purane listing pages | `index.html` | careful |
| `smart-search.js` (-> `smart-search.min.js`) | search dropdown | `index.html` | careful |
| `seo-engine.js` (-> `seo-engine.min.js`) | browser me SEO tags | kuch root pages | careful |
| `tsj-init.js` | header lagana | lagbhag saare pages | **careful: har page** |
| `tsj-quick-view.js` | listing cards ka "Quick View" popup (linked page se facts) | listing pages (dusra session hata raha hai) | yes |
| `tsj-footer-init.js` | footer lagana | saare pages | careful |
| `tsj-config.js` | static page config | saare pages | careful |
| `tsj-menu.js` | mobile/desktop menu | saare pages | careful |
| `faq-init.js` | FAQ accordion | detail pages | yes |
| `job-form-widget.js` | "Form Filling Request" widget -> `api/submit-lead.js` | job pages | careful: leads |
| `tsj-chat.js` | AI chat widget -> `api/chat.js` | tools, kai pages | careful |
| `tsj-version.js` | version check, update toast | kai pages | careful: cache |
| `sw.js` | service worker (cache) | saari site | **careful: purana content atak sakta hai** |
| `data/sw.js` | sw ki purani copy | - | careful |
| `cache-manager.js` | client cache | kai pages | careful |
| `pwa-install.js` | PWA install button | kai pages | yes |
| `analytics.js` | GA4 | root pages, all-jobs | careful |
| `perf-ultra.js` | lazy load | 2 pages | yes |
| `universal-renderer.js` | browser me detail render (purane pages) | purane detail pages | careful |
| `preferred-source-renderer.js` | "Preferred source" card render | purane pages | careful |
| `govt-services/script.js` | CSC services page | `govt-services/` | yes |
| `site-mobile-zoom.js` | mobile zoom control | `tsj-menu.js` se | yes |
| `scripts/google-crawler-secure-schema.js` | fallback JobPosting | 1 page | careful |

Templates: `header.html`, `footer.html` (JS se har page me). CSS: `styles.css`,
`styles-detail.css`, `page-design.css`, `homepage.css`, `critical.css`.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `doSearch()` | `smart-search.js` | query par results | query -> None | `scoreItem()` rank | `detectQueryType()` / input event | DOM | - | careful | browser |
| `resolveJobUrl()` | `smart-search.js` | job ka asli URL (slug) | job -> url | `canonicalSlug()` | / results | - | - | careful: slug match | - |
| `initMenu()` | `tsj-menu.js` | menu chalu | () -> None | offcanvas, dropdown | `openMenu()` / page load | DOM | - | careful | browser |
| `sendMessage()` | `tsj-chat.js` | chat sawal bhejna | text -> None | local BM25 search, phir `api/chat.js` | `localSearch()` / UI | network, IndexedDB | - | careful | browser |
| `checkVersion()` | `tsj-version.js` | naya version? cache saaf | () -> None | `version.json` fetch | `clearAllCaches()` / load | network, cache | - | careful | - |
| `networkFirstHTML()` | `sw.js` | HTML pehle network se | request -> Response | fallback cache | / fetch event | cache | offline fallback | careful | - |
| `init()` | `job-form-widget.js` | widget lagana (switch on ho to) | () -> None | `api/jfw-status.js` check | `render()` / load | network, DOM | - | careful | - |
