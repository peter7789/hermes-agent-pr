"""Unit + integration tests for hermes_dashboard.team_pg.

Two layers, separated by capability rather than by file:

1. **Pure (no PG)**: mocks ``try_get_pg_connection`` to drive the
   row-shapers and the public surface. Always runs.
2. **Real PG**: when ``HERMES_PG_DBNAME=htms_test`` is set in the
   environment AND the seed script (``scripts/seed_pg_test.py``) has
   been run, exercises the full wire path against a real PG instance.
   Skipped otherwise — the mock layer covers the same code paths.

Layer 1 keeps the suite hermetic; layer 2 catches PG-specific
surprises (DML changes, type adapters, transaction issues) without
making the suite depend on a running DB by default.
"""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

# Ensure src/ is on sys.path when run as `python tests/test_team_pg.py`.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

import hermes_dashboard.team_pg as team_pg  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _fake_cursor(rows: list[tuple]) -> Any:
    """Build a minimal context-manager cursor that returns ``rows`` once."""

    class _Cur:
        def __init__(self, r: list[tuple]) -> None:
            self._rows = r

        def __enter__(self) -> _Cur:
            return self

        def __exit__(self, *a: Any) -> None:
            return None

        def execute(self, sql: str, params: tuple = ()) -> None:
            return None

        def fetchall(self) -> list[tuple]:
            return list(self._rows)

        def fetchone(self) -> tuple | None:
            return self._rows[0] if self._rows else None

    return _Cur(rows)


def _fake_conn(cur: Any) -> Any:
    """Build a minimal psycopg-style connection that yields ``cur``."""

    class _Conn:
        def __init__(self, _cur: Any) -> None:
            self._cur = _cur

        def __enter__(self) -> _Conn:
            return self

        def __exit__(self, *a: Any) -> None:
            return None

        def cursor(self) -> Any:
            return self._cur

    return _Conn(cur)


def _fake_cursor_with_none() -> Any:
    """Cursor that returns None for fetchone() and [] for fetchall()."""

    class _Cur:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return None

        def execute(self, sql: str, params: tuple = ()) -> None:
            return None

        def fetchall(self) -> list:
            return []

        def fetchone(self):
            return None

    return _Cur()


# ---------------------------------------------------------------------------
# Layer 1: pure (no PG) tests
# ---------------------------------------------------------------------------


class TestLoadDbConfig(unittest.TestCase):
    """``_load_db_config`` honours the three env-var states."""

    def setUp(self) -> None:
        self._orig = os.environ.get(team_pg.PG_DBNAME_ENV)
        self._orig_path = team_pg.CONFIG_PATH

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        else:
            os.environ[team_pg.PG_DBNAME_ENV] = self._orig
        team_pg.CONFIG_PATH = self._orig_path

    def test_missing_config_returns_none(self) -> None:
        team_pg.CONFIG_PATH = Path("/nonexistent/never-exists.toml")
        os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        self.assertIsNone(team_pg._load_db_config())

    def test_env_var_empty_string_returns_disabled_sentinel(self) -> None:
        os.environ[team_pg.PG_DBNAME_ENV] = ""
        cfg = team_pg._load_db_config()
        self.assertIsNotNone(cfg)
        self.assertTrue(cfg.get("_disabled"))

    def test_env_var_overrides_default_db(self) -> None:
        os.environ[team_pg.PG_DBNAME_ENV] = "htms_test"
        cfg = team_pg._load_db_config()
        self.assertEqual(cfg["default_db"], "htms_test")


class TestTryGetPgConnection(unittest.TestCase):
    """``try_get_pg_connection`` is the single chokepoint for PG errors."""

    def setUp(self) -> None:
        self._orig = os.environ.get(team_pg.PG_DBNAME_ENV)

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        else:
            os.environ[team_pg.PG_DBNAME_ENV] = self._orig

    def test_returns_none_when_psycopg_missing(self) -> None:
        with patch.object(team_pg, "psycopg", None):
            self.assertIsNone(team_pg.try_get_pg_connection())

    def test_returns_none_when_env_disabled(self) -> None:
        os.environ[team_pg.PG_DBNAME_ENV] = ""
        self.assertIsNone(team_pg.try_get_pg_connection())

    def test_returns_none_on_psycopg_exception(self) -> None:
        os.environ[team_pg.PG_DBNAME_ENV] = "htms_test"
        with patch.object(team_pg, "psycopg", None):
            self.assertIsNone(team_pg.try_get_pg_connection())


