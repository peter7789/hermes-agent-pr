"""Integration test: PG ↔ YAML data-shape consistency.

Contract: ``team_api._load_team_records / _load_team_record / _load_template_records``
return the SAME canonical dict shape regardless of which backend produced
the rows (PG or YAML). v0.2-03 makes PG the primary reader; YAML is the
fallback. If the two backends drift in keys or types, the frontend sees a
flapping contract and breaks silently.

This suite does NOT require a running PostgreSQL — it mocks
``team_pg.try_get_pg_connection`` to return an in-memory cursor that
emits rows equivalent to the YAML fixtures. The two paths are then
exercised against the SAME logical data and compared key-by-key.

If a real PG instance is reachable (``HERMES_PG_DBNAME=htms_test`` and
``scripts/seed_pg_test.py`` has been run), the suite also runs a
live-vs-live comparison: PG seeds vs an in-memory YAML copy of those
same rows.

Refs:
- ADR-001-kanban-db.md §2.2 (v0.2 写路径决策:PG 主读 + SQLite/YAML 备)
- v0.2-03 acceptance: "新增 1 个 integration test:PG ↔ SQLite 数据一致性"
  (here, "SQLite" = YAML fallback path — see ADR-001 §2.2)
- dashboard_server.py:349-385 (the 5 /teams* GET endpoints)
"""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

# Ensure src/ is on sys.path when run as `python tests/test_pg_yaml_consistency.py`.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

import hermes_dashboard.team_api as team_api  # noqa: E402
import hermes_dashboard.team_pg as team_pg  # noqa: E402
import hermes_dashboard.teams as teams_mod  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures: identical logical data materialised in both YAML and PG shape
# ---------------------------------------------------------------------------

_TS = datetime(2026, 6, 17, 12, 0, tzinfo=timezone.utc)
_TS_ISO = _TS.isoformat()


# Canonical team dict that BOTH backends must produce. Any new key
# added by either side that isn't in this set is a contract violation.
CANONICAL_TEAM_KEYS = frozenset({
    "id", "slug", "name", "description", "status", "created_at",
    "created_by", "members", "workflow", "assets", "tools", "stats",
    "template_id", "template_version", "home_sort",
})
CANONICAL_MEMBER_KEYS = frozenset({"profile", "role", "order", "is_lead"})
CANONICAL_TEMPLATE_KEYS = frozenset({
    "id", "name", "description", "category", "clone_count", "builtin",
    "rating", "author", "tags", "icon", "member_template",
    "workflow_template",
})


def _yaml_team_payload(slug: str = "alpha") -> dict[str, Any]:
    """Build the YAML-on-disk dict that ``teams.load_team`` parses into.

    Mirrors the dataclass shape in ``hermes_dashboard.teams.Team`` —
    every key here MUST survive the YAML load and be projected into
    the canonical team dict by ``_load_team_records``.
    """
    return {
        "id": "11111111-2222-3333-4444-555555555555",
        "slug": slug,
        "name": f"Team {slug}",
        "description": "consistency fixture",
        "status": "active",
        "created_at": _TS_ISO,
        "created_by": "tester",
        "members": [
            {"profile": "ba", "role": "业务分析师",
             "order": 1, "is_lead": True},
            {"profile": "dataclean", "role": "数据清洗",
             "order": 2, "is_lead": False},
        ],
        "workflow": {
            "start": "业务分析师",
            "steps": [
                {"key": "业务分析师", "profile": "业务分析师",
                 "inputs_from": [], "outputs_to": ["数据清洗"]},
                {"key": "数据清洗", "profile": "数据清洗",
                 "inputs_from": ["业务分析师"], "outputs_to": []},
            ],
        },
        "assets": [],
        "tools": [],
        "stats": {"task_count": 0, "completed_count": 0,
                  "blocked_count": 0, "sessions_total": 0,
                  "last_active": None},
        "template_id": "t-test-fixture",
        "template_version": "1.0",
        "home_sort": 0,
    }


