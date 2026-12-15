# SECURITY

## Pakke niyam

- API key, token, password **kisi file, command ya jawab me mat likho**. Sirf variable ka naam
  (jaise `GROQ_API_KEY`). Owner khud GitHub Secrets / Vercel env me daalta hai.
- Repo **public** hai. Isliye `reports/` aur `exports/` git me nahi jaate; GSC/GA4 data commit mat karo.
- `scripts/validate_docs.py` docs me secret jaisi strings (Groq, GitHub, Google, JWT, Telegram,
  private key) pakadta hai.
- Secrets badalna: sirf owner se poochh kar.

## Secrets ki list (sirf naam)

GitHub: `GITHUB_TOKEN`, `GROQ_API_KEY`, `GROQ_API_KEY_FACTS`, `GOOGLE_INDEXING_SA_JSON`,
`FIREBASE_SERVICE_ACCOUNT_JSON`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_USERNAME`,
`INDEXNOW_KEY`, `VERCEL_TOKEN`.
Vercel: `GROQ_API_KEY`, `TAVILY_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_CHAT_ID`,
`CLOUDINARY_*`, `GITHUB_DISPATCH_TOKEN`, `CRON_SECRET`.

## Public by design

- Supabase URL + anon key (`config.json`): browser ke liye hoti hai; suraksha Row Level Security se
  (`supabase/*.sql`). Service role key kabhi repo me nahi.
- `INDEXNOW_KEY` ki key file site par public hoti hai (IndexNow ka niyam).

## Server side

- `api/chat.js`: Groq/Tavily keys server par; links ko allowed hosts tak seemit.
- `api/vle-*.js`: Supabase session token jaanch (`verifyVleSession()`), phir Cloudinary.
- `api/cron/trigger.js`: `CRON_SECRET` jaanch.
- `api/submit-lead.js`: phone validation (`isValidPhone()`), switch off ho to band.

## Claude settings

`.claude/settings.json` badi data files padhne se rokta hai (token aur galti dono bachao), aur
Stop hook se `scripts/validate_docs.py --hook` chalata hai. Hook hatana ho to `"hooks"` block hata do.
