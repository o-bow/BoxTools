# BoxTools — Architecture Document

## Overview

BoxTools is a Python utility library designed to be imported and used by developer-authored "Box" scripts — thin CLI wrappers that automate repetitive daily tasks such as Git operations, local file manipulation, INI configuration management, and environment setup.

The library is **not an application**; it is a toolkit. It ships no CLI entry points of its own. A "Box" consuming it will import what it needs and wire everything together.

- **Package name:** `boxtools`
- **Python version:** ≥ 3.13
- **Build tool:** Poetry (`pyproject.toml`)
- **Distribution:** wheel + sdist under `dist/`

---

## Repository Layout

```
BoxTools/
├── src/
│   └── boxtools/            # library root
│       ├── common.py        # logging shortcut shims (deprecated)
│       ├── boxHelper.py     # environment pre-flight (poetry check)
│       ├── Logs.py          # core logging layer
│       ├── profiling.py     # line-profiler sample harness
│       ├── data/            # data layer
│       │   ├── Color.py     # ANSI color constants
│       │   ├── input.py     # stdin interaction helpers
│       │   ├── access/      # file & TinyDB I/O
│       │   ├── dto/         # plain-data transfer objects
│       │   ├── fetcher/     # subprocess command execution
│       │   ├── parser/      # INI / SQL / XML parsers
│       │   ├── swapper/     # file-content mutation & Java code tools
│       │   ├── sync/        # Git operations (GitPython)
│       │   └── util/        # pure utility functions
│       ├── doc/             # documentation / help rendering
│       ├── env/             # OS & environment utilities
│       ├── exception/       # exception hierarchy
│       ├── extendables/     # base-class mixins
│       └── ui/              # Tkinter UI components
└── tests/
    └── test_MathUtils.py
```

---

## Module Reference

### `Logs` — Logging Layer

**File:** `src/boxtools/Logs.py`

Central abstraction for all console output. Everything in the library that needs to print goes through this module.

| Class / function | Purpose |
|---|---|
| `LogLevel` | Constants: `SILENT=1`, `INFO=2`, `DEBUG=3` |
| `LogDisplay` | Stateful logger; holds `app_log_level` and a `rich.Console` instance. All `show_*` methods gate on this level. |
| `LogDisplay.show_array()` | Renders multi-column list data as a Rich `Table` (header row + data rows); single-column falls back to plain `console.print` |
| `LogDisplay.show_color_log()` | Passes raw ANSI codes through via `Text.from_ansi` so Rich does not strip them |
| `LogDisplay.get_log_display()` | Factory — reads `LOG_LEVEL` from `app.ini` and returns a configured instance |
| `i_*_msg()` helpers | Emoji-prefixed message formatters (info, error, warn, success, loading, gear) |
| `print_str_array()` | Dual-mode output: writes a formatted table to a file **and/or** renders it to a logger |
| `object_to_2d_list()` | Converts any object's `__dict__` to a 2-D `[[key, value], …]` list suitable for `show_array` |

**Log level lookup flow:**

```
LogDisplay.__init__
  └── get_box_path()          ← caller's __file__ path
  └── get_log_display()
        └── Settings(app.ini)
              └── iniParser.get_int_property('SETTINGS', 'LOG_LEVEL')
```

---

### `common` — Legacy Shortcut Shims

**File:** `src/boxtools/common.py`

Module-level shortcut functions (`show_log`, `show_info_log`, `show_debug_log`, etc.) that delegate to a module-level `LogDisplay` singleton. Marked deprecated; prefer direct `LogDisplay` use.

Also contains `call_legacy_zsh` / `call_legacy_zsh_silent` for executing legacy ZSH commands (no-op on Windows).

---

### `data/` — Data Layer

#### `data/Color.py`

Defines four color/formatting classes for ANSI terminal escape codes:

| Class | Description |
|---|---|
| `ShellColor` | Named constants for all common foreground/background colors and text effects |
| `ANSICompatible` | Programmatic 256-color via `color(n, foreground)` |
| `Formatting` | Bold/dim/italic/underline/blink resets |
| `GColor` | Gnome-compatible RGB true-color via `rgb(r, g, b)` |

