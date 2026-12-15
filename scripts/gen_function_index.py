#!/usr/bin/env python3
"""
scripts/gen_function_index.py - writes DOCUMENTATION/FUNCTION_INDEX.md
=====================================================================
Lists every function in the repo's tracked .py and .js files, with:
name | file:line | purpose | params -> return | logic | calls / called-by |
side effects | errors | safe-to-modify | tests

How it reads code (safe, nothing is imported or run):
  * Python: the `ast` module parses the source text.
  * JavaScript: regex finds `function x(`, `async function x(`,
    `const x = (...) =>`, `const x = function`, `x: function(`.
Purpose comes from the docstring / the comment above the function.
"called-by" is matched by simple name across the repo, so it is approximate.

Usage:
  python scripts/gen_function_index.py           # write the index
  python scripts/gen_function_index.py --check   # exit 1 if index is stale
"""
import ast
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "DOCUMENTATION" / "FUNCTION_INDEX.md"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# Built files or data that only look like JS. Never index these.
SKIP_FILES = {
    "redirect-map.js", "redirect-map-query.js", "gone-map.js",
}
SKIP_SUFFIX = (".min.js",)

# Risk per file: what "safe-to-modify" says. Default is "careful".
CRITICAL = {
    "generate_all.py", "scraper/scraper_merge.py", "middleware.js",
    "api/old-url.js", "vercel-ignore.js", "scripts/clean_pages.py",
    "scripts/seo_pages.py", "scripts/delete_old_pages.py",
    "scripts/strip_source_promo.py", "scraper/scraper_unified_fja.py",
    "scraper/merge_sr_upload.py", "build_redirect_map.py", "build_gone_map.py",
    "scripts/build_sitemaps.py", "scraper_sarkari.py",
}
UNUSED = {
    "generate_all_pages.py", "generate_jobs.py", "generate_website.py",
    ".github/workflows/generate_all_pages.py", ".github/workflows/generate_jobs.py",
    ".github/workflows/generate_website.py", ".github/workflows/generate_jobs_root.py",
    "scripts/generate_pages.py", "generate_version.js",
    ".github/workflows/faq-init.js", ".github/workflows/universal-renderer.js",
    "fix_jobposting_schema.py", "patch_link_labels.py", "check_internal_links.py",
    "ai_quota_monitor.py", "scripts/merge_duplicate_jobs.py",
    "scripts/merge_sark_hex_duplicates.py", "scripts/sanitize_short_info.py",
    "scripts/rebuild_sections_index.py", "send-notification.js", "sitemap-auto.js",
    "sitemap-jobs-generator.js", "script-patch.js", "job-table-fixer.js",
    "perf-boost.js", "seo-meta.js", "scripts/fix_seo.py",
}
NO_IMPORT = {"generate_all.py", "generate_website.py",
             ".github/workflows/generate_website.py"}


def safe_to_modify(path):
    if path == "scripts/fix_seo.py":
        return "NO: broken, do not run"
    if path in NO_IMPORT and path in CRITICAL:
        return "CRITICAL; never import"
    if path in CRITICAL:
        return "CRITICAL"
    if path in UNUSED:
        return "unused (ask before delete)"
    if path.startswith("scripts/gen_function_index") or path.startswith("scripts/validate_docs") \
            or path.startswith("scripts/check_docs_sync"):
        return "yes (docs tooling)"
    return "careful"


def tests_for(path):
    if path.startswith("checks/") or path == "seo_guardian.py":
        return "seo_guardian.py --changed-only"
    if path.endswith(".js"):
        return "node --check"
    if path.startswith(("scripts/gen_function_index", "scripts/validate_docs",
                        "scripts/check_docs_sync")):
        return "python scripts/validate_docs.py"
    return "py_compile + scripts/validate.py"


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files", "*.py", "*.js"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        files = [l.strip() for l in out.splitlines() if l.strip()]
    except Exception:
        files = [str(p.relative_to(ROOT)).replace("\\", "/")
                 for p in list(ROOT.rglob("*.py")) + list(ROOT.rglob("*.js"))
                 if "node_modules" not in p.parts and "jobs" not in p.parts[:1]]
    # Docs tooling may be new and untracked: add it so it documents itself.
    for extra in ("scripts/gen_function_index.py", "scripts/validate_docs.py",
                  "scripts/check_docs_sync.py"):
        if (ROOT / extra).exists() and extra not in files:
            files.append(extra)
    keep = []
    for f in files:
        if Path(f).name in SKIP_FILES or f.endswith(SKIP_SUFFIX):
            continue
        if not (ROOT / f).is_file():
            continue
        keep.append(f)
    return sorted(set(keep))


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def short(items, n=6):
    items = sorted(set(items))
    if not items:
        return "-"
    more = f" +{len(items) - n}" if len(items) > n else ""
    return ", ".join(items[:n]) + more


