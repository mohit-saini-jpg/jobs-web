// Vercel Edge Middleware — historical 301 redirects + 410 Gone at the edge.
//
// WHY: Vercel ignores the Netlify-style `_redirects` file, and vercel.json caps
// redirects at 1024. This site has thousands of historical /jobs/ slug-rename 301s
// (from renamed recruitment pages). This middleware issues them with no limit,
// reading `redirect-map.js` which is regenerated from `_redirects` on every build
// by build_redirect_map.py — so it never drifts out of sync.
//
// vercel.json redirects run BEFORE middleware, so the ~96 structural redirects
// there take precedence; this handles everything else. Never put a path with
// query-string rules (view.html, education-detail.html, job.html) in vercel.json:
// it would hide those rules.
//
// It also answers known-permanently-removed paths (old expired job postings
// with no successor page) with a real HTTP 410 Gone instead of letting them
// fall through to the platform's default 404 — Search Console deindexes 410s
// much faster than 404s, which it keeps re-crawling indefinitely. That list
// (gone-map.js) is compiled from `_gone_urls.txt` by build_gone_map.py.

import REDIRECTS from './redirect-map.js';
import QUERY_REDIRECTS from './redirect-map-query.js';
import GONE from './gone-map.js';

// Legacy bare-state URL scheme: /{state}/{job}/ -> /state/{state}/{job}/
const STATES = new Set([
  'andhra-pradesh', 'arunachal-pradesh', 'assam', 'bihar', 'chhattisgarh', 'goa',
  'gujarat', 'haryana', 'himachal-pradesh', 'jharkhand', 'karnataka', 'kerala',
  'madhya-pradesh', 'maharashtra', 'manipur', 'meghalaya', 'mizoram', 'nagaland',
  'odisha', 'punjab', 'rajasthan', 'sikkim', 'tamil-nadu', 'telangana', 'tripura',
  'uttar-pradesh', 'uttarakhand', 'west-bengal', 'delhi', 'jammu-and-kashmir',
  'ladakh', 'chandigarh', 'puducherry', 'andaman-and-nicobar',
  'dadra-and-nagar-haveli', 'daman-and-diu', 'lakshadweep',
]);

// Since 8 Dec 2026 this does NOT run on every page (it was ~32,000 runs a day without a
// redirect, close to the Hobby limit). It runs only where a file exists that would
// otherwise be served instead of the redirect: old .html addresses and
// /education/{state}/?slug=. Every address without a file reaches the same rules
// through api/old-url.js (last rewrite in vercel.json). Pages that exist although
// their address redirects are kept out of the deployment: hide_redirected_pages() in
// scripts/clean_pages.py writes them to .vercelignore.
export const config = {
  matcher: [
    '/((?!header\\.html$|footer\\.html$|404\\.html$|tools/).*\\.html)',
    '/education/:state/',
  ],
};

// PERMANENT FIX (2026-07-13): a since-disabled JS widget (script.js
// renderHomeQuickLinks, dead since ~May 2026) once injected relative links
// like href="category.html?group=study" into job detail pages. The browser
// resolved those relative to the current page, producing URLs like
// /jobs/{slug}/category.html?group=study — which never existed. Google
// crawled and indexed thousands of these before the widget was disabled, and
// they still show up in Search Console as "Not found (404)". The widget is
// gone, but the URLs Google already knows about still need a real redirect
// to actually resolve — this catches ANY job slug + any of these filenames.
const JOBS_SLUG_HTML_LEAK = /^\/jobs\/[^/]+\/(index|category|helpdesk|tools|view|govt-services|resume-maker)\.html$/;
const LEAK_TARGET = {
  index: '/',
  category: '/category.html',
  helpdesk: '/helpdesk/',
  tools: '/tools/',
  view: '/',
  'govt-services': '/govt-services/',
  'resume-maker': '/resume-maker/',
};

function redirect(origin, dest, search) {
  const to = dest.endsWith('/') || dest.includes('#') ? dest : dest;
  return Response.redirect(origin + to + (search || ''), 301);
}

// Mirrors build_redirect_map.py's query_key(): pathname + sorted 'k=v' pairs
// joined by ';', order-independent so a Googlebot re-request with params in a
// different order than they were originally crawled in still matches.
function queryKey(pathname, searchParams) {
  const pairs = [];
  for (const [k, v] of searchParams) pairs.push(`${k}=${v}`);
  pairs.sort();
  return `${pathname}?${pairs.join(';')}`;
}