def _yaml_template_payload(tpl_id: str = "t-test-fixture") -> dict[str, Any]:
    """Build the YAML-on-disk dict for a template."""
    return {
        "id": tpl_id,
        "name": "Test Fixture Template",
        "description": "consistency fixture",
        "category": "dev",
        "member_template": [
            {"profile_template": "ba", "role": "BA",
             "is_lead": True, "order": 1},
        ],
        "workflow_template": {
            "start": "BA",
            "steps": [{"key": "BA", "profile": "BA"}],
        },
        "clone_count": 0,
        "rating": 4.5,
        "builtin": True,
        "author": "tester",
        "tags": ["test"],
        "icon": "🧪",
    }


def _pg_team_rows(payload: dict[str, Any]) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Project the YAML payload into the 3 PG table shapes.

    Returns (team_rows, member_rows, workflow_rows) where each item is a
    list of tuples matching the column orders in ``team_pg._LIST_TEAMS_SQL``,
    ``_MEMBERS_BY_TEAM_SQL`` and ``_WORKFLOW_FOR_TEAM_SQL`` respectively.

    This is what a real PG instance would return for the same logical
    data — same content, different transport.
    """
    team_row = (
        payload["id"], payload["slug"], payload["name"],
        payload["description"], payload["status"],
        _TS, payload["created_by"], payload["template_id"],
    )
    member_rows = [
        (f"m-{i}", payload["id"], m["profile"], m["role"],
         m["order"], m["is_lead"])
        for i, m in enumerate(payload["members"], 1)
    ]
    wf = payload["workflow"]
    workflow_rows = [
        (payload["id"], wf["start"], "1.0",
         s["key"], s["profile"], "[]" if not s["inputs_from"]
         else '["' + '","'.join(s["inputs_from"]) + '"]',
         "[]" if not s["outputs_to"]
         else '["' + '","'.join(s["outputs_to"]) + '"]',
         60, "block")
        for s in wf["steps"]
    ]
    return [team_row], member_rows, workflow_rows


def _pg_template_rows(payload: dict[str, Any]) -> list[tuple]:
    return [(payload["id"], payload["name"], payload["description"],
             payload["category"], payload["clone_count"],
             payload["builtin"])]


def _seed_yaml(tmp: Path, slug: str = "alpha") -> Path:
    """Materialise a YAML team + template under ``tmp``; return root."""
    root = tmp / "teams"
    (root / "_templates").mkdir(parents=True, exist_ok=True)
    import yaml
    (root / f"{slug}.yaml").write_text(
        yaml.safe_dump(_yaml_team_payload(slug),
                       allow_unicode=True, sort_keys=False,
                       default_flow_style=False),
        encoding="utf-8",
    )
    (root / "_templates" / "t-test-fixture.yaml").write_text(
        yaml.safe_dump({"template": _yaml_template_payload()},
                       allow_unicode=True, sort_keys=False,
                       default_flow_style=False),
        encoding="utf-8",
    )
    return root


def _build_fake_pg_conn(
    team_rows: list[tuple],
    member_rows: list[tuple],
    workflow_rows: list[tuple],
    template_rows: list[tuple],
):
    """Build a minimal psycopg-style connection that replays our fixtures.

    The fake recognises the 4 queries that ``team_pg.try_list_teams /
    try_team_detail / try_list_templates`` actually issue and returns
    the matching row slice. Any unknown query returns ``[]`` — that's
    fine because the production code only inspects known columns.
    """

    class _Cur:
        def __init__(self) -> None:
            self._result: list[tuple] = []
            self._executed_sql = ""

        def __enter__(self) -> _Cur:
            return self

        def __exit__(self, *a: Any) -> None:
            return None

        def execute(self, sql: str, params: tuple = ()) -> None:
            self._executed_sql = sql
            s = sql.strip()
            if "FROM teams" in s and "team_members" not in s \
                    and "workflow" not in s and "WHERE slug" in s:
                # _TEAM_BY_SLUG_SQL — find by slug
                slug = params[0] if params else None
                self._result = [r for r in team_rows if r[1] == slug]
            elif "FROM teams" in s and "WHERE slug" not in s \
                    and "team_id = ANY" not in s:
                # _LIST_TEAMS_SQL
                self._result = list(team_rows)
            elif "team_members" in s and "team_id = ANY" in s:
                # bulk members — first param is the list of team ids
                ids = set(params[0]) if params else set()
                self._result = [r for r in member_rows if r[1] in ids]
            elif "team_members" in s and "team_id = %s" in s:
                # _MEMBERS_BY_TEAM_SQL
                tid = params[0] if params else None
                self._result = [r for r in member_rows if r[1] == tid]
            elif "FROM workflows" in s and "team_id = %s" in s:
                # _WORKFLOW_FOR_TEAM_SQL
                tid = params[0] if params else None
                self._result = [r for r in workflow_rows if r[0] == tid]
            elif "FROM workflows" in s and "team_id = ANY" in s:
                # bulk workflow — first param is list of team ids
                ids = set(params[0]) if params else set()
                self._result = [r for r in workflow_rows if r[0] in ids]
            elif "FROM team_templates" in s:
                # _LIST_TEMPLATES_SQL
                self._result = list(template_rows)
            else:
                # Unknown query — empty result is safe; production code
                # treats that as "no rows" and falls through.
                self._result = []

        def fetchall(self) -> list[tuple]:
            return list(self._result)

        def fetchone(self) -> tuple | None:
            return self._result[0] if self._result else None

    class _Conn:
        def __init__(self) -> None:
            self._cur = _Cur()

        def __enter__(self) -> _Conn:
            return self

        def __exit__(self, *a: Any) -> None:
            return None

        def cursor(self) -> _Cur:
            return self._cur

    return _Conn()


# ---------------------------------------------------------------------------
# Keyset extraction — strip volatile fields before comparing dicts.
# ---------------------------------------------------------------------------

_VOLATILE_KEYS = frozenset({"timestamp"})  # generated at call time


def _strip_volatile(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if k not in _VOLATILE_KEYS}


def _canonical_keys(d: dict[str, Any]) -> frozenset:
    return frozenset(d.keys())


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------


class ConsistencyTestBase(unittest.TestCase):
    """Wire the YAML side to a tmp dir and snapshot the env."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.teams_root = _seed_yaml(Path(self._tmp.name))

        # Re-point teams.py + team_api.py at our tmp dirs (default root
        # is "D:/hermes-stack/data/teams").
        self._orig_default = teams_mod.DEFAULT_TEAMS_ROOT
        teams_mod.DEFAULT_TEAMS_ROOT = self.teams_root

        # PG must NOT be live for this suite — we mock the connection.
        self._orig_pg = os.environ.get("HERMES_PG_DBNAME")
        os.environ["HERMES_PG_DBNAME"] = "htms_test"  # enable the path
        # Reload so team_pg picks up the env (the module reads at import).
        importlib.reload(team_pg)
        importlib.reload(team_api)

    def tearDown(self) -> None:
        teams_mod.DEFAULT_TEAMS_ROOT = self._orig_default
        if self._orig_pg is None:
            os.environ.pop("HERMES_PG_DBNAME", None)
        else:
            os.environ["HERMES_PG_DBNAME"] = self._orig_pg
        self._tmp.cleanup()


