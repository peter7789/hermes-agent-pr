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
config.toml              # runtime config (DB connection, profiles, etc.) — see below
```

## Configuration

`config.toml` at the project root holds runtime configuration (database connection, available databases, future profile / quota overrides). Read it from Python via stdlib `tomllib`:

```python
import tomllib
with open("config.toml", "rb") as f:
    cfg = tomllib.load(f)
host = cfg["database"]["host"]
db_list = cfg["database"]["available_databases"]
```

Current sections:

- **`[database]`** — PostgreSQL connection (`host`, `port`, `user`, `password`, `default_db`) and a catalog of `available_databases` captured via `psql \l`. As of 2026-06-17 the local server has 9 databases; `mydb` is owned by `myuser` rather than `root` (limited root privileges there).

Placeholders for `[server]`, `[profiles]`, `[quotas]` are included at the bottom of the file for when `dashboard_server.py` stops hardcoding those values.

## Origins

Extracted 2026-06-17 from `D:/hermes-stack/data/scripts/dashboard-server.py`. See [`docs/superpowers/specs/2026-06-17-extract-dashboard-design.md`](docs/superpowers/specs/2026-06-17-extract-dashboard-design.md) for the extraction spec and [`docs/superpowers/plans/2026-06-17-extract-dashboard.md`](docs/superpowers/plans/2026-06-17-extract-dashboard.md) for the implementation plan.

## Related

- Upstream gateway: `http://127.0.0.1:9119/`
- Profile data source: `D:/hermes-stack/data/profiles/<name>/`
- PostgreSQL server: `D:/hermes-stack/pgsql/` (see `config.toml` for credentials)