#### `data/input.py`

Stdin interaction helpers:

| Function | Behavior |
|---|---|
| `ask_for_value(name, desc)` | Prompts, echoes with green highlight |
| `ask_for_choice(text, choices)` | First-letter shortcuts; default = first element |
| `ask_for_yes_no(msg)` | Returns `bool` |
| `ask_for_float / ask_for_int` | Typed input with `ParseException` on bad value |
| `make_afc_id(idx)` | Maps 0–35 → `'0'–'z'` for indexed choice IDs |

#### `data/access/fileAccess.py`

File system operations. Two conceptual groups:

**Path resolution** — used to locate "Box" configuration and resource files relative to the caller's script:

```
get_caller_path()           # sys.modules['__main__'].__file__
  └── get_box_path()        # parent of caller
  └── get_box_root_path()   # walks up until 'src' is found
  └── get_python_box_path() # box_path / 'pythonBox'
  └── get_legacy_box_path() # box_path / 'zshBox'
  └── get_box_config_ini_file_path(file)  # pythonBox/resources/config/<file>
```

**File I/O operations:** `write_to_file`, `append_to_file`, `get_file_as_str`, `get_file_as_list`, `insert_before_eof`, `match_in_file`, `rename_all_files`, `create_if_not_exists`, `cleanup_file`, `find`, `glob_find`, `glob_partial_name_ind`.

#### `data/access/MyTinyDB.py`

Thin wrapper around TinyDB. Resolves the database file path via `get_db_file_path()` (abstract — must be overridden in a subclass). Stores the DB with `sort_keys=True` and 4-space indentation for readability.

#### `data/access/TinyDbHelper.py`

`str_to_bool(s)` — case-insensitive string → bool coercion.

#### `data/dto/`

Plain data-transfer objects with no behavior:

| Class | Fields |
|---|---|
| `PropertyDto` | `property_group`, `property_name`, `property_value` |
| `ConfigurationChangeDto` | `configuration_file_path`; list of `PropertyDto` changes |
| `HelpEntry` | `group`, `names`, `description`, `usage`, `additional_informations`; `get_text()` renderer |
| `FieldDto` | `label`, `value`, `settings_instance`, `property_section`, `property_name`, `description` — used by Tkinter form builder |

#### `data/fetcher/DataFetcher.py`

Executes shell commands and captures output. Three execution modes:

| Method | Mode |
|---|---|
| `fetch_data()` | Single `subprocess.run` call; captures stdout+stderr; optional file write |
| `fetch_deep_data()` | Multiple `kubectl exec` calls in a loop (Vault/k8s context) |
| `fetch_chained_data()` | Interactive shell via `pexpect.spawn`; sends chained commands and reads back output |

#### `data/parser/`

| Class / module | Parses |
|---|---|
| `iniParser` | INI files via `configparser`; typed getters (string, bool, int, float, list); `ConfigurationChangeDto`-based write path |
| `SqlParser` | SQL via `sqlparse`; `format()` reformats with uppercase keywords; `memory_format()` reads/writes clipboard |
| `XmlParser` | XML via stdlib `xml.etree.ElementTree`; `memory_format()` reads/writes clipboard |

#### `data/swapper/fileContentSwapper.py`

Line-level file mutation utilities. All mutators follow the pattern: read all lines → modify list → write back.

Key operations: `update_file` (regex/substring replace), `add_line`, `add_line_before_text`, `append_to_line`, `prepend_to_line_by_text`, `remove_lines_by_content`, `find_lines_by_text`, `t2s` / `dt2s` (tabs-to-spaces conversion via system `expand`+`sponge`). YAML operations: `get_yml_value(file, hierarchy)`, `set_yml_value(file, hierarchy, value)` — structured read/write via `ruamel.yaml`, preserving comments and formatting. `get_line_by_yml_hierarchy` is deprecated in favour of these.

#### `data/swapper/javaTools.py`

`JavaTools` class — utilities for working with Java source files:

