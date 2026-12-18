# SEO Report (2026-12-18)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 24279. Auto-fix chala: 42 pages. **Critical: 0**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| koi nahi | 0 | - |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| description > 165 | 5 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/fiu-ind-recruitment-2026-apply-offline-for-12-deo-udc-and-more-posts/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/ |
| duplicate title | 239 | /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-12th-level/, /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-12th-2025/, /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-level-cen/ |
| JobPosting bina validThrough | 151 | /jobs/neyveli-nlc-junior-engineer-trainee-online-form/, /jobs/asmc-bahraich-faculty-recruitment-2026-56-posts-walk-in/, /jobs/iit-kanpur-project-multi-skilled-worker-level-1-recruitment-2026-apply-online/ |

Thin pages `--fix` par noindex,follow (`<!--TSJ_THIN-->`) ho jate hain, `/all-jobs/` se jude rehte hain.
Duplicate title zyada tar ek hi org ki alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain:
data me department/last date aane par apne aap alag honge. "bina validThrough" = notice me pakki last
date nahi ("within 30 days"): date gadhna nakli data hoga, isliye chhoda.
