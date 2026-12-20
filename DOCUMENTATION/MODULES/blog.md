# Module: blog (content/blog -> /blog/)

Kaam: `scripts/build_blog.py` Markdown posts se blog pages banata hai. Posts AIOS (owner ka local system) commit karta hai.

## Files

| File | Kaam |
|---|---|
| `scripts/build_blog.py` | renderer (sirf stdlib, koi naya package nahi) |
| `scripts/test_build_blog.py` | tests; sab temp folder me |
| `content/blog/<slug>.md` | ek post (abhi folder nahi hai = blog band, kuch nahi banta) |

Output: `/blog/<slug>/`, `/blog/` + `/blog/page/N/` (10 per page, naya pehle), `/blog/category/<cat>/`,
sitemap-blog.xml (+ `sitemap-index.xml` me entry; `scripts/build_sitemaps.py` file hone par use rakhta hai).

## Post format

File ka naam hi URL hai: a-z, 0-9, single hyphen (`page`, `category` mana).

```
---
title: SSC CGL 2026: apply kaise karein
meta: 120-155 akshar ka description
date: 2026-12-19
updated: 2026-12-20
schema: Article            # news ke liye NewsArticle
category: How to Apply     # na ho to pehla tag
tags: [SSC, Apply Online]
image: cover.jpg           # content/blog/ ki file (png/jpg/webp, <=3 MB), ya /path, ya https URL
image_alt: banner ka varnan
sources:
  - https://ssc.gov.in/notice
  - title: Official notice
    url: https://ssc.gov.in/pdf
related_jobs:
  - job-slug               # ya /jobs/job-slug/
---
Markdown yahan.
```

Zaroori: `title`, `meta`, `date`. Front matter YAML ka chhota hissa hai: `|`/`>` multi-line nahi.

Markdown: headings (`#` bhi h2 banta hai), paragraph, list, table, quote, code, `---`, bold, italic,
link, image. Raw HTML text ban kar dikhta hai.

`## FAQ` ke `###` sawal-jawab se FAQPage schema banta hai (section ki `Source:` line jawab me nahi jati).

Job guide (front matter me `h1` ho, AIOS blog v4): `lang="hi"`, H1 = title, `exam` se breadcrumb Home > Jobs > Exam,
`author` (schema Person), `published_at`/`updated_at` time ke saath, `chips` + `countdown` (list, `{n}` din),
`buttons` (JSON), `changes` box byline ke neeche, sirf H2 ka contents, `tools` (age calculator relaxation ke saath,
yogyata checklist), .gov.in/.nic.in links `rel="noopener noreferrer"`, baaki `noopener nofollow`.

## Suraksha

- Sab text escape; link sirf http/https, `#`, ya site ke andar `/path`. `javascript:`, `data:`, `//host` hat jaate hain.
- Andar ka link 404 ho to sirf text; redirect ho to naya address (SEO gate `link_404`/`link_301` se bachav).
- Kharab file: `SKIPPED <file>: <wajah>` stderr me, baaki chalti hain, exit 0.
- `/blog/` ke bahar kuch nahi likhta (siway sitemap-blog.xml aur index entry). Delete kuch nahi karta.

## Dhyaan

- Post hataane/category badalne se purana HTML disk par rehta hai (haath se hatana owner ka faisla);
  purane pagination pages bhi.
- Kharab edit wali post index/sitemap se bahar ho jaati hai, purana page live rehta hai.
- `content/blog/**` ka push `build-blog.yml` chalata hai: wahi pages banakar `main` par push karta hai, phir Vercel deploy.
- Header/footer/CSS: `generate_all.py` ke `_LIGHT_HEADER_NAV`/`_LIGHT_FOOTER_NAV` text se padhta hai (import nahi).

Test: `python scripts/test_build_blog.py`. Local build: `python scripts/build_blog.py --content <temp folder>`.

- Workflow: `.github/workflows/build-blog.yml` (content/blog push par pages bana kar commit).
