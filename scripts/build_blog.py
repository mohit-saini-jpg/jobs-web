#!/usr/bin/env python3
"""build_blog.py -- content/blog/<slug>.md se /blog/ pages banata hai.

Likhta hai: /blog/<slug>/, /blog/ (+ /blog/page/N/), /blog/category/<cat>/, sitemap-blog.xml,
aur sitemap-index.xml me us sitemap ki entry.

Markdown aur front matter UNTRUSTED hain: raw HTML hamesha escape, sirf http/https ya site ke
andar ke link, slug sirf [a-z0-9-]. Kharab file skip hoti hai (saaf error), build nahi rukta.
Koi sahi post na ho to kuch bhi nahi likhta. Kuch delete nahi karta. Sirf stdlib.

Format: DOCUMENTATION/MODULES/BLOG.md
Run: python scripts/build_blog.py   (CI: auto-update-jobs.yml, generate_all.py ke baad)
"""
import argparse
import ast
import datetime
import html
import json
import os
import re
import shutil
import sys

CODE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.topsarkarijobs.com"
BRAND = " | Top Sarkari Jobs"
PER_PAGE = 10
MAX_BYTES = 1_000_000
MAX_IMAGE_BYTES = 3_000_000
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
IMAGE_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\.(?:png|jpe?g|webp)")
RESERVED = {"category", "page"}
CHECKED_PREFIXES = ("/jobs/", "/section/", "/qualification/", "/category/", "/state-jobs/",
                    "/education/", "/all-jobs/", "/blog/")

WARNINGS = []


class BadPost(ValueError):
    pass


def warn(msg):
    WARNINGS.append(msg)
    print(f"WARNING: blog: {msg}", file=sys.stderr)


def esc(value):
    return html.escape(str(value), quote=True)


def plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def clip(text, limit):
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-|")
    return (cut or text[:limit - 1]) + "…"


def page_title(text):
    return text + BRAND if len(text) + len(BRAND) <= 70 else clip(text, 70)


def ld(data):
    """JSON-LD that cannot close its own <script> tag."""
    body = json.dumps(data, ensure_ascii=False)
    body = body.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return f'<script type="application/ld+json">{body}</script>'


# ── Links ────────────────────────────────────────────────────────────────────
class Site:
    """What exists on the site, so the blog never links to a 404 or a 301."""

    def __init__(self, root, moved=None):
        self.root = root
        self.moved = moved or (lambda path: None)
        self.blog_paths = set()
        self.official = set()  # hosts of the post's official sources

    def rel(self, url):
        host = (re.match(r"(?i)https?://([^/?#:]+)", url) or [None, ""])[1].lower()
        ours = host in self.official or host.endswith((".gov.in", ".nic.in"))
        return "noopener noreferrer" if ours else "noopener nofollow"

    def has(self, path):
        if path == "/" or path in self.blog_paths:
            return True
        parts = [p for p in path.split("/") if p]
        if ".." in parts:
            return False
        local = os.path.join(self.root, *parts)
        return os.path.isfile(local) or os.path.isfile(os.path.join(local, "index.html"))

    def link(self, url):
        """Safe href for a link written in a post, or None."""
        url = str(url).strip()
        if not url or re.search(r"[\x00-\x20\\<>\"']", url):
            return None
        if url.startswith(BASE + "/"):
            url = url[len(BASE):]
        if re.match(r"(?i)https?://[^/]", url):
            return url
        if url.startswith("#"):
            return url
        if not url.startswith("/") or url.startswith("//"):
            return None
        path, sep, tail = re.match(r"([^?#]*)([?#]?)(.*)", url).groups()
        path = self.moved(path) or path
        if path.startswith(CHECKED_PREFIXES) and not self.has(path):
            return None
        return path + sep + tail


# ── Markdown (small safe subset: everything is escaped, raw HTML never passes) ──
TOKEN_RE = re.compile(
    r"`(?P<code>[^`\n]+)`"
    r"|(?P<img>!)?\[(?P<text>[^\[\]]*)\]\(\s*(?P<url>(?:[^()\s]|\([^()\s]*\))*)(?:\s+\"[^\"]*\")?\s*\)")


def emphasis(text):
    text = esc(text)
    text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<![\w*])\*(?=[^\s*])([^*]+?)(?<=[^\s*])\*(?![\w*])", r"<em>\1</em>", text)


def inline(text, site, alt_default):
    held = []

    def hold(m):
        if m.group("code") is not None:
            held.append(f"<code>{esc(m.group('code'))}</code>")
        else:
            url = site.link(m.group("url"))
            label = m.group("text").strip()
            if m.group("img"):
                if url and not url.startswith("#"):
                    held.append(f'<img src="{esc(url)}" alt="{esc(label or alt_default)}" loading="lazy">')
                else:
                    warn(f"image dropped, address not allowed: {m.group('url')[:80]}")
                    held.append(esc(label))
            elif url:
                outside = f' target="_blank" rel="{site.rel(url)}"' if url.startswith("http") else ""
                held.append(f'<a href="{esc(url)}"{outside}>{emphasis(label or url)}</a>')
            else:
                warn(f"link dropped, address not allowed or not on the site: {m.group('url')[:80]}")
                held.append(emphasis(label))
        return f"\x00{len(held) - 1}\x00"

    out = emphasis(TOKEN_RE.sub(hold, text.replace("\x00", "")))
    return re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], out)