- Regex-based class declaration parsing (`public class … extends … implements …`)
- `add_getter`, `add_setter`, `add_constructor` — appends Java boilerplate to a string list
- `add_import` — inserts an `import` line after the package declaration (idempotent)
- `comment_line(s)` — prepends `//` to lines
- `extract_class_path` — derives a fully qualified class name from a file path
- `find_project_class` — recursive glob search for a `.java` file by name
- `create_hierarchy` — creates nested directories for a Java package structure

#### `data/sync/GitPythonCoreTools.py`

Two classes on top of **GitPython**:

**`GitPythonCoreTools`** — low-level operations: `git_fetch_all`, `git_switch`, `git_pull`, `git_checkout`, `git_update_refs`, `git_log_for_query`, `git_commit_message`, `git_compare`, `is_branch_on_remote`.

**`GitService`** extends `GitPythonCoreTools`, adding higher-level workflows:

| Method | Workflow |
|---|---|
| `git_pull_process` | rollback local config → pull → re-apply config |
| `git_switch_process` | fetch → optional backup branch → switch → re-apply config |
| `git_diff` | fetch + compare two branches |
| `custom_git_diff` | interactive: prompts for branch names, then diffs |

Accepts `rollback_local_method` and `apply_configuration_method` callbacks so the consumer's Box can hook custom config management around Git operations.

#### `data/util/`

| Module | Contents |
|---|---|
| `stringUtils` | `upper/lower_first_letter`, `none_or_empty`, `none_safe`, `bool_safe`, `new_line`, `concat_str_list` |
| `dateUtils` | Date arithmetic using pandas + dateutil; `month_range`, `format_switcher`, `get_date_str`, `get_timestamp_str`, `get_date_from_ts`, `get_date_no_hour_ts` |
| `mathUtils` | `round_decimals_up/down`, `get_decimal_places`, `format_number_suffix` (K/M/G/T suffixes, ≤1 decimal) |
| `fileUtils` | `str_to_b64`, `file_to_b64` — base64 encoding for strings and files |
| `clipboardUtils` | `clipboard_read`, `clipboard_write` — thin wrappers over `pyperclip` |
| `ObjectConverters` | `MapConverter` (list → indexed map), `ListConverter` (map → concatenated list) |
| `Settings` | Typed INI accessor — delegates all reads/writes to `iniParser`; supports `get_string/bool/int/float/list_setting`, `apply_single_setting_change` |

---

### `env/` — Environment & OS

#### `env/environment.py`

Cross-platform OS utilities: `is_windows()`, `is_osx()`, `get_java_full_version()`, `get_java_major_version()`, `ping()`, `mk_dir`, `mk_file`, `get_path_separator`, `get_line_break`, `list_dir_files`, `has_tool`, `validate_tool` (exits if tool missing), `has_alias` (checks `.zshrc`).

#### `env/osx.py`

macOS-specific helpers: `fix_ip` (resets VM network config), `add_symlink`, `delete_symlink`, `copy_to_clipboard` (via `pbcopy`).

#### `env/OsxApp.py`

`OsxApp` class — represents a macOS `.app` bundle and drives it via AppleScript:

- `exists()` — checks `/Applications` and `~/Applications`
- `open_iterm_tab(command, force_tab)` — opens a new tab in iTerm/iTerm2 and optionally runs a shell command via `osascript`

#### `env/Prerequisites.py`

`Prerequisites` class — startup validation:

- `validate_python_version()` — compares running version against `min_python_version`; prints pyenv hint on failure
- `validate_python_libs()` — cross-checks a `requirements` file against `pip freeze`; can interactively offer to `pip install`

#### `env/multiprocessingTools.py`

`multithread_starmap(data, method)` — fans out a list of argument tuples to a `multiprocessing.Pool`, then prints each process's log file sequentially with a configurable delay between outputs.

---

### `exception/` — Exception Hierarchy

```
Exception
├── ToolboxException          (Error.py — base for boxtools)
│   ├── InputException        (expression + message)
│   ├── GitException          (log + message)
│   ├── CoreException         (message + original exception)
│   └── UnreachableException  (message)
└── LibException              (Exceptions.py — base for library errors)
    └── ParseException        (message)
```

---

### `extendables/` — Base-Class Mixins

