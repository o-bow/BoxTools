# Issue: `profiling.py` auto-executes on import

**Severity:** 🔴 High  
**File:** `src/boxtools/profiling.py`

---

## Problem

`profiling.py` runs code at module level — outside any function or `if __name__ == '__main__'` guard:

```python
import time
start = time.time()
print(' *** cmd start -- ', start)

import line_profiler
import atexit

profile = line_profiler.LineProfiler()
atexit.register(profile.print_stats)   # ← registers an atexit hook for every consumer

@profile
def profiled_function():
    pass

profiled_function()                     # ← runs immediately on import

end = time.time()
print(' *** cmd end : ', end)
print(' *** cmd duration : ', end - start)
```

Any package-level import of `boxtools` (e.g. `from boxtools import Logs`) does not import `profiling.py` directly, but if any code anywhere does `import boxtools.profiling` or `from boxtools.profiling import profile`, it will:

1. Print timing output to stdout immediately.
2. Register an `atexit` hook that prints `line_profiler` stats on process exit — for every consumer that imports it, even accidentally.
3. Import `line_profiler`, a C extension, at that point — adding measurable startup cost.

Since the file lives inside the `src/boxtools/` package, it is distributed as part of the library wheel and is discoverable/importable by any consumer. It should not be.

---

## Fix

Two options, in order of preference:

### Option A — Move outside the package (recommended)

Move the file to the repository root or a `scripts/` or `dev/` directory, outside `src/`:

```
BoxTools/
├── src/
│   └── boxtools/          # profiling.py removed from here
├── scripts/
│   └── profiling_sample.py   # lives here instead
└── ...
```

The file is not imported by any other module in the library (confirmed by grep), so this is a pure move with no ripple effects. Consumers who happen to be importing it would need to update their import — but that import was never intentional library API.

### Option B — Guard with `__main__`

If the file must remain in the package for discoverability, wrap all executable code:

```python
#!/usr/bin/env python3

import line_profiler
import atexit

profile = line_profiler.LineProfiler()
atexit.register(profile.print_stats)

@profile
def profiled_function():
    pass

if __name__ == '__main__':
    import time
    start = time.time()
    print(' *** cmd start -- ', start)
    profiled_function()
    end = time.time()
    print(' *** cmd end : ', end)
    print(' *** cmd duration : ', end - start)
```

This makes `import boxtools.profiling` safe (no side effects), while `python -m boxtools.profiling` still runs the benchmark.

---

## Impact

| Scope | Option A | Option B |
|---|---|---|
| **Library consumers** | No impact — file was never public API | `import boxtools.profiling` no longer has side effects |
| **Wheel size** | Slightly smaller (one less file shipped) | Unchanged |
| **`line_profiler` dependency** | Can be removed from `pyproject.toml` if no other code uses it | Must remain |
| **Developer workflow** | Must remember to look in `scripts/` | Can still `import boxtools.profiling` to grab the `@profile` decorator |
| **Recommendation** | Preferred — cleanest separation | Acceptable fallback |