LIST_RE = re.compile(r"^(\s*)(?:([-*+])|(\d{1,3})[.)])\s+(.*)$")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def render_list(items, inline_fn):
    """items = [(indent, ordered, text)] -> nested <ul>/<ol>."""
    out, stack = [], []
    for indent, ordered, text in items:
        tag = "ol" if ordered else "ul"
        while stack and indent < stack[-1][0]:
            out.append(f"</li></{stack.pop()[1]}>")
        if stack and indent == stack[-1][0] and tag != stack[-1][1]:
            out.append(f"</li></{stack.pop()[1]}>")
        if not stack or indent > stack[-1][0]:
            out.append(f"<{tag}>")
            stack.append((indent, tag))
        else:
            out.append("</li>")
        out.append(f"<li>{inline_fn(text)}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def blocks(body, site, alt_default, depth=0):
    """Markdown -> [(kind, html)]; kind is 'h2', 'h3', 'h4' or 'x'."""
    def il(text):
        return inline(text, site, alt_default)

    lines = re.sub(r"<!--.*?-->", "", body, flags=re.S).split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        head = HEAD_RE.match(s)
        if not s:
            i += 1
        elif s.startswith("```"):
            code, i = [], i + 1
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append(("x", f"<pre><code>{esc(chr(10).join(code))}</code></pre>"))
        elif head:
            level = min(max(len(head.group(1)), 2), 4)  # the post title is the only h1
            out.append((f"h{level}", f"<h{level}>{il(head.group(2))}</h{level}>"))
            i += 1
        elif re.fullmatch(r"(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,}", s):
            out.append(("x", "<hr>"))
            i += 1
        elif "|" in s and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]) and "|" in lines[i + 1]:
            header, rows, i = cells(s), [], i + 2
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(cells(lines[i]))
                i += 1
            thead = "".join(f"<th>{il(c)}</th>" for c in header)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{il(c)}</td>" for c in (r + [""] * len(header))[:len(header)]) + "</tr>"
                for r in rows)
            out.append(("x", f'<div class="blog-table"><table><thead><tr>{thead}</tr></thead>'
                             f"<tbody>{tbody}</tbody></table></div>"))
        elif s.startswith(">") and depth < 3:
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            inner = "".join(h for _, h in blocks("\n".join(quote), site, alt_default, depth + 1))
            out.append(("x", f"<blockquote>{inner}</blockquote>"))
        elif LIST_RE.match(line):
            items = []
            while i < n:
                m = LIST_RE.match(lines[i])
                if m:
                    items.append((len(m.group(1)), bool(m.group(3)), m.group(4)))
                elif items and lines[i].strip() and lines[i][:1].isspace():
                    indent, ordered, text = items[-1]
                    items[-1] = (indent, ordered, f"{text} {lines[i].strip()}")
                else:
                    break
                i += 1
            out.append(("x", render_list(items, il)))
        else:
            para = [s]
            i += 1
            while i < n:
                t = lines[i].strip()
                if (not t or t.startswith(("```", ">")) or HEAD_RE.match(t) or LIST_RE.match(lines[i])
                        or ("|" in t and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]))):
                    break
                para.append(t)
                i += 1
            out.append(("x", f"<p>{il(' '.join(para))}</p>"))
    return out


# ── Front matter (small YAML-like subset) ────────────────────────────────────
KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$")


def scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return str(json.loads(value))
        except ValueError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def flow(value):
    value = value.strip()
    if value[:1] in ("[", "{"):
        try:
            return json.loads(value)
        except ValueError:
            if value.startswith("[") and value.endswith("]"):
                return [scalar(v) for v in value[1:-1].split(",") if v.strip()]
            raise BadPost(f"cannot read front matter value: {value[:60]}")
    if value in ("|", ">", "|-", ">-"):
        raise BadPost("multi-line front matter values (| or >) are not supported")
    return scalar(value)