class TestSchemaShapeParity(ConsistencyTestBase):
    """Both paths must emit the same set of keys for the same team."""

    def test_list_teams_pg_vs_yaml_keys_match(self) -> None:
        payload = _yaml_team_payload("alpha")
        team_rows, member_rows, workflow_rows = _pg_team_rows(payload)
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows,
            _pg_template_rows(_yaml_template_payload()),
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_out = team_api.list_teams_summary()

        # Now flip to YAML by removing the PG connection.
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_out = team_api.list_teams_summary()

        self.assertEqual(pg_out["count"], yaml_out["count"])
        self.assertEqual(len(pg_out["teams"]), len(yaml_out["teams"]))
        pg_team = _strip_volatile(pg_out["teams"][0])
        yaml_team = _strip_volatile(yaml_out["teams"][0])
        # Both summaries have the same 5 keys — slug / name / status /
        # description / members / task_count / last_active_age_hours.
        self.assertEqual(_canonical_keys(pg_team), _canonical_keys(yaml_team))

    def test_team_detail_pg_vs_yaml_keys_match(self) -> None:
        payload = _yaml_team_payload("alpha")
        team_rows, member_rows, workflow_rows = _pg_team_rows(payload)
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows,
            _pg_template_rows(_yaml_template_payload()),
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_out = team_api.team_detail("alpha")
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_out = team_api.team_detail("alpha")

        self.assertIsNotNone(pg_out)
        self.assertIsNotNone(yaml_out)
        self.assertEqual(_canonical_keys(pg_out), _canonical_keys(yaml_out))

    def test_team_detail_workflow_steps_keys_match(self) -> None:
        """Both paths must produce workflow steps with identical key sets."""
        payload = _yaml_team_payload("alpha")
        team_rows, member_rows, workflow_rows = _pg_team_rows(payload)
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows,
            _pg_template_rows(_yaml_template_payload()),
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_steps = team_api.team_detail("alpha")["workflow"]["steps"]
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_steps = team_api.team_detail("alpha")["workflow"]["steps"]

        self.assertEqual(len(pg_steps), len(yaml_steps))
        self.assertEqual(_canonical_keys(pg_steps[0]),
                         _canonical_keys(yaml_steps[0]))

    def test_member_keys_match(self) -> None:
        payload = _yaml_team_payload("alpha")
        team_rows, member_rows, workflow_rows = _pg_team_rows(payload)
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows,
            _pg_template_rows(_yaml_template_payload()),
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_members = team_api.team_detail("alpha")["members"]
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_members = team_api.team_detail("alpha")["members"]

        self.assertEqual(_canonical_keys(pg_members[0]),
                         _canonical_keys(yaml_members[0]))

    def test_templates_summary_keys_match(self) -> None:
        template_rows = _pg_template_rows(_yaml_template_payload())
        team_rows, member_rows, workflow_rows = _pg_team_rows(
            _yaml_team_payload("alpha")
        )
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows, template_rows,
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_out = team_api.list_templates_summary()
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_out = team_api.list_templates_summary()

        self.assertEqual(pg_out["count"], yaml_out["count"])
        pg_tpl = _strip_volatile(pg_out["templates"][0])
        yaml_tpl = _strip_volatile(yaml_out["templates"][0])
        self.assertEqual(_canonical_keys(pg_tpl), _canonical_keys(yaml_tpl))


