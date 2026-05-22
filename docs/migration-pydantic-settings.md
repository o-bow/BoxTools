# Migration Plan — `pydantic-settings` for configuration

## Goal

Replace the `configparser`-based `iniParser.py` + `Settings.py` stack with `pydantic-settings` as the INI parsing backend. The public interface of `Settings` does not change — callers use the same methods with the same signatures.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `pydantic-settings` (brings `pydantic` along)

**No removals yet** — `configparser` is stdlib; `iniParser.py` is also used directly by a few callers outside `Settings`. Those are migrated separately or left using `configparser` until a full consolidation pass.

---

## Approach

`pydantic-settings` works best when the shape of a config file is known at definition time. BoxTools is a generic library where the INI structure is defined by each consuming Box — so a fixed `BaseSettings` model is not applicable here.

Instead, the migration targets the **read path only**: replace `configparser.ConfigParser` with a thin `pydantic-settings` adapter that provides the same typed-getter surface. The write path (`set_properties`, `apply_configuration_change`) stays on `configparser` since `pydantic-settings` is read-only by design.

---

## What changes

### `iniParser.py` — read path

**Current:** `get_properties()` returns a raw `ConfigParser` object. Typed getters call `config[group][name]` with `.getboolean`, `.getint`, etc.

**New:** `get_properties()` is kept as-is (some callers use the raw `ConfigParser` directly). A new internal helper `_read_value(path, group, name, cast)` centralises the read and can be backed by either `configparser` or a `pydantic-settings`-based loader.

In practice the change is small: the typed getters become one-liners that delegate to the helper, and the helper uses `configparser` under the hood (unchanged). The value of adding `pydantic-settings` here is the **validation layer** — wrapping the return value in a Pydantic type catches malformed config values at read time rather than at use time.

---

### `Settings.py` — main change

**Current:** Each `get_*_setting` method calls the corresponding `iniParser.get_*_property`. Re-reads the file on every call.

**New:** Introduce a `_load()` method that reads the INI file once and caches a `configparser.ConfigParser` instance. All typed getters read from the cached object. This is independent of pydantic-settings but is the right time to fix it.

For the pydantic-settings integration, add a `get_validated_section(group, model_class)` method:

```python
from pydantic_settings import BaseSettings

def get_validated_section(self, group: str, model_class: type[BaseSettings]):
    section_dict = self.get_section_dict(group)
    return model_class(**section_dict)
```

This lets consuming Boxes define a typed `BaseSettings` model for their config section and get a validated, typed object back — without changing any existing callers.

---

## What does NOT change

- `Settings.__init__` signature
- All existing `get_string_setting`, `get_bool_setting`, `get_int_setting`, `get_float_setting`, `get_list_setting` signatures and return types
- `apply_single_setting_change`, `apply_settings_change`, `get_settings_change` — write path is unchanged
- `iniParser` module-level functions used directly by `fileAccess.write_configuration`

---

## Risk notes

- **Low-risk migration** — the public interface is preserved entirely. The main change is internal caching in `Settings._load()`, which is a pure performance improvement.
- **`get_validated_section` is additive** — it is a new method, not a replacement. Existing callers are unaffected.
- **Full pydantic-settings adoption** (replacing `configparser` entirely with a `BaseSettings` subclass per INI file) is a larger step and would require each consuming Box to define a typed model for its config. That is a future improvement and out of scope for this migration.
- **Write path stays on `configparser`** — pydantic-settings has no write capability; this is a hard constraint of the library.
