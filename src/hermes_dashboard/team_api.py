"""Team/template/task JSON API for the 9120 dashboard.

This module backs the 5 team-facing GET endpoints added in phase1-04.
It stays stdlib-only (urllib, sqlite3, json, pathlib) so dashboard_server.py
can keep its zero-new-deps posture. The PG schema (migrations/001_init.sql)
is the long-term source of truth for tasks; until that wire-up ships,
this module reads the existing SQLite kanban DB at

    D:/hermes-stack/data/kanban/boards/<current>/kanban.db

resolved via the ``D:/hermes-stack/data/kanban/current`` symlink-file
written by ``hermes kanban boards switch <slug>``. This mirrors what the
dispatcher does, so the dashboard always agrees with the live task state.

Five entry points:

* :func:`list_teams_summary`       →  ``GET /teams.json``
* :func:`team_detail`              →  ``GET /teams/{slug}.json``
* :func:`team_tasks_grouped`       →  ``GET /teams/{slug}/tasks.json``
* :func:`team_kanban_view`         →  ``GET /teams/{slug}/tasks/kanban.json``
* :func:`list_templates_summary`   →  ``GET /templates.json``

All endpoints return a JSON-serialisable dict; the HTTP wrapper in
dashboard_server.py does the actual ``self._send``/404 plumbing.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hermes_dashboard.teams import (
    TeamTemplate,
)
from hermes_dashboard.teams import (
    list_teams as _list_teams,
)
from hermes_dashboard.teams import (
    list_templates as _list_templates,
)
from hermes_dashboard.teams import (
    load_team as _load_team,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

KANBAN_ROOT = Path("D:/hermes-stack/data/kanban")
KANBAN_BOARDS_DIR = KANBAN_ROOT / "boards"
KANBAN_CURRENT_FILE = KANBAN_ROOT / "current"
DEFAULT_BOARD = "data-analytics"

# 9-task-status taxonomy (mirrors ``kanban_db.VALID_STATUSES`` and the
# phase1-11 DDL CHECK constraint). Keep this list ordered: it determines
# the column order in the 9-column mini-bar on the TeamCard.
ALL_STATUSES: tuple[str, ...] = (
    "triage",
    "todo",
    "scheduled",
    "ready",
    "running",
    "blocked",
    "review",
    "done",
    "archived",
)


# ---------------------------------------------------------------------------
# Kanban DB resolution
# ---------------------------------------------------------------------------


def _resolve_kanban_db_path() -> Path | None:
    """Resolve the current board's kanban.db path.

    Reads the one-line ``D:/hermes-stack/data/kanban/current`` file the
    dispatcher writes via ``hermes kanban boards switch <slug>``. If the
    file is missing, falls back to the legacy single-board layout
    (``D:/hermes-stack/data/kanban/kanban.db``) and finally to a
    best-effort default. Returns ``None`` if no DB can be located.
    """
    slug: str | None = None
    if KANBAN_CURRENT_FILE.is_file():
        try:
            slug = KANBAN_CURRENT_FILE.read_text(encoding="utf-8").strip() or None
        except OSError:
            slug = None
    if slug:
        candidate = KANBAN_BOARDS_DIR / slug / "kanban.db"
        if candidate.is_file():
            return candidate
    # Legacy single-DB layout (pre-boards feature).
    legacy = KANBAN_ROOT / "kanban.db"
    if legacy.is_file():
        return legacy
    # Last-ditch: try the default board even if the current file is wrong.
    fallback = KANBAN_BOARDS_DIR / DEFAULT_BOARD / "kanban.db"
    if fallback.is_file():
        return fallback
    return None


def _open_kanban_ro() -> sqlite3.Connection | None:
    """Open the kanban DB in read-only mode. ``None`` if unavailable."""
    path = _resolve_kanban_db_path()
    if path is None:
        return None
    # ``mode=ro`` + ``uri=True`` makes sqlite3 fail fast if the DB is
    # missing or unwritable, instead of silently creating an empty file.
    try:
        uri = f"file:{path.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5)
    except sqlite3.OperationalError:
        return None
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Task aggregation
# ---------------------------------------------------------------------------


def _task_counts_for_tenant(conn: sqlite3.Connection, tenant: str) -> dict[str, int]:
    """Return ``{status: count}`` for tasks where ``tenant = ?``.

    Excludes ``archived`` by default (mirrors ``kanban_db.list_tasks``
    default). All 9 statuses are always present in the result, with 0
    for missing buckets — the frontend counts mini-bar expects every
    column to be defined.
    """
    counts: dict[str, int] = {s: 0 for s in ALL_STATUSES}
    try:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS n "
            "FROM tasks "
            "WHERE tenant = ? AND status != 'archived' "
            "GROUP BY status",
            (tenant,),
        ).fetchall()
    except sqlite3.OperationalError:
        return counts
    for r in rows:
        status = r["status"]
        if status in counts:
            counts[status] = int(r["n"])
    return counts


def _task_total_for_tenant(conn: sqlite3.Connection, tenant: str) -> int:
    """Total task count for a tenant, *including* archived."""
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM tasks WHERE tenant = ?", (tenant,)
        ).fetchone()
    except sqlite3.OperationalError:
        return 0
    return int(row["n"]) if row else 0


def _last_active_age_hours(conn: sqlite3.Connection, tenant: str) -> int | None:
    """Hours since the most recent activity in this tenant's tasks.

    ``activity`` = max(started_at, completed_at, created_at) — a task
    that was created but never started counts as activity because the
    team still produced it. ``None`` if the tenant has no tasks.
    """
    try:
        row = conn.execute(
            "SELECT MAX(MAX(COALESCE(started_at, 0), "
            "              COALESCE(completed_at, 0), "
            "              COALESCE(created_at, 0))) AS last "
            "FROM tasks WHERE tenant = ?",
            (tenant,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if not row or not row["last"]:
        return None
    last = int(row["last"])
    # Kanban stores epoch seconds. If the value is implausibly small
    # (pre-2001 in seconds ⇒ pre-1970 in ms) we treat it as unknown.
    if last < 1_000_000_000:
        return None
    now = int(datetime.now(timezone.utc).timestamp())
    return max(0, int((now - last) / 3600))


def _list_tasks_for_tenant(
    conn: sqlite3.Connection, tenant: str
) -> list[dict[str, Any]]:
    """Return a compact task view for a tenant, ordered by recency.

    Same column shape across all five endpoints — the kanban view
    is just this list with a precomputed counts dict. The columns
    mirror the placeholders in team-kanban.html so the frontend
    doesn't need a second render path.
    """
    try:
        rows = conn.execute(
            "SELECT id, title, status, priority, assignee, "
            "       workflow_template_id, started_at, "
            "       last_failure_error "
            "FROM tasks "
            "WHERE tenant = ? "
            "ORDER BY COALESCE(started_at, created_at) DESC, id ASC",
            (tenant,),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "title": r["title"] or "",
                "status": r["status"],
                "priority": int(r["priority"] or 0),
                "assignee": r["assignee"] or "",
                "workflow_template_id": r["workflow_template_id"] or "",
                "started_at": int(r["started_at"]) if r["started_at"] else None,
                "last_failure_error": r["last_failure_error"] or "",
            }
        )
    return out


# ---------------------------------------------------------------------------
# Public API — 5 endpoints
# ---------------------------------------------------------------------------


def list_teams_summary() -> dict[str, Any]:
    """``GET /teams.json`` body.

    Returns::

        {
          "timestamp": "...",
          "count": N,
          "teams": [
            {
              "slug": "demo", "name": "...", "status": "active",
              "members": [...],  # from teams.py
              "task_count": 12,  # from kanban_db
              "last_active_age_hours": 3
            },
            ...
          ]
        }

    A missing kanban DB degrades gracefully — teams still appear, just
    with ``task_count = 0`` and ``last_active_age_hours = null``.
    """
    teams = _list_teams()
    conn = _open_kanban_ro()
    rows: list[dict[str, Any]] = []
    for t in teams:
        if conn is not None:
            task_count = _task_total_for_tenant(conn, t.slug)
            last_active = _last_active_age_hours(conn, t.slug)
        else:
            task_count = 0
            last_active = None
        rows.append(
            {
                "slug": t.slug,
                "name": t.name,
                "status": t.status,
                "description": t.description,
                "members": [m.to_dict() for m in t.members],
                "task_count": task_count,
                "last_active_age_hours": last_active,
            }
        )
    if conn is not None:
        conn.close()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "count": len(rows),
        "teams": rows,
    }


def team_detail(slug: str) -> dict[str, Any] | None:
    """``GET /teams/{slug}.json`` body, or ``None`` if slug not found."""
    team = _load_team(slug)
    if team is None:
        return None
    conn = _open_kanban_ro()
    if conn is not None:
        try:
            counts = _task_counts_for_tenant(conn, team.slug)
            task_count = _task_total_for_tenant(conn, team.slug)
            last_active = _last_active_age_hours(conn, team.slug)
        finally:
            conn.close()
    else:
        counts = {s: 0 for s in ALL_STATUSES}
        task_count = 0
        last_active = None
    return {
        "slug": team.slug,
        "name": team.name,
        "status": team.status,
        "description": team.description,
        "created_at": team.created_at,
        "created_by": team.created_by,
        "members": [m.to_dict() for m in team.members],
        "workflow": {
            "start": team.workflow.get("start", ""),
            "steps": [s.to_dict() for s in team.workflow.get("steps", [])],
        },
        "assets": list(team.assets),
        "tools": list(team.tools),
        "stats": dict(team.stats),
        "template_id": team.template_id,
        "template_version": team.template_version,
        "task_count": task_count,
        "task_counts": counts,
        "last_active_age_hours": last_active,
    }


def team_tasks_grouped(slug: str) -> dict[str, Any] | None:
    """``GET /teams/{slug}/tasks.json`` — 9-bucket grouping.

    Returns ``None`` if the team doesn't exist (so the HTTP layer can
    emit 404). Output shape::

        {
          "slug": "demo",
          "counts": {"triage":0, "todo":1, ..., "archived":0},
          "groups": {
            "triage":   [task, ...],
            "todo":     [...],
            ...
            "archived": [...]
          }
        }
    """
    if _load_team(slug) is None:
        return None
    conn = _open_kanban_ro()
    if conn is None:
        groups = {s: [] for s in ALL_STATUSES}
        counts = {s: 0 for s in ALL_STATUSES}
    else:
        try:
            tasks = _list_tasks_for_tenant(conn, slug)
        finally:
            conn.close()
        groups = {s: [] for s in ALL_STATUSES}
        for t in tasks:
            status = t.get("status")
            if status in groups:
                groups[status].append(t)
        counts = {s: len(groups[s]) for s in ALL_STATUSES}
    return {
        "slug": slug,
        "counts": counts,
        "groups": groups,
    }


def team_kanban_view(slug: str) -> dict[str, Any] | None:
    """``GET /teams/{slug}/tasks/kanban.json`` — flat task list + counts.

    Same data as :func:`team_tasks_grouped` but in the flat shape the
    team-kanban.html frontend expects: ``{tasks: [...], counts: {...}}``.
    Returns ``None`` if the team doesn't exist.
    """
    if _load_team(slug) is None:
        return None
    conn = _open_kanban_ro()
    if conn is None:
        tasks: list[dict[str, Any]] = []
        counts = {s: 0 for s in ALL_STATUSES}
    else:
        try:
            tasks = _list_tasks_for_tenant(conn, slug)
        finally:
            conn.close()
        counts = {s: 0 for s in ALL_STATUSES}
        for t in tasks:
            status = t.get("status")
            if status in counts:
                counts[status] += 1
    return {
        "slug": slug,
        "tasks": tasks,
        "counts": counts,
    }


def list_templates_summary() -> dict[str, Any]:
    """``GET /templates.json`` body — wraps :func:`list_templates`."""
    tpls: list[TeamTemplate] = _list_templates()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "count": len(tpls),
        "templates": [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "category": t.category,
                "icon": t.icon,
                "clone_count": t.clone_count,
                "rating": t.rating,
                "builtin": t.builtin,
                "author": t.author,
                "tags": list(t.tags),
                "member_count": len(t.member_template or []),
            }
            for t in tpls
        ],
    }


# ---------------------------------------------------------------------------
# Self-test (run with ``python -m hermes_dashboard.team_api``)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Tiny smoke check that prints the 5 endpoints' shapes against the
    # live data on this machine. Useful for ``python -m`` debugging.
    print(json.dumps(list_teams_summary(), ensure_ascii=False, indent=2)[:500])
    print("---")
    print(json.dumps(list_templates_summary(), ensure_ascii=False, indent=2)[:500])
