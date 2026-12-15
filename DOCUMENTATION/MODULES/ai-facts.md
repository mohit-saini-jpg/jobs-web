# Module: ai-facts (official PDF se tathya, AI)

Kaam: khuli job ke page par jo miss hai (umar, fees, yogyata, selection, salary, address) wo
official notification PDF se nikaal kar bharna. AI: Groq (secret `GROQ_API_KEY`,
patcher ke liye `GROQ_API_KEY_FACTS`). Niyam: sirf PDF me likha tathya; andaza nahi.

## Files

| File | Kaam | Input -> Output | Kaun chalata | Safe to modify |
|---|---|---|---|---|
| `scripts/extract_facts.py` | miss tathya PDF se | PDF + Groq -> `data/job-facts.json`, job pages | ai-nightly, ai-patch-html | careful: galat salary/address ka khatra |
| `ai_html_enricher.py` | purana AI section + FAQ | job page + Groq -> job page | **koi nahi** (8 Dec 2026 se band: bina PDF galat yogyata) | band rakho |
| `patch_ai_html.py` | data se AI block lagana | main data -> job page | ai-patch-html (abhi 0 page badalta hai) | careful |
| `ai_quota_monitor.py` | AI quota ginti | usage file -> report | koi nahi | unused |

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `main()` | `scripts/extract_facts.py` | khuli jobs walk, miss tathya bharna | () -> None | `missing_details()` -> PDF -> `ask()` -> accept | `official_pdf()`, `pdf_text()`, `ask()`, `apply_to_pages()` / workflows | network (Groq, PDF), files likhta hai | rate limit par rukta hai | careful | `checks/job_facts.py` |
| `ask()` | `scripts/extract_facts.py` | Groq se JSON tathya | prompt -> dict | `build_prompt()` | / `main()` | network | retry/skip | careful | - |
| `accept_salary()` | `scripts/extract_facts.py` | salary tabhi maano jab PDF text me ho | value, text -> value | text match | / `main()` | - | - | careful | - |
| `accept_address()` | `scripts/extract_facts.py` | address/PIN PDF me ho tabhi | value, text -> value | text match | / `main()` | - | - | careful | - |
| `apply_to_pages()` | `scripts/extract_facts.py` | tathya page par lagana | facts -> None | `clean_pages.py` ke through | / `main()` | pages likhta hai | - | careful | `scripts/verify_seo.py` |
| `call_groq()` | `ai_html_enricher.py` | purana Groq call | prompt -> text | retry | / `patch_html()` | network | retry | band | - |
| `patch_html()` | `patch_ai_html.py` | AI block page me | html, job -> html | markers | `render_ai_sections()` / main block | page likhta hai | - | careful | `checks/ai_marker_integrity.py` |

## Dhyaan

- Groq free limit: enrichment din ki limit lagbhag poori le leta hai.
- Kuch pages par purani anuman wali salary (21700-69100) thi; `scripts/seo_pages.py` ka
  `drop_made_up_salary()` use hatata hai.
