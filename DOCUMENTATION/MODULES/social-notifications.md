# Module: social-notifications (Telegram + push)

## Files

| File | Kaam | Kaun chalata | Safe to modify |
|---|---|---|---|
| `run_social_autopost.py` | entry point (generator import nahi karta) | social-autopost (har 3 ghante) | careful |
| `social_autopost.py` | Telegram post; `posted_jobs.txt` se dohra post rokna | `run_social_autopost.py` | careful: dohra post |
| `scripts/sync_social_profiles.py` | `data/social-profiles.json` ke profile URL static pages ke Organization `sameAs` me (generate_all.py wahi JSON padhta hai); `--check` | haath se, profile badle tab | yes |
| `.github/workflows/send-fcm.js` | Firebase push bhejna | send-push-notification | careful |
| `tsj-push.js` | browser me push permission, local rotation | kuch pages | careful |
| `send-notification.js` | purana FCM sender | koi nahi | unused |

Secrets (sirf naam): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_USERNAME`, `FIREBASE_SERVICE_ACCOUNT_JSON`.

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `autopost_new_jobs()` | `social_autopost.py` | naye jobs Telegram par | jobs -> int | posted list check | `post_to_telegram()`, `_mark_as_posted()` / `run_social_autopost.py` | network, `posted_jobs.txt` likhta hai | error par skip | careful | run log |
| `get_own_site_url()` | `social_autopost.py` | apni site ka link (source site ka nahi) | job -> url | slug | / post | - | - | careful | - |
| `initFCM()` | `tsj-push.js` | Firebase messaging chalu | () -> None | SW register, token | `regSW()`, `getToken()` / load | network | - | careful | browser |


## Bluesky + Mastodon (2026-12-17)
- `social_autopost.py`: `post_to_bluesky()`, `post_to_mastodon()` — Telegram jis job ko post kare usi ko yahan bhi (ek hi `posted_jobs.txt`).
- Secrets (owner daale, naam hi): `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD`, `MASTODON_INSTANCE`, `MASTODON_TOKEN`. Na ho to chupchap skip.
- RSS: `feed.xml` (`scripts/build_rss.py`) — Feedly/IFTTT/Blogger jaise tools naye job apne aap utha sakte hain.
