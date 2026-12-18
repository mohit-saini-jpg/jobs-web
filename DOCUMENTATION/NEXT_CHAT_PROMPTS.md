# Next chat prompts (detail page layout + human text)

Ye file naye chat ke liye hai. Analysis 2026-12-15 ko live site (mobile 375px) par kiya gaya. Naye chat me
dobara analysis mat karo: yahi file padho, phir kaam karo. Har chat me sirf EK prompt chalao.

## A. Live analysis (2026-12-15)

Sab detail pages `/jobs/<slug>/` par hain aur ek hi template use karte hain: `generate_all.py:build_detail_page`.

### Sab pages ki common dikkatein (pehli screen, 812px)
- Content se pehle ~600px chali jaati hai: app banner, header, breadcrumb, H1, "Reviewed by", 4 fact box,
  badges aur share row. Asli info pehli screen me lagbhag nahi dikhti.
- Har type me 4 fact box same hain: Vacancies / Last Date / Apply Mode / Location. Result, admit card aur
  education pages par ye galat ya khaali dikhte hain, jaise "Last Date —", ya result page par 2025 ki application date.
- Badges wahi info dobara dikhate hain jo fact box me hai ("HARYANA HARYANA", "India", "Online"). Share row
  ek poori line le leti hai.
- Section order har type me same hai: Fee → Age → Vacancy → How to Apply → Links. Result/Admit/Answer Key
  page par asli link (download/check) neeche 41-54% par aata hai.
- 2-column tables me label column bahut chauda hai aur icons ki wajah se rows lambi ho jaati hain.
- Date format mixed hai: `2026-12-16`, `16-11-2026`, `15.12.2026`, `26/06/2025 upto 11 PM`.
- Last date nikal chuki ho to bhi "Closed" nahi likha aata, date sirf laal dikhti hai.
- Location aksar "India" dikhti hai, jabki data me district/state hota hai.
- Fixed (2026-12-15): badge me "SR Result / SR Latest Jobs" (source ka code) dikh raha tha.

### Har type ke liye: upar sabse pehle kya dikhe (user ka sawal)
| Type (section) | Fact box (max 4) | Pehla button | Uske baad |
|---|---|---|---|
| Latest Job / Notification / State job (FJA) | Last Date (+ X din baaki / Closed), Total Post, Qualification (short), Age | Apply Online + Notification PDF | Fee, vacancy table, salary, selection |
| Admit Card | Exam Date, Admit Card Date, Exam City Slip date, Post | Download Admit Card | Kya chahiye (Reg No/DOB), exam day instructions |
| Result | Result Date, Exam Date, Total Post, Next Step (DV/Interview date) | Check Result | Cutoff/merit table, kaise check kare |
| Answer Key | Answer Key Date, Objection Last Date, Objection Fee, Exam Date | Download Answer Key + Raise Objection | Kaise objection kare, result kab |
| Admission | Course, Last Date, Fee, Entrance Exam Date | Apply Online | Eligibility, seats, exam pattern |
| Offline Form | Last Date (receipt), Total Post, Fee mode (DD/IPO), Qualification | Form PDF Download | Bhejne ka address (box me), enclosures list |
| Upcoming Job | Expected Notification, Expected Post, Qualification, Age | Notify me / Official site | Pichhli bharti ki details (andaza likh ke) |
| Education (state: result / time table / date sheet) | University, Course/Semester, Notice Date, Type (Result/Date Sheet) | Direct Link / PDF | Notices table, kaise check kare |
| Govt Scheme / Yojna | Benefit, Kaun le sakta, Last Date, Mode | Official Apply/Status link | Documents, steps (abhi page bahut chhota hai, ~650 chars) |
| Today Updates / CSC PDF / CSC Link | Kya hai, Date | Download / Open link | Short steps |

### Text ki dikkatein (AI jaisa lagta hai)
- Education page par template headings bhari padi hain: "Expert Analysis", "Who Should Check", "What To Do Now",
  "Cutoff & Merit", "Next Stage Details", "Next Steps". Har page par yahi aati hain aur kuch naya nahi batati.
- Upcoming page par duplicate sections hain: "Exam Pattern" 2 baar, "Details / Overview / Job Overview" teeno.
- Overview table me label galat: "Post Name | Last Date" (offline form page).
- Heading pattern "<Title> : Important Dates & Timelines" har section me poora title dohraata hai.

## B. Prompt 1 (naya chat): compact layout

