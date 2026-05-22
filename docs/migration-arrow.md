# Migration Plan — `arrow` for date utilities

## Goal

Replace `pandas`, `python-dateutil`, `pytz`, `tzdata`, and `numpy` (transitive) with `arrow` as the internal implementation of `data/util/dateUtils.py`.

**The public interface of `dateUtils.py` does not change.** All functions continue to accept and return native `datetime` objects. Arrow is an internal detail, invisible to callers.

---

## Dependency changes

**Remove from `pyproject.toml`:**
- `pandas`
- `python-dateutil`
- `pytz`
- `tzdata`
- `numpy` (transitive — drops automatically)

**Add to `pyproject.toml`:**
- `arrow`

---

## Function-by-function changes

### `month_range(start_date, duration_in_months) -> list[str]`

**Current:** Uses `datetime.strptime` + `pd.date_range` + `pd.DateOffset`.  
**New:** Use `arrow.get` to parse, iterate monthly with `.shift(months=1)` in a loop, collect `.format("YYYY-MM")` strings.  
**Return type:** unchanged — `list[str]`.

---

### `format_switcher(date, src_format, output_format) -> str`

**Current:** `datetime.strptime` + `strftime`.  
**New:** `arrow.get(date, src_format).format(output_format)`.  
Arrow format tokens differ from `strftime` (e.g. `%Y-%m` → `YYYY-MM`) — all format strings in this file must be translated.  
**Return type:** unchanged — `str`.

---

### `month_date_to_date_month_format` / `date_month_to_month_date_format`

Thin wrappers over `format_switcher` — no change beyond the format string translation that `format_switcher` handles.

---

### `next_month_date(start_date) -> datetime`

**Current:** `start_date + pd.DateOffset(months=1)` — accepts a pandas `Timestamp` or `datetime`.  
**New:** `arrow.get(start_date).shift(months=1).datetime`.  
The `.datetime` call at the boundary ensures the return value is a native `datetime`.  
**Return type:** unchanged — `datetime`.

---

### `day_count(start_date, end_date) -> int`

**Current:** `(end_date - start_date).days` — pure stdlib, no pandas involved.  
**New:** no change needed; keep as-is.

---

### `full_date_format(date) -> str`

**Current:** `date.strftime("%Y/%m/%d %H:%M:%S")`.  
**New:** no change needed; pure stdlib `strftime`, no pandas involved.

---

### `add_years(date, nb_years) -> datetime`

**Current:** `date + pd.DateOffset(months=int(nb_years*12))`.  
**New:** `arrow.get(date).shift(years=nb_years).datetime`.  
Note: current implementation converts years to months (lossy for leap years). Arrow's `.shift(years=n)` handles this correctly.  
**Return type:** unchanged — `datetime`.

---

### `today_minus_n_months(nb_minus) -> datetime`

**Current:** `datetime.now() - relativedelta(months=12)` — note: `nb_minus` parameter is ignored, `12` is hardcoded (existing bug).  
**New:** `arrow.now().shift(months=-nb_minus).datetime` — also fixes the bug by using the parameter.  
**Return type:** unchanged — `datetime`.

---

### `get_date_str`, `get_hour_str`, `get_timestamp_str`

Pure stdlib `strftime` / `timestamp()` calls — no change needed.

---

### `get_date_from_ts(ts) -> datetime`

**Current:** `datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc)`.  
**New:** `arrow.get(ts / 1000.0).to('UTC').datetime` — equivalent, same return type.  
**Return type:** unchanged — `datetime`.

---

### `get_date_no_hour_ts(date) -> float`

Pure stdlib `.replace()` + `.timestamp()` — no change needed.

---

## Format string translation reference

| `strftime` / pandas | Arrow |
|---|---|
| `%Y` | `YYYY` |
| `%m` | `MM` |
| `%d` | `DD` |
| `%H` | `HH` |
| `%M` | `mm` |
| `%S` | `ss` |

Affected format strings in the file:
- `'%m-%Y'` → `'MM-YYYY'`
- `'%Y-%m'` → `'YYYY-MM'`
- `"%Y/%m/%d %H:%M:%S"` — used in `full_date_format` via stdlib `strftime`, not Arrow — no change.
- `'%Y-%m-%d'` → `'YYYY-MM-DD'`
- `'%H:%M:%S'` — used via stdlib `strftime` — no change.

---

## Risk notes

- **No API surface change** — all public signatures stay identical; callers are unaffected.
- **`today_minus_n_months` bug fix is a behaviour change** — currently always subtracts 12 months regardless of argument. The fix is correct but worth flagging.
- **`add_years` leap-year improvement** — current months-based approximation is replaced with exact year shift. Very unlikely to affect callers but technically a behaviour change.
- **No callsite audit required** — because the return type boundary is enforced with `.datetime` in every Arrow-returning function.
