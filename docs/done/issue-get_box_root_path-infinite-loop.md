# Issue: `get_box_root_path()` infinite loop

**Severity:** 🔴 High  
**File:** `src/boxtools/data/access/fileAccess.py:150`

---

## Problem

`get_box_root_path()` walks up the directory tree looking for a segment named `src`:

```python
def get_box_root_path() -> PurePath:
    path: PurePath = PurePath(get_caller_path())
    while path.name != 'src':
        path = path.parent
        if path.name is None:     # ← this guard never fires
            raise ParseException(...)
    return path.joinpath('..')
```

The guard `path.name is None` is dead code. `PurePath.name` returns an empty string `""` at the filesystem root — it is never `None`. The loop therefore runs past the root and keeps calling `.parent` on it, which returns the same root path forever.

**Trigger:** any caller whose script is not located under a directory named `src` in its path — e.g. a script placed at the top level of a project, or run from a virtual environment shell.

---

## Fix

Replace the `is None` guard with a check for an empty name (filesystem root):

```python
def get_box_root_path() -> PurePath:
    path: PurePath = PurePath(get_caller_path())
    while path.name != 'src':
        parent = path.parent
        if parent == path:  # reached filesystem root
            raise ParseException(
                "Box path can't be determined: your box implementation project "
                "MUST contain an src folder at root level"
            )
        path = parent
    return path.joinpath('..')
```

Using `parent == path` is the idiomatic and cross-platform way to detect the filesystem root with `pathlib` — it works on both POSIX (`/`) and Windows (`C:\`).

---

## Impact

| Scope | Notes |
|---|---|
| **Runtime** | Eliminates a hard hang that consumes 100% CPU until the process is killed |
| **Callers** | No change to the return type or the happy-path return value |
| **Error path** | Callers that currently rely on the function never raising (because they always supply a valid `src/` path) are unaffected |
| **Tests** | A new test should cover the error path with a tmp directory that has no `src/` ancestor |
