# Hermes Dashboard Extraction — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lift-and-shift the 9120 dashboard service from `D:/hermes-stack/data/scripts/` into a new independent git repo at `D:/hermes-stack/repo/hermes-dashboard/` with no behavioral change.

**Architecture:** Pure Python `src/`-layout package. Single 408-line server module preserved verbatim except for a 2-line path-constant update so the relocated HTML files resolve correctly. Entry point is `python -m hermes_dashboard` via `runpy.run_path`. No dependencies beyond stdlib.

**Tech Stack:** Python ≥ 3.10 stdlib only (`http.server`, `urllib`, `pathlib`, `socket`, `subprocess`). stdlib `unittest` for smoke test. `setuptools` build backend declared for forward-compatibility but no wheel is published in this plan.

**Spec:** `docs/superpowers/specs/2026-06-17-extract-dashboard-design.md`

**Constraints (from spec, do not violate):**
- Running PID 6268 on port 9120 is **never killed, restarted, or replaced** by this plan.
- `hermes-gateway-watchdog.py`, `Hermes_Gateway_work.cmd`, Scheduled Tasks, `data/proxy/server.js` are **not touched**.
- No refactor: hardcoded `PROFILES`, `QUOTAS`, `PROFILES_DIR`, `UPSTREAM`, `PORT` stay exactly as in the original.

---

## File Map

| Path | Status | Responsibility |
|---|---|---|
| `D:/hermes-stack/repo/hermes-dashboard/pyproject.toml` | **Create** | PEP 621 metadata, setuptools build config |
| `D:/hermes-stack/repo/hermes-dashboard/README.md` | **Create** | Project overview, run instructions, port inventory |
| `D:/hermes-stack/repo/hermes-dashboard/.gitignore` | **Create** | Python artifacts, IDE files |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__init__.py` | **Create** | Package marker, `__version__` |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__main__.py` | **Create** | `python -m hermes_dashboard` entry |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py` | **Create (copy + 2-line edit)** | The 9120 server itself |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/dashboard.html` | **Create (copy)** | Profile cards UI |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/chat-fixed.html` | **Create (copy)** | Patched chat iframe shell |
| `D:/hermes-stack/repo/hermes-dashboard/tests/__init__.py` | **Create** | Tests package marker |
| `D:/hermes-stack/repo/hermes-dashboard/tests/test_smoke.py` | **Create** | Import-level smoke test (stdlib `unittest`) |
| `D:/hermes-stack/data/scripts/dashboard-server.py` | **Delete after final task** | Original moved to new project |
| `D:/hermes-stack/data/scripts/dashboard.html` | **Delete after final task** | Original moved to new project |
| `D:/hermes-stack/data/scripts/chat-fixed.html` | **Delete after final task** | Original moved to new project |

The three source files are deleted from the old location **only at the end**, after the new project has been verified. The running PID 6268 is untouched throughout (it has the old code already loaded into memory).

---

### Task 1: Scaffold the project root

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/pyproject.toml`
- Create: `D:/hermes-stack/repo/hermes-dashboard/README.md`
- Create: `D:/hermes-stack/repo/hermes-dashboard/.gitignore`

- [ ] **Step 1: Create `pyproject.toml`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "hermes-dashboard"
version = "0.1.0"
description = "Hermes stack profile management dashboard (port 9120)"
requires-python = ">=3.10"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
hermes_dashboard = ["static/*.html"]
```

- [ ] **Step 2: Create `README.md`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/README.md`:

````markdown
# Hermes Dashboard

The Hermes stack profile management dashboard. Listens on `http://127.0.0.1:9120/` and provides:

- **Profile cards** (`/`) — 14-profile health snapshot (sessions, disk, PID, HTTP status, last-used age)
- **Patched chat** (`/chat`) — iframe to `/chat-proxy` with `hermesDesktop` mocks injected
- **Raw reverse proxy** (`/chat-proxy/*`) — same-origin proxy to gateway at 9119
- **Data API** (`/data.json`, `/quota.json`) — JSON view of profile state
- **Health** (`/healthz`) — plain-text `ok`
- **Port forwarders** — 8000 and 8080 also forward to 9119 (frontend hardcoded)

