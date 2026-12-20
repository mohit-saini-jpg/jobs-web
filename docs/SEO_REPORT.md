# SEO Report (2026-12-20)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 24877. Auto-fix chala: 39 pages. **Critical: 0**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| koi nahi | 0 | - |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| description > 165 | 4 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/film-and-television-institute-of-india-vacancy-2026-apply-online-for-teaching-non-teaching-posts/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/ |
| duplicate title | 3 | /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-12th-2025/, /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-12th-level/, /jobs/railway-rrb-non-technical-popular-categories-ntpc-10-2-under-graduate-level-cen/ |
| JobPosting bina validThrough | 152 | /jobs/bobcaps-executive-recruitment-2026-apply-online/, /jobs/imu-faculty-recruitment-2026-apply-online/, /jobs/india-optel-recruitment-2026-apply-offline-for-9-project-technician-project-mana/ |

Thin pages `--fix` par noindex,follow (`<!--TSJ_THIN-->`) ho jate hain, `/all-jobs/` se jude rehte hain.
Duplicate title zyada tar ek hi org ki alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain:
data me department/last date aane par apne aap alag honge. "bina validThrough" = notice me pakki last
date nahi ("within 30 days"): date gadhna nakli data hoga, isliye chhoda.