# ---------------------------------------------------------------- Python
WRITE_CALLS = {"write_text", "write_bytes", "dump", "makedirs", "mkdir", "unlink",
               "remove", "rmtree", "rename", "replace", "copy", "copyfile", "copy2",
               "move", "touch"}
NET_MODULES = {"requests", "urllib", "httpx", "aiohttp", "smtplib"}


def call_name(node):
    f = node.func
    if isinstance(f, ast.Name):
        return f.id, None
    if isinstance(f, ast.Attribute):
        base = f.value
        root = base.id if isinstance(base, ast.Name) else None
        return f.attr, root
    return None, None


def py_functions(path):
    src = (ROOT / path).read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [], f"SyntaxError line {e.lineno}"
    out = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append(py_record(path, child, prefix))
                visit(child, prefix + child.name + ".")
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")
    visit(tree, "")
    return out, None


def py_record(path, fn, prefix):
    a = fn.args
    params = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    if a.vararg:
        params.append("*" + a.vararg.arg)
    if a.kwarg:
        params.append("**" + a.kwarg.arg)
    params = [p for p in params if p not in ("self", "cls")]
    ret = ast.unparse(fn.returns) if fn.returns is not None else ""
    if not ret:
        has_ret = any(isinstance(n, ast.Return) and n.value is not None
                      for n in ast.walk(fn))
        ret = "value" if has_ret else "None"
    doc = ast.get_docstring(fn) or ""
    purpose = doc.strip().splitlines()[0] if doc.strip() else ""
    calls, effects, errors = set(), set(), set()
    loops = ifs = 0
    for n in ast.walk(fn):
        if isinstance(n, (ast.For, ast.While, ast.AsyncFor)):
            loops += 1
        elif isinstance(n, ast.If):
            ifs += 1
        elif isinstance(n, ast.Raise):
            if n.exc is not None:
                e = n.exc.func if isinstance(n.exc, ast.Call) else n.exc
                errors.add("raises " + (ast.unparse(e)[:30]))
            else:
                errors.add("re-raises")
        elif isinstance(n, ast.ExceptHandler):
            errors.add("catches " + (ast.unparse(n.type)[:30] if n.type else "all"))
        elif isinstance(n, ast.Call):
            name, root = call_name(n)
            if not name:
                continue
            calls.add(name)
            if name == "open":
                mode = ""
                if len(n.args) > 1 and isinstance(n.args[1], ast.Constant):
                    mode = str(n.args[1].value)
                for kw in n.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                        mode = str(kw.value.value)
                effects.add("writes file" if any(c in mode for c in "wax") else "reads file")
            elif name in WRITE_CALLS:
                effects.add("writes disk")
            elif name in ("read_text", "read_bytes", "load", "glob", "rglob"):
                effects.add("reads disk")
            elif root in NET_MODULES or name in ("urlopen", "get", "post") and root in NET_MODULES:
                effects.add("network")
            elif root == "subprocess" or name in ("system", "popen", "Popen"):
                effects.add("runs command")
            elif name == "exit" and root == "sys":
                effects.add("exits process")
            elif name == "print":
                effects.add("prints")
        elif isinstance(n, ast.Global):
            effects.add("changes globals")
    end = getattr(fn, "end_lineno", fn.lineno)
    logic = f"{end - fn.lineno + 1} lines"
    if loops:
        logic += f", {loops} loop"
    if ifs:
        logic += f", {ifs} if"
    return {
        "name": prefix + fn.name, "simple": fn.name, "file": path, "line": fn.lineno,
        "purpose": purpose, "sig": f"({', '.join(params)}) -> {ret}", "logic": logic,
        "calls": calls, "effects": effects, "errors": errors,
    }


# ---------------------------------------------------------------- JavaScript
JS_PATTERNS = [
    re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(([^)]*)\)"),
    re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?function\b[^(]*\(([^)]*)\)"),
    re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>"),
    re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?([A-Za-z_$][\w$]*)\s*=>"),
    re.compile(r"^\s*([A-Za-z_$][\w$]*)\s*:\s*(?:async\s+)?function\s*\(([^)]*)\)"),
]
JS_CALL = re.compile(r"\b([A-Za-z_$][\w$]*)\s*\(")
JS_KEYWORDS = {"if", "for", "while", "switch", "catch", "function", "return", "typeof",
               "new", "await", "async", "with", "else", "do", "try", "yield", "delete",
               "void", "in", "of", "instanceof"}


