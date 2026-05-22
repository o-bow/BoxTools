# BoxTools — Candidate Library Integrations

Third-party libraries worth integrating to simplify existing code and make it more robust.

---

## `questionary` — User input prompts

**Replaces:** `data/input.py`

Everything in `input.py` (`ask_for_choice`, `ask_for_yes_no`, `ask_for_value`, typed numeric prompts) is a manual reimplementation of what `questionary` provides out of the box — with arrow-key navigation, input validation, and consistent styling on top.

Renders cleanly alongside Rich since it uses `prompt_toolkit` under the hood.

- https://github.com/tmbo/questionary
- [Implementation plan](docs/todo/migration-questionary.md)

---

## `pydantic-settings` — Typed configuration

~~**Replaces:** `data/parser/iniParser.py`, `data/util/Settings.py`, `data/dto/PropertyDto.py`, `data/dto/ConfigurationChangeDto.py`~~

**Dropped.** Each consuming Box defines its own INI structure, so there is no single config shape to model. The write path must stay on `configparser` regardless. The `ConfigurationChangeDto` shared mutable default bug — the main concrete fix this would have delivered — was resolved directly with a one-line change.

---

## `pydantic` — Data transfer objects

~~**Replaces:** `data/dto/PropertyDto.py`, `data/dto/FieldDto.py`, `data/dto/HelpEntry.py`, `data/dto/ConfigurationChangeDto.py`~~

**Dropped.** The DTOs are constructed internally by library code, not from untrusted input, so runtime validation adds no real safety. `HelpEntry` has behaviour that works against the `BaseModel` pattern. The `Printable` mixin already covers `__repr__`. Pydantic earns its keep at system boundaries (API responses, user-submitted data) — none of these DTOs sit there.

---

## `arrow` — Date arithmetic

**Replaces:** `pandas`, `python-dateutil`, `pytz`, `tzdata`, `numpy` (transitive) — all used solely by `data/util/dateUtils.py`

`dateUtils.py` pulls in five heavy dependencies just for date arithmetic (ranges, formatting, timezone conversion, relative deltas). Arrow covers everything that module does as a single lightweight library with no numpy baggage. The dependency weight reduction is significant.

- https://arrow.readthedocs.io/
- [Implementation plan](docs/done/migration-arrow.md) ✓

---

## `plumbum` — Shell / subprocess

~~**Replaces:** `pexpect` in `data/fetcher/DataFetcher.py`~~

**Dropped.** `fetch_chained_data` is a niche interactive-shell pattern that may be used with remote commands (`kubectl exec`) where `plumbum.local.session()` doesn't apply. `fetch_data` works correctly as-is and swapping it would change exception types for no gain. `pexpect` is lightweight and imported lazily — not worth replacing.

---

## `pathspec` — File glob / search

**Replaces:** `glob_find`, `glob_partial_name_ind` in `data/access/fileAccess.py`

The glob helpers are manual recursive walks. Pathspec handles `.gitignore`-style patterns cleanly and pairs well with the existing `pathlib` usage throughout the library.

- https://github.com/cpburnz/python-pathspec
- [Implementation plan](docs/todo/migration-pathspec.md)

---

## `ruamel.yaml` — YAML file mutation

**Replaces:** `get_line_by_yml_hierarchy` in `data/swapper/fileContentSwapper.py`

The current YAML hierarchy walk is a brittle line-by-line string scan that assumes 2-space indents. Ruamel parses YAML into a round-trip-safe structure that preserves comments and formatting on write, which is exactly what a file mutation layer needs.

- https://yaml.readthedocs.io/en/latest/
- [Implementation plan](docs/done/migration-ruamel.md) ✓

---

## Summary

| Area | Current approach | Candidate | Primary win |
|---|---|---|---|
| User input prompts | Manual `input()` + first-letter shortcuts | `questionary` | Arrow keys, validation, cleaner code |
| Typed config / INI | `configparser` + manual getters | `pydantic-settings` | Type-safe, validated, one class |
| Data transfer objects | Plain classes | `pydantic` | Validation, catches bugs by design |
| Date arithmetic | `pandas` + `dateutil` + `pytz` + `numpy` | `arrow` | 4–5 heavy deps → 1 light dep |
| Subprocess / shell | Mixed `subprocess` + `pexpect` | `plumbum` | Single API, drops `pexpect` dep |
| File glob / search | Manual recursive glob | `pathspec` | `.gitignore`-style patterns |
| YAML mutation | Line-by-line string walk | `ruamel.yaml` | Structured, round-trip safe |

**Highest-impact swap:** `arrow` — removes four to five heavy dependencies for a handful of utility functions in `dateUtils.py`.  
**Most visible UX improvement:** `questionary` — replaces all manual prompt logic in `input.py` with a polished interactive interface.
