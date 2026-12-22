/**
 * indexnow-ping.js — Submit URLs to IndexNow (Bing/Yandex)
 * ==========================================================
 * Called by auto-update-jobs.yml via: node .github/workflows/indexnow-ping.js
 *
 * Required env: INDEXNOW_KEY (from GitHub Secrets)
 * Zero external dependencies — uses only Node.js built-in https module
 * Failures are logged but never throw — continue-on-error behavior baked in
 */

'use strict';

const https = require('https');
const fs    = require('fs');
const path  = require('path');

const HOST  = 'www.topsarkarijobs.com';
const SITE  = `https://${HOST}`;

// Key: secret INDEXNOW_KEY, warna repo root ki key file (<32 hex>.txt jiska content = naam).
// Key public hoti hai (Bing usi file ko site par padhta hai), secret nahi.
function findKeyFile() {
  try {
    for (const f of fs.readdirSync(process.cwd())) {
      const m = f.match(/^([0-9a-f]{32})\.txt$/);
      if (m && fs.readFileSync(f, 'utf8').trim() === m[1]) return m[1];
    }
  } catch (e) { /* ignore */ }
  return '';
}
const KEY = process.env.INDEXNOW_KEY || findKeyFile();

if (!KEY) {
  console.warn('⚠️  INDEXNOW_KEY not set and no key file — skipping IndexNow ping');
  process.exit(0);
}
if (!fs.existsSync(`${KEY}.txt`)) {
  console.warn(`⚠️  key file ${KEY}.txt repo me nahi — Bing key verify nahi kar payega`);
}

// ── Base URLs to always submit ─────────────────────────────────────────
const BASE_URLS = [
  `${SITE}/`,
  `${SITE}/section/latest-jobs/`,
  `${SITE}/section/results/`,
  `${SITE}/section/admit-card/`,
  `${SITE}/section/answer-key/`,
  `${SITE}/section/today-updates/`,
  `${SITE}/section/upcoming-jobs/`,
];

// ── Add top 20 most recent job URLs from jobs-index.json ───────────────
let jobUrls = [];
const indexPaths = ['jobs-index.json', path.join(process.cwd(), 'jobs-index.json')];
for (const p of indexPaths) {
  try {
    if (fs.existsSync(p)) {
      const idx = JSON.parse(fs.readFileSync(p, 'utf8'));
      // jobs-index.json format: { slug: { cat, title, last_date, org } }
      const entries = Object.entries(idx);
      // Sort by last_date descending to get most recent
      entries.sort((a, b) => {
        const da = (a[1].last_date || '').slice(0, 10);
        const db = (b[1].last_date || '').slice(0, 10);
        return db.localeCompare(da);
      });
      jobUrls = entries.slice(0, 20).map(([slug]) => `${SITE}/jobs/${slug}/`);
      console.log(`📋 Loaded ${jobUrls.length} recent job URLs from jobs-index.json`);
      break;
    }
  } catch (e) {
    console.warn('⚠️  Could not load jobs-index.json:', e.message);
  }
}

