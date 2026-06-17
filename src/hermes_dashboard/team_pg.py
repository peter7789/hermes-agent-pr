"""PostgreSQL adapter for the team/template read path.

Phase 1-13 introduces a PG primary source of truth for the 5 team-facing
GET endpoints served on port 9120. The DDL in ``migrations/001_init.sql``
materialised 12 tables; the 3 that drive ``/teams.json`` and
``/templates.json`` are ``teams``, ``team_members``, and ``team_templates``.
Workflow data (start + steps) is split across ``workflows`` and
``workflow_steps`` and re-joined at read time.

This module is the ONLY place that talks to psycopg from inside the
team_api read path. ``team_api.py`` calls into the small public surface
(:func:`try_list_teams`, :func:`try_team_detail`,
:func:`try_list_templates`) and falls back to the YAML loader on any
PG error or empty result. The contract is:

  * Every public function returns ``None`` on any failure (connection,
    auth, missing tables, query exception, etc.). Callers MUST treat
    ``None`` as "PG unavailable" and use the YAML fallback.
  * On success, returns a dict in the same shape ``team_api`` already
    consumes — see docstrings below for the exact shape per endpoint.

The PG connection is opt-in: it tries ``config.toml``'s ``[database]``
section. If the file is missing, the section is absent, or the
connection itself fails, every function returns ``None`` and the YAML
path takes over. Tests can pin the database via the ``HERMES_PG_DBNAME``
env var (set to ``htms_test`` in CI) without editing config.toml.
"""

from __future__ import annotations

import json
import logging
import os
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ``psycopg[binary]`` is in pyproject deps. Imported lazily so a missing
# driver (e.g. in a future slim install) does not break the YAML path.
try:
    import psycopg
    from psycopg import sql
except ImportError:  # pragma: no cover - exercised only if binary not installed
    psycopg = None
    sql = None  # type: ignore[assignment]

log = logging.getLogger("hermes_dashboard.team_pg")

# -----------------------------------------------------------------------------
# Config
# -----------------------------------------------------------------------------

CONFIG_PATH = Path("D:/hermes-stack/repo/hermes-dashboard/config.toml")
# Env-var override for the database name. Production points at
# ``default_db`` from config.toml; tests set this to ``htms_test`` so
# they can drop+recreate freely. An empty string explicitly disables PG
# (used by the YAML-only test suite).
PG_DBNAME_ENV = "HERMES_PG_DBNAME"


def _load_db_config() -> dict[str, Any] | None:
    """Read the ``[database]`` section of ``config.toml``.

    Returns ``None`` when the file is missing or the section is absent.
    Never raises — bad TOML or a typo in the path is treated the same
    as "PG not configured" so the YAML fallback always wins.
    """
    try:
        with CONFIG_PATH.open("rb") as f:
            cfg = tomllib.load(f)
    except (FileNotFoundError, OSError, tomllib.TOMLDecodeError) as e:
        log.debug("team_pg: config not loaded (%s)", e)
        return None
    db = cfg.get("database")
    if not isinstance(db, dict):
        return None
    # Env-var override for the dbname. Used by the test suite to:
    #   * point at ``htms_test`` (real PG integration) — set to the name
    #   * opt out of PG entirely (YAML-only tests) — set to empty string.
    # An unset env var means "use config.toml's default_db" (production).
    env_db = os.environ.get(PG_DBNAME_ENV)
    if env_db == "":
        # Explicit opt-out — return a sentinel that the connection
        # helper recognises as "skip PG". We can't just return None
        # here because None is the natural "config missing" sentinel.
        return {"_disabled": True}
    if env_db:
        db["default_db"] = env_db
    return db


# -----------------------------------------------------------------------------
# Connection
# -----------------------------------------------------------------------------


