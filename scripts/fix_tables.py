"""
Make scraped tables readable. Used by clean_pages.py; running it again changes nothing.

Job data comes from many sites, and two things go wrong:
  * several different tables get merged into one, leaving most cells empty
    -> split back into separate tables, empty columns removed
  * raw data (type / text / items / rows) is printed as tables inside tables
    -> turned into normal paragraphs, lists, links and tables
Wide tables are also marked so that phones can show each row as a card.
"""
import html
import re

TAG_RE = re.compile(r"<(/?)(table|tr|th|td)\b([^>]*)>", re.I)
LIST_TAG_RE = re.compile(r"<(/?)(ul|ol|li)\b[^>]*>", re.I)
SR_RE = re.compile(r"^(?:sr|s|sl)\.?\s*(?:no)?\.?$", re.I)
BLOCK_COLUMNS = {"sr.", "type", "text", "style", "items", "headers", "rows", "links"}
BLOCK_TYPES = {"paragraph", "list", "table", "heading", "important_links", "merged_info"}
BEFORE_RE = re.compile(r'<div class="tbl-scroll">\s*\Z')
AFTER_RE = re.compile(r"\s*</div>")
PHONE_WIDTH = 350  # pixels available for a table on a small phone


def text_of(cell):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", cell)).split())


def is_empty(cell):
    # Only truly blank cells: "-" is a real value (for example no posts in a category).
    return not text_of(cell) and not re.search(r"<(a|img|ul|ol|table|input|svg)\b", cell)


def find_tables(page):
    """Yield (start, end) of every outermost table."""
    depth, start = 0, 0
    for m in TAG_RE.finditer(page):
        if m.group(2).lower() != "table":
            continue
        if not m.group(1):
            if depth == 0:
                start = m.start()
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0:
                yield start, m.end()


def parse(table):
    """Rows of a table as lists of [tag, attributes, inner html]; inner tables stay inside cells."""
    rows, depth, cell = [], 0, None
    for m in TAG_RE.finditer(table):
        closing, tag = bool(m.group(1)), m.group(2).lower()
        if tag == "table":
            depth += -1 if closing else 1
        elif depth != 1:
            continue
        elif tag == "tr" and not closing:
            rows.append([])
        elif tag in ("td", "th"):
            if not closing and rows:
                cell = (tag, m.group(3), m.end())
            elif closing and cell:
                rows[-1].append([cell[0], cell[1], table[cell[2]:m.start()]])
                cell = None
    return [r for r in rows if r]


def list_items(fragment):
    """Inner html of the items of the first list in the fragment."""
    items, depth, start = [], 0, None
    for m in LIST_TAG_RE.finditer(fragment):
        closing, tag = bool(m.group(1)), m.group(2).lower()
        if tag == "li":
            if depth == 1 and not closing:
                start = m.end()
            elif depth == 1 and closing and start is not None:
                items.append(fragment[start:m.start()])
                start = None
        else:
            depth += -1 if closing else 1
            if depth == 0:
                break
    return items


def paragraph(cell):
    cell = cell.strip()
    if re.match(r"<(p|ul|ol|div|h\d|table)\b", cell):
        return cell
    return "<p>%s</p>" % cell


def too_wide(heads, rows):
    """Would this table be hard to read on a phone?"""
    if len(heads) < 3:
        return False
    columns = [[h] for h in heads]
    for row in rows:
        for i, (_, value) in enumerate(row[:len(heads)]):
            columns[i].append(value)
    need, long_columns = 0, 0
    for cells in columns:
        texts = [text_of(c) for c in cells]
        long_columns += max(len(t) for t in texts) > 60
        longest = max((len(w) for t in texts for w in t.split()), default=1)
        need += longest * 7 + 14
    if len(heads) == 3:  # one long column still reads well, two squeeze each other
        return long_columns >= 2
    return long_columns >= 1 or need > PHONE_WIDTH


def build_table(heads, rows):
    """heads: list of html; rows: list of lists of (attributes, html)."""
    count = len(heads)
    stack = too_wide(heads, rows)
    kind = " tx-stack" if stack else " tx-tight" if count >= 4 else ""
    out = ['<div class="tbl-scroll"><table class="data-table%s"><thead><tr>' % kind]
    out += ["<th>%s</th>" % h for h in heads]
    out.append("</tr></thead><tbody>")
    labels = [html.escape(text_of(h), quote=True) for h in heads]
    for row in rows:
        out.append("<tr>")
        column = 0
        for attrs, value in row:
            if stack and column < count:
                empty = ' data-empty="1"' if is_empty(value) else ""
                attrs += ' data-label="%s"%s' % (labels[column], empty)
            out.append("<td%s>%s</td>" % (attrs, value))
            span = re.search(r'colspan="?(\d+)', attrs)
            column += int(span.group(1)) if span else 1
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def from_links(names, rows):
    url_at = names.index("url")
    label_at = next((i for i, n in enumerate(names) if n in ("text", "label")), None)
    items = []
    for row in rows:
        href = re.search(r'href="([^"]+)"', row[url_at][2])
        if not href:
            return None
        label = text_of(row[label_at][2]) if label_at is not None else ""
        items.append('<li><a href="%s" target="_blank" rel="noopener noreferrer">%s</a></li>'
                     % (href.group(1), html.escape(label or html.unescape(href.group(1)), quote=False)))
    return '<ul class="tx-links">%s</ul>' % "".join(items)


