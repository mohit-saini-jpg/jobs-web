# SEO Report (2026-12-16)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 23803. Auto-fix chala: 72 pages. **Critical: 0**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| koi nahi | 0 | - |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| title > 70 | 50 | /jobs/allahabad-university-pgat-score-card-2026-ips-pgat-ii-score-cards-released/, /jobs/andaman-nicobar-administration-mazdoor-recruitment-2026-apply-online-for-64-post/, /jobs/audc-guest-faculty-life-science-bio-informatics-recruitment-2026-walkin/ |
| title adhoore shabd par khatam ("... Admit", "... for") | 17 | /jobs/aps-jaipur-teaching-and-non-teaching-recruitment-2026-apply-offline-for-18-posts-teaching-faculty/, /jobs/bihar-police-radio-wireless-bpssc-asi-technical-recruitment-2026-admit-card-2026/, /jobs/ciet-ncert-recruitment-2026-apply-online-for-21-srf-jpf-and-more-posts/ |
| description > 165 | 5 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts-diploma/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/ |
| duplicate title | 721 | /jobs/acpc-gujarat-b-tech-mock-allotment-result-2026-to-be-released-on-june-17-at-guja/, /education/gujarat/acpc-gujarat-btech-mock-allotment-result-2026-to-be-released-on-june-17-at-gujac/, /jobs/aiims-delhi-project-research-scientist-ii-recruitment-2026-apply-online/ |
| thin job page (< 250 shabd) | 33 | /jobs/bihar-bpsc-prosecution-officer-recruitment-2026-answer-key/, /jobs/bsnl-junior-telecom-officer-telecom-recruitment-2026-admit-card-for-100-post/, /jobs/cbse-re-check-photocopy-of-answer-book-and-re-evaluation-online-form-2026/ |
| JobPosting bina validThrough | 149 | /jobs/aepc-manager-recruitment-2026-apply-offline/, /jobs/aiims-bhopal-recruitment-2026-apply-offline-for-14-medical-superintendent-nursin/, /jobs/aiims-bibinagar-faculty-recruitment-2026-apply-online-for-51-professor-associate/ |

Thin pages sitemap se bahar hain par `/all-jobs/` se jude hain. Duplicate title zyada tar ek hi org ki
alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain: data me department aane par apne aap alag honge.