## Run

```bash
cd "D:/hermes-stack/repo/hermes-dashboard"
PYTHONPATH=src python -m hermes_dashboard
```

`PYTHONPATH=src` is required because the package lives under `src/` (PEP 517 layout). Once installed (e.g. `pip install -e .`), the prefix is no longer needed.

No external dependencies — Python ≥ 3.10 stdlib only.

## Project layout

```
src/hermes_dashboard/
  __init__.py
  __main__.py            # python -m entry
  dashboard_server.py    # the 9120 server
  static/
    dashboard.html
    chat-fixed.html
tests/
  test_smoke.py
```

## Origins

Extracted 2026-06-17 from `D:/hermes-stack/data/scripts/dashboard-server.py`. See [`docs/superpowers/specs/2026-06-17-extract-dashboard-design.md`](docs/superpowers/specs/2026-06-17-extract-dashboard-design.md) for the extraction spec and [`docs/superpowers/plans/2026-06-17-extract-dashboard.md`](docs/superpowers/plans/2026-06-17-extract-dashboard.md) for the implementation plan.

## Related

- Upstream gateway: `http://127.0.0.1:9119/`
- Profile data source: `D:/hermes-stack/data/profiles/<name>/`
````

- [ ] **Step 3: Create `.gitignore`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/.gitignore`:

```
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
.venv/
build/
dist/
.pytest_cache/
.ruff_cache/
.mypy_cache/
.vscode/
.idea/
*.log
```

- [ ] **Step 4: Verify the three files exist with the expected sizes**

Run:
```bash
ls -la "D:/hermes-stack/repo/hermes-dashboard/pyproject.toml" \
       "D:/hermes-stack/repo/hermes-dashboard/README.md" \
       "D:/hermes-stack/repo/hermes-dashboard/.gitignore"
```

Expected: three lines, sizes roughly 400 B / 1.6 KB / 200 B respectively.

- [ ] **Step 5: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add pyproject.toml README.md .gitignore && \
  git commit -m "chore: scaffold project skeleton (pyproject, readme, gitignore)"
```

Expected output ends with: `[main abcdefg] chore: scaffold project skeleton ...`

---

### Task 2: Add the package marker (`__init__.py`)

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__init__.py`

- [ ] **Step 1: Create the package directory**

Run:
```bash
mkdir -p "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static"
```

Expected: command exits 0, no output.

- [ ] **Step 2: Create `__init__.py`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__init__.py`:

```python
"""Hermes stack profile management dashboard (port 9120)."""

__version__ = "0.1.0"
```

- [ ] **Step 3: Verify import works**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -c "import hermes_dashboard; print(hermes_dashboard.__version__)"
```

Expected output: `0.1.0`

Note: `PYTHONPATH=src` is required because the package lives under `src/` (PEP 517 layout). Without it, Python's module finder doesn't know to look in `src/`.

- [ ] **Step 4: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add src/hermes_dashboard/__init__.py && \
  git commit -m "feat: add hermes_dashboard package init"
```

Expected output ends with: `1 file changed, 3 insertions(+)`

---

### Task 3: Add the smoke test (TDD-style: write test, watch it pass on trivial import)

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/tests/__init__.py`
- Create: `D:/hermes-stack/repo/hermes-dashboard/tests/test_smoke.py`

- [ ] **Step 1: Create the tests package directory**

Run:
```bash
mkdir -p "D:/hermes-stack/repo/hermes-dashboard/tests"
```

Expected: exits 0, no output. Skip if the directory already exists.

- [ ] **Step 2: Create `tests/__init__.py` (empty file)**

Write an empty file at `D:/hermes-stack/repo/hermes-dashboard/tests/__init__.py`. No content is required — the file's existence makes `tests` a package so `unittest discover` and `python -m unittest tests.test_smoke` work correctly.

- [ ] **Step 3: Create `tests/test_smoke.py`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/tests/test_smoke.py`:

