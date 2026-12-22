/**
 * gsc_keep_list.js: GSC se "rakho" list banata hai; sirf wahi URL 410 ke liye clear jo dono jaanch me saaf.
 * Chalta hai GitHub Actions me (gsc-keep-list.yml), secret GOOGLE_INDEXING_SA_JSON (service account Search Console me hona chahiye).
 *   (a) Search Analytics, page dimension, pichhle 16 mahine, rowLimit 25000 pages me: jis URL ko koi bhi impression/click = KEEP.
 *   (b) bache candidates par URL Inspection (daily quota ke andar, INSPECT_CAP): clear sirf "unknown to Google" /
 *       "Crawled|Discovered - currently not indexed" (verdict PASS nahi); indexed, duplicate/redirect, jaanch fail/quota = KEEP.
 * Input: data/gsc-candidates.json (scripts/gsc_candidates.py). Output: reports/gsc-410-report.json
 *   {date, count_candidates, count_clear, samples, clear[], kept{url:reason}, unchecked}.
 * Kuch bhi apply nahi karta. Zero dependencies. Secret kabhi print nahi hota.
 * Backlinks: yahan check nahi hote (GSC API me nahi); report me likha jata hai.
 */
'use strict';
const https = require('https');
const crypto = require('crypto');
const fs = require('fs');

const PROPERTY = 'sc-domain:topsarkarijobs.com';
const INSPECT_CAP = Number(process.env.INSPECT_CAP || 1800);   // URL Inspection quota 2000/din
const TIME_BUDGET_MS = 40 * 60 * 1000;
const START = Date.now();

// URL -> sirf path (host, ?query, #fragment hata do). utm_campaign wale URL bhi asli page se match hon.
function norm(u) {
  let p = String(u).replace(/^https?:\/\/(www\.)?topsarkarijobs\.com/i, '').split('#')[0].split('?')[0];
  return p.replace(/\/+$/, '') + '/';
}
if (require.main !== module) { module.exports = { norm }; return; }

const STATE_FILE = process.env.INSPECT_STATE || 'data/gsc-inspect-state.json';   // actions/cache se restore hota hai
const CONCURRENCY = Number(process.env.INSPECT_CONCURRENCY || 4);

let SA;
try { SA = JSON.parse(process.env.GOOGLE_INDEXING_SA_JSON || ''); } catch (e) { console.error('GOOGLE_INDEXING_SA_JSON missing/invalid'); process.exit(1); }
const b64 = (x) => Buffer.from(x).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');

function req(opts, body) {
  return new Promise((resolve) => {
    const r = https.request(opts, (res) => { let d = ''; res.on('data', (c) => d += c); res.on('end', () => resolve({ status: res.statusCode, body: d })); });
    r.on('error', (e) => resolve({ status: 0, body: String(e.message) }));
    r.setTimeout(30000, () => { r.destroy(); resolve({ status: 0, body: 'timeout' }); });
    if (body) r.write(body);
    r.end();
  });
}

async function token() {
  const now = Math.floor(Date.now() / 1000);
  const un = b64(JSON.stringify({ alg: 'RS256', typ: 'JWT' })) + '.' + b64(JSON.stringify({
    iss: SA.client_email, scope: 'https://www.googleapis.com/auth/webmasters.readonly',
    aud: 'https://oauth2.googleapis.com/token', iat: now, exp: now + 3600 }));
  const sig = crypto.createSign('RSA-SHA256').update(un).sign(String(SA.private_key).replace(/\\n/g, '\n'))
    .toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const form = 'grant_type=' + encodeURIComponent('urn:ietf:params:oauth:grant-type:jwt-bearer') + '&assertion=' + encodeURIComponent(un + '.' + sig);
  const r = await req({ hostname: 'oauth2.googleapis.com', path: '/token', method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'Content-Length': Buffer.byteLength(form) } }, form);
  if (r.status !== 200) { console.error('token failed', r.status); process.exit(1); }
  return JSON.parse(r.body).access_token;
}

async function analyticsPages(tok) {
  const end = new Date(); const start = new Date(); start.setMonth(start.getMonth() - 16);
  const seen = new Set();
  for (let startRow = 0; ; startRow += 25000) {
    const body = JSON.stringify({ startDate: start.toISOString().slice(0, 10), endDate: end.toISOString().slice(0, 10),
      dimensions: ['page'], rowLimit: 25000, startRow });
    const r = await req({ hostname: 'searchconsole.googleapis.com', path: '/webmasters/v3/sites/' + encodeURIComponent(PROPERTY) + '/searchAnalytics/query',
      method: 'POST', headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) } }, body);
    if (r.status !== 200) { console.error('searchAnalytics failed', r.status, r.body.slice(0, 120)); return null; }
    const rows = JSON.parse(r.body).rows || [];
    for (const x of rows) if ((x.impressions || 0) > 0 || (x.clicks || 0) > 0) seen.add(norm(x.keys[0]));
    console.log(`analytics rows ${startRow}+${rows.length}`);
    if (rows.length < 25000) break;
  }
  return seen;
}

