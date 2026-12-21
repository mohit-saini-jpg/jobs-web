# Module: vercel-server (hosting, redirects, API)

Vercel par build nahi hota: repo ki files waise hi serve hoti hain. Vercel pehle file dhoondta hai.
File na ho to `api/old-url.js` chalta hai: `middleware.js` ke rule se 301/410, warna `404.html`.

## Files

| File | Kaam | Safe to modify |
|---|---|---|
| `vercel.json` | redirects, headers, vle rewrite, `ignoreCommand` | **CRITICAL** |
| `vercel-ignore.js` | kuch bot commit par deploy skip (commit subject se). Exit 0 = skip | **CRITICAL** |
| `middleware.js` | Edge: 301, 410, purane `/{state}/` URL; sirf `.html` aur `/education/{state}/` par | **CRITICAL: sab purane URL** |
| `api/old-url.js` | bina file wale URL ka jawab | **CRITICAL** |
| `redirect-map.js`, `redirect-map-query.js`, `gone-map.js` | bani hui files (`build_redirect_map.py`, `build_gone_map.py`); haath se mat badlo | generated |
| `api/chat.js`, `api/_llm.js` | chat proxy (free-tier provider fallback), keys server par | careful |
| `api/submit-lead.js` | form lead -> Supabase + Telegram | careful: leads |
| `api/submit-custom-request.js` | custom apply request -> Supabase + Telegram | careful |
| `api/jfw-status.js` | form widget on/off switch | careful |
| `api/vle-upload-signature.js` | Cloudinary signed upload | careful |
| `api/vle-delete-media.js` | Cloudinary media delete | careful |
| `api/cron/trigger.js` | bahar se GitHub workflow shuru | careful |
| `scripts/vercel_cleanup.py` | purane Vercel deployment mitana (naye 3 + live rakho; Hobby 10 GB) | careful |

Vercel env vars (sirf naam): `GROQ_API_KEY`, `GEMINI_API_KEY`, `CEREBRAS_API_KEY`, `MISTRAL_API_KEY`, `OPENROUTER_API_KEY`, `SILICONFLOW_API_KEY` (chat, sab optional; model badalne ko `<NAME>_MODEL`), `TELEGRAM_BOT_TOKEN`,
`TELEGRAM_ADMIN_CHAT_ID`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`,
`GITHUB_DISPATCH_TOKEN`, `CRON_SECRET`. Supabase URL + anon key `config.json` aur api files me
(anon key public hoti hai; service key kabhi repo me nahi).

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `middleware()` | `middleware.js` | har request par 301/410 | request -> Response/undefined | exact map, query map, `.html` rules, gone | `redirect()`, `queryKey()`, `gone()` / Vercel | - | - | CRITICAL | `curl -sI` purane URL |
| `queryKey()` | `middleware.js` | query wale rule ki key; `build_redirect_map.py` ke `query_key()` jaisi | path, params -> str | sorted k=v | / `middleware()` | - | - | CRITICAL: dono match | - |
| `handler()` | `api/old-url.js` | bina file URL ka jawab | req -> Response | middleware rule ya 404 | `middleware()` / Vercel | - | - | CRITICAL | `curl -sI` |
| `handler()` | `api/chat.js` | chat stream proxy, sirf free-text sawal | req -> stream | rate limit (8/min, 60/ghanta per instance) + input cap + site data + provider | `fetchTopMatchDetail()` / `tsj-chat.js` | network | jsonError | careful | `node scripts/test_tsj_ai.js` |
| `notifyTelegram()` | `api/submit-lead.js` | naye lead ka Telegram msg | lead -> None | - | / handler | network | - | careful | - |
| `verifyVleSession()` | `api/vle-upload-signature.js` | VLE login token jaanch | req -> user | Supabase auth | / handler | network | 401 | careful | - |
| `main()` | `scripts/vercel_cleanup.py` | purane deploy mitao | () -> None | list, keep 3 + live | `call()` / vercel-cleanup | **Vercel deploy mitata hai** | bina `VERCEL_TOKEN` skip | careful | run log |

## Dhyaan

- `view.html`, `education-detail.html`, `job.html` ke rule `vercel.json` me mat daalo; warna `middleware.js` ke rule chhup jaate hain.
- `.vercelignore` me `.py`, `.md`, `scripts/`, `scraper/` deploy se bahar.
- Test: `scripts/test_tsj_ai.js` (`node` se chalao) (TSJ AI list queries, provider fallback, API guards).