def js_functions(path):
    lines = (ROOT / path).read_text(encoding="utf-8", errors="replace").splitlines()
    hits = []
    for i, line in enumerate(lines):
        if len(line) > 2000:  # minified or data line
            continue
        for pat in JS_PATTERNS:
            m = pat.match(line)
            if m:
                hits.append((i, m.group(1), m.group(2)))
                break
    out = []
    for k, (i, name, params) in enumerate(hits):
        end = hits[k + 1][0] if k + 1 < len(hits) else min(len(lines), i + 400)
        body = "\n".join(lines[i + 1:end])
        purpose = ""
        j = i - 1
        while j >= 0 and lines[j].strip().startswith(("//", "*", "/*")):
            t = lines[j].strip().lstrip("/*").strip()
            if t and not t.startswith("@"):
                purpose = t
            j -= 1
        calls = {c for c in JS_CALL.findall(body) if c not in JS_KEYWORDS}
        effects = set()
        if "fetch(" in body or "XMLHttpRequest" in body or "axios" in body:
            effects.add("network")
        if "localStorage" in body or "sessionStorage" in body or "indexedDB" in body:
            effects.add("browser storage")
        if re.search(r"\.(innerHTML|appendChild|insertAdjacentHTML|textContent)\b", body):
            effects.add("changes DOM")
        if re.search(r"\b(writeFileSync|writeFile|appendFileSync|mkdirSync|unlinkSync)\b", body):
            effects.add("writes disk")
        if re.search(r"\b(readFileSync|readFile)\b", body):
            effects.add("reads disk")
        if "process.exit" in body:
            effects.add("exits process")
        errors = set()
        if "throw " in body:
            errors.add("throws")
        if "catch" in body:
            errors.add("catches")
        ret = "value" if re.search(r"\breturn\s+[^;\s]", body) else "None"
        params = ", ".join(p.strip() for p in params.split(",") if p.strip())
        out.append({
            "name": name, "simple": name, "file": path, "line": i + 1,
            "purpose": purpose[:120], "sig": f"({params}) -> {ret}",
            "logic": f"~{end - i} lines (regex)", "calls": calls,
            "effects": effects, "errors": errors,
        })
    return out


def collect():
    records, problems = [], []
    for f in tracked_files():
        if f.endswith(".py"):
            recs, prob = py_functions(f)
            if prob:
                problems.append(f"{f}: {prob}")
        else:
            recs = js_functions(f)
        records.extend(recs)
    return records, problems


def render(records, problems):
    defined = defaultdict(list)
    for r in records:
        defined[r["simple"]].append(r)
    called_by = defaultdict(set)
    for r in records:
        for c in r["calls"]:
            if c in defined:
                called_by[c].add(r["name"].split(".")[-1])
    files = defaultdict(list)
    for r in records:
        files[r["file"]].append(r)

    lines = [
        "# FUNCTION_INDEX",
        "",
        "Auto-generated by `python scripts/gen_function_index.py`. Do not edit by hand.",
        "Search this file with grep. Do not read it whole: it is large.",
        "",
        f"Files: {len(files)}. Functions: {len(records)}.",
        "",
        "How to read the columns:",
        "- purpose: docstring or comment above the function. `-` means none in code;",
        "  see the module doc in `DOCUMENTATION/MODULES/` for the human summary.",
        "- calls / called-by: matched by simple name across the repo, so approximate.",
        "- side effects and errors: found by scanning the code (ast for Python, text for JS).",
        "- safe-to-modify: CRITICAL = whole site or old URLs can break; read CLAUDE.md first.",
        "",
    ]
    if problems:
        lines += ["Parse problems:", ""] + [f"- {p}" for p in problems] + [""]
    lines += ["## Files", ""]
    for f in sorted(files):
        lines.append(f"- `{f}`: {len(files[f])} functions")
    lines.append("")
    for f in sorted(files):
        lines += [f"## {f}", "",
                  f"safe-to-modify: {safe_to_modify(f)}. tests: {tests_for(f)}.", "",
                  "| name | file:line | purpose | params -> return | logic | calls / called-by | side effects | errors | safe-to-modify | tests |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for r in sorted(files[f], key=lambda x: x["line"]):
            cb = called_by.get(r["simple"], set()) - {r["simple"]}
            lines.append("| " + " | ".join([
                f"`{esc(r['name'])}`",
                f"{f}:{r['line']}",
                esc(r["purpose"])[:140] or "-",
                f"`{esc(r['sig'])[:90]}`",
                r["logic"],
                esc(short(r["calls"])) + " / " + esc(short(cb, 4)),
                esc(short(r["effects"], 5)),
                esc(short(r["errors"], 3)),
                safe_to_modify(f),
                tests_for(f),
            ]) + " |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    records, problems = collect()
    text = render(records, problems)
    if "--check" in sys.argv:
        old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if old != text:
            print("FUNCTION_INDEX.md is stale. Run: python scripts/gen_function_index.py")
            sys.exit(1)
        print("FUNCTION_INDEX.md is up to date.")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(records)} functions in "
          f"{len({r['file'] for r in records})} files.")
    if problems:
        print("Parse problems:", *problems, sep="\n  ")


if __name__ == "__main__":
    main()