```python
"""Smoke test: hermes_dashboard package imports cleanly."""

import unittest

import hermes_dashboard


class TestPackageImport(unittest.TestCase):
    def test_package_imports(self):
        """The package object is importable."""
        self.assertIsNotNone(hermes_dashboard)

    def test_version_string(self):
        """The package exposes a __version__ string."""
        self.assertEqual(hermes_dashboard.__version__, "0.1.0")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 4: Run the smoke test (expect pass — `__init__.py` from Task 2 makes this green)**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -m unittest tests.test_smoke -v
```

Expected output ends with:
```
test_package_imports ... ok
test_version_string ... ok
----------------------------------------------------------------------
Ran 2 tests in 0.001s

OK
```

- [ ] **Step 5: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add tests/__init__.py tests/test_smoke.py && \
  git commit -m "test: add smoke test for package import"
```

Expected output ends with: `2 files changed, ...`

---

### Task 4: Add the `python -m hermes_dashboard` entry point

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__main__.py`

- [ ] **Step 1: Create `__main__.py`**

Write the following content exactly to `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__main__.py`:

```python
"""Entry point: ``python -m hermes_dashboard``.

Invokes :mod:`hermes_dashboard.dashboard_server` as ``__main__`` via
:func:`runpy.run_path`, so the source file remains unchanged apart from
the path-constant update documented in the spec.
"""

from pathlib import Path
import runpy

_server_py = Path(__file__).parent / "dashboard_server.py"
runpy.run_path(str(_server_py), run_name="__main__")
```

- [ ] **Step 2: Syntax-check the module without running it**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -c "
import ast, pathlib
src = pathlib.Path('src/hermes_dashboard/__main__.py').read_text(encoding='utf-8')
ast.parse(src)
print('__main__.py parses cleanly')
"
```

Expected output: `__main__.py parses cleanly`

We deliberately do **not** run `python -m hermes_dashboard` here because at this stage the `dashboard_server.py` module does not yet exist, so the `runpy.run_path` call inside `__main__.py` would raise `FileNotFoundError`. The first end-to-end run is reserved for Task 7.

- [ ] **Step 3: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add src/hermes_dashboard/__main__.py && \
  git commit -m "feat: add python -m hermes_dashboard entry point"
```

Expected output ends with: `1 file changed, 14 insertions(+)`

---

### Task 5: Copy the static HTML assets

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/dashboard.html`
- Create: `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/chat-fixed.html`

- [ ] **Step 1: Confirm source files exist**

Run:
```bash
ls -la "D:/hermes-stack/data/scripts/dashboard.html" \
       "D:/hermes-stack/data/scripts/chat-fixed.html"
```

Expected: both files present, sizes ~5496 B and ~1246 B respectively.

- [ ] **Step 2: Copy the two HTML files byte-for-byte**

Run:
```bash
cp "D:/hermes-stack/data/scripts/dashboard.html" \
   "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/dashboard.html" && \
cp "D:/hermes-stack/data/scripts/chat-fixed.html" \
   "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/chat-fixed.html"
```

Expected: exits 0, no output.

- [ ] **Step 3: Verify byte-for-byte equality**

Run:
```bash
cmp "D:/hermes-stack/data/scripts/dashboard.html" \
    "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/dashboard.html" && \
cmp "D:/hermes-stack/data/scripts/chat-fixed.html" \
    "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/chat-fixed.html" && \
echo "OK: both HTML files copied byte-for-byte"
```

Expected output: `OK: both HTML files copied byte-for-byte`

- [ ] **Step 4: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add src/hermes_dashboard/static/ && \
  git commit -m "feat: add static HTML assets (dashboard + chat-fixed)"
```

Expected output ends with: `2 files changed, ...`

---

### Task 6: Copy `dashboard_server.py` with the 2-line path-constant update

**Files:**
- Create: `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py`

- [ ] **Step 1: Confirm the original is intact (capture its byte count and line count for later comparison)**

Run:
```bash
wc -c -l "D:/hermes-stack/data/scripts/dashboard-server.py"
```

Expected: `16671 ... 408 ...` (or thereabouts — the file is 16,671 bytes / 408 lines as of spec time). Record this.

- [ ] **Step 2: Copy the original verbatim**

