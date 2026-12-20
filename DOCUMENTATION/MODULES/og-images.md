# Share (OG) images

Har public page ka apna 1200x630 JPEG (WhatsApp/Facebook/X/Telegram/LinkedIn preview).

## Flow
`scripts/og_images.py`: sitemap + internal links -> built HTML se type/facts -> `scripts/og_template.py` (Playwright Chromium, Hindi shaping ke liye) -> images branch `og-images` (1 commit, purani history nahi) -> page ke `og:image`/`twitter:image` tag badalta hai, sirf tab jab image branch me ho.
`/og/<file>` = `vercel.json` rewrite -> raw.githubusercontent.com. Images `main` me commit nahi hoti (Vercel storage bachti hai).
Pipeline step "Share images": `auto-update-jobs.yml`, `generate-static-pages.yml` (fail ho to purane tag rehte hain).

## Type kaise tay hota hai
Breadcrumb (JSON-LD ya dikhne wala, jo lamba ho) -> badge -> H1; listing pages route se. `/jobs/<slug>/` slug se kabhi nahi. Tay na ho to `generic_update`.

Sirf images banani ho: Actions -> "OG images" (`.github/workflows/og-images.yml`).

## Commands
```
python scripts/og_images.py inventory                            # og-out/og-inventory.csv
python scripts/og_images.py build --url <URL> --force            # ek page, local og-out/
python scripts/og_images.py build --force --publish --inject     # sab dobara
python scripts/test_og_images.py                                 # tests + og-out/contact.jpg
```
Test file: `scripts/test_og_images.py`; owner ke 12 URL mapping: `scripts/og_owner_urls.tsv`.
Design badlo to `TEMPLATE_VERSION` badhao. Image naam me content hash hai: data/design/presenter/logo badle to naya naam, deleted page ki image agle publish me hat jaati hai (badli hui image ek run tak rehti hai).
Presenters: `assets/og/presenters/` (+ manifest), font `assets/og/fonts/`. Blog post ka haath se bana cover waisa hi rehta hai.

## Social cache refresh
- Facebook / WhatsApp: developers.facebook.com/tools/debug -> URL -> "Scrape Again". WhatsApp purane chat me purana preview rakhta hai.
- LinkedIn: linkedin.com/post-inspector
- Telegram: @WebpageBot ko URL bhejo
- X: naya post draft karke card dekho (official validator preview band hai)

Local git me ye branch download nahi karni: `git config --add remote.origin.fetch '^refs/heads/og-images'`.
- 2026-12-20: OG design v3 (local, owner approval baaki): safed header me bada logo/naam, bada title, 2 bade fact box, bada character; sirf narrow pose wale presenters (width <= 1.15*height).
- 2026-12-20: OG content type-wise (Result Declared/Admit Card Released/कुल पद/अंतिम तिथि, walk-in, syllabus, state hub, Page N) + status pages ke og/twitter title-description, og:image:type. TEMPLATE_VERSION 4. Approval baaki.