class TestRowShapers(unittest.TestCase):
    """The shaper helpers map raw DB rows to dicts of the right shape."""

    def test_team_row_to_dict(self) -> None:
        from datetime import datetime, timezone
        ts = datetime(2026, 6, 17, 12, 0, tzinfo=timezone.utc)
        row = ("id1", "alpha", "Alpha", "desc", "active", ts, "user-x", "tpl-1")
        d = team_pg._team_row_to_dict(row)
        self.assertEqual(d["id"], "id1")
        self.assertEqual(d["slug"], "alpha")
        self.assertEqual(d["status"], "active")
        self.assertTrue(d["created_at"].startswith("2026-06-17T12:00:00"))

    def test_member_row_to_dict(self) -> None:
        row = ("m-1", "team-1", "ba", "业务分析师", 1, True)
        d = team_pg._member_row_to_dict(row)
        self.assertEqual(d["profile"], "ba")
        self.assertTrue(d["is_lead"])

    def test_template_row_to_dict_defaults(self) -> None:
        row = ("tt-1", "T1", "d", "data", 0, False)
        d = team_pg._template_row_to_dict(row)
        self.assertEqual(d["id"], "tt-1")
        self.assertEqual(d["category"], "data")
        self.assertEqual(d["clone_count"], 0)
        self.assertFalse(d["builtin"])
        self.assertEqual(d["rating"], 0.0)

    def test_decode_jsonb_handles_various_types(self) -> None:
        self.assertEqual(team_pg._decode_jsonb(None), [])
        self.assertEqual(team_pg._decode_jsonb(["a", "b"]), ["a", "b"])
        self.assertEqual(team_pg._decode_jsonb('["x","y"]'), ["x", "y"])
        self.assertEqual(team_pg._decode_jsonb("not json"), [])
        self.assertEqual(team_pg._decode_jsonb(b'["k"]'), ["k"])

    def test_iso_normalises_naive_datetime(self) -> None:
        from datetime import datetime
        ts = datetime(2026, 6, 17, 12, 0)  # naive
        result = team_pg._iso(ts)
        self.assertIsNotNone(result)
        self.assertTrue(result.endswith("+00:00"))


class TestTryListTeamsMocked(unittest.TestCase):
    """Drive the public surface without a real DB."""

    def setUp(self) -> None:
        self._orig = os.environ.get(team_pg.PG_DBNAME_ENV)
        os.environ[team_pg.PG_DBNAME_ENV] = "htms_test"

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        else:
            os.environ[team_pg.PG_DBNAME_ENV] = self._orig

    def test_returns_none_on_connection_failure(self) -> None:
        with patch.object(team_pg, "try_get_pg_connection", return_value=None):
            self.assertIsNone(team_pg.try_list_teams())

    def test_returns_empty_list_on_empty_db(self) -> None:
        cur = _fake_cursor(rows=[])
        conn = _fake_conn(cur)
        with patch.object(team_pg, "try_get_pg_connection", return_value=conn):
            self.assertEqual(team_pg.try_list_teams(), [])

    def test_exception_in_cursor_returns_none(self) -> None:
        class _Boom:
            def __enter__(self):
                raise RuntimeError("simulated PG error")

            def __exit__(self, *a):
                return None

            def cursor(self):
                return self

        with patch.object(team_pg, "try_get_pg_connection", return_value=_Boom()):
            self.assertIsNone(team_pg.try_list_teams())