| Class | Purpose |
|---|---|
| `Logable` | File-based logging mixin. `log()`, `log_error()` (with traceback), `tlog()` (timestamped). `init_log_file()` creates a dated log file. `get_logs_file_path()` is abstract. |
| `Printable` | `__repr__` that recursively formats all `__dict__` fields; handles nested `Printable` and list types. |

---

### `doc/` — Documentation Rendering

| Class | Purpose |
|---|---|
| `Doc` | Reads a `ConfigParser` object and prints its sections as a formatted table via `LogDisplay.show_array()`. Supports column-value filtering. |
| `Help` | Builds a grouped help string from `HelpEntry` objects. `add_entry()` + `get_help_string()`. |

---

### `ui/` — Tkinter UI Components

| Class | Purpose |
|---|---|
| `GridLayout` | Grid-geometry manager helpers for action buttons, input fields, separators, titles |
| `PackLayout` | Pack-geometry manager form builder; handles text fields and checkboxes from DTO |
| `IniEditor` | Abstract `tk.Frame` that renders an INI config section as a scrollable form with Save/Cancel; `get_section_name()`, `get_settings()`, `get_desc_for_key()`, `back_command()` are abstract |
| `VerticalScrollableFrame` | Scrollable canvas container (referenced by `IniEditor`) |
| `strip_colours()` | Strips ANSI escape codes from a string (for rendering colored terminal text in Tkinter) |

---

## Dependency Map

```
boxtools
├── gitpython       ← data/sync/GitPythonCoreTools
├── tinydb          ← data/access/MyTinyDB
├── sqlparse        ← data/parser/SqlParser
├── rich            ← Logs.py (Console, Table, Text)
├── pyperclip       ← data/util/clipboardUtils, SqlParser/XmlParser memory_format
├── arrow           ← data/util/dateUtils
├── ruamel.yaml     ← data/swapper/fileContentSwapper (get_yml_value, set_yml_value)
├── line-profiler   ← profiling.py (dev tool only)
├── pexpect         ← data/fetcher/DataFetcher.fetch_chained_data
└── stdlib only     ← everything else
    (configparser, xml.etree, subprocess, multiprocessing,
     tkinter, pathlib, os, platform, re, base64, …)
```

---

## Key Design Patterns

**Box path resolution via caller `__main__`**  
`fileAccess.get_box_path()` resolves to `Path(sys.modules['__main__'].__file__).parent`. This means all configuration file lookups are relative to the script that *invokes* the library, not to the library itself. A consuming Box must therefore be structured with its config under `pythonBox/resources/config/`.

**`LogDisplay` as a singleton-per-config**  
`LogDisplay().get_log_display()` creates a fresh `LogDisplay` that reads `LOG_LEVEL` from the calling Box's `app.ini`. Every module that needs logging calls this factory; there is no global logger object.

**Settings ↔ INI round-trip via `ConfigurationChangeDto`**  
All INI writes go through `ConfigurationChangeDto` which accumulates `PropertyDto` changes before applying them in one pass. This avoids partial writes.

**Callbacks for Git lifecycle hooks**  
`GitService` takes `rollback_local_method` and `apply_configuration_method` as constructor arguments so the consuming Box can inject its own config management logic around Git operations without subclassing.

**Abstract base classes for extensibility**  
`MyTinyDB.get_db_file_path()`, `IniEditor` methods, and `Logable.get_logs_file_path()` are deliberately abstract, requiring the consuming project to provide context-specific implementations.

---

## Testing

A single test file exists: `tests/test_MathUtils.py` (covers `mathUtils`). `tests/test_Logs.py` was added alongside the Rich refactor and covers `LogDisplay.show_array`, `show_color_log`, and `show_log`. `tests/test_DateUtils.py` (29 tests, 100% coverage) and `tests/test_Logable.py` (11 tests, 81% coverage) were added alongside the arrow migration. The rest of the library is untested at the unit level.

---

## Potential Improvements

See [INTEGRATIONS.md](INTEGRATIONS.md) for a dedicated list of third-party libraries worth adopting to simplify existing code and reduce dependency weight.