def try_get_pg_connection() -> Any | None:
    """Return a live psycopg connection or ``None``.

    Reads config.toml [database]; opens the connection with a 2-second
    connect timeout so a PG outage doesn't block the dashboard's HTTP
    thread. Any error (missing config, auth fail, network down, missing
    driver, explicit opt-out via env) is logged at WARNING and surfaced
    as ``None``.

    Callers should not assume the schema exists — DDL may not have been
    applied yet. Wrap queries in ``try/except psycopg.Error``.
    """
    if psycopg is None:
        return None
    db = _load_db_config()
    if db is None:
        return None
    if db.get("_disabled"):
        # Caller asked for YAML-only mode (HERMES_PG_DBNAME="").
        return None
    try:
        conn = psycopg.connect(
            host=db.get("host", "127.0.0.1"),
            port=int(db.get("port", 5432)),
            user=db.get("user", "root"),
            password=db.get("password", ""),
            dbname=db.get("default_db", "postgres"),
            connect_timeout=2,
        )
        return conn
    except Exception as e:  # noqa: BLE001 - any failure = PG unavailable
        log.warning("team_pg: connect failed: %s", e)
        return None


# -----------------------------------------------------------------------------
# Row → dict shapers
# -----------------------------------------------------------------------------


def _iso(ts: Any) -> str | None:
    """Normalise a PG timestamptz to an ISO-8601 string.

    Returns ``None`` for ``NULL`` or any unparseable value. The dashboard
    frontend expects ISO strings (the YAML loader writes them) so callers
    don't need to special-case the type.
    """
    if ts is None:
        return None
    if isinstance(ts, datetime):
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts.isoformat()
    if isinstance(ts, str):
        return ts
    return str(ts)


def _team_row_to_dict(row: Any) -> dict[str, Any]:
    """Map a ``SELECT t.*`` row to a dict (no members/workflow yet)."""
    return {
        "id": row[0],
        "slug": row[1],
        "name": row[2],
        "description": row[3],
        "status": row[4] or "active",
        "created_at": _iso(row[5]),
        "created_by": row[6] or "",
        "template_id": row[7] or "",
    }


def _member_row_to_dict(row: Any) -> dict[str, Any]:
    """Map a ``SELECT * FROM team_members`` row to a TeamMember dict.

    The SELECT order is ``id, team_id, profile, role, "order", is_lead``
    (6 columns). We emit ``profile`` to match the YAML shape.
    """
    return {
        "profile": row[2],
        "role": row[3] or "",
        "order": int(row[4] or 0),
        "is_lead": bool(row[5]),
    }


def _template_row_to_dict(row: Any) -> dict[str, Any]:
    """Map a ``SELECT * FROM team_templates`` row to a TeamTemplate dict.

    We synthesise a minimal template shape that the existing
    ``list_templates_summary`` endpoint already projects — no need to
    rebuild the full dataclass since the dashboard doesn't read
    workflow_template from the wire.
    """
    return {
        "id": row[0],
        "name": row[1],
        "description": row[2] or "",
        "category": row[3] or "",
        "clone_count": int(row[4] or 0),
        "builtin": bool(row[5]),
        # Fields the JSON summary uses, with sane defaults so a sparse
        # row in PG still serialises cleanly.
        "rating": 0.0,
        "author": "",
        "tags": [],
        "icon": "",
        "member_template": [],
        "workflow_template": {"start": "", "steps": []},
    }


# -----------------------------------------------------------------------------
# Public reads
# -----------------------------------------------------------------------------

# SQL: SELECT id, slug, name, description, status, created_at, created_by,
#                   template_id FROM teams WHERE status != 'archived'
#                   ORDER BY slug
_LIST_TEAMS_SQL = """
    SELECT id, slug, name, description, status, created_at, created_by,
           template_id
    FROM teams
    WHERE status != 'archived'
    ORDER BY slug
"""

# Same column list, filtered by slug.
_TEAM_BY_SLUG_SQL = """
    SELECT id, slug, name, description, status, created_at, created_by,
           template_id
    FROM teams
    WHERE slug = %s
"""

_MEMBERS_BY_TEAM_SQL = """
    SELECT id, team_id, profile, role, "order", is_lead
    FROM team_members
    WHERE team_id = %s
    ORDER BY "order", profile
"""

# SQL: SELECT * FROM team_templates ORDER BY id
_LIST_TEMPLATES_SQL = """
    SELECT id, name, description, category, clone_count, builtin
    FROM team_templates
    ORDER BY id
"""