```
Kaam: job detail page ka compact layout. Sirf generator badlo: generate_all.py:build_detail_page
(+ uske helpers). Pehle DOCUMENTATION/NEXT_CHAT_PROMPTS.md section A padho, dobara analysis mat karo.
Goal: mobile 375px par pehli screen me us type ki 4 sabse zaroori facts + pehla button dikhe (table A).
Steps:
1) content type pehchaano (category + title words): job, admit, result, answer_key, admission,
   offline, upcoming, education, scheme, update.
2) type-wise fact box (4) + pehla CTA. Khaali fact (—) mat dikhao; agla fact lo.
3) Last date: "X din baaki" / "Closed" chip. Dates ek format: DD-MM-YYYY.
4) Badges hatao jo fact box dohraate hain; share row chhoti icons line, H1 ke saath.
5) Section order type-wise (Result/Admit/Answer Key me link section upar).
6) 2-col tables: label column max 38%, icons hatao, padding kam.
Limit: purane URL, schema/JSON-LD, slug mat chhedo. Bana HTML haath se mat badlo.
Test: 10 sample type ke page generate karke (sirf un slugs ke liye) mobile screenshot; scripts/validate.py.
Docs: MODULES/<x>.md, CHANGELOG, AI_HANDOVER; validate_docs 0 errors. Phir commit + push.
```

## C. Prompt 2 (naya chat): human-written text

```
Kaam: detail pages ka text human jaisa banao. Pehle DOCUMENTATION/NEXT_CHAT_PROMPTS.md section A
("Text ki dikkatein") padho. Sirf generator/source script badlo.
1) generate_all.py me template headings/paragraphs dhundo (grep "Expert Analysis", "Who Should Check",
   "What To Do Now", "Next Steps", "Cutoff & Merit"). Jo section data se kuch naya nahi batata, use hatao.
   Jo rakhna hai, uska text sirf asli data se bane (date, post, fee), general gyaan nahi.
2) Duplicate sections (Exam Pattern x2, Details/Overview/Job Overview) ek karo.
3) Headings chhoti: "Important Dates" (poora title dohrana nahi).
4) Overview table ka galat label ("Post Name | Last Date") theek karo.
5) Ek hi page par repeated sentence pattern (har section ek hi tarah shuru) hatao.
Rule: nakli data nahi; salary/date sirf data se. Source site ka naam/link nahi (strip_source_promo guard).
Test: 5 type ke page generate karke text padho; scripts/validate.py. Docs update, commit + push.
```

## D. Token bachao (dono chats ke liye)
- Is file ke alawa sirf `generate_all.py` ke relevant functions padho (`grep -n "def "`, line range).
- Poori site mat banao: jo function/flag ek slug ke liye page bana sake, wahi chalao.
- Screenshots 0.5 scale; text check ke liye `get_page_text` / JS se headings list.

## Prompt 3 — SEO pending + social profiles (2026-12-17)

```
Repo: C:\Users\Best\Documents\GitHub\jobs-web-live (live: mohit-saini-jpg/jobs-web). Pehle CLAUDE.md, AI_HANDOVER.md (Latest update + Pending) aur docs/SEO_REPORT.md padho.
Rule: sirf generator/source script badlo, bana HTML haath se nahi. Nakli data nahi. Purane URL na todo. data/slug-registry.json mat chhedo. Token kam.
Ho chuka: Vercel me GROQ_API_KEY daal di. Bluesky + Telegram auto-post chal raha hai. Bing + Yandex me site judi.

1) CI: latest "Auto Update Jobs" run dekho (gh run list -R mohit-saini-jpg/jobs-web -w auto-update-jobs.yml). SEO gate (validate.py --fail) pass ho. Fail ho to root cause fix (KNOWN_FIXES pehle grep).
2) Homepage par "Latest Jobs New" card abhi bhi live hai: kaun likhta hai dhundho (generate_all + post-steps), source me hatao.
3) validate.py warning: index.html ke 38 link 301 se jaate hain (e.g. /state/gujarat/) — kahan se aate hain, source me final URL karo.
4) docs/SEO_REPORT.md warnings kam karo: dup titles (~324), jp_no_validthrough (149: last date data se aaye), title_long (48), thin_job (33: noindex,follow ya content), title_cut (17).
5) Purane pending: validate.py slug check; generate_all.py walk-through doc.
6) Social profiles: main browser me Facebook, Instagram, YouTube, X, LinkedIn, Pinterest, Quora, Medium ke pages kholunga. Har ek check + fix: naam "Top Sarkari Jobs", website https://www.topsarkarijobs.com, same bio, logo/cover, category, contact. Koi kami ho to theek karo. Site ke footer/Organization schema `sameAs` me in profiles ke URL jodo (generator/source me).
   Mastodon login karun to use bhi auto-post me jodo (secrets MASTODON_INSTANCE, MASTODON_TOKEN — main khud daalunga).
7) Test: validate.py 0 errors, seo_crawl 0 critical, py_compile, node --check. Docs sync (CLAUDE.md). Commit, origin/main merge, push (gh auth switch -u mohit-saini-jpg -> push -> gh auth switch -u labnearmecom-ux).

Main khud: blocked Vercel account (har commit par "Account is blocked.") me login karke uska jobs-web project Settings -> Git -> Disconnect ya Delete.
```

