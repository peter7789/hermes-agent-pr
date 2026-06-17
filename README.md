# Hermes Dashboard

The Hermes stack profile management dashboard. Listens on `http://127.0.0.1:9120/` and provides:

- **Profile cards** (`/`) — 13-profile health snapshot (sessions, disk, PID, HTTP status, last-used age)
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
scripts/
  parse_config.py        # stdlib tomllib-based config debug tool
config.toml.example      # config template (committed) — copy to config.toml to use
config.toml              # LOCAL config (gitignored, contains secrets)
CLAUDE.md                # encoding behavior guidelines + project-specific notes for AI tooling
.github/workflows/       # CI (smoke test on Python 3.10/3.11/3.12)
.pre-commit-config.yaml  # local pre-commit hooks (ruff lint + format)
.editorconfig            # cross-IDE editor settings (LF, UTF-8, 4-space)
LICENSE                  # MIT
```

## Configuration

`config.toml.example` is the committed template. Copy it to `config.toml` (gitignored) and fill in real values:

```bash
cp config.toml.example config.toml
$EDITOR config.toml
```

`config.toml` holds runtime configuration (database connection, available databases, future profile / quota overrides). Read it from Python via stdlib `tomllib`:

```python
import tomllib
with open("config.toml", "rb") as f:
    cfg = tomllib.load(f)
host = cfg["database"]["host"]
db_list = cfg["database"]["available_databases"]
```

A ready-made debug tool lives at `scripts/parse_config.py` — it loads the file and prints the parsed structure. Run it from the project root:

```bash
python scripts/parse_config.py
```

Current sections:

- **`[database]`** — PostgreSQL connection (`host`, `port`, `user`, `password`, `default_db`) and a catalog of `available_databases`. As of 2026-06-17 only `mydb` (working DB, owner `myuser`) and `postgres` (system catalog) remain after the cleanup of scratch clones (`atheos`, `geo_platform`, `lobechat`, `mindgraph`, `neuroclaw_db` dropped).

Placeholders for `[server]`, `[profiles]`, `[quotas]` are included at the bottom of the file for when `dashboard_server.py` stops hardcoding those values.

Note: `dashboard_server.py` does **not** read `config.toml` yet — wiring it in is a follow-up task. Until then the hardcoded values in `dashboard_server.py` are the source of truth.

## Development

Quick reference for working on this codebase:

```bash
cd "D:/hermes-stack/repo/hermes-dashboard"

# Run the 9120 server (foreground)
PYTHONPATH=src python -m hermes_dashboard

# Run the smoke test (stdlib unittest, no pytest required)
PYTHONPATH=src python -m unittest tests.test_smoke -v

# Inspect the runtime config (debug tool)
python scripts/parse_config.py

# Validate config.toml parses cleanly without writing any code
python scripts/parse_config.py && echo "config OK"
```

The `scripts/` directory is intentionally stdlib-only — keep new scripts dependency-free to match the project ethos.

`CLAUDE.md` at the project root has detailed behavior guidelines + project-specific notes (PID / port / constraint reminders, debugging entry points, related memory index) for AI-assisted development sessions.

### Dev tools (optional)

Install dev-time tooling (linting, type-checking):

```bash
pip install -e ".[dev]"    # adds ruff + mypy
```

Linting (excludes the verbatim-extracted `dashboard_server.py` per the pure-copy contract):

```bash
ruff check src/ tests/ scripts/
ruff format --check src/ tests/ scripts/
```

Type-checking:

```bash
mypy src/hermes_dashboard/ scripts/
```

Pre-commit hooks (runs ruff + standard hygiene on every commit):

```bash
pip install pre-commit
pre-commit install
```

CI runs the smoke test on a Python 3.10/3.11/3.12 matrix via `.github/workflows/test.yml`. Linting and type-checking are intentionally **not** in CI — they're local-only, fast, and not gating the smoke test.

## Development

Quick reference for working on this codebase:

```bash
cd "D:/hermes-stack/repo/hermes-dashboard"

# Run the 9120 server (foreground)
PYTHONPATH=src python -m hermes_dashboard

# Run the smoke test (stdlib unittest, no pytest required)
PYTHONPATH=src python -m unittest tests.test_smoke -v

# Inspect the runtime config (debug tool)
python scripts/parse_config.py

# Validate config.toml parses cleanly without writing any code
python scripts/parse_config.py && echo "config OK"
```

The `scripts/` directory is intentionally stdlib-only — keep new scripts dependency-free to match the project ethos.

`CLAUDE.md` at the project root has detailed behavior guidelines + project-specific notes (PID / port / constraint reminders, debugging entry points, related memory index) for AI-assisted development sessions.

## Origins

Extracted 2026-06-17 from `D:/hermes-stack/data/scripts/dashboard-server.py`. See [`docs/superpowers/specs/2026-06-17-extract-dashboard-design.md`](docs/superpowers/specs/2026-06-17-extract-dashboard-design.md) for the extraction spec and [`docs/superpowers/plans/2026-06-17-extract-dashboard.md`](docs/superpowers/plans/2026-06-17-extract-dashboard.md) for the implementation plan.

## License

MIT — see [`LICENSE`](LICENSE).

## Related

- Upstream gateway: `http://127.0.0.1:9119/`
- Profile data source: `D:/hermes-stack/data/profiles/<name>/`
- PostgreSQL server: `D:/hermes-stack/pgsql/` (see `config.toml` for credentials)
