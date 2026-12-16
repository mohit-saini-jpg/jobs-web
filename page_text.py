#!/usr/bin/env python3
"""
page_text.py: detail-page text cleanup shared by generate_all.py and
scripts/inject_dynamic_headings.py (orphan pages the generator never rewrites).

What it does to a built detail page (HTML in, HTML out, idempotent):

1. strip_ai_commentary(): removes the LLM commentary cards (Expert Analysis,
   Who Should Apply/Check, Preparation Tips, Salary/Cutoff Insights, Job
   Profile, Next Steps, Selection Strategy, "What To Do Next" ...). They were
   general knowledge, not data from the notification. An AI FAQ card (if any)
   stays. The <!-- tsj-ai-enriched --> marker pair is kept (empty) so the
   nightly enricher still sees the page as done and does not spend API calls.

2. short_heading(): "AAI Recruitment 2026 : Important Dates & Timelines" ->
   "Important Dates". The page H1 already carries the full title; repeating
   it in every <h2> made every section start the same way.

3. merge_duplicate_cards(): cards whose short headings mean the same thing
   (Overview / Job Overview / Details, Exam Pattern x2, Important
   Instructions x2 ...) become one card. A later card whose text is already
   in the earlier one is dropped; otherwise its body is appended, so no data
   is lost.

Nothing here writes new prose: it only removes, shortens or merges what the
data already produced.
"""
import re
import html as _html

AI_MARKER = '<!-- tsj-ai-enriched -->'

# ── 1. AI commentary cards ────────────────────────────────────────────────────
_CARD_SPLIT = re.compile(r'(?=<(?:div|section) class="sec-card")')


def _card_bounds(part):
    """Split a part (one card + trailing glue) into (card, glue)."""
    m = re.match(r'<(section|div) class="sec-card">', part)
    if not m:
        return '', part
    tag = m.group(1)
    depth, i = 0, 0
    rx = re.compile(r'<(/?)' + tag + r'\b[^>]*>')
    for t in rx.finditer(part):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            i = t.end()
            return part[:i], part[i:]
    return part, ''


def _h2_text(card_html):
    m = re.search(r'<h2[^>]*>(.*?)</h2>', card_html, re.S)
    if not m:
        return ''
    return _html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()


# Internal tag fields that older builds rendered as cards ("Fja Categories" also
# leaks the source site's short name). Never page content.
_INTERNAL_CARD_RX = re.compile(r'^(?:fja categories|state tags|district tags)$', re.I)


def drop_internal_cards(html):
    if not html or 'sec-card' not in html:
        return html
    out = []
    for part in _CARD_SPLIT.split(html):
        card, glue = _card_bounds(part)
        if card and _INTERNAL_CARD_RX.match(_h2_text(card)):
            out.append(glue)
        else:
            out.append(part)
    return ''.join(out)


# Headings of the LLM commentary cards (ai_html_enricher BASE/INTENT_HEADINGS,
# generate_all._render_ai_sections, patch_ai_html). Used only OUTSIDE the
# enricher markers, and only together with an AI card colour, because a few
# words ("Application Process", "Marking Scheme") can also be real data headings.
_AI_HEAD_RX = re.compile(
    r'(?:expert analysis|preparation tips|salary insights|job profile|selection strategy|'
    r'what to do next|next stage details|next steps|cutoff & merit insights|exam day tips|'
    r'exam pattern insights|exam center guidelines|last-minute strategy|expected cutoff|'
    r'study plan tips|weightage & marks distribution|subject-wise strategy|revision strategy|'
    r'fee & scholarship details|course & career insights|admission strategy|key takeaways|'
    r'detailed insights|related context)\s*$'
    r'|^(?:who should (?:apply|check|download|follow|read)\b|who is eligible:|how to raise objection:)',
    re.I)
_AI_GRAD_RX = re.compile(
    r'linear-gradient\(135deg,#(?:1d4ed8,#3b82f6|7c3aed,#a855f7|0f766e,#0891b2|047857,#10b981|'
    r'b45309,#f59e0b|475569,#334155|be123c,#f43f5e|6d28d9,#7c3aed|0f766e,#0d9488|047857,#059669|'
    r'b45309,#d97706)\)')


def _drop_cards(fragment, should_drop):
    """Remove whole cards for which should_drop(card) is true; keep the text
    between cards (it may hold other markers, which must stay balanced)."""
    out = []
    for part in _CARD_SPLIT.split(fragment):
        card, glue = _card_bounds(part)
        if card and should_drop(card):
            out.append(glue)
        else:
            out.append(part)
    return ''.join(out)


