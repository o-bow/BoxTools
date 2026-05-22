# BoxTools — Candidate Library Integrations

Third-party libraries worth integrating to simplify existing code and make it more robust.

---

## `questionary` — User input prompts

**Replaces:** `data/input.py`

Everything in `input.py` (`ask_for_choice`, `ask_for_yes_no`, `ask_for_value`, typed numeric prompts) is a manual reimplementation of what `questionary` provides out of the box — with arrow-key navigation, input validation, and consistent styling on top.

Renders cleanly alongside Rich since it uses `prompt_toolkit` under the hood.

- https://github.com/tmbo/questionary

---

## `pydantic-settings` — Typed configuration

**Replaces:** `data/parser/iniParser.py`, `data/util/Settings.py`, `data/dto/PropertyDto.py`, `data/dto/ConfigurationChangeDto.py`

The `Settings` + `iniParser` combo does a lot of manual typed-getter work (`get_string_setting`, `get_bool_setting`, etc.). Pydantic-settings handles INI files, environment variables, and dotfiles with a single typed model class, with field validation at load time. This would flatten four modules into one and eliminate the `ConfigurationChangeDto` shared mutable default bug by design.

- https://docs.pydantic.dev/latest/concepts/pydantic_settings/

---

## `pydantic` — Data transfer objects

**Replaces:** `data/dto/PropertyDto.py`, `data/dto/FieldDto.py`, `data/dto/HelpEntry.py`, `data/dto/ConfigurationChangeDto.py`

The DTO classes are plain unvalidated data classes. Replacing them with `pydantic.BaseModel` gives field validation, type coercion, and a clean `model_dump()` / `model_validate()` interface. The class-level mutable default bug in `ConfigurationChangeDto` cannot occur with Pydantic models.

Note: if `pydantic-settings` is adopted, `pydantic` comes along as a dependency at no extra cost.

- https://docs.pydantic.dev/

---

## `arrow` — Date arithmetic

**Replaces:** `pandas`, `python-dateutil`, `pytz`, `tzdata`, `numpy` (transitive) — all used solely by `data/util/dateUtils.py`

`dateUtils.py` pulls in five heavy dependencies just for date arithmetic (ranges, formatting, timezone conversion, relative deltas). Arrow covers everything that module does as a single lightweight library with no numpy baggage. The dependency weight reduction is significant.

- https://arrow.readthedocs.io/

---

## `plumbum` — Shell / subprocess

**Replaces:** `pexpect` in `data/fetcher/DataFetcher.py`; simplifies `subprocess.run` usage throughout

`DataFetcher` mixes `subprocess.run` and `pexpect.spawn` for different execution modes. Plumbum provides a single clean API for both — command piping, output capture, and interactive sessions — and would remove `pexpect` as a separate dependency.

- https://plumbum.readthedocs.io/

---

## `pathspec` — File glob / search

**Replaces:** `glob_find`, `glob_partial_name_ind` in `data/access/fileAccess.py`

The glob helpers are manual recursive walks. Pathspec handles `.gitignore`-style patterns cleanly and pairs well with the existing `pathlib` usage throughout the library.

- https://github.com/cpburnz/python-pathspec

---

## `ruamel.yaml` — YAML file mutation

**Replaces:** `get_line_by_yml_hierarchy` in `data/swapper/fileContentSwapper.py`

The current YAML hierarchy walk is a brittle line-by-line string scan that assumes 2-space indents. Ruamel parses YAML into a round-trip-safe structure that preserves comments and formatting on write, which is exactly what a file mutation layer needs.

- https://yaml.readthedocs.io/en/latest/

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
