// norm() test: node scripts/test_gsc_keep_list.js
const assert = require('assert');
const { norm } = require('./gsc_keep_list.js');
const a = '/jobs/abc-123/';
assert.strictEqual(norm('https://topsarkarijobs.com/jobs/abc-123/'), a);
assert.strictEqual(norm('https://www.topsarkarijobs.com/jobs/abc-123'), a);
assert.strictEqual(norm('https://topsarkarijobs.com/jobs/abc-123/?utm_campaign=push&utm_source=x'), a);
assert.strictEqual(norm('https://topsarkarijobs.com/jobs/abc-123?utm_campaign=push'), a);
assert.strictEqual(norm('https://topsarkarijobs.com/jobs/abc-123/#faq'), a);
assert.strictEqual(norm('/jobs/abc-123/?x=1#y'), a);
console.log('gsc_keep_list norm: OK');