### Priority overview

| Severity | Item |
|---|---|
| 🔴 High | [`profiling.py` auto-executes on import](docs/issues/issue-profiling-auto-executes.md) — any consumer that imports the package runs profiling code |
| 🟡 Medium | [`LogDisplay` singleton in `common.py`](#logging) — hard to override in tests or multi-Box setups |
| 🟡 Medium | [Two separate exception hierarchies](#exception-handling) — `ToolboxException` and `LibException` have no clear boundary |
| 🟡 Medium | [`IniEditor` swallows `ParseException` silently](#ui) — fallback description is never shown |
| 🟡 Medium | [`DataFetcher` hard-coded domain constants](#data-layer) — Vault/kubectl defaults are not parameters |
| 🟡 Medium | [Test coverage sparse](#testing) — `iniParser`, `GitService`, `Settings` uncovered |
| 🟢 Low | [`Settings` re-reads INI on every call](#configuration) — no caching |
| 🟢 Low | [`common.py` shims undocumented deprecation](#logging) — no migration path |
| 🟢 Low | [`PackLayout.show_input_feature` dead code](#ui) — `is_checkbox` set but never used |
| 🟢 Low | [`JavaTools` module placement](#data-layer) — belongs in its own `codegen/` sub-package as it grows |
| 🟢 Low | [No CI configuration](#testing) — GitHub Actions workflow missing |
| 🟢 Low | [Empty `description` in `pyproject.toml`](#packaging) |
| 🟢 Low | [Add structured logging backend](#logging) — optional `logging.Logger` alongside `LogDisplay` |

---

### Logging

- **Replace module-level `LogDisplay` singleton in `common.py`** with a proper DI pattern (pass `LogDisplay` as a constructor argument). The current module-level instance is constructed at import time from `app.ini`, making it hard to override in tests or multi-Box setups.
- **Consolidate `common.py` shims.** The file is self-described as deprecated, but there is no migration path documented. Either remove it or make the deprecation explicit with `warnings.warn`.
- **Add structured logging support.** The library only writes to stdout. Adding an optional `logging.Logger` backend (alongside the existing `LogDisplay`) would make it composable with standard Python tooling and log aggregators.

### Configuration

- **`Settings` re-reads the INI file on every getter call** (no caching). For scripts that read many settings at startup, a single `get_settings()` call and local variable access would be faster and cleaner.

### Exception Handling

- **Two separate hierarchies** (`ToolboxException` in `Error.py` and `LibException`/`ParseException` in `Exceptions.py`) exist without a clear boundary. Consolidating them under a single root (e.g., `BoxToolsException`) would simplify `except` clauses in consumer code.

### Data Layer

- **`DataFetcher.fetch_deep_data` and `fetch_chained_data`** contain hard-coded Vault/kubectl references (`VAULT_ADDR`, `/bin/sh`, `echo READY`). These domain-specific defaults should be parameters with sensible defaults, not constants embedded in a general-purpose utility class.
- **`JavaTools`** belongs in the `swapper` module today but is really a code-generation layer. As it grows, it would benefit from being extracted into its own `codegen/` sub-package.

### UI

- **`IniEditor.show_settings_frame`** swallows `ParseException` silently (the except block builds a string but never assigns it). The fallback description is never shown.
- **`PackLayout.show_input_feature`** sets `is_checkbox` but never uses it. Dead code.

### Testing

- **Coverage is still sparse.** High-value targets for coverage: `iniParser` (file I/O with tmp files), `fileContentSwapper` mutation functions (`update_file`, `add_line`, etc. — YAML functions are already covered), `GitService` (mock GitPython), `Settings` (integration with `iniParser`).
- **No CI configuration** is present in the repository. Adding a `pyproject.toml` `[tool.pytest.ini_options]` block and a GitHub Actions workflow would close this gap.

### Packaging

- **`pyproject.toml` has an empty `description = ""`**. A short description improves discoverability on PyPI and within Poetry.
- **`profiling.py` is a development scratch file** (auto-executes on import). It should not live in the library package; move it outside `src/boxtools/` or behind a `if __name__ == '__main__'` guard.
