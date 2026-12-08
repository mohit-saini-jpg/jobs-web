# Workflows: kaun kya karta hai aur kisse juda hai

Samay IST me hai. GitHub free schedule aksar der se chalta hai.

## Rozana ki kadi

```
05:37  Scraper (FJA + Education)  --> Complete_Jobs_Full_Data.json
                                        |
PC se SR upload --> Merge SR -----------+
                                        v
07:00  Auto Update Jobs  --> saare pages, sitemap, version banata hai ("Auto v..." = deploy)
                                        |
                                        +--> Check Broken Links --> _redirects
09:30  AI Content Enrichment  --> job pages me AI section likhta hai
         (Expert Analysis, Who Should Apply, Preparation Tips, Salary Insights,
          Job Profile, Selection Strategy, FAQ)
                                        |
13:00  AI HTML Patcher (Enrichment ke baad)
         1. purana step: patch_ai_html.py
         2. naya step: official PDF se salary, address, PIN aur unke sawal-jawab
13:30  SEO Guardian full scan --> galtiyan theek, clean_pages
14:00  Google Indexing API    --> naye URL Google ko bhejta hai
14:30  Search Console check   --> kaunse URL index hue
```

Alag se: Telegram post (har 3 ghante), job notification (09:30 se 23:20),
SEO health check (09:00). Punctual Dispatcher subah 05:30 se 15:30 tak har 5 minute
dekhta hai ki koi rozana wala kaam chhoot to nahi gaya.

## Sirf haath se chalne wale

| Workflow | Kaam |
|---|---|
| Generate Static Pages (Full Regen) | poori site dobara banata hai |
| Delete Old Pages | purane pages mitata hai (soch kar chalayein) |
| Rebuild Section Data | section data emergency me |
| Fix Duplicate Overview/FAQ | ek baar wali safai |
| Google Index Manual / Diagnose | indexing jaanch |
| Lighthouse | speed report |

`Send Push Notifications` sirf haath se kiye gaye data push par chalta hai
(bot ke push se doosre workflow shuru nahi hote). Aakhri run 15 October.

## AI HTML Patcher ke baare me

Live site par dikhne wale AI section `AI Content Enrichment` (`ai_html_enricher.py`)
likhta hai, Patcher nahi. Patcher ka purana step (`patch_ai_html.py`) AI data
`Complete_Jobs_Full_Data.json` me dhoondhta hai, jahan wo nahi hota, isliye dekhe
gaye run me 0 page badle.

## Haal (8 December 2026)

- Scraper: 5 December ke baad safal nahi (60 minute limit). Fix: 150 minute.
- Auto Update `qualification/` ke naye pages commit nahi karta tha (sitemap me 404). Theek.
- Auto Update ki time limit 25 se 60 minute.
- Enrichment pehle ki tarah dono AI model use karta hai. `GROQ_API_KEY_FACTS` na ho to Patcher ke
  PDF step ko kam limit milti hai.
- Patcher ka commit alag deploy nahi karta; uske pages agle Auto Update ke saath live hote hain.
- Scraper ke dauran SR upload aaye to ab dono ka data bachta hai.
- Notification: har 10 minute set hai, din me lagbhag 2 baar chalta hai.
- AI Salary Insights: kuch pages par anuman wali salary. Wajah: page ke schema me
  default salary (21700-69100) thi, jise AI ne sach maana.
- Groq: Enrichment din ki free limit lagbhag poori leta hai. Patcher ke liye
  `GROQ_API_KEY_FACTS` secret alag rakhein.

## Band workflow

`docs/google-data-export.yml.txt`: har hafte GSC/GA4 data nikalna. Chalu nahi hai. Repo public hai, isliye data bhi public ho jayega.
