// Answers every page address that has no file (last rewrite in vercel.json).
// Vercel looks for a file first, so normal pages never run this. The rules for
// old addresses (301, 410) are in middleware.js; anything they don't know is a 404.

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import oldUrl from '../middleware.js';

let notFound;

export default async function handler(req, res) {
  // The rules are part of the deployment, so the CDN may keep the answer until the next one.
  res.setHeader('Cache-Control', 'public, max-age=0, s-maxage=86400');
  const answer = oldUrl({ url: new URL(req.url, `https://${req.headers.host}`).href });
  if (answer) {
    res.statusCode = answer.status;
    answer.headers.forEach((value, name) => res.setHeader(name, value));
    res.end(await answer.text());
    return;
  }
  notFound = notFound || readFileSync(join(process.cwd(), '404.html'));
  res.statusCode = 404;
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.end(notFound);
}
