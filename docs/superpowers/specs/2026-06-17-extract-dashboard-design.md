# Hermes Dashboard — Extract from `data/scripts/` to Independent Repo

**Date:** 2026-06-17
**Status:** Draft — awaiting user review
**Spec scope:** Lift-and-shift extraction of the 9120 service into its own engineering project. No behavioral change, no refactor.

---

## 1. Context

The Hermes stack currently runs a profile-management web UI on `http://127.0.0.1:9120/` from a single Python file at:

```
D:/hermes-stack/data/scripts/dashboard-server.py
```

Process is `python.exe` (PID 6268 at spec time) on Python 3.12.13, stdlib `http.server` only, no external dependencies, no tests, no `pyproject.toml`, no version control of its own. The file lives in a "scratch" scripts directory shared with five other unrelated shell helpers (`hermes-backup.sh`, `hermes-knowledge-commit.sh`, `cross-session.sh`, etc.).

The 9120 service is **logically independent** of those helpers — it has nothing to do with backup, knowledge commits, or session hygiene. Treating it as a peer of those scripts understates its role and makes it harder to evolve: there is no project layout, no test harness, no metadata, no README, no git history of its own.

**Goal of this spec:** move the 9120 service into a dedicated, version-controlled engineering project so that future feature work has a proper home, without changing what the service does today.

## 2. Goals

1. The 9120 service has its own repository at `D:/hermes-stack/repo/hermes-dashboard/`.
2. The repository is initialized as a git repo on `main` with the spec and skeleton committed.
3. All source currently in `dashboard-server.py` and its two HTML files is relocated into the new project.
4. The relocated code is **runnable from the new project** with `python -m hermes_dashboard`.
5. No behavioral change: same port (9120), same upstream (9119), same profiles, same HTML injection logic, same port forwarders (8000/8080), same cache TTL (30s), same response shape.
6. The currently-running 9120 service (PID 6268) is left untouched during extraction. Cutover is deferred to a future change.

## 3. Non-Goals (explicit)

| Not doing | Why deferred |
|---|---|
| Extracting hardcoded values (PROFILES list, QUOTAS dict, PROFILES_DIR, UPSTREAM, PORT) to YAML/env | Pure copy; refactor lives in future spec |
| Replacing the running 9120 process (PID 6268) | Out of scope; cutover is a separate change |
| Modifying `hermes-gateway-watchdog.py`, `Hermes_Gateway_work.cmd`, or Scheduled Tasks | Not part of 9120; those are infrastructure that starts it |
| Rewriting in FastAPI, aiohttp, Next.js, or any other framework | Pure copy |
| Deleting the legacy `D:/hermes-stack/data/proxy/server.js` Node.js implementation | It is an unrelated historical artifact, not the active 9120 |
| Adding CI, Docker, pre-commit, LICENSE, README badges | Pure copy |
| Writing real integration tests against the live 9119 upstream | Pure copy; only a smoke test for now |
| Adding `setup.py` / `setup.cfg` | `pyproject.toml` alone is sufficient for an import-only package |

## 4. Scope of extraction

### 4.1 Files moved (source)

| From | To |
|---|---|
| `D:/hermes-stack/data/scripts/dashboard-server.py` | `src/hermes_dashboard/dashboard_server.py` |
| `D:/hermes-stack/data/scripts/dashboard.html` | `src/hermes_dashboard/static/dashboard.html` |
| `D:/hermes-stack/data/scripts/chat-fixed.html` | `src/hermes_dashboard/static/chat-fixed.html` |

### 4.2 Files NOT moved

- `D:/hermes-stack/data/scripts/chat-fixed.html` copy of itself (n/a)
- `D:/hermes-stack/data/proxy/server.js` — old Node.js implementation
- All `*.sh` / `*.bat` / `*.cmd` in `data/scripts/` — unrelated helpers
- `D:/hermes-stack/data/scripts/README.md` — describes the whole scripts directory; stays at the original location as documentation for the remaining scripts

### 4.3 Files created (new)

| Path | Purpose |
|---|---|
| `D:/hermes-stack/repo/hermes-dashboard/.gitignore` | Ignore Python build artifacts and IDE files |
| `D:/hermes-stack/repo/hermes-dashboard/README.md` | Project overview, run instructions, port inventory |
| `D:/hermes-stack/repo/hermes-dashboard/pyproject.toml` | PEP 517 metadata; declares the package, marks Python ≥ 3.10 |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__init__.py` | Marks the package; contains `__version__ = "0.1.0"` |
| `D:/hermes-stack/repo/hermes-dashboard/src/hermes_dashboard/__main__.py` | Entry point: `python -m hermes_dashboard` |
| `D:/hermes-stack/repo/hermes-dashboard/tests/__init__.py` | Marks tests as a package |
| `D:/hermes-stack/repo/hermes-dashboard/tests/test_smoke.py` | One assertion: package imports cleanly (uses stdlib `unittest`, no pytest dependency) |

## 5. Target directory layout

```
D:/hermes-stack/repo/hermes-dashboard/
├── .gitignore
├── README.md
├── pyproject.toml
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-06-17-extract-dashboard-design.md    # this file
├── src/
│   └── hermes_dashboard/
│       ├── __init__.py
│       ├── __main__.py
│       ├── dashboard_server.py
│       └── static/
│           ├── dashboard.html
│           └── chat-fixed.html
└── tests/
    ├── __init__.py
    └── test_smoke.py
