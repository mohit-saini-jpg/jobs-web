#!/usr/bin/env python3
"""
scripts/validate_docs.py - checks that the documentation still matches the code
==============================================================================
Reads only Markdown docs and source text. Imports nothing from the site code
and runs nothing, so it is safe to run any time (also as a Claude Stop hook).

Checks:
  1. Paths written in docs (`like/this.py`) exist in the repo (or are git-ignored
     local files such as merged_sarkari_data.json).
  2. Function names written as `name()` in docs exist in the source.
  3. Markdown links [text](path) between docs are not broken.
  4. No secret-looking strings (API keys, tokens, private keys) in docs.
  5. Every code file (.py .js .yml .sql) is named in some DOCUMENTATION/MODULES/*.md.
  6. DOCUMENTATION/FUNCTION_INDEX.md is not stale.
  7. CHANGELOG.md and DEVELOPMENT_HISTORY.md are append-only (old lines kept).
  8. Size limits: CLAUDE.md, AI_HANDOVER.md.
  9. Git warning: code changed but no doc changed.

Usage:
  python scripts/validate_docs.py            # print report; exit 1 on errors
  python scripts/validate_docs.py --hook     # Stop hook mode: on errors print to
                                             # stderr and exit 2 (Claude sees it)
  python scripts/validate_docs.py --quiet    # only print problems
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "DOCUMENTATION"
MODULES_DIR = DOCS_DIR / "MODULES"
HOOK = "--hook" in sys.argv
QUIET = "--quiet" in sys.argv or HOOK

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, str(ROOT / "scripts"))
import gen_function_index as gfi  # noqa: E402  (docs tool only; safe to import)

TOP_DOCS = ["CLAUDE.md", "AI_HANDOVER.md", "MASTER_PROJECT_DOCUMENTATION.md",
            "PROJECT_DOCUMENTATION_RULES.md", "DOCUMENTATION_COVERAGE_REPORT.md"]
REQUIRED = TOP_DOCS + [
    "DOCUMENTATION/" + n for n in (
        "README.md", "ARCHITECTURE.md", "CODEBASE_INDEX.md", "DATABASE_DOCUMENTATION.md",
        "API_INTEGRATIONS.md", "UI_DASHBOARD_DOCUMENTATION.md", "SECURITY.md",
        "TESTING.md", "DEPLOYMENT.md", "KNOWN_ISSUES.md", "PENDING_TASKS.md",
        "DECISIONS.md", "CHANGELOG.md", "DEVELOPMENT_HISTORY.md", "PROGRESS.md",
        "FUNCTION_INDEX.md")
] + ["scripts/gen_function_index.py", "scripts/validate_docs.py", "scripts/check_docs_sync.py"]
APPEND_ONLY = ["DOCUMENTATION/CHANGELOG.md", "DOCUMENTATION/DEVELOPMENT_HISTORY.md"]
CODE_EXT = (".py", ".js", ".yml", ".yaml", ".sql", ".mjs")
DOC_EXT = (".md",)
LIMITS = {"CLAUDE.md": 60, "AI_HANDOVER.md": 300}

SECRET_PATTERNS = [
    (r"gsk_[A-Za-z0-9]{20,}", "Groq key"),
    (r"sk-[A-Za-z0-9_\-]{20,}", "OpenAI/Anthropic-style key"),
    (r"gh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
    (r"github_pat_[A-Za-z0-9_]{30,}", "GitHub token"),
    (r"AKIA[0-9A-Z]{16}", "AWS key"),
    (r"AIza[0-9A-Za-z_\-]{30,}", "Google API key"),
    (r"xox[baprs]-[A-Za-z0-9\-]{10,}", "Slack token"),
    (r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}", "JWT / Supabase key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\b\d{9,10}:[A-Za-z0-9_\-]{30,}\b", "Telegram bot token"),
    (r"tvly-[A-Za-z0-9]{20,}", "Tavily key"),
]

errors, warnings, info = [], [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace").stdout
    except Exception:
        return ""


def doc_files():
    files = [ROOT / d for d in TOP_DOCS if (ROOT / d).exists()]
    if DOCS_DIR.exists():
        files += sorted(DOCS_DIR.rglob("*.md"))
    return files


def rel(p):
    return str(p.relative_to(ROOT)).replace("\\", "/")


TRACKED = set(l.strip() for l in git("ls-files").splitlines() if l.strip())


def exists_or_ignored(path):
    p = path.strip().rstrip("/")
    while p.startswith("./"):
        p = p[2:]
    if not p:
        return True
    if (ROOT / p).exists():
        return True
    # Git-ignored local files (PC-only data, caches) are allowed to be missing.
    for probe in (p, p + "/x"):
        if subprocess.run(["git", "check-ignore", "-q", probe], cwd=ROOT).returncode == 0:
            return True
    return False


PATH_RE = re.compile(r"`([A-Za-z0-9_.\-/]+(?:/[A-Za-z0-9_.\-]*)*)`")
KNOWN_EXT = (".py", ".js", ".json", ".yml", ".yaml", ".md", ".html", ".css", ".sql",
             ".txt", ".xml", ".toml")
FUNC_RE = re.compile(r"`([A-Za-z_$][\w$.]*)\(\)`")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def check_required():
    for r in REQUIRED:
        if not (ROOT / r).exists():
            err(f"missing required doc file: {r}")


def check_paths_and_links(docs, func_names):
    for d in docs:
        if d.name == "FUNCTION_INDEX.md":
            continue  # generated from the code itself
        if rel(d) in APPEND_ONLY:
            continue  # history: names files that were later deleted, and old lines can't change
        text = d.read_text(encoding="utf-8", errors="replace")
        # strip fenced code blocks: they hold commands and examples
        body = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in PATH_RE.finditer(body):
            p = m.group(1)
            if any(c in p for c in "*<>{}") or p.startswith(("http", "-", "origin/")):
                continue
            if p.startswith(".") and "/" not in p:
                continue  # an extension like `.min.js`, not a path
            looks_path = ("/" in p and not p.startswith("/")) or p.endswith(KNOWN_EXT)
            if not looks_path or p.count(".") > 3:
                continue
            if (d.parent / p).exists():
                continue  # relative to the doc itself
            if p.endswith(KNOWN_EXT) and "/" not in p and not (ROOT / p).exists():
                # bare file name: accept if it exists anywhere tracked
                if not any(t.endswith("/" + p) or t == p for t in TRACKED) \
                        and not exists_or_ignored(p):
                    err(f"{rel(d)}: path not found: `{p}`")
                continue
            if not exists_or_ignored(p):
                err(f"{rel(d)}: path not found: `{p}`")
        for m in FUNC_RE.finditer(body):
            name = m.group(1).split(".")[-1]
            if name not in func_names:
                err(f"{rel(d)}: function not found in source: `{m.group(1)}()`")
        for m in LINK_RE.finditer(body):
            target = m.group(1)
            if target.startswith(("http:", "https:", "mailto:")):
                continue
            if not (d.parent / target).resolve().exists():
                err(f"{rel(d)}: broken link -> {target}")


def check_secrets(files):
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for pat, label in SECRET_PATTERNS:
            if f.name == "validate_docs.py":
                continue
            for m in re.finditer(pat, text):
                line = text[:m.start()].count("\n") + 1
                err(f"{rel(f)}:{line}: looks like a secret ({label}). Remove it.")


def code_files():
    out = []
    for t in TRACKED:
        if not t.endswith(CODE_EXT):
            continue
        name = Path(t).name
        if name in gfi.SKIP_FILES or t.endswith(gfi.SKIP_SUFFIX):
            continue
        if t.startswith(("jobs/", "education/", "node_modules/")):
            continue
        out.append(t)
    for extra in ("scripts/gen_function_index.py", "scripts/validate_docs.py",
                  "scripts/check_docs_sync.py"):
        if (ROOT / extra).exists():
            out.append(extra)
    return sorted(set(out))


def check_module_coverage():
    if not MODULES_DIR.exists():
        err("DOCUMENTATION/MODULES/ is missing")
        return 0, 0
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace")
                     for p in MODULES_DIR.glob("*.md"))
    files = code_files()
    missing = [f for f in files if f"`{f}`" not in text]
    for f in missing:
        err(f"code file not documented in any DOCUMENTATION/MODULES/*.md: {f}")
    return len(files) - len(missing), len(files)


def check_function_index():
    records, problems = gfi.collect()
    fresh = gfi.render(records, problems)
    out = gfi.OUT
    old = out.read_text(encoding="utf-8") if out.exists() else ""
    if old != fresh:
        err("DOCUMENTATION/FUNCTION_INDEX.md is stale. Run: python scripts/gen_function_index.py")
    with_purpose = sum(1 for r in records if r["purpose"])
    info.append(f"functions indexed: {len(records)} "
                f"(with docstring/comment purpose: {with_purpose})")
    return {r["simple"] for r in records} | {r["name"] for r in records}


def check_append_only():
    for f in APPEND_ONLY:
        head = git("show", f"HEAD:{f}")
        if not head or not (ROOT / f).exists():
            continue
        cur = (ROOT / f).read_text(encoding="utf-8", errors="replace").splitlines()
        it = iter(cur)
        for line in head.splitlines():
            if line.strip() and not any(line == c for c in it):
                err(f"{f}: an old line was changed or removed (append-only): {line[:80]!r}")
                break


def check_limits():
    for f, limit in LIMITS.items():
        p = ROOT / f
        if p.exists():
            n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
            if n > limit:
                (err if n > limit + 15 else warn)(f"{f} has {n} lines (limit ~{limit})")


def check_git_sync():
    changed = set()
    for line in git("status", "--porcelain").splitlines():
        p = line[3:].strip().strip('"')
        if " -> " in p:
            p = p.split(" -> ")[1]
        changed.add(p)
    code = [c for c in changed if c.endswith(CODE_EXT) and not c.startswith(
        ("jobs/", "education/", "DOCUMENTATION/"))]
    docs = [c for c in changed if c.endswith(DOC_EXT) and (
        c.startswith("DOCUMENTATION/") or c in TOP_DOCS)]
    if code and not docs:
        warn("code changed but no docs changed: " + ", ".join(sorted(code)[:8]) +
             ". Update DOCUMENTATION/ (see CLAUDE.md, DOCUMENTATION SYNC).")


def main():
    check_required()
    func_names = check_function_index()
    docs = doc_files()
    check_paths_and_links(docs, func_names)
    check_secrets(docs + [ROOT / "scripts/gen_function_index.py",
                          ROOT / "scripts/check_docs_sync.py"])
    covered, total = check_module_coverage()
    info.append(f"code files named in MODULES docs: {covered}/{total}")
    check_append_only()
    check_limits()
    check_git_sync()

    out = sys.stderr if HOOK else sys.stdout
    if not QUIET:
        print("validate_docs:")
        for i in info:
            print("  [INFO] " + i)
    for w in warnings:
        print("  [WARN] " + w, file=out)
    for e in errors:
        print("  [ERROR] " + e, file=out)
    if not QUIET or errors:
        print(f"  result: {len(errors)} errors, {len(warnings)} warnings", file=out)
    if errors:
        if HOOK and stop_hook_already_active():
            sys.exit(0)  # already blocked once this turn: do not loop forever
        sys.exit(2 if HOOK else 1)


def stop_hook_already_active():
    """Claude Code sends JSON on stdin; stop_hook_active=true means we blocked once."""
    try:
        import json
        if sys.stdin is None or sys.stdin.isatty():
            return False
        data = json.loads(sys.stdin.read() or "{}")
        return bool(data.get("stop_hook_active"))
    except Exception:
        return False


if __name__ == "__main__":
    main()