_PAIR_MARKERS = (('<!-- TSJ_AI_BLOCK_START -->', '<!-- TSJ_AI_BLOCK_END -->'),
                 ('<!-- TSJ_AI_FAQ_START -->', '<!-- TSJ_AI_FAQ_END -->'))


def _repair_odd_markers(html):
    """Old runs of _dedup_section_cards dropped a duplicate card together with
    the marker that followed it, which left a lone <!-- tsj-ai-enriched --> or
    a TSJ_AI_BLOCK_END with no START. Close each orphan with an empty partner
    right next to it, so counts are even/balanced again. Cards the lost marker
    used to open are then outside any pair and go by the heading+colour rule."""
    if html.count(AI_MARKER) % 2:
        i = html.rfind(AI_MARKER) + len(AI_MARKER)
        html = html[:i] + '\n' + AI_MARKER + html[i:]
    for opn, cls in _PAIR_MARKERS:
        if html.count(opn) == html.count(cls):
            continue
        rx = re.compile(re.escape(opn) + '|' + re.escape(cls))
        out, pos, depth = [], 0, 0
        for m in rx.finditer(html):
            if m.group(0) == opn:
                if depth:                      # START inside START: close it
                    out.append(html[pos:m.start()] + cls)
                    pos = m.start()
                depth = 1
            elif depth:
                depth = 0
            else:                              # END with no START
                out.append(html[pos:m.start()] + opn)
                pos = m.start()
        out.append(html[pos:])
        html = ''.join(out)
        if depth:                              # START never closed
            i = html.rfind(opn) + len(opn)
            html = html[:i] + cls + html[i:]
    return html


def strip_ai_commentary(html):
    """Drop LLM commentary cards. Inside <!-- tsj-ai-enriched --> pairs (only
    the enricher writes there) every non-FAQ card goes; elsewhere a card goes
    only if its heading AND its colour are the AI ones. Markers are never
    removed singly, so pair counts stay even/balanced."""
    if not html or 'sec-card' not in html:
        return html
    html = _repair_odd_markers(html)
    if AI_MARKER in html:
        rx = re.compile(re.escape(AI_MARKER) + r'(.*?)' + re.escape(AI_MARKER), re.S)
        html = rx.sub(lambda m: AI_MARKER + _drop_cards(m.group(1), lambda c: 'faq-' not in c)
                      + AI_MARKER, html)
    html = _drop_cards(html, lambda c: 'faq-' not in c
                       and bool(_AI_GRAD_RX.search(c[:300]))
                       and bool(_AI_HEAD_RX.search(_h2_text(c))))
    return _tidy_empty_markers(html)


_EMPTY_PAIR_RX = re.compile(r'\s*(?:' + re.escape(AI_MARKER) + r'\s*' + re.escape(AI_MARKER) + r'\s*)+')


def _tidy_empty_markers(html):
    """Several empty enricher marker pairs (and the blank lines removed cards
    left around them) -> one pair. Count stays even."""
    if AI_MARKER not in html:
        return html
    return _EMPTY_PAIR_RX.sub('\n' + AI_MARKER + '\n' + AI_MARKER + '\n', html)


# ── 2. Short headings ─────────────────────────────────────────────────────────
# Verbose labels -> short label. Keys are lowercase.
_LABEL_SHORT = {
    'job overview': 'Overview', 'result overview': 'Overview', 'admit card overview': 'Overview',
    'answer key overview': 'Overview', 'admission overview': 'Overview',
    'syllabus overview': 'Overview', 'scheme overview': 'Overview',
    'important dates & timelines': 'Important Dates',
    'application fee details': 'Application Fee',
    'eligibility & qualification': 'Eligibility',
    'qualification / eligibility': 'Eligibility',
    'eligibility criteria': 'Eligibility',
    'eligibility details': 'Eligibility',
    'salary details & pay scale': 'Salary',
    'salary & pay scale': 'Salary', 'salary structure': 'Salary', 'salary details': 'Salary',
    'selection process & exam pattern': 'Selection Process',
    'how to apply online step-by-step': 'How to Apply',
    'how to apply online': 'How to Apply',
    'important links & notification pdf': 'Important Links',
    'frequently asked questions (faq)': 'FAQs', 'frequently asked questions': 'FAQs', 'faq': 'FAQs',
    'vacancy details & eligibility': 'Vacancy Details',
    'subject-wise vacancy details': 'Subject-wise Vacancy',
    'category-wise vacancy details': 'Category-wise Vacancy',
    'application fees': 'Application Fee',
    'salary/ stipend': 'Salary / Stipend', 'salary stipend': 'Salary / Stipend',
    'eligibility section': 'Eligibility',
    'vacancy': 'Vacancy Details',
}