def front_matter(text):
    """(dict, body)."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    m = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    if not m:
        raise BadPost("front matter missing: the file must start with --- and close it with ---")
    meta, key = {}, None
    for line in m.group(1).split("\n"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        top = KEY_RE.match(line.rstrip())
        if top:
            key = top.group(1).lower()
            meta[key] = flow(top.group(2)) if top.group(2) else []
            continue
        if key is None or not isinstance(meta[key], list):
            raise BadPost(f"cannot read front matter line: {s[:60]}")
        if s == "-" or s.startswith("- "):
            item = s[1:].strip()
            pair = KEY_RE.match(item)
            if pair:
                meta[key].append({pair.group(1).lower(): scalar(pair.group(2) or "")})
            elif item:
                meta[key].append(flow(item))
        else:
            pair = KEY_RE.match(s)
            if not pair or not meta[key] or not isinstance(meta[key][-1], dict):
                raise BadPost(f"cannot read front matter line: {s[:60]}")
            meta[key][-1][pair.group(1).lower()] = scalar(pair.group(2) or "")
    return meta, text[m.end():]


# ── Posts ────────────────────────────────────────────────────────────────────
def text_field(meta, key, limit, required=False):
    value = meta.get(key)
    if value in (None, [], ""):
        if required:
            raise BadPost(f"front matter '{key}' is required")
        return ""
    if not isinstance(value, str):
        raise BadPost(f"front matter '{key}' must be text")
    return clip(value, limit)


def as_list(value):
    if value in (None, ""):
        return []
    return value if isinstance(value, list) else [value]


def date_field(meta, key, default=None):
    value = text_field(meta, key, 40, required=default is None)
    if not value:
        return default
    try:
        if not re.match(r"\d{4}-\d{2}-\d{2}(?:$|[T ])", value):
            raise ValueError
        return datetime.date.fromisoformat(value[:10])
    except ValueError:
        raise BadPost(f"front matter '{key}' must be a real date, YYYY-MM-DD")


def category_of(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60].strip("-")
    return (slug, name) if slug and slug != "page" else None


def sources_of(meta):
    out = []
    for item in as_list(meta.get("sources")):
        url = item.get("url", "") if isinstance(item, dict) else item
        url = str(url).strip()
        if not re.match(r"(?i)https?://[^/\s]", url) or re.search(r"[\s<>\"\\]", url):
            warn(f"source dropped, not an http/https address: {url[:80]}")
            continue
        title = str(item.get("title") or "") if isinstance(item, dict) else ""
        out.append((clip(title, 160) or re.sub(r"(?i)^https?://(www\.)?", "", url).split("/")[0], url))
    return out


def related_of(meta, site):
    out = []
    for item in as_list(meta.get("related_jobs")):
        title = str(item.get("title") or "") if isinstance(item, dict) else ""
        ref = str(item.get("url") or item.get("slug") or "") if isinstance(item, dict) else str(item)
        ref = ref.strip()
        if SLUG_RE.fullmatch(ref):
            ref = f"/jobs/{ref}/"
        url = site.link(ref)
        if not url or not url.startswith("/") or not site.has(url.split("#")[0].split("?")[0]):
            warn(f"related job dropped, page not on the site: {ref[:80]}")
            continue
        if not title:
            page = os.path.join(site.root, *[p for p in url.split("/") if p], "index.html")
            try:
                with open(page, encoding="utf-8", errors="ignore") as f:
                    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", f.read(), re.S)
                title = plain(h1.group(1)) if h1 else ""
            except OSError:
                pass
        title = title or url.strip("/").rsplit("/", 1)[-1].replace("-", " ").title()
        out.append((clip(title, 160), url))
    return out


def image_of(meta, content_dir, site, slug):
    """(src, absolute url, source file to copy) or None."""
    value = text_field(meta, "image", 500)
    if not value:
        return None
    if IMAGE_NAME_RE.fullmatch(value):
        source = os.path.join(content_dir, value)
        if (os.path.isfile(source) and not os.path.islink(source)
                and os.path.getsize(source) <= MAX_IMAGE_BYTES):
            return (f"/blog/{slug}/{value}", f"{BASE}/blog/{slug}/{value}", source)
        warn(f"{slug}: image file missing or over 3 MB: {value}")
        return None
    url = site.link(value)
    if url and url.startswith("http"):
        return (url, url, None)
    if url and url.startswith("/") and site.has(url):
        return (url, BASE + url, None)
    warn(f"{slug}: image dropped: {value[:80]}")
    return None


def read_post(path, site):
    name = os.path.basename(path)
    slug = name[:-3]
    if not SLUG_RE.fullmatch(slug) or len(slug) > 100 or slug in RESERVED:
        raise BadPost("file name must be a slug: a-z, 0-9 and single hyphens (not 'page' or 'category')")
    if os.path.islink(path) or os.path.getsize(path) > MAX_BYTES:
        raise BadPost("file is a link or larger than 1 MB")
    with open(path, encoding="utf-8") as f:
        meta, body = front_matter(f.read())
    post = {
        "slug": slug,
        "url": f"/blog/{slug}/",
        "title": text_field(meta, "title", 160, required=True),
        "meta": text_field(meta, "meta", 160, required=True),
        "date": date_field(meta, "date"),
        "body": body,
        "meta_raw": meta,
    }
    if not body.strip():
        raise BadPost("post has no text")
    post["updated"] = max(date_field(meta, "updated", post["date"]), post["date"])
    schema = [str(s).lower() for s in as_list(meta.get("schema"))]
    post["type"] = "NewsArticle" if {"news", "newsarticle"} & set(schema) else "Article"
    post["tags"] = [clip(str(t), 40) for t in as_list(meta.get("tags")) if str(t).strip()][:10]
    names = [text_field(meta, "category", 40)] + post["tags"]
    post["category"] = next((c for c in (category_of(n) for n in names if n) if c), None)
    return post


def load_posts(content_dir, site):
    if not os.path.isdir(content_dir):
        return []
    posts = []
    for name in sorted(os.listdir(content_dir)):
        if not name.endswith(".md") or name.lower() == "readme.md":
            continue
        try:
            posts.append(read_post(os.path.join(content_dir, name), site))
        except Exception as ex:  # one bad file must not stop the others
            warn(f"SKIPPED {name}: {ex}")
    return posts


# ── Page shell ───────────────────────────────────────────────────────────────
def site_shell():
    """Header/footer nav from generate_all.py (read, never imported) + cache version."""
    navs, version = {"_LIGHT_HEADER_NAV": "", "_LIGHT_FOOTER_NAV": ""}, "1"
    try:
        with open(os.path.join(CODE_ROOT, "generate_all.py"), encoding="utf-8") as f:
            source = f.read()
        for name in navs:
            m = re.search(rf"^{name}\s*=\s*(\(.*?^\))", source, re.S | re.M)
            navs[name] = ast.literal_eval(m.group(1))
    except Exception as ex:
        warn(f"header/footer links not read from generate_all.py: {ex}")
    try:
        with open(os.path.join(CODE_ROOT, "version.json"), encoding="utf-8") as f:
            version = re.sub(r"\W", "", str(json.load(f)["version"]))
    except Exception:
        pass
    return navs["_LIGHT_HEADER_NAV"], navs["_LIGHT_FOOTER_NAV"], version


CSS = """<style>
.blog{max-width:860px;margin:0 auto;padding:16px;line-height:1.7;overflow-wrap:break-word}
.blog a{color:#1d6dbc}.blog h1{font-size:1.6rem;line-height:1.3;margin:12px 0}
.blog h2{font-size:1.25rem;margin:24px 0 8px}.blog h3{font-size:1.08rem;margin:18px 0 6px}
.blog ul,.blog ol{padding-left:22px}.blog img{max-width:100%;height:auto;border-radius:8px}
.blog-meta{color:#64748b;font-size:.85rem}.blog-table{overflow-x:auto}
.blog table{border-collapse:collapse;width:100%}.blog th,.blog td{border:1px solid #e2e8f0;padding:8px;text-align:left}
.blog th{background:#eaf1fd}.blog pre{overflow-x:auto;background:#f1f5f9;padding:10px}
.blog blockquote{border-left:4px solid #1a56db;margin:12px 0;padding:4px 14px;background:#f8fafc}
.blog-list{list-style:none;padding:0!important}.blog-list li{border-bottom:1px solid #e2e8f0;padding:14px 0}
.blog-list h2{margin:0 0 4px;font-size:1.1rem}
.toc{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px 14px}.toc ul{margin:6px 0 0}
.toc .t-h3{margin-left:16px;font-size:.93rem}.changed{background:#fff4d6;border-radius:8px;padding:10px 14px}
.btns{display:flex;flex-wrap:wrap;gap:8px}.blog .btns a{border:1px solid #1d6dbc;border-radius:8px;padding:8px 14px;text-decoration:none}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.chips span{background:#eaf1fd;border-radius:14px;padding:3px 10px;font-size:.88rem}
.tool{border:1px solid #cbd5e1;border-radius:8px;padding:12px 14px;margin:18px 0}.tool h3{margin-top:0}
.tool input,.tool select,.tool button{font:inherit;padding:7px;margin:4px 8px 4px 0;max-width:100%}
.tool label{display:block;margin:6px 0}.tool output{display:block;font-weight:600;margin-top:8px}
.ok{color:#166534}.no{color:#991b1b}.filter{width:100%;padding:8px;margin:6px 0;box-sizing:border-box}
@media print{#headerPlaceholder,#footerPlaceholder,.toc,.btns,.chips,.tool button,.filter,.bc{display:none!important}}
</style>"""


def shell(parts, *, title, desc, path, og_type, og_image, schemas, crumbs, main, lang="en-IN", head=""):
    header, footer, version = parts
    canon = BASE + path
    trail = [("Home", "/")] + crumbs
    nav = '<span class="bc-sep">›</span>'.join(
        f'<a href="{esc(u)}">{esc(t)}</a>' if u else f'<span aria-current="page">{esc(t)}</span>'
        for t, u in trail)
    if lang == "hi":
        head = '<meta property="og:locale" content="hi_IN"/>\n' + head
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": t, "item": BASE + (u or path)}
        for i, (t, u) in enumerate(trail, 1)]}
    image_tags = ""
    if og_image:
        image_tags = (f'<meta property="og:image" content="{esc(og_image)}"/>\n'
                      f'<meta name="twitter:image" content="{esc(og_image)}"/>\n')
    scripts = "\n".join(ld(s) for s in [breadcrumb] + schemas)
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"/>
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large"/>
<link rel="canonical" href="{esc(canon)}"/>
<meta property="og:type" content="{og_type}"/>
<meta property="og:site_name" content="Top Sarkari Jobs"/>
<meta property="og:title" content="{esc(title)}"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:url" content="{esc(canon)}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{esc(title)}"/>
<meta name="twitter:description" content="{esc(desc)}"/>
{image_tags}{head}{scripts}
<script src="/tsj-config.js"></script>
<link rel="icon" href="/image.ico"/>
<link rel="stylesheet" href="/styles.css"/>
<link rel="stylesheet" href="/styles-detail.css"/>
<link rel="stylesheet" href="/fonts/fa/all.min.css"/>
<meta name="theme-color" content="#0d2257"/>
{CSS}
<script src="/analytics.js" defer></script>
</head>
<body>
<div id="headerPlaceholder">{header}</div>
<script src="/tsj-init.js?v={version}"></script>
<main id="main" class="blog">
<nav class="bc" aria-label="Breadcrumb">{nav}</nav>
{main}
</main>
<div id="footerPlaceholder">{footer}</div>
<script src="/tsj-footer-init.js?v={version}"></script>
<script src="/tsj-menu.js?v={version}" defer></script>
</body>
</html>
"""


def time_tag(day):
    return f'<time datetime="{day.isoformat()}">{day.day} {day.strftime("%b %Y")}</time>'


PREFERRED = "https://www.google.com/preferences/source?q=topsarkarijobs.com"  # Google's own preferred-sources tool
WHATSAPP = "https://whatsapp.com/channel/0029Vb2rMdsHbFUyxUBfKk0T"  # data/social-profiles.json
TEAM = "Top Sarkari Jobs Editorial Team"
MONTHS_HI = ("जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")


def today():
    """The date in India: the build runs on a UTC machine."""
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date()


def day_hi(day):
    return f'<time datetime="{day.isoformat()}">{day.day} {MONTHS_HI[day.month - 1]} {day.year}</time>'


def with_toc(md):
    """(the fragments with an id on every H2/H3, the table of contents of the main H2s). Tables scroll inside."""
    out, entries = [], []
    for kind, fragment in md:
        if kind in ("h2", "h3"):
            anchor = f"s{len(entries) + 1}"
            entries.append((kind, anchor, plain(fragment)))
            fragment = fragment.replace(f"<{kind}>", f'<{kind} id="{anchor}">', 1)
        out.append((kind, fragment))
    for n, (kind, fragment) in enumerate(out):  # the heading above a table is also its caption
        if n and "<table>" in fragment and out[n - 1][0] in ("h2", "h3"):
            name = plain(out[n - 1][1])
            out[n] = (kind, fragment.replace("<table>", f'<table><caption class="sr">{esc(name)}</caption>', 1))
    items = "".join(f'<li class="t-{kind}"><a href="#{anchor}">{esc(text)}</a></li>' for kind, anchor, text in entries if kind == "h2")
    toc = f'<nav class="toc" aria-label="Table of contents"><strong>इस page पर</strong><ul>{items}</ul></nav>' if items else ""
    return out, toc


TOOLS_JS = """<script>
(function(){
var all=document.querySelectorAll.bind(document);
function ist(){var n=new Date(Date.now()+19800000);return Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate())}
function day(s){var p=s.split("-");return Date.UTC(+p[0],p[1]-1,+p[2])}
all("[data-count]").forEach(function(e){var l=JSON.parse(e.dataset.count),i=0,d=-1;
for(;i<l.length;i++){d=Math.round((day(l[i].date)-ist())/864e5);if(d>=0)break}
e.textContent=d>0?l[i].label.replace("{n}",d):d===0?"आज आखिरी दिन है":"आवेदन बंद"});
function ageOn(dob,on){var a=new Date(day(dob)),b=new Date(day(on)),y=b.getUTCFullYear()-a.getUTCFullYear(),
m=b.getUTCMonth()-a.getUTCMonth(),d=b.getUTCDate()-a.getUTCDate();
if(d<0){m--;d+=new Date(Date.UTC(b.getUTCFullYear(),b.getUTCMonth(),0)).getUTCDate();if(d<0)d=0}
if(m<0){y--;m+=12}return [y,m,d]}
function verdict(dob,max,r){var v=judge(dob,max,r);
if(r.was&&judge(dob,max,{on:r.was,min:r.min,min_on:r.min_on}).join()[0]!==v.join()[0]&&v[0]!=="ok")
return ["",hin(r.was)+" और "+hin(r.on)+" के बीच आपकी उम्र सीमा पार होती है। "+r.doubt];return v}
function hin(d){var m="जनवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(" "),p=d.split("-");return +p[2]+" "+m[p[1]-1]+" "+p[0]}
function judge(dob,max,r){var x=ageOn(dob,r.on),least=r.min?ageOn(dob,r.min_on||r.on):null;
if(least&&least[0]<r.min)return ["no","नहीं: "+hin(r.min_on||r.on)+" को उम्र "+least[0]+" साल "+least[1]+" महीने है, कम से कम "+r.min+" साल चाहिए।"];
var t=hin(r.on)+" को उम्र "+x[0]+" साल "+x[1]+" महीने "+x[2]+" दिन; सीमा "+max+" साल। ";
if(x[0]<max||(x[0]===max&&!x[1]&&!x[2]))return ["ok",t+"आप उम्र सीमा के अंदर हैं।"];
if(x[0]===max)return ["",t+"आप ठीक सीमा वाले साल में हैं: महीने-दिन कैसे गिनेंगे, notice से confirm करें।"];
return ["no",t+"सीमा से ज्यादा है। छूट वाला वर्ग हो तो उम्र वाले हिस्से में छूट के नियम देखें।"]}
window.tsjAge=verdict;
all("[data-age]").forEach(function(box){var r=JSON.parse(box.dataset.age),dob=box.querySelector("input"),
sel=box.querySelector("select"),rel=box.querySelectorAll("select")[1],out=box.querySelector("output");
function show(){if(!dob.value){out.textContent="";return}var v=verdict(dob.value,+sel.value+(rel?+rel.value:0),r);out.className=v[0];out.textContent=v[1]}
dob.addEventListener("input",show);sel.addEventListener("change",show);if(rel)rel.addEventListener("change",show)});
all("[data-check]").forEach(function(box){var c=box.querySelectorAll("input"),out=box.querySelector("output");
box.addEventListener("change",function(){var n=[].filter.call(c,function(i){return i.checked}).length;
out.className=n===c.length?"ok":"no";out.textContent=n===c.length?"सभी शर्तें पूरी दिख रही हैं। Notice से एक बार मिला लें।":(c.length-n)+" शर्त बाकी है।"})});
all(".blog-table table").forEach(function(t){var rows=t.tBodies[0]?t.tBodies[0].rows:[];if(rows.length<=12)return;
var f=document.createElement("input");f.className="filter";f.type="search";f.placeholder="इस table में खोजें";
f.setAttribute("aria-label",f.placeholder);t.parentNode.insertBefore(f,t);
f.addEventListener("input",function(){var q=f.value.trim().toLowerCase();
[].forEach.call(rows,function(r){r.hidden=q&&r.textContent.toLowerCase().indexOf(q)<0})})});
all("[data-print]").forEach(function(b){b.addEventListener("click",function(){window.print()})});
})();
</script>"""


def tool_boxes(tools):
    """{"age": calculator, "check": checklist}. Only what has checked limits: no rule, no calculator."""
    out = {}
    rules = tools.get("age_rules") if isinstance(tools, dict) else None
    if rules and rules.get("groups") and rules.get("on"):
        options = lambda pairs: "".join(f'<option value="{int(n)}">{esc(name)}</option>' for name, n in pairs)
        relax = (f'<label>छूट <select>{options(rules["relax"])}</select></label>' if rules.get("relax") else "")
        out["age"] = (f'<div class="tool" data-age="{esc(json.dumps(rules, ensure_ascii=False))}"><h3>Age calculator</h3>'
                      f'<label>जन्म तारीख <input type="date"></label><label>वर्ग <select>{options(rules["groups"])}</select></label>'
                      f'{relax}<output aria-live="polite"></output></div>')
    if isinstance(tools, dict) and tools.get("checklist"):
        items = "".join(f'<label><input type="checkbox"> {esc(x)}</label>' for x in tools["checklist"])
        out["check"] = f'<div class="tool" data-check><h3>योग्यता checklist</h3>{items}<output aria-live="polite"></output></div>'
    return out


def faq_schema(md):
    """FAQPage from the questions and answers the reader sees."""
    pairs, inside = [], False
    for kind, fragment in md:
        if kind == "h2":
            inside = plain(fragment).strip() == "FAQ"
        elif inside and kind == "h3":
            pairs.append([plain(fragment).strip(), []])
        elif inside and pairs and not plain(fragment).strip().startswith("Source:"):  # a citation is not the answer
            pairs[-1][1].append(plain(fragment).strip())
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": " ".join(a)}}
        for q, a in pairs if a]} if pairs else None


def stamp(meta, key, day):
    """A full time when the post gives one, so a same-day rebuild still has its own dateModified."""
    value = text_field(meta, key, 40)
    return value if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+05:30", value) else day.isoformat() + "T00:00:00+05:30"


# owner 2026-12-20: every blog post carries a bold link to the home page
HOME_LINK = '<p><strong>{}: <a href="/">Top Sarkari Jobs</a></strong></p>'


def guide_page(post, site, content_dir, parts):
    """A job guide (front matter has h1): Hindi page, days left, what changed, contents, buttons."""
    meta = post["meta_raw"]
    sources = sources_of(meta)
    site.official = {(re.match(r"(?i)https?://([^/?#:]+)", u) or [None, ""])[1].lower()
                     for t, u in sources if not u.startswith(BASE)}
    md, toc = with_toc(blocks(post["body"], site, post["title"]))
    image = image_of(meta, content_dir, site, post["slug"])
    post["image"] = image
    h1 = text_field(meta, "h1", 200, required=True)
    exam = text_field(meta, "exam", 80) or h1
    author = text_field(meta, "author", 60) or TEAM
    path = post["url"]
    line = f'अपडेट: {day_hi(post["updated"])} · लेखक: <a href="/editorial-policy/">{esc(author)}</a>'
    main = [f"<article>\n<h1>{esc(h1)}</h1>", f'<p class="blog-meta">{line}</p>']
    changes = [str(c) for c in as_list(meta.get("changes")) if str(c).strip()]
    if changes:
        main.append(f'<div class="changed"><strong>Updated {day_hi(post["updated"])}: क्या बदला</strong><ul>'
                    + "".join(f"<li>{esc(c)}</li>" for c in changes[:8]) + "</ul></div>")
    counts = [c for c in as_list(meta.get("countdown")) if isinstance(c, dict) and c.get("date") and c.get("label")]
    chips = [esc(c) for c in as_list(meta.get("chips")) if str(c).strip()]
    if counts:
        left = [(datetime.date.fromisoformat(c["date"]) - today()).days for c in counts]
        n = next((i for i, d in enumerate(left) if d >= 0), len(left) - 1)
        state = (counts[n]["label"].replace("{n}", str(left[n])) if left[n] > 0 else
                 "आज आखिरी दिन है" if left[n] == 0 else "आवेदन बंद")
        chips.insert(0, f'<strong data-count="{esc(json.dumps(counts, ensure_ascii=False))}">{esc(state)}</strong>')
    if chips:
        main.append('<p class="chips">' + "".join(f"<span>{c}</span>" for c in chips) + "</p>")
    buttons = [(str(b[0]), site.link(b[1])) for b in as_list(meta.get("buttons")) if isinstance(b, list) and len(b) == 2]
    buttons = [(t, u) for t, u in buttons if u] + [("Add us on Google", PREFERRED), ("Join WhatsApp", WHATSAPP)]
    main.append('<p class="btns">' + "".join(
        f'<a href="{esc(u)}" target="_blank" rel="{site.rel(u)}">{esc(t)}</a>' for t, u in buttons) + "</p>")
    main.append('<p class="btns"><button type="button" data-print>Apply checklist print करें</button></p>')
    if image:
        alt = text_field(meta, "image_alt", 300) or h1
        main.append(f'<p><img src="{esc(image[0])}" alt="{esc(alt)}" width="1200" height="630" fetchpriority="high"></p>')
    main.append(HOME_LINK.format("सभी नई सरकारी नौकरियां यहां देखें"))
    main.append(toc)
    tools = meta.get("tools") if isinstance(meta.get("tools"), dict) else {}
    boxes, inside = tool_boxes(tools), ""
    for kind, fragment in md:
        if kind == "h2":
            for key, after in (("check", "check_after"), ("age", "age_after")):  # under the section it belongs to
                if key in boxes and inside and inside == tools.get(after):
                    main.append(boxes.pop(key))
            inside = plain(fragment).strip()
            if inside == "FAQ":
                main += boxes.values()
                boxes = {}
        main.append(fragment.replace("<th>", '<th scope="col">'))
    main += boxes.values()
    main.append("</article>")
    main.append(TOOLS_JS)

    published, modified = stamp(meta, "published_at", post["date"]), stamp(meta, "updated_at", post["updated"])
    publisher = {"@type": "Organization", "name": "Top Sarkari Jobs", "url": BASE + "/",
                 "logo": {"@type": "ImageObject", "url": BASE + "/image.webp"}}
    article = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": clip(h1, 110),
        "description": post["meta"], "inLanguage": "hi", "mainEntityOfPage": BASE + path,
        "datePublished": published, "dateModified": modified,
        "author": {"@type": "Person", "name": author},
        "publisher": publisher,
    }
    if image:
        article["image"] = [image[1]]
    if sources:
        article["citation"] = [u for _, u in sources]
    head = (f'<meta property="article:published_time" content="{published}"/>\n'
            f'<meta property="article:modified_time" content="{modified}"/>\n')
    if image:
        head += '<meta property="og:image:width" content="1200"/>\n<meta property="og:image:height" content="630"/>\n'
    crumbs = [("Jobs", "/all-jobs/"), (exam, None)]
    faq = faq_schema(md)
    return shell(parts, title=post["title"], desc=post["meta"], path=path, og_type="article",
                 og_image=image[1] if image else BASE + "/image.webp", schemas=[article, *([faq] if faq else [])], crumbs=crumbs,
                 main="\n".join(main), lang="hi", head=head)


def post_page(post, site, content_dir, parts):
    if post["meta_raw"].get("h1"):
        return guide_page(post, site, content_dir, parts)
    md = blocks(post["body"], site, post["title"])
    image = image_of(post["meta_raw"], content_dir, site, post["slug"])
    post["image"] = image
    sources = sources_of(post["meta_raw"])
    related = related_of(post["meta_raw"], site)
    title, desc, path = post["title"], post["meta"], post["url"]
    org = {"@type": "Organization", "name": "Top Sarkari Jobs", "url": BASE + "/",
           "logo": {"@type": "ImageObject", "url": BASE + "/image.webp"}}
    article = {
        "@context": "https://schema.org", "@type": post["type"], "headline": clip(title, 110),
        "description": desc, "inLanguage": "en-IN", "mainEntityOfPage": BASE + path,
        "datePublished": post["date"].isoformat() + "T00:00:00+05:30",
        "dateModified": post["updated"].isoformat() + "T00:00:00+05:30",
        "author": org, "publisher": org,
    }
    if image:
        article["image"] = [image[1]]
    if post["tags"]:
        article["keywords"] = ", ".join(post["tags"])
    if sources:
        article["citation"] = [u for _, u in sources]
    schemas = [article]
    crumbs = [("Blog", "/blog/")]
    if post["category"]:
        crumbs.append((post["category"][1], f"/blog/category/{post['category'][0]}/"))
    crumbs.append((title, None))
    main = [f"<article>\n<h1>{esc(title)}</h1>",
            f'<p class="blog-meta">Published: {time_tag(post["date"])} · '
            f'Last updated: {time_tag(post["updated"])}</p>']
    if image:
        alt = text_field(post["meta_raw"], "image_alt", 200) or title
        main.append(f'<p><img src="{esc(image[0])}" alt="{esc(alt)}" width="1200" height="630"></p>')
    main.extend(fragment for _, fragment in md)
    if related:
        main.append("<h2>Related jobs</h2><ul>" + "".join(
            f'<li><a href="{esc(u)}">{esc(t)}</a></li>' for t, u in related) + "</ul>")
    if sources:
        main.append("<h2>Sources</h2><ul>" + "".join(
            f'<li><a href="{esc(u)}" target="_blank" rel="{site.rel(u)}">{esc(t)}</a></li>'
            for t, u in sources) + "</ul>")
    main.append(HOME_LINK.format("See all new government jobs"))
    main.append("</article>")
    return shell(parts, title=page_title(title), desc=desc, path=path, og_type="article",
                 og_image=image[1] if image else BASE + "/image.webp",
                 schemas=schemas, crumbs=crumbs, main="\n".join(main))


def list_pages(posts, base, heading, desc, crumbs, parts):
    """[(site path, html)] for one paginated list."""
    total = max(1, (len(posts) + PER_PAGE - 1) // PER_PAGE)

    def path(n):
        return base if n == 1 else f"{base}page/{n}/"

    out = []
    for n in range(1, total + 1):
        items = []
        for p in posts[(n - 1) * PER_PAGE:n * PER_PAGE]:
            items.append(f'<li><h2><a href="{p["url"]}">{esc(p["title"])}</a></h2>'
                         f'<p class="blog-meta">Last updated: {time_tag(p["updated"])}</p>'
                         f"<p>{esc(p['meta'])}</p></li>")
        main = [f"<h1>{esc(heading)}" + (f" - Page {n}" if n > 1 else "") + "</h1>",
                f'<ul class="blog-list">{"".join(items)}</ul>']
        if total > 1:
            main.append('<nav aria-label="Pages"><p>' + " ".join(
                f"<strong>{i}</strong>" if i == n else f'<a href="{path(i)}">{i}</a>'
                for i in range(1, total + 1)) + "</p></nav>")
        suffix = f" - Page {n}" if n > 1 else ""
        out.append((path(n), shell(
            parts, title=page_title(heading + suffix), desc=clip(desc, 155 - len(suffix)) + suffix,
            path=path(n), og_type="website", og_image=BASE + "/image.webp", schemas=[],
            crumbs=crumbs, main="\n".join(main))))
    return out


# ── Writing ──────────────────────────────────────────────────────────────────
def inside_blog(root, site_path):
    """File path for a /blog/... page; refuses anything that resolves outside <root>/blog."""
    blog = os.path.join(os.path.realpath(root), "blog")
    target = os.path.join(os.path.realpath(root), *[p for p in site_path.split("/") if p])
    real = os.path.realpath(target)
    if real != blog and not real.startswith(blog + os.sep):
        raise BadPost(f"refusing to write outside /blog/: {site_path}")
    return target


def write_file(path, text):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            if f.read() == text:
                return
    except (OSError, UnicodeDecodeError):
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_sitemap(root, entries):
    """entries = [(site path, date)]; also lists sitemap-blog.xml in sitemap-index.xml."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lines += [f"  <url><loc>{BASE}{p}</loc><lastmod>{d.isoformat()}</lastmod></url>" for p, d in entries]
    write_file(os.path.join(root, "sitemap-blog.xml"), "\n".join(lines + ["</urlset>"]) + "\n")

    index = os.path.join(root, "sitemap-index.xml")
    if not os.path.isfile(index):
        warn("sitemap-index.xml not found; sitemap-blog.xml not listed")
        return
    with open(index, encoding="utf-8", newline="") as f:
        text = f.read()
    if "/sitemap-blog.xml<" not in text and "</sitemapindex>" in text:
        newest = max(d for _, d in entries).isoformat()
        entry = f"  <sitemap><loc>{BASE}/sitemap-blog.xml</loc><lastmod>{newest}</lastmod></sitemap>\n"
        write_file(index, text.replace("</sitemapindex>", entry + "</sitemapindex>"))


def build(root, content_dir, moved=None, shell_parts=None):
    """Build the blog into <root>. Returns the number of posts published."""
    del WARNINGS[:]
    site = Site(root, moved)
    posts = load_posts(content_dir, site)
    if not posts:
        return 0
    parts = shell_parts or site_shell()
    posts.sort(key=lambda p: (p["date"], p["updated"], p["slug"]), reverse=True)
    # links between posts must work before the pages are on disk
    site.blog_paths = {"/blog/"} | {p["url"] for p in posts} | {
        f"/blog/category/{p['category'][0]}/" for p in posts if p["category"]}

    done = []
    for post in posts:
        try:
            page = post_page(post, site, content_dir, parts)
            target = inside_blog(root, post["url"])
            write_file(os.path.join(target, "index.html"), page)
            if post["image"] and post["image"][2]:
                shutil.copyfile(post["image"][2], os.path.join(target, os.path.basename(post["image"][0])))
            done.append(post)
        except Exception as ex:
            warn(f"SKIPPED {post['slug']}.md: {ex}")
    if not done:
        return 0

    pages = list_pages(done, "/blog/", "Sarkari Jobs Blog",
                       "Guides on government job applications, results, admit cards, syllabus, eligibility "
                       "and last dates from Top Sarkari Jobs, newest first.",
                       [("Blog", None)], parts)
    entries = [(p["url"], p["updated"]) for p in done]
    entries.append(("/blog/", max(p["updated"] for p in done)))
    categories = {}
    for p in done:
        if p["category"]:
            categories.setdefault(p["category"][0], (p["category"][1], []))[1].append(p)
    for slug, (name, members) in sorted(categories.items()):
        pages += list_pages(members, f"/blog/category/{slug}/", f"{name}: Blog",
                            f"All blog posts about {name} on Top Sarkari Jobs, newest first: guides, "
                            "important dates and how to apply.",
                            [("Blog", "/blog/"), (name, None)], parts)
        entries.append((f"/blog/category/{slug}/", max(p["updated"] for p in members)))
    for path, page in pages:
        try:
            write_file(os.path.join(inside_blog(root, path), "index.html"), page)
        except Exception as ex:
            warn(f"list page {path} not written: {ex}")
    write_sitemap(root, entries)
    return len(done)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build /blog/ from content/blog/*.md")
    ap.add_argument("--root", default=CODE_ROOT, help="site folder to write into")
    ap.add_argument("--content", help="folder with the .md posts (default: <root>/content/blog)")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    content = os.path.abspath(args.content or os.path.join(root, "content", "blog"))
    moved = None
    if os.path.isdir(content) and os.path.samefile(root, CODE_ROOT):
        try:
            os.chdir(CODE_ROOT)  # seo_pages reads the redirect files relative to the repo
            from seo_pages import moved
        except Exception as ex:
            warn(f"redirect list not loaded: {ex}")
    count = build(root, content, moved)
    print(f"Blog: {count} post(s) built, {len(WARNINGS)} warning(s)")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
