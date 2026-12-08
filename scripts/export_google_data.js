#!/usr/bin/env node
/**
 * Weekly read-only export from the official Google APIs.
 *   Search Console: last 28 days against the 28 days before, by query, page, device
 *   GA4 (only if GA4_PROPERTY_ID is set): sessions by source, views by page
 * Writes exports/gsc_performance_YYYY-MM-DD.json and exports/ga4_YYYY-MM-DD.json.
 * exports/ is ignored by git: this repository is public and the numbers are private.
 *
 * Needs GOOGLE_INDEXING_SA_JSON (the existing service account). GA4 also needs the
 * "Google Analytics Data API" enabled and the account added as Viewer in GA4.
 */
'use strict';
const crypto = require('crypto');
const fs = require('fs');

const PROPERTY = encodeURIComponent('sc-domain:topsarkarijobs.com');
const SCOPE = 'https://www.googleapis.com/auth/webmasters.readonly https://www.googleapis.com/auth/analytics.readonly';
const day = (ago) => new Date(Date.now() - ago * 864e5).toISOString().slice(0, 10);

async function accessToken(account) {
  const enc = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
  const now = Math.floor(Date.now() / 1000);
  const unsigned = enc({ alg: 'RS256', typ: 'JWT' }) + '.' + enc({
    iss: account.client_email, scope: SCOPE, aud: 'https://oauth2.googleapis.com/token', iat: now, exp: now + 3600,
  });
  const signature = crypto.createSign('RSA-SHA256').update(unsigned).sign(account.private_key).toString('base64url');
  const res = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST',
    body: new URLSearchParams({ grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer', assertion: unsigned + '.' + signature }),
  });
  if (!res.ok) throw new Error(`Google sign-in failed: ${res.status}`);
  return (await res.json()).access_token;
}

async function post(token, url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${url.split('/')[2]} answered ${res.status}: ${(await res.text()).slice(0, 200)}`);
  return res.json();
}

async function searchConsole(token) {
  const url = `https://www.googleapis.com/webmasters/v3/sites/${PROPERTY}/searchAnalytics/query`;
  const out = {};
  for (const [name, from, to] of [['last28', 30, 3], ['before28', 58, 31]]) {
    out[name] = { from: day(from), to: day(to) };
    for (const dimension of ['total', 'query', 'page', 'device']) {
      const data = await post(token, url, {
        startDate: day(from), endDate: day(to), rowLimit: 5000,
        dimensions: dimension === 'total' ? [] : [dimension],
      });
      out[name][dimension] = data.rows || [];
    }
  }
  return out;
}

async function analytics(token, id) {
  const url = `https://analyticsdata.googleapis.com/v1beta/properties/${id}:runReport`;
  const report = (dimension, metric) => post(token, url, {
    dateRanges: [{ startDate: '28daysAgo', endDate: 'yesterday' }],
    dimensions: [{ name: dimension }], metrics: [{ name: metric }], limit: 500,
  }).then((d) => (d.rows || []).map((r) => [r.dimensionValues[0].value, Number(r.metricValues[0].value)]));
  return { sources: await report('sessionSourceMedium', 'sessions'), pages: await report('pagePath', 'screenPageViews') };
}

async function main() {
  if (!process.env.GOOGLE_INDEXING_SA_JSON) {
    console.log('GOOGLE_INDEXING_SA_JSON is not set. Nothing exported.');
    return;
  }
  const token = await accessToken(JSON.parse(process.env.GOOGLE_INDEXING_SA_JSON));
  fs.mkdirSync('exports', { recursive: true });
  const save = (name, data) => fs.writeFileSync(`exports/${name}_${day(0)}.json`, JSON.stringify(data, null, 1));
  save('gsc_performance', await searchConsole(token));
  if (process.env.GA4_PROPERTY_ID) save('ga4', await analytics(token, process.env.GA4_PROPERTY_ID));
  console.log('Export finished.');
}

main().catch((e) => { console.error(e.message); process.exit(1); });
