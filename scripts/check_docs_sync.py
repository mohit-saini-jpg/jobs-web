#!/usr/bin/env python3
"""
scripts/check_docs_sync.py - small pre-commit check: code changed, docs not?
===========================================================================
Looks at the files staged for commit (or, with --all, every uncommitted file).
If code (.py .js .yml .sql) changed but nothing under DOCUMENTATION/ or
AI_HANDOVER.md changed, it prints a warning. It only warns; it never blocks,
unless you pass --strict.

Usage:
  python scripts/check_docs_sync.py            # staged files (pre-commit)
  python scripts/check_docs_sync.py --all      # all uncommitted files
  python scripts/check_docs_sync.py --strict   # exit 1 on warning
  python scripts/check_docs_sync.py --install  # add as .git/hooks/pre-commit
                                               # (only warns; GitHub Desktop runs it)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE_EXT = (".py", ".js", ".yml", ".yaml", ".sql", ".mjs")
GENERATED_DIRS = ("jobs/", "education/", "state/", "district/", "vle/", "category/",
                  "qualification/", "section/", "state-jobs/", "all-jobs/", "data/")
GENERATED_FILES = {"redirect-map.js", "redirect-map-query.js", "gone-map.js", "sw.js",
                   "data/sw.js"}
DOC_FILES = ("AI_HANDOVER.md", "MASTER_PROJECT_DOCUMENTATION.md", "CLAUDE.md")


def changed_files():
    """Staged files (ya --all par saari uncommitted) ki list."""
    if "--all" in sys.argv:
        out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                             capture_output=True, text=True).stdout
        return [l[3:].strip().strip('"').split(" -> ")[-1] for l in out.splitlines()]
    out = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    return [l.strip() for l in out.splitlines() if l.strip()]


def install():
    """.git/hooks/pre-commit me ye check lagao (sirf warn, commit nahi rokta)."""
    hook = ROOT / ".git" / "hooks" / "pre-commit"
    if hook.exists():
        print(f"{hook} already exists. Not overwriting. Add this line to it yourself:")
        print("  python scripts/check_docs_sync.py")
        return
    hook.write_text("#!/bin/sh\npython scripts/check_docs_sync.py || true\nexit 0\n",
                    encoding="utf-8", newline="\n")
    print(f"Installed {hook} (warn only).")


def main():
    """Code badla par docs nahi to warning; --strict par exit 1."""
    if "--install" in sys.argv:
        install()
        return
    files = changed_files()
    code = [f for f in files if f.endswith(CODE_EXT)
            and not f.startswith(GENERATED_DIRS) and f not in GENERATED_FILES]
    docs = [f for f in files if f.startswith("DOCUMENTATION/") or f in DOC_FILES]
    if code and not docs:
        print("WARNING (docs sync): code changed but docs did not.")
        for f in code[:10]:
            print("  code: " + f)
        print("  Update DOCUMENTATION/MODULES/, CHANGELOG, AI_HANDOVER.md, then run:")
        print("  python scripts/gen_function_index.py && python scripts/validate_docs.py")
        if "--strict" in sys.argv:
            sys.exit(1)
    else:
        print("docs sync: OK")


if __name__ == "__main__":
    main()