Run:
```bash
cp "D:/hermes-stack/data/scripts/dashboard-server.py" \
   "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py"
```

Expected: exits 0.

- [ ] **Step 3: Apply the 2-line path-constant change**

Edit `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py` to change lines 27–29 from:

```python
SCRIPT_DIR = Path("D:/hermes-stack/data/scripts")
HTML_FILE = SCRIPT_DIR / "dashboard.html"
CHAT_FIXED_FILE = SCRIPT_DIR / "chat-fixed.html"
```

to:

```python
SCRIPT_DIR = Path(__file__).parent
HTML_FILE = SCRIPT_DIR / "static" / "dashboard.html"
CHAT_FIXED_FILE = SCRIPT_DIR / "static" / "chat-fixed.html"
```

These three lines are unique in the file (no other occurrence of `Path("D:/hermes-stack/data/scripts")` exists), so a literal-string replace_all=false edit is safe.

- [ ] **Step 4: Confirm the diff is exactly the 3-line replacement (no other drift)**

Run:
```bash
diff "D:/hermes-stack/data/scripts/dashboard-server.py" \
     "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py"
```

Expected output (exactly):
```diff
27,29c27,29
< SCRIPT_DIR = Path("D:/hermes-stack/data/scripts")
< HTML_FILE = SCRIPT_DIR / "dashboard.html"
< CHAT_FIXED_FILE = SCRIPT_DIR / "chat-fixed.html"
---
> SCRIPT_DIR = Path(__file__).parent
> HTML_FILE = SCRIPT_DIR / "static" / "dashboard.html"
> CHAT_FIXED_FILE = SCRIPT_DIR / "static" / "chat-fixed.html"
```

Any additional output means an unintended edit was made — re-copy from Step 2 and retry.

- [ ] **Step 5: Verify the new module parses and the key constants resolve correctly**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -c "
import hermes_dashboard.dashboard_server as m
print('PORT:', m.PORT)
print('UPSTREAM:', m.UPSTREAM)
print('PROFILES:', len(m.PROFILES))
print('HTML_FILE exists:', m.HTML_FILE.exists(), '->', m.HTML_FILE.name)
print('CHAT_FIXED_FILE exists:', m.CHAT_FIXED_FILE.exists(), '->', m.CHAT_FIXED_FILE.name)
"
```

Expected output:
```
PORT: 9120
UPSTREAM: http://127.0.0.1:9119
PROFILES: 13
HTML_FILE exists: True -> dashboard.html
CHAT_FIXED_FILE exists: True -> chat-fixed.html
```

If `HTML_FILE exists` or `CHAT_FIXED_FILE exists` is `False`, Step 3's edit did not apply correctly — re-do.

- [ ] **Step 6: Re-run the smoke test (still passes — the new module imports without errors)**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -m unittest tests.test_smoke -v
```

Expected: `Ran 2 tests in 0.001s` ... `OK`

- [ ] **Step 7: Commit**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git add src/hermes_dashboard/dashboard_server.py && \
  git commit -m "feat: extract dashboard_server module from data/scripts"
```

Expected output ends with: `1 file changed, 408 insertions(+)`

---

### Task 7: End-to-end verification

This task runs the six verification steps from spec section 9. Each step is its own checkbox.

**Files:** none modified — verification only.

- [ ] **Step 1: File integrity (re-run the diff)**

Run:
```bash
diff "D:/hermes-stack/data/scripts/dashboard-server.py" \
     "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py" > /tmp/diff.txt && \
grep -c "^[<>]" /tmp/diff.txt
```

Expected output: `6` (three `<` lines + three `>` lines). Any other number means drift.

- [ ] **Step 2: Import check**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  PYTHONPATH=src python -c "import hermes_dashboard.dashboard_server as m; assert callable(m.Handler); print('import OK')"
```

Expected output: `import OK`

- [ ] **Step 3: Confirm the running 9120 service is still PID 6268 (untouched)**

Run:
```bash
powershell.exe -NoProfile -Command "(Get-NetTCPConnection -LocalPort 9120 -State Listen | Select-Object OwningProcess,@{n='ProcName';e={(Get-Process -Id \$_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Format-Table -AutoSize | Out-String).Trim()"
```