```

## 6. Minimal code change

The source file at `dashboard_server.py` is preserved verbatim **except** for the path-constant block at lines 27–29 of the original. The change is required for the relocated code to find its own HTML files when launched from the new project location.

**Before (lines 27–29 of original):**

```python
SCRIPT_DIR = Path("D:/hermes-stack/data/scripts")
HTML_FILE = SCRIPT_DIR / "dashboard.html"
CHAT_FIXED_FILE = SCRIPT_DIR / "chat-fixed.html"
```

**After:**

```python
SCRIPT_DIR = Path(__file__).parent
HTML_FILE = SCRIPT_DIR / "static" / "dashboard.html"
CHAT_FIXED_FILE = SCRIPT_DIR / "static" / "chat-fixed.html"
```

All other hardcoded values remain unchanged:

- `PROFILES_DIR = Path("D:/hermes-stack/data/profiles")`
- `PROFILES = ["work", "assistant", "playground", "pm", "writer", "ba", "dataclean", "model", "visual", "report", "monitor", "ops", "sre"]`
- `QUOTAS = { ... }` (per-profile session/disk caps)
- `DASHBOARD_URL = "http://127.0.0.1:9119/"`
- `UPSTREAM = "http://127.0.0.1:9119"`
- `PORT = 9120`
- `GatewayPortForwarder` ports `8000` and `8080`

No new imports. No new functions. No edits to `Handler.do_GET`, `Handler.do_POST`, `inject_onboot_progress_patch`, or the proxy logic.

## 7. Entry point design

`src/hermes_dashboard/__main__.py` invokes the existing module without extracting a `main()` function (which would be a refactor):

```python
"""Entry point: ``python -m hermes_dashboard``.

Invokes :mod:`hermes_dashboard.dashboard_server` as ``__main__`` via
:func:`runpy.run_path`, so the source file remains unchanged apart from
the path-constant update documented in section 6.
"""
from pathlib import Path
import runpy

_server_py = Path(__file__).parent / "dashboard_server.py"
runpy.run_path(str(_server_py), run_name="__main__")
```

## 8. `pyproject.toml` shape

Minimal PEP 621 metadata. No dependencies (pure stdlib). No build backend beyond the standard one (project is installable but no wheel is published).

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

No `[project.scripts]` entry: there is no `main()` function in the moved code, and inventing a placeholder script entry would break `pip install`. The canonical invocation is `python -m hermes_dashboard`.

## 9. Verification plan

Each step is a gate; the extraction is not "done" until all pass.

1. **File integrity** — byte-for-byte comparison of moved files against originals, excluding the 2-line path-constant update.
2. **Import check** — `python -c "import hermes_dashboard.dashboard_server as m; assert callable(m.Handler)"` exits 0.
3. **Module invocation** — `python -m hermes_dashboard` starts a server bound to 9120 with the new HTML paths resolved against `src/hermes_dashboard/static/`.
4. **Health probe on alternate port** — to avoid touching the running PID 6268, temporarily run a second instance with `PORT=9121` (via env override or one-line patch), curl `http://127.0.0.1:9121/healthz` expecting `ok`, then kill it within 10 seconds.
5. **Smoke test** — `python -m unittest tests.test_smoke` passes (stdlib `unittest`, no third-party test framework required).
6. **Running service untouched** — `Get-NetTCPConnection -LocalPort 9120` still shows PID 6268 as the listener.

No step 4 is mandatory; if env-override plumbing is impractical, step 4 is skipped and only steps 1, 2, 3, 5, 6 are required.

## 10. Git strategy

- `git init -b main` in `D:/hermes-stack/repo/hermes-dashboard/`.
- Single initial commit: `chore: extract dashboard-server from hermes data/scripts`.
- No remote configured (user has not asked for one).

## 11. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| The 2-line path-constant change breaks the original-location copy if anyone re-runs `dashboard-server.py` from `data/scripts/` after the move | Low (file no longer exists there once moved) | The source file is moved, not duplicated. The `data/scripts/` path will simply no longer have the file. |
| A future change to the 9120 service forgets the new project location and edits the wrong copy | Low | The legacy copy is removed from `data/scripts/`; the only copy lives in the new repo. |
| Spec, code, and verification drift apart over time | Low | Spec is committed alongside the code; future changes update both. |
| Step 4 of verification collides with an existing 9121 listener | Negligible | Quick port scan before the test; abort if 9121 is taken. |

## 12. Open questions

None at spec time. The user's stated follow-up ("随后我会给出开发需求") will trigger future specs.

## 13. Approval

Awaiting user review of this spec file before invoking `writing-plans` to produce the implementation plan.