def from_sections(names, rows):
    out = []
    for row in rows:
        cells = dict(zip(names, (c[2].strip() for c in row)))
        heading = text_of(cells.get("heading", ""))
        body = cells.get("content", "")
        if heading:
            out.append("<h3>%s</h3>" % html.escape(heading, quote=False))
        if not is_empty(body):
            out.append(paragraph(body))
    return '<div class="tx-block">%s</div>' % "".join(out)


def from_blocks(names, rows):
    out = []
    for row in rows:
        cells = dict(zip(names, (c[2].strip() for c in row)))
        text = cells.get("text", "")
        links = cells.get("links", "")
        # A paragraph that only repeats the text of its own link is dropped.
        if text and not is_empty(text) and not (links and text_of(text) == text_of(links)):
            out.append(paragraph(text))
        if cells.get("items"):
            out.append(cells["items"])
        heads = list_items(cells.get("headers", ""))
        body = [list_items(item) or [item] for item in list_items(cells.get("rows", ""))]
        if body:
            if not heads:
                heads, body = body[0], body[1:]
            width = max([len(heads)] + [len(r) for r in body])
            heads += [""] * (width - len(heads))
            out.append(tidy(heads, [[("", v) for v in r + [""] * (width - len(r))] for r in body]))
        elif cells.get("rows") and not is_empty(cells["rows"]):
            out.append(paragraph(cells["rows"]))
        if links:
            out.append(links)
    return '<div class="tx-block">%s</div>' % "".join(out)


def column_groups(count, first, rows):
    """Groups of columns that are ever filled in the same row."""
    parent = list(range(count))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    used = set()
    for row in rows:
        filled = [i for i in range(first, count) if not is_empty(row[i][1])]
        used.update(filled)
        for i in filled[1:]:
            parent[root(i)] = root(filled[0])
    groups = {}
    for i in sorted(used):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def tidy(heads, rows):
    """Split a merged table and drop empty columns."""
    count = len(heads)
    spans = any("span=" in attrs for row in rows for attrs, _ in row)
    if count > 1 and not spans:
        for row in rows:
            # "Total | 21" under three columns: let "Total" cover the gap.
            if 1 < len(row) < count and text_of(row[0][1]).lower().startswith(("total", "grand total")):
                row[0] = (' colspan="%d"' % (count - len(row) + 1), row[0][1])
    even = all(len(row) == count for row in rows)
    if count < 3 or spans or not even or not rows:
        return build_table(heads, rows)
    first = 1 if SR_RE.match(text_of(heads[0])) else 0
    groups = column_groups(count, first, rows)
    if not groups or (len(groups) == 1 and len(groups[0]) == count - first):
        return build_table(heads, rows)
    tables = []
    for group in groups:
        part = [row for row in rows if any(not is_empty(row[i][1]) for i in group)]
        part_heads = [heads[i] for i in group]
        part_rows = [[row[i] for i in group] for row in part]
        if first and len(part_rows) > 1:
            part_heads.insert(0, heads[0])
            number = 0
            for new, old in zip(part_rows, part):
                if text_of(old[0][1]).isdigit():
                    number += 1
                    new.insert(0, ("", str(number)))
                else:
                    new.insert(0, old[0])
        tables.append(build_table(part_heads, part_rows))
    return "".join(tables)


def convert(table):
    """New html for one table, or None when it should stay as it is."""
    opening = table[:table.index(">") + 1]
    if "data-table" not in opening or "<caption" in table:
        return None
    rows = parse(table)
    if len(rows) < 2 or any(c[0] != "th" or "span=" in c[1] for c in rows[0]):
        return None
    if any(c[0] == "th" for row in rows[1:] for c in row):
        return None
    for row in rows[1:]:
        for cell in row:
            cell[1] = re.sub(r'\s*data-(?:label|empty)="[^"]*"', "", cell[1])
            cell[2] = fix_tables(cell[2])
    heads = [c[2] for c in rows[0]]
    names = [text_of(h).lower() for h in heads]
    body = rows[1:]
    even = all(len(r) == len(names) for r in body)
    if even and "url" in names and set(names) <= {"sr.", "text", "label", "url"}:
        links = from_links(names, body)
        if links:
            return links
    if even and "content" in names and "heading" in names and set(names) <= {"sr.", "heading", "content"}:
        return from_sections(names, body)
    if even and "type" in names and set(names) <= BLOCK_COLUMNS:
        at = names.index("type")
        if all(text_of(r[at][2]) in BLOCK_TYPES for r in body):
            return from_blocks(names, body)
    return tidy(heads, [[(c[1], c[2]) for c in row] for row in body])


def fix_tables(page):
    """Rewrite every table in a piece of html."""
    if "data-table" not in page:
        return page
    out, last = [], 0
    for start, end in find_tables(page):
        new = convert(page[start:end])
        if new is None:
            continue
        near = max(last, start - 80)  # look only just around the table
        before = BEFORE_RE.search(page, near, start)
        after = AFTER_RE.match(page, end)
        if before and after:
            start, end = before.start(), after.end()
        elif new.startswith('<div class="tbl-scroll">') and new.count("<table") == 1:
            new = new[len('<div class="tbl-scroll">'):-len("</div>")]
        out.append(page[last:start])
        out.append(new)
        last = end
    out.append(page[last:])
    return "".join(out)