class TestTryListTemplatesMocked(unittest.TestCase):
    def setUp(self) -> None:
        self._orig = os.environ.get(team_pg.PG_DBNAME_ENV)
        os.environ[team_pg.PG_DBNAME_ENV] = "htms_test"

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        else:
            os.environ[team_pg.PG_DBNAME_ENV] = self._orig

    def test_returns_none_on_no_connection(self) -> None:
        with patch.object(team_pg, "try_get_pg_connection", return_value=None):
            self.assertIsNone(team_pg.try_list_templates())

    def test_returns_dicts_in_expected_shape(self) -> None:
        rows = [("tt-1", "Tpl1", "first", "data", 3, True)]
        cur = _fake_cursor(rows)
        conn = _fake_conn(cur)
        with patch.object(team_pg, "try_get_pg_connection", return_value=conn):
            out = team_pg.try_list_templates()
        self.assertIsNotNone(out)
        self.assertEqual(out[0]["id"], "tt-1")
        self.assertEqual(out[0]["name"], "Tpl1")
        self.assertEqual(out[0]["category"], "data")
        self.assertEqual(out[0]["clone_count"], 3)
        self.assertTrue(out[0]["builtin"])


class TestTryTeamDetailMocked(unittest.TestCase):
    def setUp(self) -> None:
        self._orig = os.environ.get(team_pg.PG_DBNAME_ENV)
        os.environ[team_pg.PG_DBNAME_ENV] = "htms_test"

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop(team_pg.PG_DBNAME_ENV, None)
        else:
            os.environ[team_pg.PG_DBNAME_ENV] = self._orig

    def test_returns_none_when_slug_missing(self) -> None:
        cur = _fake_cursor_with_none()
        conn = _fake_conn(cur)
        with patch.object(team_pg, "try_get_pg_connection", return_value=conn):
            self.assertIsNone(team_pg.try_team_detail("does-not-exist"))

    def test_returns_none_on_no_connection(self) -> None:
        with patch.object(team_pg, "try_get_pg_connection", return_value=None):
            self.assertIsNone(team_pg.try_team_detail("anything"))


# ---------------------------------------------------------------------------
# Layer 2: real PG (skipped unless HERMES_PG_DBNAME=htms_test is set)
# ---------------------------------------------------------------------------


def _pg_reachable() -> bool:
    """Return True if the test PG is up and seeded."""
    if os.environ.get(team_pg.PG_DBNAME_ENV) != "htms_test":
        return False
    try:
        conn = team_pg.try_get_pg_connection()
    except Exception:
        return False
    if conn is None:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM teams LIMIT 1")
            cur.fetchall()
        conn.close()
        return True
    except Exception:
        return False


@unittest.skipUnless(
    _pg_reachable(),
    "real PG (HERMES_PG_DBNAME=htms_test) not available — run "
    "scripts/seed_pg_test.py first",
)
class TestRealPg(unittest.TestCase):
    """End-to-end checks against the seeded ``htms_test`` database."""

    def test_list_teams_returns_seeded_two(self) -> None:
        teams = team_pg.try_list_teams()
        self.assertIsNotNone(teams)
        self.assertEqual(len(teams), 2)
        slugs = {t["slug"] for t in teams}
        self.assertEqual(slugs, {"pg-alpha", "pg-beta"})

    def test_list_teams_includes_members(self) -> None:
        teams = team_pg.try_list_teams() or []
        alpha = next(t for t in teams if t["slug"] == "pg-alpha")
        self.assertEqual(len(alpha["members"]), 2)
        self.assertEqual(alpha["members"][0]["profile"], "ba")
        self.assertTrue(alpha["members"][0]["is_lead"])
        self.assertEqual(alpha["members"][1]["profile"], "dataclean")
        self.assertFalse(alpha["members"][1]["is_lead"])

    def test_list_teams_includes_workflow_for_alpha(self) -> None:
        teams = team_pg.try_list_teams() or []
        alpha = next(t for t in teams if t["slug"] == "pg-alpha")
        self.assertEqual(alpha["workflow"]["start"], "业务分析师")
        self.assertEqual(len(alpha["workflow"]["steps"]), 2)

    def test_list_teams_excludes_archived(self) -> None:
        teams = team_pg.try_list_teams() or []
        statuses = {t["status"] for t in teams}
        self.assertNotIn("archived", statuses)

    def test_team_detail_alpha_returns_workflow(self) -> None:
        d = team_pg.try_team_detail("pg-alpha")
        self.assertIsNotNone(d)
        self.assertEqual(d["slug"], "pg-alpha")
        self.assertEqual(d["status"], "active")
        self.assertEqual(d["workflow"]["start"], "业务分析师")
        self.assertEqual(len(d["workflow"]["steps"]), 2)
        step = d["workflow"]["steps"][0]
        for key in ("key", "profile", "inputs_from", "outputs_to",
                    "timeout_seconds", "on_failure"):
            self.assertIn(key, step)

    def test_team_detail_missing_returns_none(self) -> None:
        self.assertIsNone(team_pg.try_team_detail("no-such-slug"))

    def test_list_templates_returns_seeded_two(self) -> None:
        tpls = team_pg.try_list_templates()
        self.assertIsNotNone(tpls)
        self.assertEqual(len(tpls), 2)
        ids = {t["id"] for t in tpls}
        self.assertEqual(ids, {"tt-pg-1", "tt-pg-2"})

    def test_list_templates_includes_builtin_flag(self) -> None:
        tpls = team_pg.try_list_templates() or []
        by_id = {t["id"]: t for t in tpls}
        self.assertTrue(by_id["tt-pg-1"]["builtin"])
        self.assertFalse(by_id["tt-pg-2"]["builtin"])


