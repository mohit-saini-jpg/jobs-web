# SEO Report (2026-12-17)

Har run `scripts/seo_crawl.py --fix --report` apne aap banata hai (haath se mat badlo).
Pages jaanche: 24068. Auto-fix chala: 144 pages. **Critical: 34**.

## Critical (validate.py inhe error maanta hai)

| Galti | Pages | Udaharan |
|---|---|---|
| internal link 301 par | 34 | /all-jobs/, /all-jobs/page-35/, /all-jobs/page-26/ |

## Warning (apne aap theek nahi hota, dhyan do)

| Galti | Pages | Udaharan |
|---|---|---|
| title > 70 | 48 | /jobs/mumbai-university-result-2026-be-mca-semester-results-declared-on-mumresultsin/, /jobs/itat-recruitment-2026-apply-online-for-42-senior-private-secretary-private-sec/, /jobs/punjab-sind-bank-so-recruitment-2026-last-date-extended-apply-online-for-171-man/ |
| title adhoore shabd par khatam ("... Admit", "... for") | 17 | /jobs/jmi-recruitment-2026-apply-offline-for-primary-teacher-nursery-teacher-and-more-posts-iti/, /jobs/court-lift-operator-recruitment-2026/, /jobs/sr_result-uppsc-lt-grade-assistant-teacher-mains-admit-card-2026-297f51/ |
| description > 165 | 5 | /jobs/andaman-nicobar-police-constable-recruitment-2026-notification-out-apply-online-for-495-group-b-ng-group-c-posts/, /jobs/fiu-ind-recruitment-2026-apply-offline-for-12-deo-udc-and-more-posts/, /jobs/bprd-recruitment-2026-apply-offline-for-98-stenographer-staff-nurse-and-more-pos/ |
| duplicate title | 299 | /jobs/bihar-bpsc-integrated-72nd-combined-preliminary-competitive-exam-2026-pre-exam-d/, /jobs/bihar-bpsc-integrated-72nd-combined-preliminary-competitive-exam-2026-pre-exam-p/, /jobs/bihar-simultala-awasiya-vidyalaya-sav-jamui-class-vi-6th-admission-2027-mains-ad/ |
| thin job page (< 250 shabd) | 33 | /jobs/nta-allahabad-high-court-ro-aro-computer-assistant-online-form-2026/, /jobs/indian-airforce-afcat-022026-batch-recruitment-2026-answer-key/, /jobs/state-bank-of-india-sbi-apprentices-recruitment-2026-result-for-7150-post/ |
| JobPosting bina validThrough | 152 | /jobs/aiims-deoghar-senior-resident-recruitment-2026-apply-offline-for-159-posts/, /jobs/gu-recruitment-2026-apply-online-for-3-junior-research-fellow-field-worker-posts/, /jobs/nrida-expertsconsultants-recruitment-2026-apply-online/ |

Thin pages sitemap se bahar hain par `/all-jobs/` se jude hain. Duplicate title zyada tar ek hi org ki
alag posts ("IIT Kharagpur Junior Research (1 Posts)") hain: data me department aane par apne aap alag honge.