Expected output: a row with `OwningProcess = 6268` and `ProcName = python`. If the process ID differs, the running service was disturbed and we must stop and investigate before continuing.

- [ ] **Step 4: Health probe on alternate port 9121 (no port-collision risk)**

We start a temporary instance of the new project on port 9121 by patching PORT in a copy of the module, running it, then restoring the original. This is a **test-only** procedure; the committed code is unchanged.

Run this entire block (it copies → patches PORT → runs → probes → stops → restores → verifies restoration):

```bash
set -e
SRC="D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py"
BACKUP="${SRC}.verify.bak"
cp "$SRC" "$BACKUP"

# Patch PORT=9120 -> PORT=9121 in the copy (path passed via sys.argv, not bash interpolation)
python -c "
import sys, pathlib
p = pathlib.Path(sys.argv[1])
src = p.read_text(encoding='utf-8')
patched = src.replace('PORT = 9120', 'PORT = 9121', 1)
assert patched != src, 'PORT replacement did not match'
p.write_text(patched, encoding='utf-8')
print('patched PORT to 9121')
" "$SRC"

cd "D:/hermes-stack/repo/hermes-dashboard"
PYTHONPATH=src python -m hermes_dashboard > /tmp/verify9121.log 2>&1 &
PID=$!
sleep 3
HEALTH=$(curl -sS --max-time 3 http://127.0.0.1:9121/healthz || echo "FAIL")
echo "healthz response: '$HEALTH'"

# Stop the server (try graceful then force, belt-and-suspenders)
kill $PID 2>/dev/null || true
sleep 1
powershell.exe -NoProfile -Command "Stop-Process -Id $PID -Force -ErrorAction SilentlyContinue" 2>/dev/null || true
sleep 1

# Restore original
mv "$BACKUP" "$SRC"
echo "restored original PORT=9120"
grep -c "^PORT = 9120$" "$SRC"
```

Expected output:
```
patched PORT to 9121
healthz response: 'ok'
restored original PORT=9120
1
```

The trailing `1` confirms the restoration grep matched exactly once.

If `healthz response` is `FAIL` instead of `ok`, inspect `/tmp/verify9121.log` and `/tmp/diff.txt` (from Step 1) before proceeding.

- [ ] **Step 5: Smoke test passes**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && PYTHONPATH=src python -m unittest tests.test_smoke -v
```

Expected: `Ran 2 tests ...` ... `OK`

- [ ] **Step 6: Final untouched-state check (re-confirm PID 6268 still owns 9120)**

Run:
```bash
powershell.exe -NoProfile -Command "(Get-NetTCPConnection -LocalPort 9120 -State Listen | Select-Object OwningProcess | Format-Table -AutoSize | Out-String).Trim()"
```

Expected: still `6268`.

---

### Task 8: Remove the original files from `data/scripts/`

This task removes the three source files from their old location now that the new project is verified. The running PID 6268 has the old code loaded into memory and continues serving 9120 unaffected.

**Files:**
- Delete: `D:/hermes-stack/data/scripts/dashboard-server.py`
- Delete: `D:/hermes-stack/data/scripts/dashboard.html`
- Delete: `D:/hermes-stack/data/scripts/chat-fixed.html`

- [ ] **Step 1: Confirm the new project is fully committed (clean working tree)**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && git status --short
```

Expected: empty output (clean tree).

- [ ] **Step 2: Capture the current PID-6268 snapshot for post-delete verification**

Run:
```bash
powershell.exe -NoProfile -Command "(Get-Process -Id 6268 -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,StartTime | Format-List | Out-String).Trim()"
```

Expected: a process record with `Id: 6268`, `ProcessName: python`, and a `StartTime` from earlier today.

- [ ] **Step 3: Delete the three original files**

Run:
```bash
rm "D:/hermes-stack/data/scripts/dashboard-server.py" \
   "D:/hermes-stack/data/scripts/dashboard.html" \
   "D:/hermes-stack/data/scripts/chat-fixed.html" && \
ls "D:/hermes-stack/data/scripts/dashboard-server.py" 2>&1 || echo "removed OK"
```

