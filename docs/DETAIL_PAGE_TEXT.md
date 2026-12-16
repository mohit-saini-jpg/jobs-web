# Detail page text: rules (2026-12)

Job / Result / Admit Card / Answer Key / Admission detail pages should read like
a person wrote them from the notification. These rules hold across the
generator and the post-build scripts.

## Rules

1. **Every sentence comes from the job data.** No general advice, no
   "expert" commentary, no salary or date that is not in the data.
2. **Short section headings.** The H1 has the full title. An `<h2>` is just
   the label: `Important Dates`, `Application Fee`, `Eligibility`,
   `Vacancy Details (389 Posts)`, `How to Apply`, `FAQs`.
3. **One card per topic.** Overview / Job Overview / Details become one
   `Overview` card. Exam Pattern x2, Important Instructions x2 and the like
   become one card. A repeated card that adds nothing is dropped; one that adds
   something is merged in (only its new list items, or the whole body), so no
   data is lost.
4. **Labels match values.** The `Total Vacancies` row and the `Vacancies`
   stat must hold a number. When the scraper put a post name there, the row
   becomes `Post Name` and the stat takes the count from the title
   (`... for 389 ... Posts`), else shows `Post`.
5. **No repeated sentence pattern.** Auto FAQs and the brand FAQ use the short
   name in the question and do not repeat it in the answer (no `Ans:` prefix).
   Source-site filler is removed: `Read the notification for ... all other
   information`, `Get complete details about ..., and more.`
6. **No boilerplate steps.** Sarkari `How to Apply` lines that every page
   repeats (`Kindly Check and Collect the All Document...`, `Take A Print Out
   of Final Submitted Form`, `Candidate Read the Notification Before Apply...`)
   are dropped, unless the line carries its own date, count, advt no or link
   (a bare year does not count). Steps with real dates/address stay.
7. **Organization is a body, not a post.** An organization value that is a
   post code (`DEO`, `MTS`, `DEO, MTS`), equals the post name, or is a bare
   number is dropped: no Overview row, no `Organization` hero stat. Nothing is
   put in its place. A post-name row that is a bare number is dropped too.
8. **No garbled data FAQs.** A source FAQ whose question has a sentence or a
   date pasted into it (`Where can I find the syllabus for the MPESB The
   Examination will begin on 02 August 2026 Examination?`) is dropped. A date
   is allowed only in a question that asks about a date. The data-based
   `auto_generate_faqs()` FAQs still fill the card.
9. **No source site names.** Internal tag cards (`Fja Categories`,
   `State Tags`, `District Tags`) are removed. No new text names a source site.

## Where it lives

| Piece | File |
|---|---|
| Heading shortener, AI-card removal, duplicate merge, filler removal | `page_text.py` (`humanize_detail_html`) |
| Applied to every built page | `generate_all.py` `build_detail_page()` (before `_dedup_section_cards`) |
| Applied to orphan pages in CI | `scripts/inject_dynamic_headings.py --apply` (name kept for the workflows) |
| AI commentary cards off | `generate_all._render_ai_sections()`, `_preserve_ai_blocks()`, `ai_html_enricher.patch_html()`, `patch_ai_html.render_ai_sections()` |
| FAQ wording | `generate_all.auto_generate_faqs()`, `brand_help_faq()` |
| Short-info filler | `generate_all.sanitize_short_info()` |
| Overview label, org/post mismatch guard | `generate_all.render_basic_details()`, `_org_looks_like_post()`, hero stat in `build_detail_page()` |
| Boilerplate How to Apply lines | `generate_all._is_generic_step()` (used by `render_hta()` and the `text_sections` renderer) |
| Garbled data FAQs | `generate_all._faq_is_garbled()` (used by `render_faq()`) |
| Marker repair on old pages | `page_text._repair_odd_markers()` |
| Quick View popup on listing cards | `generate_all.build_listing_page()` (button) + `/tsj-quick-view.js` |

`TEMPLATE_VERSION` is `20261215.2-datatext`, so the next generator run
rebuilds every detail page once.

## AI enricher after this change

`ai_html_enricher.py` still writes title, meta description, H1 and (only when
the page has none) an FAQ. It no longer asks the model for, or inserts, the
commentary fields. The prompt tells the model to use only the page facts.
A page it touches always gets a `<!-- tsj-ai-enriched -->` pair (empty if
nothing was added), so the nightly run does not call the API for it again.
`generate_all.py` keeps an empty pair when it rebuilds a page that had one.

## Safety notes

- `TSJ_AI_BLOCK_START/END` regions on existing pages often hold real data
  cards (Age Limit, Fee, How to Apply) because `scripts/fix_ai_duplication.py`
  used to wrap cards by colour. Its step 3 now goes by heading only
  (`Expert Analysis`, `Who Should Apply`, ...; not `Overview`, which is a
  real-data card now), so it no longer wraps data cards. `page_text` therefore never deletes a whole region.
  Inside `tsj-ai-enriched` pairs it drops cards only (not the text between
  them). Outside those pairs a card goes only when both its heading and its
  colour are the AI ones. Marker counts stay even/balanced.
- Odd/unbalanced markers (e.g. Oil India `contractual-data-assistant` page:
  one `tsj-ai-enriched`; 12 pages with `TSJ_AI_BLOCK` 1 START vs 2 END) came
  from `_dedup_section_cards()` (generator and enricher). It splits the page
  at each card, so a dropped duplicate card took the marker that followed it.
  It now keeps those markers. `page_text._repair_odd_markers()` closes the
  orphans already on disk with an empty partner.
- `humanize_detail_html` is idempotent: running it again changes nothing.

## Quick View on listing pages

Every card on a listing page (section, category, qualification, state, and the
state-wise landing pages `/state-jobs/`, `/education/`) has a `Quick View`
button. `/tsj-quick-view.js` fetches the linked page on click (cached) and
shows, in a popup (bottom sheet on mobile): the hero stats plus the Important
Dates, Fee, Age Limit, Vacancy, Eligibility, Salary, Selection and Important
Links cards. For a landing card it shows the first 10 records of that state.
Nothing is copied into the listing HTML, so page size does not grow.

## How to test

```
python scripts/validate.py
python scripts/inject_dynamic_headings.py            # dry run: lists pages it would clean
```

To read rendered text without a full build, load the generator's functions up
to `print("Loading JSON data...")`, then call `build_detail_page()` for a job
from `jobs/data/<slug>.json` (FJA) or for a `sarkari_data` job (Result, Admit
Card, Answer Key, Admission).