# Section labels a long heading may END with ("<org> <year> <label>").
_KNOWN_LABELS = sorted({
    'important dates', 'application fee', 'age limit', 'vacancy details', 'eligibility',
    'eligibility criteria', 'educational qualification', 'qualification', 'selection process',
    'exam pattern', 'syllabus', 'salary', 'salary details', 'salary structure', 'pay scale',
    'how to apply', 'important links', 'important instructions', 'required documents',
    'documents required', 'faqs', 'faq', 'notification pdf', 'physical eligibility',
    'physical standards', 'admit card', 'answer key', 'result', 'cut off', 'cutoff marks',
    'exam date', 'exam schedule', 'merit list', 'overview', 'counselling schedule',
    'category wise vacancy', 'post wise vacancy', 'post-wise vacancy', 'vacancy',
    'interview details', 'walk-in procedure', 'walk-in details', 'application form',
    'age limit and relaxation', 'age limit & relaxation', 'age relaxation', 'reservation details',
} | set(_LABEL_SHORT), key=len, reverse=True)
_KNOWN_LABELS_SET = set(_KNOWN_LABELS)

_YEAR_RX = re.compile(r'\b(?:19|20)\d\d(?:\s*[-–]\s*\d{2,4})?\b(?!\s*(?:posts?|vacanc|seats?)\b)', re.I)
# Words that, sitting right before the year, name the section ("... Vacancy 2026 Post-wise Details").
_PRE_YEAR_NOUN = re.compile(
    r'\b(vacancy|syllabus|result|admit card|answer key|exam date|cut ?off|salary|'
    r'exam pattern|admission|merit list|notification)\s*$', re.I)


def _tidy(label):
    label = re.sub(r'\s+', ' ', label).strip(' :-–—|,')
    if not label:
        return ''
    short = _LABEL_SHORT.get(label.lower())
    if short:
        return short
    if label.islower():
        label = label[:1].upper() + label[1:]
    return label


def _is_label(x):
    x = re.sub(r'\s+', ' ', x).strip(' :-–—|,').lower()
    return x in _LABEL_SHORT or x in _KNOWN_LABELS_SET


def _vac_total(tail):
    m = re.match(r'(?i)vacancy details total\s*:\s*([\d,]+)\s*posts?$', tail.strip())
    if not m:
        return ''
    n = m.group(1)
    return f'Vacancy Details ({n} Post{"" if n.lstrip("0") == "1" else "s"})'