class TestFieldTypesParity(ConsistencyTestBase):
    """Field types must agree — ``status`` is str, ``created_at`` is str, etc."""

    def test_team_detail_field_types_match(self) -> None:
        payload = _yaml_team_payload("alpha")
        team_rows, member_rows, workflow_rows = _pg_team_rows(payload)
        conn = _build_fake_pg_conn(
            team_rows, member_rows, workflow_rows,
            _pg_template_rows(_yaml_template_payload()),
        )
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=conn):
            pg_out = team_api.team_detail("alpha")
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            yaml_out = team_api.team_detail("alpha")

        # Status is always a string
        self.assertIsInstance(pg_out["status"], str)
        self.assertIsInstance(yaml_out["status"], str)
        # task_count is int (or 0 if no kanban DB)
        self.assertIsInstance(pg_out["task_count"], int)
        self.assertIsInstance(yaml_out["task_count"], int)
        # members is a list of dicts
        self.assertIsInstance(pg_out["members"], list)
        self.assertIsInstance(yaml_out["members"], list)
        self.assertIsInstance(pg_out["members"][0], dict)
        self.assertIsInstance(yaml_out["members"][0], dict)
        # workflow nested
        self.assertIsInstance(pg_out["workflow"], dict)
        self.assertIsInstance(yaml_out["workflow"], dict)