// job.html?slug=X has NO per-value _redirects rule (there are too many to
// enumerate one by one, unlike view.html/category.html/state-jobs.html's
// small enumerable value sets) -- mirrors job.html's own client-side
// window.location.replace() cleanup exactly, just as a real, instant 301
// instead of a redirect that depends on Googlebot successfully executing JS.
function jobHtmlSlugTarget(searchParams) {
  const raw = searchParams.get('slug') || searchParams.get('_slug') || '';
  if (!raw) return null;
  const cleaned = raw.replace(/^sr_[a-z_]+-/, '').replace(/-[0-9a-f]{6,8}$/, '');
  return cleaned ? `/jobs/${encodeURIComponent(cleaned)}/` : null;
}

// view.html?section=X brought most of the Google clicks after the home page. The small
// differences in how old links wrote the section ("12th Pass", "Top_20_Jobs") are ignored here.
const VIEW_SECTIONS = {};
const sectionKey = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
for (const key in QUERY_REDIRECTS) {
  const m = key.match(/^\/view\.html\?section=([^;]+)$/);
  if (m) VIEW_SECTIONS[sectionKey(m[1])] = QUERY_REDIRECTS[key];
}
Object.assign(VIEW_SECTIONS, {
  importantcsclink: '/section/important-csc-link/',
  top10jobs: '/section/top-20-jobs/',
  '12thpass': '/section/12th-pass-jobs/',
  itidiplomajobs: '/section/iti-jobs/',
});

function viewHtmlTarget(url) {
  const section = VIEW_SECTIONS[sectionKey(url.searchParams.get('section') || '')];
  if (section) return section;
  return /resume/i.test(url.search) ? '/resume-maker/' : '/';
}

function gone() {
  return new Response('410 Gone — this page has been permanently removed.', {
    status: 410,
    headers: { 'content-type': 'text/plain; charset=utf-8' },
  });
}

export default function middleware(request) {
  const url = new URL(request.url);
  const p = url.pathname;

  // 00) junk tail after a real page: icon-font private-use chars + text, e.g.
  // /section/upsc-jobs/%EE%85%8D%EE%A2%9E%EE%A2%B6Jun (GSC 404, 2026-12-16) -> 301 to the page itself.
  const junk = p.match(/^(\/[^?#]*?\/)%EE%[0-9A-F%]{4}/i);
  if (junk) return redirect(url.origin, junk[1], url.search);

  // 0) legacy /jobs/{slug}/{utility}.html leak from the disabled nav-grid widget
  const leak = p.match(JOBS_SLUG_HTML_LEAK);
  if (leak) {
    const dest = LEAK_TARGET[leak[1]];
    if (dest) return redirect(url.origin, dest, url.search);
  }

  // 0b) legacy query-string URLs (job.html?slug=, view.html?section=,
  // category.html?group=, state-jobs.html?state=, state-job-detail.html?
  // state=&slug=, education-detail.html?section=, education/<state>/?slug=)
  // -- these .html files still exist on disk but only redirect client-side
  // via window.location.replace(), which depends on Googlebot successfully
  // rendering the page. A real GSC "Page indexing" export showed these
  // patterns are a large share of the "Not found (404)" bucket. Query-string
  // rules are never in REDIRECTS (build_redirect_map.py keeps them in a
  // separate map since the lookup key must include the search string).
  if (url.search) {
    const qDest = QUERY_REDIRECTS[queryKey(p, url.searchParams)];
    if (qDest && qDest !== p) return redirect(url.origin, qDest, '');
    if (p === '/job.html') {
      const jobDest = jobHtmlSlugTarget(url.searchParams);
      if (jobDest) return redirect(url.origin, jobDest, '');
    }
    if (p === '/view.html') return redirect(url.origin, viewHtmlTarget(url), '');
  }

  // 1) exact map lookup — try as-is, then toggle the trailing slash
  const candidates = p.endsWith('/') ? [p, p.slice(0, -1)] : [p, p + '/'];
  for (const c of candidates) {
    const dest = REDIRECTS[c];
    if (dest && dest !== p) return redirect(url.origin, dest, url.search);
  }

  // 1b) known-permanently-removed pages (expired postings, no successor) —
  // 410 Gone instead of falling through to the platform default 404, so
  // Search Console deindexes them instead of re-crawling forever.
  for (const c of candidates) {
    if (GONE.has(c)) return gone();
  }

  // 2) legacy bare-state scheme: /{state}/{rest} -> /state/{state}/{rest}
  const m = p.match(/^\/([a-z][a-z-]*)\/(.+)$/);
  if (m && STATES.has(m[1])) {
    let dest = `/state/${m[1]}/${m[2]}`;
    if (!dest.endsWith('/')) dest += '/';
    if (dest !== p) return redirect(url.origin, dest, url.search);
  }

  return undefined; // no match — continue to the static file
}
