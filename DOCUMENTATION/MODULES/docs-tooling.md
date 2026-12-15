# Module: docs-tooling (ye documentation system)

Teeno scripts sirf text padhti hain. Site ka code import ya run nahi karti. Site par koi asar nahi.

## Files

| File | Kaam | Kaun chalata | Safe to modify |
|---|---|---|---|
| `scripts/gen_function_index.py` | har function ki list -> `DOCUMENTATION/FUNCTION_INDEX.md` | AI, har code badlaav ke baad | yes |
| `scripts/validate_docs.py` | docs vs code jaanch | AI; Stop hook (`.claude/settings.json`, har jawab se pehle) | yes |
| `scripts/check_docs_sync.py` | pre-commit: code badla, docs nahi? warning | haath se ya git hook (`--install`) | yes |

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `collect()` | `scripts/gen_function_index.py` | saari tracked .py/.js se functions | () -> (records, problems) | `git ls-files`, phir ast/regex | `py_functions()`, `js_functions()` / `main()`, validate_docs | git command | SyntaxError file list me | yes | `python scripts/validate_docs.py` |
| `py_record()` | `scripts/gen_function_index.py` | ek Python function ka record | fn node -> dict | params, return, calls, side effects, errors | `call_name()` / `py_functions()` | - | - | yes | - |
| `js_functions()` | `scripts/gen_function_index.py` | JS functions regex se | path -> list | 5 patterns | / `collect()` | file padhta hai | - | yes | - |
| `render()` | `scripts/gen_function_index.py` | Markdown table | records -> str | called-by map | `safe_to_modify()`, `tests_for()` / `main()` | - | - | yes | - |
| `main()` | `scripts/validate_docs.py` | saari jaanch chalana | () -> None | required, paths, functions, links, secrets, coverage, append-only, size, git | `check_paths_and_links()`, `check_secrets()`, `check_module_coverage()` / CLI, hook | - | exit 1 (CLI) / 2 (hook) | yes | khud |
| `check_git_sync()` | `scripts/validate_docs.py` | code badla par docs nahi -> WARN | () -> None | `git status` | / `main()` | git command | - | yes | - |
| `check_append_only()` | `scripts/validate_docs.py` | CHANGELOG/HISTORY ki purani line na badle | () -> None | HEAD version se subsequence | / `main()` | git command | ERROR | yes | - |
| `stop_hook_already_active()` | `scripts/validate_docs.py` | hook ek baar rok chuka to dobara na roke (loop nahi) | () -> bool | stdin JSON | / `main()` | stdin padhta hai | - | yes | - |
| `main()` | `scripts/check_docs_sync.py` | staged files jaanch | () -> None | code vs docs list | `changed_files()`, `install()` / CLI, hook | `--install` hook file likhta hai | `--strict` par exit 1 | yes | - |

## Commands

```
python scripts/gen_function_index.py
python scripts/validate_docs.py
python scripts/check_docs_sync.py --all
```
