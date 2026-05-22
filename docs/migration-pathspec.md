# Migration Plan — `pathspec` for file glob / search

## Goal

Replace the manual recursive glob helpers in `data/access/fileAccess.py` with `pathspec`-backed implementations. The public interface (function signatures and return types) does not change.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `pathspec`

---

## Function-by-function changes

### `glob_find(name, path) -> list[str]`

**Current:** `glob.glob(str(path) + '/**/' + name, recursive=True)` — exact filename match, recursive.

**New:**
```python
import pathspec
from pathlib import Path

def glob_find(name: str, path) -> list[str]:
    spec = pathspec.PathSpec.from_lines("gitwildmatch", [f"**/{name}"])
    return [str(Path(path) / m) for m in spec.match_tree(path)]
```

**Return type:** unchanged — `list[str]`.

---

### `glob_partial_name_ind(part, path) -> list[str]`

**Current:** `glob.glob(str(path) + '/**/*' + part + '*', recursive=True)` — partial filename match, recursive.

**New:**
```python
def glob_partial_name_ind(part: str, path) -> list[str]:
    spec = pathspec.PathSpec.from_lines("gitwildmatch", [f"**/*{part}*"])
    return [str(Path(path) / m) for m in spec.match_tree(path)]
```

**Return type:** unchanged — `list[str]`.

---

### `find(name, path)` — no change

**Current:** Uses `os.walk` for a non-recursive single-file search. No glob involved. Leave as-is — the implementation is correct and pathspec adds no value here.

---

## Why pathspec over stdlib glob

The current implementations work, but `pathspec` becomes valuable when:

1. **Exclusion patterns are needed** — e.g. skip `**/target/**` or `**/.git/**`. Stdlib glob has no negation syntax; pathspec supports it natively via gitignore-style `!pattern` lines.
2. **Pattern lists from config** — if a consuming Box wants to pass a list of patterns (like `dt2s` already does for file extensions in `fileContentSwapper.py`), pathspec accepts a list of pattern lines directly, whereas stdlib glob requires manual iteration.

For the current two functions the behaviour is equivalent. The migration is low-risk and positions the functions to handle exclusion patterns without a rewrite later.

---

## Risk notes

- **Return values are equivalent** — both old and new return `list[str]` of absolute path strings.
- **Path separator handling** — `pathspec.match_tree` uses the OS path separator internally; the `str(Path(path) / m)` construction ensures consistent absolute paths on both macOS and Windows.
- **No callsite changes required** — function signatures are identical.
- **Low priority** — the existing glob implementations are correct. This migration is primarily about future-proofing for exclusion patterns and multi-pattern config. It can be deferred without consequence.
