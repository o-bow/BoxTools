# Issue: Open file handles left unclosed

**Severity:** 🔴 High  
**Files:** `src/boxtools/data/access/fileAccess.py`, `src/boxtools/data/swapper/fileContentSwapper.py`

---

## Problem

Several functions open files using the bare `open()` call and store the handle in a local variable, then close it manually at the end. If any exception is raised between `open()` and `close()`, the handle leaks — the OS file descriptor stays open until GC collects the object, which is non-deterministic in CPython and never happens in PyPy.

### Affected functions

**`fileAccess.py`**

| Function | Line | Pattern |
|---|---|---|
| `write_to_file` | 64 | `file_content = open(...); ...; file_content.close()` |
| `append_to_file` | 71 | `file_content = open(...); ...; file_content.close()` |
| `cleanup_file` | 78 | `f = open(..., 'r+'); ...; f.close()` |
| `cleanup_and_write_file` | 86 | `f = open(..., 'a'); ...; f.close()` |
| `create_if_not_exists` | 142 | `open(file_path, 'w').close()` — temporary but still opens without `with` |

**`fileContentSwapper.py`**

| Function | Line | Pattern |
|---|---|---|
| `add_to_file` | 44 | `file_content = open(..., 'a'); ...; file_content.close()` |
| `replace_in_file` | 49 | `file_content = open(..., 'w'); ...; file_content.close()` |
| `update_line` | 113 | `file_content = open(..., 'r'); ...` (no close at all) |
| `add_line` | 119 | `file_content = open(..., 'r'); ...` (no close at all) |
| `add_line_before_text` | 127 | `file_content = open(..., 'r'); ...` (no close at all) |
| `append_to_line` | 139 | `file_content = open(..., 'r'); ...` (no close at all) |
| `prepend_to_lines` | 149 | `file_content = open(..., 'r'); ...` (no close at all) |
| `prepend_to_line_by_text` | 169 | `file_content = open(..., 'r'); ...` (no close at all) |
| `find_lines_by_text` | 196 | `file_content = open(..., 'r'); ...` (no close at all) |

Note: `update_line` through `find_lines_by_text` don't even call `close()` — they rely entirely on GC.

---

## Fix

Replace every bare `open()` + manual `close()` with a `with` block. Representative examples:

```python
# fileAccess.py — write_to_file
def write_to_file(file_path, content, mode: str = "w"):
    with open(file_path, mode, encoding="utf-8") as f:
        f.writelines(content)

# fileContentSwapper.py — add_to_file / replace_in_file
def add_to_file(file_path: str, list_of_lines):
    with open(file_path, "a") as f:
        f.writelines(list_of_lines)

def replace_in_file(file_path: str, list_of_lines):
    with open(file_path, "w") as f:
        f.writelines(list_of_lines)

# fileContentSwapper.py — functions that only read
def add_line(file_path, line_number, value, no_duplicate: bool = False):
    with open(file_path, "r") as f:
        list_of_lines = f.readlines()
    if no_duplicate and value in list_of_lines[line_number]:
        return
    list_of_lines.insert(line_number, value + new_line())
    replace_in_file(file_path, list_of_lines)
```

The same pattern applies to every function in the table above.

---

## Impact

| Scope | Notes |
|---|---|
| **Runtime** | Eliminates file descriptor leaks; prevents "too many open files" errors on long-running Box scripts that call these helpers in a loop |
| **Behaviour** | Identical on the happy path — `with` closes the handle at the end of the block exactly as `close()` would |
| **Error path** | Handles are now guaranteed closed even when an exception is raised mid-write, preventing partial-write file corruption in some edge cases |
| **Callers** | No API change; pure internal fix |
| **Tests** | Existing tests are unaffected; no new tests strictly required, though mutation function tests (currently missing) would catch regressions |