# Workflow join — one row per (workflows, workflow_steps) with JSONB
# inputs_from / outputs_to decoded. A team with no workflow gets no rows;
# a team with a workflow but no steps gets one row with empty steps list.
_WORKFLOW_FOR_TEAM_SQL = """
    SELECT w."start", w.schema_version,
           s.key, s.profile, s.inputs_from, s.outputs_to, s.timeout_seconds,
           s.on_failure
    FROM workflows w
    LEFT JOIN workflow_steps s ON s.workflow_id = w.id
    WHERE w.team_id = %s
    ORDER BY s.key
"""


def try_list_teams() -> list[dict[str, Any]] | None:
    """Return ``[{slug, name, status, members, ...}, ...]`` from PG, or ``None``.

    Mirrors the dict shape produced by :func:`hermes_dashboard.teams.list_teams`
    + :func:`list_teams_summary` so the caller can drop the PG result in
    transparently. Specifically each row has the keys::

        id, slug, name, description, status, created_at, created_by,
        template_id, members (list of dicts), workflow (dict), assets (list),
        tools (list), stats (dict), template_id, template_version,
        home_sort

    ``home_sort`` defaults to 0 in the SQL loader (no column in PG).
    ``assets``/``tools`` default to empty (not yet in PG).
    ``stats`` is a zero'd-out default — the YAML loader writes real values.

    Returns ``None`` on any PG error or empty connection.
    """
    conn = try_get_pg_connection()
    if conn is None:
        return None
    try:
        with conn, conn.cursor() as cur:
            cur.execute(_LIST_TEAMS_SQL)
            team_rows = cur.fetchall()
            if not team_rows:
                return []  # not an error — empty DB still means PG is up
            team_ids = [r[0] for r in team_rows]
            # Bulk fetch members (one round-trip, not N+1).
            cur.execute(
                "SELECT id, team_id, profile, role, \"order\", is_lead "
                "FROM team_members WHERE team_id = ANY(%s) "
                "ORDER BY team_id, \"order\", profile",
                (team_ids,),
            )
            members_by_team: dict[str, list[dict[str, Any]]] = {}
            for m in cur.fetchall():
                members_by_team.setdefault(m[1], []).append(_member_row_to_dict(m))
            # Bulk-fetch workflows + steps in a single round-trip. Teams
            # with no workflow get an empty entry; teams with a workflow
            # but no steps get start only.
            cur.execute(
                "SELECT w.team_id, w.\"start\", w.schema_version, "
                "       s.key, s.profile, s.inputs_from, s.outputs_to, "
                "       s.timeout_seconds, s.on_failure "
                "FROM workflows w "
                "LEFT JOIN workflow_steps s ON s.workflow_id = w.id "
                "WHERE w.team_id = ANY(%s) "
                "ORDER BY w.team_id, s.key",
                (team_ids,),
            )
            workflow_by_team: dict[str, dict[str, Any]] = {}
            for w in cur.fetchall():
                tid = w[0]
                wf = workflow_by_team.setdefault(
                    tid, {"start": "", "steps": []}
                )
                if w[1]:  # start
                    wf["start"] = w[1]
                key = w[3]
                if key is None:
                    continue
                wf["steps"].append(
                    {
                        "key": key,
                        "profile": w[4] or "",
                        "inputs_from": _decode_jsonb(w[5]),
                        "outputs_to": _decode_jsonb(w[6]),
                        "timeout_seconds": (
                            int(w[7]) if w[7] is not None else None
                        ),
                        "on_failure": w[8] or "block",
                    }
                )
        out: list[dict[str, Any]] = []
        for r in team_rows:
            d = _team_row_to_dict(r)
            tid = d["id"]
            wf = workflow_by_team.get(tid, {"start": "", "steps": []})
            out.append(
                {
                    "id": d["id"],
                    "slug": d["slug"],
                    "name": d["name"],
                    "description": d["description"] or "",
                    "status": d["status"],
                    "created_at": d["created_at"] or "",
                    "created_by": d["created_by"] or "",
                    "members": members_by_team.get(tid, []),
                    "template_id": d["template_id"] or "",
                    "template_version": "1.0",
                    "workflow": wf,
                    "assets": [],
                    "tools": [],
                    "stats": {
                        "task_count": 0,
                        "completed_count": 0,
                        "blocked_count": 0,
                        "sessions_total": 0,
                        "last_active": None,
                    },
                    "home_sort": 0,
                }
            )
        return out
    except Exception as e:  # noqa: BLE001 - any failure = PG unavailable
        log.warning("team_pg: try_list_teams failed: %s", e)
        return None


