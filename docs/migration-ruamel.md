# Migration Plan — `ruamel.yaml` for YAML file mutation

## Goal

Replace the brittle line-by-line YAML hierarchy walk in `data/swapper/fileContentSwapper.py` with a structured `ruamel.yaml`-backed implementation. The public interface does not change.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `ruamel.yaml`

---

## Function-by-function changes

### `get_line_by_yml_hierarchy(file_path, hierarchy_array) -> int | None`

**Current:** Walks the file line by line, counting leading spaces (hardcoded 2-space indent assumption) to track depth. Returns the **line number** of the matching key.

This is the only YAML-related function in the file. It is used by callers who then pass that line number to `update_line()` to change the value.

**The line-number contract is the core problem.** A structured YAML parser does not think in line numbers — it thinks in keys and values. The migration therefore needs to widen the scope slightly.

---

## Proposed new approach

Rather than returning a line number (a positional, fragile reference), introduce two new functions that work at the value level:

```python
def get_yml_value(file_path: str, hierarchy: list[str]) -> str | None:
    """Return the value at the given key hierarchy, or None if not found."""

def set_yml_value(file_path: str, hierarchy: list[str], value: str) -> None:
    """Set the value at the given key hierarchy, preserving all formatting and comments."""
```

Both use `ruamel.yaml` internally:

```python
from ruamel.yaml import YAML

def _load_yaml(file_path: str):
    yaml = YAML()
    yaml.preserve_quotes = True
    with open(file_path, 'r') as f:
        return yaml, yaml.load(f)

def get_yml_value(file_path: str, hierarchy: list[str]) -> str | None:
    _, data = _load_yaml(file_path)
    node = data
    for key in hierarchy[:-1]:
        node = node.get(key)
        if node is None:
            return None
    return node.get(hierarchy[-1])

def set_yml_value(file_path: str, hierarchy: list[str], value: str) -> None:
    yaml, data = _load_yaml(file_path)
    node = data
    for key in hierarchy[:-1]:
        node = node[key]
    node[hierarchy[-1]] = value
    with open(file_path, 'w') as f:
        yaml.dump(data, f)
```

---

## What happens to `get_line_by_yml_hierarchy`

**Option A — keep it, re-implement internally.**  
Re-implement using ruamel to find the line number via `data.lc.key(key)` (ruamel stores line/column metadata). Return type stays `int | None`. Zero callsite changes.

**Option B — deprecate it, add the new functions.**  
Mark `get_line_by_yml_hierarchy` as deprecated and add `get_yml_value` / `set_yml_value` alongside. Callers that currently do `get_line_by_yml_hierarchy` + `update_line` migrate to `set_yml_value` in one call.

**Recommendation: Option B.** The line-number pattern forces callers to do two operations for what is logically one. Option A preserves a leaky abstraction. The migration doc for each consuming Box would be: replace `get_line_by_yml_hierarchy(path, h)` + `update_line(path, n, v)` with `set_yml_value(path, h, v)`.

---

## Why ruamel over PyYAML

- **Round-trip safety** — ruamel preserves comments, blank lines, and quote styles on write. PyYAML's `yaml.dump` strips all comments and reformats the file, which is destructive for config files edited by humans.
- **Line/column metadata** — ruamel exposes `.lc` attributes on parsed nodes, enabling Option A if needed.
- **Active maintenance** — PyYAML is largely in maintenance mode; ruamel is actively developed and fully supports YAML 1.2.

---

## Risk notes

- **`get_line_by_yml_hierarchy` currently used in ctebox** — audit before removing. If Option A is chosen, the return value is identical; if Option B, callers need updating.
- **2-space indent assumption is eliminated** — ruamel parses any valid YAML regardless of indentation style. This is a strict improvement.
- **Comments and formatting preserved** — ruamel's round-trip mode means the file looks identical after a write except for the changed value. PyYAML would not be safe here.
- **`set_yml_value` requires the key to exist** — it does not create missing keys. If the hierarchy path does not exist in the file, a `KeyError` is raised. Add explicit handling or document this as a precondition, matching the current behaviour (current code returns `None` silently for missing keys).