// SEO system (2026-12-16): is run me jo pages bane/badle (CHANGED_FILES = git diff --name-only
// list, workflow commit step likhta hai) wahi bhejo. noindex pages nahi bhejte.
const SCOPE = /^(jobs|category|section|qualification|state-jobs|all-jobs|education)\/.*index\.html$/;
let changedUrls = [];
const CF = process.env.CHANGED_FILES || '';
if (CF && fs.existsSync(CF)) {
  for (const f of fs.readFileSync(CF, 'utf8').split(/\r?\n/)) {
    if (!SCOPE.test(f) || !fs.existsSync(f)) continue;
    const head = fs.readFileSync(f, 'utf8').slice(0, 20000);
    if (/<meta\s+name=["']robots["'][^>]*noindex/i.test(head)) continue;
    changedUrls.push(`${SITE}/${f.replace(/index\.html$/, '')}`);
  }
  console.log(`📋 ${changedUrls.length} new/changed indexable URLs from ${CF}`);
  if (changedUrls.length) jobUrls = [];
}

// index-priority (2026-12-22): ACTIVE pages pehle. data/priority-urls.json (build_priority_sitemap.py)
// me jo page pichhle FRESH_DAYS din me badla (lastmod) wo bhi jata hai, taaki badle result/admit card
// bhi pahunche. Expired/noindex/redirect/410 URL kabhi nahi: priority list me wo hain hi nahi, aur
// changedUrls me noindex upar hi chhant diye gaye; redirect/410 source yahan filter hote hain.
const FRESH_DAYS = 3;
let priorityUrls = [];
try {
  const d = JSON.parse(fs.readFileSync('data/priority-urls.json', 'utf8'));
  const cut = new Date(Date.now() - FRESH_DAYS * 86400000).toISOString().slice(0, 10);
  priorityUrls = (d.urls || []).filter((x) => x.lastmod && x.lastmod >= cut).map((x) => x.url);
  console.log(`📋 ${priorityUrls.length} active URLs changed in last ${FRESH_DAYS} days (priority list)`);
} catch (e) { /* list optional */ }

const DEAD = new Set();
for (const name of ['_redirects', '_gone_urls.txt']) {
  try {
    for (const line of fs.readFileSync(name, 'utf8').split(/\r?\n/)) {
      const t = line.trim().split(/\s+/)[0];
      if (t && t.startsWith('/')) DEAD.add(t.replace(/\/+$/, '') + '/');
    }
  } catch (e) { /* missing file */ }
}
const alive = (u) => !DEAD.has(u.replace(SITE, '').replace(/\/+$/, '') + '/') || u === `${SITE}/`;

// Order: badle active pages -> priority list -> hubs -> baaki recent.
const ALL_URLS = [...new Set([...changedUrls, ...priorityUrls, ...BASE_URLS, ...jobUrls])]
  .filter(alive).slice(0, 10000);
console.log(`📡 Submitting ${ALL_URLS.length} URLs to IndexNow...`);

// ── Build IndexNow payload ─────────────────────────────────────────────
const payload = JSON.stringify({
  host:       HOST,
  key:        KEY,
  keyLocation: `${SITE}/${KEY}.txt`,
  urlList:    ALL_URLS,
});

// ── Send to IndexNow API ───────────────────────────────────────────────
function postIndexNow(endpointHost) {
  return new Promise((resolve) => {
    const options = {
      hostname: endpointHost,
      path:     '/indexnow',
      method:   'POST',
      headers:  {
        'Content-Type':   'application/json; charset=utf-8',
        'Content-Length': Buffer.byteLength(payload),
      },
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => { data += chunk; });
      res.on('end', () => {
        if (res.statusCode === 200 || res.statusCode === 202) {
          console.log(`✅ ${endpointHost}: ${res.statusCode} — ${ALL_URLS.length} URLs accepted`);
        } else if (res.statusCode === 422) {
          console.warn(`⚠️  ${endpointHost}: 422 — some URLs may be invalid`);
        } else {
          console.warn(`⚠️  ${endpointHost}: ${res.statusCode} — ${data.slice(0, 100)}`);
        }
        resolve();
      });
    });

    req.on('error', (e) => {
      console.warn(`⚠️  ${endpointHost} request failed:`, e.message);
      resolve(); // never reject — continue-on-error behavior
    });

    req.setTimeout(10000, () => {
      console.warn(`⚠️  ${endpointHost} timeout`);
      req.destroy();
      resolve();
    });

    req.write(payload);
    req.end();
  });
}

// Submit to both IndexNow endpoints
Promise.all([
  postIndexNow('api.indexnow.org'),
  postIndexNow('www.bing.com'),
]).then(() => {
  console.log('✅ IndexNow ping complete');
  process.exit(0);
}).catch(() => {
  process.exit(0); // never fail the workflow
});
