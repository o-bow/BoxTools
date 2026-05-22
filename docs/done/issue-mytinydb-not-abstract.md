# Issue: `MyTinyDB.get_db_file_path()` not enforced as abstract

**Severity:** 🔴 High  
**File:** `src/boxtools/data/access/MyTinyDB.py:22`

---

## Problem

`get_db_file_path()` is the only method a subclass must override — it provides the path to the JSON database file. The current implementation is:

```python
def get_db_file_path(self, file_name: str, custom_path: list[str] = None) -> PurePath:
    pass
```

`pass` returns `None`. Because the class does not inherit from `abc.ABC` and the method is not decorated with `@abstractmethod`, Python allows instantiating a subclass that forgets to override it. When that happens:

1. `__init__` calls `self.get_db_file_path(...)` which returns `None`.
2. `str(None)` produces the string `"None"`.
3. TinyDB opens (or creates) a file literally named `None` in the current working directory.
4. All reads and writes silently succeed against this wrong file. Data is never saved where expected.

There is no exception, no warning, and no visible indication that anything is wrong until a consumer notices their data is missing.

---

## Fix

Inherit from `abc.ABC` and decorate the method with `@abstractmethod`:

```python
from abc import ABC, abstractmethod
from pathlib import PurePath
from tinydb import TinyDB, Query


class MyTinyDB(ABC):
    def __init__(self, db_name: str):
        if '/' in db_name:
            parts: list[str] = db_name.split('/')
            self.db: TinyDB = TinyDB(
                str(self.get_db_file_path(
                    file_name=db_name if db_name.endswith('.json') else db_name + '.json',
                    custom_path=parts[:-1]
                )),
                sort_keys=True, indent=4, separators=(',', ': ')
            )
        else:
            self.db: TinyDB = TinyDB(
                str(self.get_db_file_path(
                    file_name=db_name if db_name.endswith('.json') else db_name + '.json'
                )),
                sort_keys=True, indent=4, separators=(',', ': ')
            )

    def get_db(self) -> TinyDB:
        return self.db

    @abstractmethod
    def get_db_file_path(self, file_name: str, custom_path: list[str] = None) -> PurePath:
        ...
```

---

## Impact

| Scope | Notes |
|---|---|
| **Runtime** | Python raises `TypeError: Can't instantiate abstract class X without an implementation for abstract method 'get_db_file_path'` at instantiation time — clear, immediate, and impossible to miss |
| **Existing subclasses** | Any subclass that already overrides `get_db_file_path` is unaffected |
| **Forgotten overrides** | Subclasses that omit the override now fail at class instantiation instead of silently corrupting data |
| **API** | No change to the public interface; method signature is identical |
| **Tests** | A test that attempts to instantiate `MyTinyDB` directly (without a subclass) should assert a `TypeError` is raised |
