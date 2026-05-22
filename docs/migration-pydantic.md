# Migration Plan — `pydantic` for data transfer objects

## Goal

Replace the four plain DTO classes in `data/dto/` with `pydantic.BaseModel` subclasses. The public interface (field names, types) does not change. Callers that construct or read these objects are unaffected.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `pydantic`

Note: if `pydantic-settings` is also adopted, this comes at no extra cost.

---

## Class-by-class changes

### `PropertyDto`

**Current:**
```python
class PropertyDto:
    def __init__(self, property_group, property_name, property_value):
        self.property_group = property_group
        self.property_name = property_name
        self.property_value = property_value
```

**New:**
```python
from pydantic import BaseModel

class PropertyDto(BaseModel):
    property_group: str
    property_name: str
    property_value: str
```

No behaviour change for callers — field access via `dto.property_group` still works.

---

### `ConfigurationChangeDto`

**Current:** Has a class-level mutable default `properties = []` shared across all instances — a known bug. `add_property_change` appends to this shared list.

**New:**
```python
from pydantic import BaseModel, Field

class ConfigurationChangeDto(BaseModel):
    configuration_file_path: PurePath
    properties: list[PropertyDto] = Field(default_factory=list)

    def add_property_change(self, group_name: str, property_name: str, property_value: str):
        self.properties.append(PropertyDto(
            property_group=group_name,
            property_name=property_name,
            property_value=property_value
        ))

    def get_changes(self) -> list[PropertyDto]:
        return self.properties
```

`Field(default_factory=list)` eliminates the shared mutable default bug by design.

**Pydantic + `PurePath`:** Pydantic v2 does not natively coerce `PurePath` from string. The field type stays `PurePath` and callers already pass a `PurePath`, so no change is needed. If coercion from string is ever wanted, add `model_config = ConfigDict(arbitrary_types_allowed=True)`.

---

### `FieldDto`

**Current:** Plain `__init__` with all optional fields defaulting to `None`.

**New:**
```python
from pydantic import BaseModel
from typing import Any

class FieldDto(BaseModel):
    label: str
    value: Any
    settings_instance: Any = None
    property_section: str | None = None
    property_name: str | None = None
    description: str | None = None
```

`settings_instance` is typed `Any` because it holds a `Settings` object — a forward reference would create a circular import. This is the same implicit contract as today.

---

### `HelpEntry`

**Current:** Plain `__init__`; stores a `LogDisplay` instance as `self.logger` and has a `get_text()` method with logic.

**New:** Pydantic models work best as pure data. `get_text()` contains real logic and can stay as a method — Pydantic allows methods on `BaseModel`.

```python
from pydantic import BaseModel, model_validator
from typing import Any

class HelpEntry(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    help_entry_group: str
    help_entry_names: str | list[str]
    help_entry_description: str
    help_entry_usage: str | None = None
    help_entry_additional_information: str | list[str] | None = None

    def get_text(self, indent: str) -> str:
        # unchanged logic
        ...
```

The `LogDisplay` instance (`self.logger`) used inside `get_text` is removed — replace those `show_debug_log` calls with stdlib `logging.debug` or remove them (they are internal tracing calls, not user-facing output).

---

## Risk notes

- **`ConfigurationChangeDto` bug fix is a behaviour change** — instances no longer share a `properties` list. Any code that relied on the (broken) cross-instance sharing would behave differently. In practice this was always a bug, not a feature.
- **Pydantic v2 is strict about field types at construction time** — callers passing wrong types will now get a `ValidationError` at construction instead of silently storing bad data. This is the intended improvement but worth testing against ctebox.
- **`HelpEntry.logger` removal** — the debug log calls inside `get_text` are low-value tracing. Removing them has no functional impact.
- **No changes to `iniParser.py` or `Settings.py`** — those modules construct and consume DTOs but do not depend on the internal structure; the swap is transparent.