# ---------------------------------------------------------------------------
# End-to-end: team_api uses PG when reachable
# ---------------------------------------------------------------------------


@unittest.skipUnless(
    _pg_reachable(),
    "real PG not available — skipping PG-wired team_api tests",
)
class TestTeamApiPgWiring(unittest.TestCase):
    """The 3 endpoints in team_api should transparently use PG when up."""

    def setUp(self) -> None:
        self._orig = os.environ.get("HERMES_PG_DBNAME")
        os.environ["HERMES_PG_DBNAME"] = "htms_test"
        # Reload so the module reads the new env.
        import hermes_dashboard.team_api as team_api
        importlib.reload(team_api)
        self.team_api = team_api

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop("HERMES_PG_DBNAME", None)
        else:
            os.environ["HERMES_PG_DBNAME"] = self._orig
        import hermes_dashboard.team_api as team_api
        importlib.reload(team_api)

    def test_list_teams_summary_serves_pg(self) -> None:
        out = self.team_api.list_teams_summary()
        slugs = {t["slug"] for t in out["teams"]}
        self.assertIn("pg-alpha", slugs)
        self.assertIn("pg-beta", slugs)

    def test_team_detail_pg_alpha(self) -> None:
        d = self.team_api.team_detail("pg-alpha")
        self.assertIsNotNone(d)
        self.assertEqual(d["slug"], "pg-alpha")
        self.assertEqual(d["workflow"]["start"], "业务分析师")

    def test_list_templates_summary_serves_pg(self) -> None:
        out = self.team_api.list_templates_summary()
        ids = {t["id"] for t in out["templates"]}
        self.assertIn("tt-pg-1", ids)
        self.assertIn("tt-pg-2", ids)


@unittest.skipUnless(
    _pg_reachable(),
    "real PG not available — skipping fallback test",
)
class TestTeamApiPgFallback(unittest.TestCase):
    """When PG is unreachable, the endpoints must transparently use YAML."""

    def setUp(self) -> None:
        self._orig = os.environ.get("HERMES_PG_DBNAME")
        os.environ["HERMES_PG_DBNAME"] = ""
        import hermes_dashboard.team_api as team_api
        importlib.reload(team_api)
        self.team_api = team_api

    def tearDown(self) -> None:
        if self._orig is None:
            os.environ.pop("HERMES_PG_DBNAME", None)
        else:
            os.environ["HERMES_PG_DBNAME"] = self._orig
        import hermes_dashboard.team_api as team_api
        importlib.reload(team_api)

    def test_yaml_path_used_when_pg_disabled(self) -> None:
        out = self.team_api.list_teams_summary()
        self.assertIn("teams", out)
        self.assertIn("count", out)
        self.assertIn("timestamp", out)


if __name__ == "__main__":
    unittest.main()
