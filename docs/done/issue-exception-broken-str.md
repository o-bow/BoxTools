# Issue: `InputException` and `CoreException` produce empty `str(e)`

**Severity:** 🔴 High  
**File:** `src/boxtools/exception/Error.py:19,44`

---

## Problem

`InputException`, `CoreException`, `UnreachableException`, and `ParseException` all store their message in `self.message` but never pass it to `Exception.__init__`. Python's `Exception` stores its args in `self.args`; `str(e)` and `repr(e)` render from `self.args`, not from arbitrary instance attributes.

```python
class InputException(ToolboxException):
    def __init__(self, expression, message: str):
        self.expression = expression
        self.message = message          # ← never reaches super().__init__

class CoreException(Exception):
    def __init__(self, message: str, error: Type[Exception]):
        self.message = message          # ← same problem
        self.error = error
```

Consequences:

- `str(InputException("x > 0", "must be positive"))` → `""`
- `repr(InputException(...))` → `"InputException()"`
- `logging.exception(e)` logs an empty message
- `raise InputException(...) from original` — the chained traceback shows no message
- Any `except InputException as e: print(e)` in consumer code silently swallows the error text

The same defect exists in `ParseException` (`Exceptions.py:16`) and `UnreachableException` (`Error.py:52`).

---

## Fix

Call `super().__init__()` with the message (and any other displayable fields) in every affected class:

```python
# Error.py
class InputException(ToolboxException):
    def __init__(self, expression, message: str):
        super().__init__(f"{expression}: {message}")
        self.expression = expression
        self.message = message


class GitException(ToolboxException):
    def __init__(self, log, message: str):
        super().__init__(message)
        self.log = log
        self.message = message


class CoreException(Exception):
    def __init__(self, message: str, error: Type[Exception]):
        super().__init__(message)
        self.message = message
        self.error = error


class UnreachableException(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
```

```python
# Exceptions.py
class ParseException(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
```

`self.message` is kept for backwards compatibility — existing consumer code that accesses `e.message` directly still works.

---

## Impact

| Scope | Notes |
|---|---|
| **`str(e)` / `repr(e)`** | Now return the message text as expected |
| **Logging** | `logging.exception`, `logging.error`, and `logger.show_error_log` all print a meaningful message instead of an empty string |
| **Traceback display** | The exception message appears in the traceback line (`InputException: x > 0: must be positive`) |
| **Consumer code using `e.message`** | Unaffected — the attribute is still set |
| **`except InputException as e: raise RuntimeError(...) from e`** | The chained exception now carries the original message |
| **Tests** | Each exception class should have a test asserting `str(instance) == expected_message` |
