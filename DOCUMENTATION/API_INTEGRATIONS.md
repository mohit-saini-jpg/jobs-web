# API_INTEGRATIONS: bahar ki services

Secret ki value kabhi mat likho. Sirf naam. Owner GitHub Secrets / Vercel env me daalta hai.

| Service | Kaam | Code | Secret / env naam | Kahan set |
|---|---|---|---|---|
| FreeJobAlert, education site | job data scrape | `scraper/` | - | - |
| 3 sarkari sites | SR data scrape (PC se) | `scraper_sarkari.py` | - | - |
| Groq (LLM) | PDF se tathya, chat | `scripts/extract_facts.py`, `api/chat.js` | `GROQ_API_KEY`, `GROQ_API_KEY_FACTS` | GitHub, Vercel |
| Tavily | chat web search | `api/chat.js` | `TAVILY_API_KEY` | Vercel |
| Google Indexing API | naye URL bhejna | `.github/workflows/google-index-submit.js` | `GOOGLE_INDEXING_SA_JSON` | GitHub |
| Search Console API | index status | `.github/workflows/gsc_check_index_status.js` | `GOOGLE_INDEXING_SA_JSON` | GitHub |
| GA4 / GSC export | reports (haath se) | `scripts/export_google_data.js` | `SA_JSON`, `GA4_PROPERTY_ID` | local |
| IndexNow (Bing/Yandex) | ping | `.github/workflows/indexnow-ping.js` | `INDEXNOW_KEY` | GitHub |
| Firebase FCM | push notification | `.github/workflows/send-fcm.js`, `tsj-push.js` | `FIREBASE_SERVICE_ACCOUNT_JSON` | GitHub |
| Telegram | channel post, lead alert | `social_autopost.py`, `api/submit-lead.js` | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_USERNAME`, `TELEGRAM_ADMIN_CHAT_ID` | GitHub, Vercel |
| Supabase | VLE + leads DB, auth | `vle/`, `api/` | URL + anon key `config.json` (public) | - |
| Cloudinary | VLE media | `api/vle-upload-signature.js`, `api/vle-delete-media.js` | `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Vercel |
| GitHub API | workflow dispatch | `api/cron/trigger.js`, `.github/workflows/punctual_dispatcher.py` | `GITHUB_DISPATCH_TOKEN`, `CRON_SECRET`, `GITHUB_TOKEN` | Vercel, GitHub |
| Vercel API | purane deploy mitana | `scripts/vercel_cleanup.py` | `VERCEL_TOKEN` | GitHub |
| Lighthouse CI | speed | `.github/workflows/lighthouse.yml` | - | - |

## Apne API endpoints (Vercel functions)

| URL | File | Kaun bulata |
|---|---|---|
| `/api/chat` | `api/chat.js` | `tsj-chat.js` |
| `/api/submit-lead` | `api/submit-lead.js` | `job-form-widget.js` |
| `/api/submit-custom-request` | `api/submit-custom-request.js` | custom request form |
| `/api/jfw-status` | `api/jfw-status.js` | `job-form-widget.js` |
| `/api/vle-upload-signature` | `api/vle-upload-signature.js` | `vle/vle-dashboard.js` |
| `/api/vle-delete-media` | `api/vle-delete-media.js` | `vle/vle-dashboard.js` |
| `/api/cron/trigger` | `api/cron/trigger.js` | bahar ki cron service |
| (har bina file URL) | `api/old-url.js` | `vercel.json` ka aakhri rewrite |