def try_team_detail(slug: str) -> dict[str, Any] | None:
    """Return the team-detail dict for ``slug`` from PG, or ``None``.

    Mirrors the YAML-loader output that ``team_api.team_detail`` builds.
    Specifically::

        {
          "id, slug, name, description, status, created_at, created_by,
           members: [TeamMember dicts ordered by ``order``],
           workflow: {"start": str, "steps": [WorkflowStep dicts]},
           assets: [], tools: [],
           stats: {...},
           template_id, template_version, home_sort,
        }

    Returns ``None`` on any PG error or if the slug isn't present.
    """
    conn = try_get_pg_connection()
    if conn is None:
        return None
    try:
        with conn, conn.cursor() as cur:
            cur.execute(_TEAM_BY_SLUG_SQL, (slug,))
            row = cur.fetchone()
            if row is None:
                return None
            team = _team_row_to_dict(row)
            tid = team["id"]
            cur.execute(_MEMBERS_BY_TEAM_SQL, (tid,))
            members = [_member_row_to_dict(m) for m in cur.fetchall()]
            cur.execute(_WORKFLOW_FOR_TEAM_SQL, (tid,))
            start = ""
            steps: list[dict[str, Any]] = []
            for w in cur.fetchall():
                # w = (start, schema_version, key, profile, inputs_from,
                #      outputs_to, timeout_seconds, on_failure)
                start = w[0] or start
                key = w[2]
                if key is None:
                    continue  # workflow with no steps yet
                steps.append(
                    {
                        "key": key,
                        "profile": w[3] or "",
                        "inputs_from": _decode_jsonb(w[4]),
                        "outputs_to": _decode_jsonb(w[5]),
                        "timeout_seconds": int(w[6]) if w[6] is not None else None,
                        "on_failure": w[7] or "block",
                    }
                )
        return {
            "id": team["id"],
            "slug": team["slug"],
            "name": team["name"],
            "description": team["description"] or "",
            "status": team["status"],
            "created_at": team["created_at"] or "",
            "created_by": team["created_by"] or "",
            "members": members,
            "workflow": {"start": start, "steps": steps},
            "assets": [],
            "tools": [],
            "stats": {
                "task_count": 0,
                "completed_count": 0,
                "blocked_count": 0,
                "sessions_total": 0,
                "last_active": None,
            },
            "template_id": team["template_id"] or "",
            "template_version": "1.0",
            "home_sort": 0,
        }
    except Exception as e:  # noqa: BLE001 - any failure = PG unavailable
        log.warning("team_pg: try_team_detail(%r) failed: %s", slug, e)
        return None


def try_list_templates() -> list[dict[str, Any]] | None:
    """Return ``[TeamTemplate dicts]`` from PG, or ``None``.

    Mirrors the YAML-loader output that ``teams.list_templates`` produces,
    augmented with the fields the ``/templates.json`` summary endpoint
    reads (``rating``, ``author``, ``tags``, ``icon``,
    ``member_count``) — these get default-zero values here since they
    aren't in the current DDL.
    """
    conn = try_get_pg_connection()
    if conn is None:
        return None
    try:
        with conn, conn.cursor() as cur:
            cur.execute(_LIST_TEMPLATES_SQL)
            rows = cur.fetchall()
        return [_template_row_to_dict(r) for r in rows]
    except Exception as e:  # noqa: BLE001 - any failure = PG unavailable
        log.warning("team_pg: try_list_templates failed: %s", e)
        return None


def _decode_jsonb(value: Any) -> list[str]:
    """Decode a JSONB column to ``list[str]``.

    psycopg returns JSONB as ``str`` (raw JSON) when no type adapter is
    registered. We parse it; on failure (None, malformed, wrong shape)
    we return an empty list. Workflow steps that are mid-construction
    may have ``null`` here.
    """
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x) for x in value]
    if isinstance(value, (str, bytes, bytearray)):
        try:
            data = json.loads(value)
        except (ValueError, TypeError):
            return []
        if isinstance(data, list):
            return [str(x) for x in data]
        return []
    return []


__all__ = [
    "PG_DBNAME_ENV",
    "try_get_pg_connection",
    "try_list_teams",
    "try_team_detail",
    "try_list_templates",
]
