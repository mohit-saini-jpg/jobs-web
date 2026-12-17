# SEO Report (2026-12-17)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 24065. Auto-fix chala: 121 pages. **Critical: 0**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| koi nahi | 0 | - |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| description > 165 | 5 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/fiu-ind-recruitment-2026-apply-offline-for-12-deo-udc-and-more-posts/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/ |
| duplicate title | 245 | /jobs/kgbv-ghaziabad-chowkidar-cook-and-more-26-posts/, /jobs/kgbv-ghaziabad-recruitment-2026-apply-offline-for-26-chowkidar-cook-and-more-posts-diploma/, /jobs/jharsuguda-district-court-recruitment-2026-apply-offline-for-11-junior-typist-steno-and-more-posts/ |
| JobPosting bina validThrough | 151 | /jobs/aiims-deoghar-senior-resident-recruitment-2026-apply-offline-for-159-posts/, /jobs/gu-recruitment-2026-apply-online-for-3-junior-research-fellow-field-worker-posts/, /jobs/nrida-expertsconsultants-recruitment-2026-apply-online/ |

Thin pages `--fix` par noindex,follow (`<!--TSJ_THIN-->`) ho jate hain, `/all-jobs/` se jude rehte hain.
Duplicate title zyada tar ek hi org ki alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain:
data me department/last date aane par apne aap alag honge. "bina validThrough" = notice me pakki last
date nahi ("within 30 days"): date gadhna nakli data hoga, isliye chhoda.