Expected output: `removed OK` (the `ls` fails, the `|| echo` triggers).

- [ ] **Step 4: Confirm PID 6268 is still alive and still bound to 9120**

Run:
```bash
powershell.exe -NoProfile -Command "(Get-NetTCPConnection -LocalPort 9120 -State Listen | Select-Object OwningProcess | Format-Table -AutoSize | Out-String).Trim()"
```

Expected: still `6268`. If the PID has changed or the port is unbound, the running service crashed as a side-effect — STOP and investigate before continuing.

- [ ] **Step 5: Verify the three endpoints the running service depends on still respond**

```bash
curl -sS --max-time 5 -o /dev/null -w "data.json -> %{http_code} (%{size_download} bytes)\n" http://127.0.0.1:9120/data.json && \
curl -sS --max-time 5 -o /dev/null -w "quota.json -> %{http_code} (%{size_download} bytes)\n" http://127.0.0.1:9120/quota.json && \
curl -sS --max-time 5 http://127.0.0.1:9120/healthz
```

Expected output (one line + one line + `ok`):
```
data.json -> 200 (XXXX bytes)
quota.json -> 200 (XXXX bytes)
ok
```

If any return non-200 or `ok` is missing, PID 6268 has been disturbed. Roll back the deletion by restoring from the new project:
```bash
cp "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/dashboard_server.py" \
   "D:/hermes-stack/data/scripts/dashboard-server.py" && \
cp "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/dashboard.html" \
   "D:/hermes-stack/data/scripts/dashboard.html" && \
cp "D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/static/chat-fixed.html" \
   "D:/hermes-stack/data/scripts/chat-fixed.html"
```

- [ ] **Step 6: Commit (no file change in the new repo, but record the milestone)**

```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  git commit --allow-empty -m "chore: original files removed from data/scripts; running 9120 (PID 6268) untouched"
```

Expected output ends with: `[main ...] chore: original files removed ...`

- [ ] **Step 7: Final summary**

Run:
```bash
cd "D:/hermes-stack/repo/hermes-dashboard" && \
  echo "=== git log ===" && git log --oneline && \
  echo "" && echo "=== final tree ===" && \
  ls -R . | grep -v "^\./\.git" | head -40
```

Expected output: commit chain visible, with `chore: original files removed ...` at HEAD, and a tree listing that matches the file map at the top of this plan.

---

## Self-Review Notes (plan-vs-spec)

- **Spec section 2 (Goals)** — covered by Tasks 1, 5, 6, 8 (project skeleton, files moved, runnable from new project, originals removed).
- **Spec section 4.3 (Files created)** — Tasks 1, 2, 3, 4, 5, 6 cover every file listed.
- **Spec section 6 (Minimal code change)** — Task 6 Step 3 applies exactly the 3-line edit described; Step 4 verifies the diff is precisely that and nothing more.
- **Spec section 7 (Entry point)** — Task 4 Step 1 writes `__main__.py` exactly as specified.
- **Spec section 8 (`pyproject.toml`)** — Task 1 Step 1 writes the file exactly as specified.
- **Spec section 9 (Verification)** — Task 7 maps to all six verification steps (file integrity → Step 1, import check → Step 2, module invocation → Steps 4+5, unittest smoke → Step 5, running service untouched → Steps 3 and 6).
- **Spec section 10 (Git)** — Tasks 1, 2, 3, 4, 5, 6, 8 each commit; Step 8.6 uses `--allow-empty` to record the milestone even though the new repo has no further file changes.
- **Spec section 11 (Risks)** — Task 7 Step 4 isolates alternate-port testing to a temporary patch + restore; Task 8 Steps 4–5 explicitly guard against the unlikely scenario where deleting the source files disturbs the running service.
- **No placeholders** — every step shows exact code, exact commands, expected output.
- **Type / symbol consistency** — `PORT`, `HTML_FILE`, `CHAT_FIXED_FILE`, `UPSTREAM`, `PROFILES`, `Handler` are referenced consistently across Tasks 2, 4, 5, 6, 7 against the original module's symbols.