async function inspect(tok, url) {
  const body = JSON.stringify({ inspectionUrl: url, siteUrl: PROPERTY });
  const r = await req({ hostname: 'searchconsole.googleapis.com', path: '/v1/urlInspection/index:inspect', method: 'POST',
    headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) } }, body);
  if (r.status !== 200) return { err: r.status };
  const s = (JSON.parse(r.body).inspectionResult || {}).indexStatusResult || {};
  return { state: s.coverageState || '', verdict: s.verdict || '' };
}

(async () => {
  const cands = JSON.parse(fs.readFileSync('data/gsc-candidates.json', 'utf8')).candidates;
  const urls = Object.keys(cands);
  const tok = await token();
  const withImp = await analyticsPages(tok);
  if (!withImp) { console.error('No analytics data: nothing is cleared (rule: no GSC data = keep).'); process.exit(1); }
  const kept = {}, clear = [];
  let state = {};
  try { state = JSON.parse(fs.readFileSync(STATE_FILE, 'utf8')); } catch (e) { /* pehli run */ }
  const prior = Object.keys(state).length;
  let queue = [];
  for (const u of urls) { if (withImp.has(norm(u))) kept[u] = 'has-impressions'; else queue.push(u); }
  console.log(`candidates ${urls.length}; kept by analytics ${urls.length - queue.length}; to inspect ${queue.length}; already inspected in earlier runs ${queue.filter((u) => state[u]).length}`);
  const verdictOf = (r) => (r.verdict !== 'PASS' && /unknown to Google|(crawled|discovered) - currently not indexed/i.test(r.state)) ? 'clear' : 'google-knows:' + r.state;
  const todo = queue.filter((u) => !state[u]);
  let n = 0, stop = false, done = 0, errs = 0;
  const t0 = Date.now();
  async function worker() {
    while (!stop) {
      const u = todo.shift();
      if (!u) return;
      if (n >= INSPECT_CAP || Date.now() - START > TIME_BUDGET_MS) { stop = true; todo.unshift(u); return; }
      n++;
      const r = await inspect(tok, u);
      if (r.err) { errs++; kept[u] = 'inspect-failed-' + r.err; if (r.err === 429) stop = true; continue; }
      state[u] = { s: r.state, v: r.verdict, d: new Date().toISOString().slice(0, 10) };
      done++;
    }
  }
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));
  const secs = (Date.now() - t0) / 1000;
  const perUrl = done ? +(secs / done).toFixed(2) : 0;
  fs.mkdirSync(require('path').dirname(STATE_FILE), { recursive: true });
  fs.writeFileSync(STATE_FILE, JSON.stringify(state));
  let unchecked = 0;
  for (const u of queue) {
    if (state[u]) { const v = verdictOf({ state: state[u].s, verdict: state[u].v }); if (v === 'clear') clear.push(u); else kept[u] = v; }
    else if (!kept[u]) { unchecked++; kept[u] = 'not-inspected'; }
  }
  console.log(`inspected this run ${done} in ${secs.toFixed(0)}s (${perUrl}s/URL, concurrency ${CONCURRENCY}), errors ${errs}, total in state ${Object.keys(state).length} (was ${prior})`);
  const rep = { date: new Date().toISOString().slice(0, 10), count_candidates: urls.length, count_clear: clear.length,
    count_kept: Object.keys(kept).length, unchecked, inspected_this_run: done, seconds_per_url: perUrl, inspected_total: Object.keys(state).length, reasons: cands,
    note: 'Backlinks not checked (not in GSC API). Clear = no impressions/clicks in 16 months AND URL not indexed (unknown / crawled / discovered-not-indexed).',
    samples: clear.slice(0, 10), clear, kept };
  fs.mkdirSync('reports', { recursive: true });
  fs.writeFileSync('reports/gsc-410-report.json', JSON.stringify(rep));
  console.log(`clear ${clear.length}, kept ${Object.keys(kept).length}, not inspected ${unchecked}`);
  console.log('samples:\n' + rep.samples.join('\n'));
})();
