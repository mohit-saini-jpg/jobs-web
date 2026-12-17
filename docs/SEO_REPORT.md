# SEO Report (2026-12-17)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 24064. Auto-fix chala: 45 pages. **Critical: 0**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| koi nahi | 0 | - |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| description > 165 | 5 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/, /jobs/fiu-ind-recruitment-2026-apply-offline-for-12-deo-udc-and-more-posts/ |
| duplicate title | 243 | /jobs/jharsuguda-district-court-recruitment-2026-apply-offline-for-11-junior-typist-steno-and-more-posts/, /jobs/jharsuguda-district-court-recruitment-2026-apply-offline-for-11-junior-typiststeno-and-more-posts/, /jobs/kgbv-ghaziabad-chowkidar-cook-and-more-26-posts/ |
| JobPosting bina validThrough | 151 | /jobs/meity-scientist-b-vacancy-online-form-2026/, /jobs/csir-imtech-project-technical-support-ii-recruitment-2026-apply-online/, /jobs/npci-data-engineer-recruitment-2026-apply-online/ |

Thin pages `--fix` par noindex,follow (`<!--TSJ_THIN-->`) ho jate hain, `/all-jobs/` se jude rehte hain.
Duplicate title zyada tar ek hi org ki alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain:
data me department/last date aane par apne aap alag honge. "bina validThrough" = notice me pakki last
date nahi ("within 30 days"): date gadhna nakli data hoga, isliye chhoda.
