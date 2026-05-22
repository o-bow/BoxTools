# Migration Plan — `plumbum` for subprocess / shell execution

## Goal

Replace `pexpect` in `DataFetcher.fetch_chained_data` with `plumbum`, and optionally simplify the `subprocess`-based `fetch_data`. The public interface of `DataFetcher` does not change.

---

## Dependency changes

**Add to `pyproject.toml`:**
- `plumbum`

**Remove from `pyproject.toml`:**
- `pexpect`

---

## Method-by-method changes

### `fetch_data` — optional simplification

**Current:** Uses `subprocess.run` with `PIPE` / `STDOUT`. Works correctly as-is.

**With plumbum:**
```python
from plumbum import local

cmd = local[cmd_list[0]][cmd_list[1:]]
output = cmd()
```

Plumbum raises `ProcessExecutionError` instead of `CalledProcessError` on non-zero exit. The exception type exposed to callers would change — this is a **breaking change** for any caller that catches `CalledProcessError` specifically.

**Recommendation:** Leave `fetch_data` on `subprocess.run`. The current implementation is correct and the exception-type change is not worth the disruption.

---

### `fetch_deep_data` — no change

Uses `subprocess.Popen` directly and is already working. The hard-coded `VAULT_ADDR` and `/bin/sh` references are a separate concern (parameterisation, not a plumbum concern). Leave as-is.

---

### `fetch_chained_data` — primary target

**Current:** Uses `pexpect.spawn` to open an interactive shell, waits for prompts, sends commands, reads output. The `echo READY` handshake clears the initial buffer.

**New:** Plumbum's `SshMachine` or `local.session()` covers interactive sessions without pexpect.

```python
from plumbum.machines import LocalCommand
from plumbum import local

def fetch_chained_data(self, spawn_cmd: str, chained_cmds: list[str], expected_prompt: str = r'[#\$] ') -> list[list[Any]]:
    session = local.session()
    outputs = []
    for cmd in chained_cmds:
        retcode, stdout, stderr = session.run(cmd)
        self.LOGGER.debug(f'Output for command {cmd}: {stdout}')
        outputs.append(stdout)
    session.close()
    return outputs
```

**Behaviour note:** `local.session()` runs commands in a persistent shell session, equivalent to `pexpect.spawn` + sendline. The prompt-matching loop is replaced by plumbum's internal session management. The `echo READY` buffer-clearing handshake is no longer needed.

**Limitation:** `spawn_cmd` currently accepts an arbitrary shell command (used to `kubectl exec` into a pod). Plumbum's `local.session()` opens a local shell only. For remote/kubectl sessions, `plumbum.SshMachine` would be the equivalent — but that changes the API. If `fetch_chained_data` is used for remote sessions in ctebox, this migration needs to be scoped more carefully.

---

## Risk notes

- **`fetch_chained_data` remote-session caveat** — if `spawn_cmd` is ever a `kubectl exec` or `ssh` command in ctebox, `local.session()` is not a drop-in replacement. Audit ctebox usage before implementing.
- **`fetch_data` left unchanged** — avoids the `CalledProcessError` → `ProcessExecutionError` exception-type break for existing callers.
- **`pexpect` removal is the main win** — it is used in exactly one method. Dropping it reduces the dependency surface.
- **No public interface change** — all method signatures stay identical; return types stay `list[list[Any]]` for `fetch_chained_data` and `str` for `fetch_data`.