def short_heading(text):
    """Return the short, title-free form of a section heading."""
    t = re.sub(r'\s+', ' ', _html.unescape(text or '')).strip()
    if not t:
        return t
    low = t.lower()
    if low in _LABEL_SHORT:
        return _LABEL_SHORT[low]
    if low in _KNOWN_LABELS_SET:              # already a plain label
        return t
    if re.fullmatch(r'(?i)vacancy details \(\d[\d,]* posts?\)', t):
        return t
    # "<title> : <label>" (generator's dynamic headings). The title itself may
    # hold " : " ("UPPSC ATP 2025 : Pre : Age Limit") and so may the label
    # ("Vacancy Details Total : 389 Posts"): take the first split whose tail
    # is a known label.
    if ' : ' in t:
        bits = t.split(' : ')
        for i in range(1, len(bits)):
            tail = ' : '.join(bits[i:])
            if _vac_total(tail):
                return _vac_total(tail)
            if _is_label(tail) or re.match(r'(?i)age limit as on\b', tail):
                return _tidy(tail)
        head, tail = t.split(' : ', 1)
        if len(head.split()) >= 2:
            return _tidy(tail)
    # "<label> – <title>" → label
    m = re.match(r'^(.{3,45}?)\s+[–—-]\s+.+$', t)
    if m and _is_label(m.group(1)):
        return _tidy(m.group(1))
    # "<title> <label> 2026" → drop the trailing year, then retry
    t2 = re.sub(r'\s*\b(?:19|20)\d\d\s*$', '', t)
    if t2 != t and t2:
        r = short_heading(t2)
        if r != t2:
            return r
    # "<label> for <title> 2026 <rest>" → "<label> for <rest>" / "<label>?"
    m = re.match(r'(?i)^(.{3,40}?)\s+for\s+.+?\b(?:19|20)\d\d\b\s*(.*)$', t)
    if m:
        lead, rest = m.group(1).strip(), m.group(2).strip()
        if not (_is_label(lead) or re.match(
                r'(?i)(who|what|how|where|when|which|important|advice|instructions|preparation|tips|steps|'
                r'reservation|eligibility|documents|notes?)\b', lead)):
            m = None
    if m:
        if _is_label(rest):
            return _tidy(rest)
        if not rest or rest in ('?', '.'):
            return _tidy(lead) + ('?' if rest == '?' and not _is_label(lead) else '')
        return f'{lead} for {rest}'
    # "<title> <known label>" → label
    for lab in _KNOWN_LABELS:
        if low.endswith(' ' + lab) and len(t) - len(lab) > 4:
            pre = low[:-len(lab)].strip()
            if re.search(r'(?:wise|category|post|subject|final|tentative|provisional|revised)$', pre):
                continue
            return _tidy(t[-len(lab):])
    # "<org> <post> <noun> 2026 <tail>" → "<noun> <tail>" / "<tail>"
    ms = list(_YEAR_RX.finditer(t))
    if ms:
        m = ms[-1]
        before, tail = t[:m.start()].strip(), t[m.end():].strip(' :-–—|,')
        if re.match(r'(?i)(?:how|what|why|when|where|which|who)\b', before):
            return t                           # a question: keep it whole
        if tail.startswith('(') and tail.endswith(')'):
            tail = tail[1:-1].strip()
        # "... Vacancy 2026 Out" / "... Notification PDF Out": "Out" is news
        # wording, not a section name
        tail = re.sub(r'(?i)\s*\b(?:out|released)\s*$', '', tail).strip()
        if not tail:
            noun = _PRE_YEAR_NOUN.search(before)
            if noun:
                return _tidy(noun.group(1))
        if re.search(r'[A-Za-z]{3}', tail):
            noun = _PRE_YEAR_NOUN.search(before)
            if noun and noun.group(1).lower() not in tail.lower():
                _w = re.fullmatch(r'(?i)(\w+)-?\s*wise(?:\s+details)?', tail)
                if _w:
                    tail = f'{_w.group(1).title()}-wise {noun.group(1)}' + (' Details' if 'details' in tail.lower() else '')
                elif re.fullmatch(r'(?i)details', tail):
                    tail = f'{noun.group(1)} Details'
            tail = _tidy(tail)
            dm = re.match(r'^(.{3,45}?)\s+[–—-]\s+.+$', tail)
            return _tidy(dm.group(1)) if dm and _is_label(dm.group(1)) else tail
    return t


def shorten_headings(html):
    def _sub(m):
        txt = re.sub(r'<[^>]+>', '', m.group(2))
        new = short_heading(txt)
        if not new or new == _html.unescape(txt).strip():
            return m.group(0)
        return m.group(1) + _html.escape(new, quote=False) + m.group(3)
    return re.sub(r'(<div class="sec-head"[^>]*>.*?<h2[^>]*>)(.*?)(</h2>)', _sub, html, flags=re.S)


# ── 3. Merge duplicate cards ──────────────────────────────────────────────────
_GROUP = {
    'overview': 'overview', 'details': 'overview', 'basic details': 'overview',
    'eligibility': 'eligibility', 'qualification': 'eligibility',
    'educational qualification': 'eligibility',
    'important links': 'links', 'useful links': 'links',
    'faqs': 'faq', 'faq': 'faq',
    'salary': 'salary', 'pay scale': 'salary',
    'how to apply': 'how to apply',
    'required documents': 'documents', 'documents required': 'documents',
}


def _group_key(heading):
    k = re.sub(r'\s+', ' ', heading.lower()).strip()
    k = re.sub(r'\s*\(\d[\d,]*\s*posts?\)$', '', k)
    return _GROUP.get(k, k)


def _words(s):
    s = _html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).lower()
    return set(re.findall(r'[a-z0-9]+', s))


def _body_of(card):
    m = re.search(r'<div class="sec-body">(.*)</div>\s*</(?:section|div)>\s*$', card, re.S)
    return m.group(1) if m else ''


_ITEM_RX = re.compile(r'<(li|p)\b[^>]*>(.*?)</\1>', re.S)


def _new_items(body, old_w):
    """List items / paragraphs of body that are not already in old_w, as a
    <ul>. None when body is not made of such items (tables etc.), so the
    caller appends it whole rather than lose anything."""
    items = _ITEM_RX.findall(body)
    if not items:
        return None
    covered = ' '.join(m[1] for m in items)
    if len(_words(covered)) < 0.9 * len(_words(body)):
        return None
    fresh = []
    for _tag, inner in items:
        w = _words(inner)
        if w and not w <= old_w:
            fresh.append(f'<li>{inner}</li>')
    return f'<ul class="val-list">{"".join(fresh)}</ul>' if fresh else ''


