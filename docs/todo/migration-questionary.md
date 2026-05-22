# Migration Plan — `questionary` for user input

## Goal

Replace the manual prompt logic in `data/input.py` with `questionary` as the rendering backend.

**The public interface of `input.py` does not change.** All existing function signatures are preserved. Questionary is an internal detail.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `questionary`

**No removals** — `input.py` has no dedicated dependencies today; it uses only stdlib `input()`.

---

## New internal module

A new file `data/input_backend.py` holds the questionary-backed implementations. `input.py` delegates to it. This keeps the public interface stable and makes the backend easy to swap or test.

---

## Function-by-function changes

### `ask_for_value(value_name, desc, log) -> str`

**Current:** `input('Please write down your ' + value_name + ' ...')`.  
**New:** `questionary.text(prompt).ask()`.  
The `desc` parameter becomes placeholder text (shown greyed out inside the field).  
**Return type:** unchanged — `str`.

---

### `ask_for_choice(text, choices_array, log) -> str`

**Current:** Displays first-letter shortcuts; user types a letter or presses Enter for the default.  
**New:** `questionary.select(text, choices=choices_array).ask()`. Arrow-key navigation; first element is the default.  

**Behaviour change to document:** The first-letter shortcut system (`(g)it`, `(s)tash`, …) is replaced by arrow-key selection. Users who have muscle memory for the letter shortcuts will need to adjust. The first-letter convention is not replicated — questionary's select widget does not support it.

**Return type:** unchanged — `str`.

---

### `ask_for_yes_no(message_name) -> bool`

**Current:** `input(message_name + ' ( y / n ): ')` + manual `y`/`n` evaluation.  
**New:** `questionary.confirm(message_name).ask()`.  
**Return type:** unchanged — `bool`.

---

### `ask_for_float(value_name) -> float`

**Current:** `ask_for_value` + `float()` with `ParseException` on failure.  
**New:** `questionary.text(value_name, validate=lambda v: v.replace('.','',1).isdigit()).ask()` + `float()`. Validation fires inline before the value is returned, so `ParseException` is still raised if the result cannot be cast (defensive, but questionary's validator makes it unreachable in practice).  
**Return type:** unchanged — `float`.

---

### `ask_for_int(value_name) -> int`

Same pattern as `ask_for_float` with `str.isdigit()` as the validator.  
**Return type:** unchanged — `int`.

---

### `make_afc_id(idx) -> str`

Pure utility function — no prompt involved, no change needed.

---

## TTY guard

Questionary requires an interactive terminal. If `sys.stdin.isatty()` is `False` (piped input, CI, subprocess), `questionary` calls return `None` and the functions would silently return `None` instead of raising.

**Mitigation:** Add a guard at the top of `input_backend.py`:

```python
import sys

def _require_tty():
    if not sys.stdin.isatty():
        raise RuntimeError("input.py functions require an interactive terminal (stdin is not a TTY)")
```

Each backend function calls `_require_tty()` before delegating to questionary.

---

## Risk notes

- **First-letter shortcuts are removed.** Any Box script or user workflow that relies on typing a letter to select a choice (the current `ask_for_choice` contract) will need to switch to arrow-key navigation. This is the only user-visible breaking change.
- **TTY guard prevents silent `None` returns** — without it, non-interactive callers would get `None` back with no error, which would be hard to debug.
- **`ask_for_yes_no` currently calls `show_info_input_feedback_log` from `common.py`** (deprecated module). The migration is a good opportunity to remove that call and rely on questionary's own confirmation display instead.
- **No return type changes** — all functions return the same types as before.