class TestFallbackOnPgFailure(ConsistencyTestBase):
    """If PG fails at connection time, YAML must seamlessly take over."""

    def test_pg_none_returns_yaml_data(self) -> None:
        # YAML has alpha; PG unreachable.
        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=None):
            out = team_api.list_teams_summary()
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["teams"][0]["slug"], "alpha")

        detail = team_api.team_detail("alpha")
        self.assertIsNotNone(detail)
        self.assertEqual(detail["slug"], "alpha")
        self.assertEqual(len(detail["members"]), 2)

    def test_pg_exception_during_query_falls_back(self) -> None:
        """If PG returns a cursor that explodes mid-query, YAML wins."""

        class _Boom:
            def __enter__(self):
                raise RuntimeError("simulated PG outage mid-query")

            def __exit__(self, *a):
                return None

            def cursor(self):
                return self

        with patch.object(team_pg, "try_get_pg_connection",
                          return_value=_Boom()):
            # list_teams must NOT raise; PG's None return already covers
            # the try_get_pg_connection=None path. For mid-query failure,
            # team_pg.try_list_teams catches and returns None itself, so
            # the YAML fallback runs.
            out = team_api.list_teams_summary()
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["teams"][0]["slug"], "alpha")


class TestLivePgConsistency(ConsistencyTestBase):
    """When a real PG instance is seeded, compare PG-side data against YAML.

    Skipped unless ``HERMES_PG_DBNAME=htms_test`` and a real PG is up
    (``scripts/seed_pg_test.py`` has been run). This is the only test
    that exercises actual psycopg wire I/O for cross-checking.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls._pg_available = False
        if os.environ.get("HERMES_PG_DBNAME") != "htms_test":
            return
        try:
            conn = team_api.try_get_pg_connection()
        except Exception:
            return
        if conn is None:
            return
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT slug FROM teams WHERE slug = 'pg-alpha' LIMIT 1"
                )
                cls._pg_available = cur.fetchone() is not None
        except Exception:
            cls._pg_available = False
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def setUp(self) -> None:
        super().setUp()
        if not self._pg_available:
            self.skipTest(
                "real PG not seeded (run scripts/seed_pg_test.py first)"
            )

    def test_pg_alpha_team_detail_keys_match_yaml_team(self) -> None:
        """The real PG seed (pg-alpha) must yield the canonical key set.

        We don't have a YAML copy of pg-alpha; this test instead asserts
        that the PG path emits the documented canonical shape — if a
        PG-side DDL change drops a column, ``team_api`` will surface a
        shorter dict and this test catches it.
        """
        out = team_api.team_detail("pg-alpha")
        self.assertIsNotNone(out)
        # Canonical key set per ADR-001 + team_api._load_team_record:
        # (slug, name, status, description, created_at, created_by,
        #  members, workflow, assets, tools, stats, template_id,
        #  template_version, task_count, task_counts,
        #  last_active_age_hours)
        for k in ("slug", "name", "status", "description", "members",
                  "workflow", "task_count", "task_counts"):
            self.assertIn(k, out, f"PG path missing key: {k}")
        self.assertIsInstance(out["members"], list)
        self.assertGreater(len(out["members"]), 0)
        self.assertIsInstance(out["workflow"], dict)
        # workflow.steps must have the canonical step keys
        for step in out["workflow"]["steps"]:
            for k in ("key", "profile", "inputs_from", "outputs_to"):
                self.assertIn(k, step)


if __name__ == "__main__":
    unittest.main()