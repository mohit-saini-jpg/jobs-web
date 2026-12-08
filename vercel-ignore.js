// Vercel "Ignored Build Step" (see ignoreCommand in vercel.json).
// Exit 0 = skip this deployment, exit 1 = deploy.
//
// WHY: the pipeline pushes ~10 commits a day and each one stored a full copy of
// the site, which exhausts the Hobby plan's Deployment Storage. The commits
// below either change nothing visitors see, or are followed by an
// "Auto v..." regeneration commit that deploys the same content.
// Anything not listed here (including every manual commit) still deploys.

const SKIP = [
  /Update posted_jobs\.txt/,
  /GSC index-status state/,
  /Google index state/,
  /SEO Guardian .*full-scan heal/,
  /scraper update \(/,
  /Merge SR upload \(/,
  /AI HTML: \d+ pages enriched/,
  /AI enriched: \d+ HTML pages/,
  /AI patched: \d+ HTML pages/,
];

const subject = (process.env.VERCEL_GIT_COMMIT_MESSAGE || '').split('\n')[0];
const skip = SKIP.some((re) => re.test(subject));

console.log(`${skip ? 'Skipping' : 'Deploying'}: ${subject}`);
process.exit(skip ? 0 : 1);