def merge_duplicate_cards(html):
    if not html or html.count('class="sec-card"') < 2:
        return html
    parts = _CARD_SPLIT.split(html)
    out, first = [], {}          # group key -> index into out
    for part in parts:
        card, glue = _card_bounds(part)
        head = _h2_text(card) if card else ''
        if not head:
            out.append(part)
            continue
        key = _group_key(head)
        if key not in first or key == 'additional details':
            first.setdefault(key, len(out))
            out.append(part)
            continue
        i = first[key]
        prev_card, prev_glue = _card_bounds(out[i])
        if key == 'faq':                       # one FAQ list only, keep the first
            out.append(glue)
            continue
        new_body, old_body = _body_of(card), _body_of(prev_card)
        new_w, old_w = _words(new_body), _words(old_body)
        if not new_w or new_w <= old_w:
            out.append(glue)                   # later card adds nothing
            continue
        if old_w and old_w <= new_w:
            merged_body = new_body             # earlier card fully inside later one
        elif len(new_w & old_w) >= 0.6 * len(new_w):
            # mostly the same text: add only the items/paragraphs that are new
            extra = _new_items(new_body, old_w)
            merged_body = old_body + extra if extra is not None else old_body + new_body
        else:
            merged_body = old_body + new_body
        pm = re.search(r'<div class="sec-body">(.*)</div>\s*</(?:section|div)>\s*$', prev_card, re.S)
        if pm:
            prev_card = prev_card[:pm.start(1)] + merged_body + prev_card[pm.end(1):]
            if key == 'overview':              # "Details" + "Overview" -> "Overview"
                prev_card = re.sub(r'(<h2[^>]*>).*?(</h2>)', r'\1Overview\2', prev_card, count=1, flags=re.S)
            out[i] = prev_card + prev_glue
            out.append(glue)
        else:
            out.append(part)
    return ''.join(out)


def _plain(s):
    t = _html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).lower()
    # 2026-09-03 -> 03/09/2026 so ISO and Indian date forms compare equal
    t = re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b', r'\3/\2/\1', t)
    return re.sub(r'\s+', ' ', t).strip()


def drop_repeated_scalar_cards(html):
    """Leftover one-value cards (generic fa-circle-dot cards such as
    "Application Start: 2026-09-03", "Admit Card Date: Before Exam Date") are
    dropped when that value is already shown elsewhere on the page."""
    if not html or 'fa-circle-dot' not in html:
        return html
    parts = _CARD_SPLIT.split(html)
    out = []
    for n, part in enumerate(parts):
        card, glue = _card_bounds(part)
        if card and 'fa-circle-dot' in card[:400]:
            val = _plain(_body_of(card))
            if val and len(val) <= 80:
                rest = _plain(''.join(parts[:n]) + glue + ''.join(parts[n + 1:]))
                if val in rest:
                    out.append(glue)
                    continue
        out.append(part)
    return ''.join(out)


# Source-site filler sentences: same words on every page, no facts.
_FILLER_RX = re.compile(
    r'(?:[^<>.:]{0,120}:\s*)?Get complete details about [^<>.]{0,250}?\band more\.?\s*', re.I)


def drop_filler_sentences(html):
    return _FILLER_RX.sub('', html) if html and 'complete details about' in html else html


def drop_echo_subheadings(html):
    """Inside a card, an <h3> that only repeats the card's own <h2> is noise;
    empty paragraphs (left after filler removal) too."""
    if not html or 'sec-card' not in html:
        return html
    html = re.sub(r'<p class="edu-para">\s*</p>', '', html)
    out = []
    for part in _CARD_SPLIT.split(html):
        card, glue = _card_bounds(part)
        h2 = _h2_text(card).lower() if card else ''
        if h2:
            def _h3(m):
                t = _html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip().lower()
                return '' if t == h2 else m.group(0)
            card = re.sub(r'<h3[^>]*>(.*?)</h3>', _h3, card, flags=re.S)
            part = card + glue
        out.append(part)
    return ''.join(out)


def humanize_detail_html(html):
    """Full pass for a built detail page (or a fragment of section cards)."""
    html = strip_ai_commentary(html)
    html = drop_internal_cards(html)
    html = drop_filler_sentences(html)
    html = shorten_headings(html)
    html = merge_duplicate_cards(html)
    html = drop_repeated_scalar_cards(html)
    html = drop_echo_subheadings(html)
    return _tidy_empty_markers(html)
