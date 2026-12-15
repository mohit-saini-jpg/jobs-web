# DEPLOYMENT

## Kaise live hota hai

1. Bot (`auto-update-jobs`) `main` par commit "Auto v..." karta hai.
2. Vercel har commit dekhta hai. `vercel.json` ka `ignoreCommand` -> `vercel-ignore.js`
   commit subject dekh kar deploy karta ya chhodta hai.
3. Vercel par build nahi: repo files seedhe serve.
4. `scripts/vercel_cleanup.py` (har 4 ghante) purane deploy mitata hai: Hobby limit 10 GB, har deploy ~1.2 GB.

## Owner ka push (GitHub Desktop)

- Push **sirf owner ke "push karo" bolne par**. AI khud push nahi karta.
- Bot din me kai commit `main` par karta hai. Push se pehle `origin/main` merge/pull karo.
- Live repo = is folder ka `origin` (`git remote -v`; GitHub par mohit-saini-jpg/jobs-web).
  Push GitHub Desktop se hota hai; command-line git ka login is repo par push nahi kar sakta.
- Purana folder `Documents\GitHub\jobs-web` ek purana fork hai: usme kaam mat karo, wahan ka badlaav site tak nahi jata.

## Cache

- Deploy par `version.json` aur `sw.js` badalte hain (`.github/workflows/generate_version.js`).
- `script.js`, `smart-search.js`, `seo-engine.js` badle to `.min.js` banao (sirf manual full regen me terser).
- `tools/tool-ui.*` badle to tool pages par `?v=` badhao.

## Manual workflows (soch kar)

`generate-static-pages` (poori regen), `delete-old-pages` (**pages mitata hai, poochho**),
`rebuild-section-data`, `fix-duplicates-onetime`. List: [workflows](MODULES/workflows.md).