## Common header (Prompt 4-7 ke upar lagao)

Repo: C:\Users\Best\Documents\GitHub\jobs-web-live (live: mohit-saini-jpg/jobs-web). Pehle CLAUDE.md, AI_HANDOVER.md (Latest update + Pending), phir sirf relevant DOCUMENTATION/MODULES doc.
Rule: sirf generator/source script badlo, bana HTML haath se nahi. Nakli data nahi. Purane URL na todo (badle to 301). data/slug-registry.json mat chhedo. Token kam.
Test: validate.py --fail 0 errors, seo_crawl 0 critical, py_compile, node --check, validate_docs 0. Docs sync. Commit, origin/main merge, push (gh auth switch -u mohit-saini-jpg -> push -> gh auth switch -u labnearmecom-ux).

## Prompt 4 — Upcoming jobs: sarkarinetwork hatao, apna filter (2026-12-18)

1) `scraper_sarkari.py` se sarkarinetwork.com ka UPCOMING_JOBS scrape hatao (doc: MODULES/scraper-sarkari.md, `sn_scrape_listing(SN_UPCOMING_URL...)`). Jo upcoming HTML pages ban chuke hain wo waise hi rahein (jaise OFFLINE_FORM ke saath kiya tha: page/URL zinda, sirf naya scrape band).
2) Upcoming section (homepage card + /section/upcoming-jobs/ page) ab saari jobs se filter ho: jo job abhi start nahi hui (apply start date future me / "coming soon" / notification aane wali). Sirf real date/data se, andaza nahi. Jinki apply date aa gayi wo upcoming se nikal kar normal list me.
3) Offline form ki tarah: agar upcoming job ka data adhura hai to bhi card/page par dikhe (jo hai wo), khaali na rahe.

## Prompt 5 — Homepage manual sections: fast live + admin panel (2026-12-18)

Homepage ke section card "Govt Scheme & Yojna", "Today Updates", "Important CSC PDF", "Important CSC Link" owner `dailyupdates.json` me haath se bharta hai. Dikkat: JSON edit mushkil, live hone me der (poora build/deploy).
Banao: aisa system jisme owner form se item jode/hataye aur site par turant (bina rebuild) dikhe. Pehle se admin panel hai: https://www.topsarkarijobs.com/vle/admin/ (`vle/vle-admin.js`, Supabase Auth + `admin_users` allow-list, `site_settings` table). Usi me naya tab/page jodo (Supabase table, RLS: sirf admin likhe, sab padhein). Homepage JS ye sections Supabase se padhe; fallback `dailyupdates.json` (SEO/no-JS ke liye build me bhi). Owner ko batao admin kaise bane (SQL). Secrets/keys file me nahi.

## Prompt 6 — /state/ aur /education/ list design (2026-12-18)

https://www.topsarkarijobs.com/state/ aur /education/ par abhi lambi list hai ("Andhra Pradesh Government Jobs 2026", "50 Posts"). Proper card grid banao: state ka naam bada, saaf lage ki andar list hai (jaise "55 jobs", "Dekho ->"), mobile par 2 column, desktop 3-4. Education me "Posts" ki jagah sahi shabd (updates) aur naam "<State> Education Updates" saaf. "Other All India ..." alag group me. Generator (`generate_all.py` listing page ka function, grep) badlo, HTML nahi. SEO: H1, links, schema same rahein.

## Prompt 7 — /category/study/ qualification cards (2026-12-18)

https://www.topsarkarijobs.com/category/study/ par har qualification group (Below 10th, 10th & 12th, ITI/Diploma, Graduate...) ka card theek karo: qualification chips ek size, saaf count badge, wrap sahi, mobile par toota na lage. Group ka lamba description text user ko na dikhe par Google padh sake: visually-hidden (sr-only class, `display:none` nahi) ya `<details>` collapsed. Source: generator / `Qualification_Wise_Jobs.json` banane wala code (generate_all.py ~9832, grep) aur page ka template/CSS.
