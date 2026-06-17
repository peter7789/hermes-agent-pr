"""Unit tests for hermes_dashboard.team_api — phase1-04 acceptance.

Covers the 5 GET endpoints in dashboard_server.py that route through
team_api:

  1. /teams.json                — list of teams + per-team task_count
  2. /teams/{slug}.json         — team detail (workflow + members)
  3. /teams/{slug}/tasks.json   — 9-bucket task grouping
  4. /templates.json            — TeamTemplate list
  5. /teams/{slug}/tasks/kanban.json — flat tasks + counts shape

These tests exercise ``team_api`` directly, not the HTTP layer, so they
don't depend on a running 9120 server. A separate acceptance step runs
the live HTTP smoke checks against the running server (see
``dev_notes.md`` in the task handoff).
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

# Ensure src/ is on sys.path when run as `python tests/test_team_api.py`.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

import hermes_dashboard.team_api as team_api  # noqa: E402
import hermes_dashboard.teams as teams_mod  # noqa: E402
from hermes_dashboard.teams import (  # noqa: E402
    Team,
    TeamMember,
    TeamTemplate,
    WorkflowStep,
    save_team,
)


def _seed_team(slug: str, root: Path) -> Team:
    """Build + persist a minimal team for tests."""
    team = Team(
        id="11111111-2222-3333-4444-555555555555",
        slug=slug,
        name=f"Test Team {slug}",
        description="unit-test fixture",
        created_at="2026-06-17T10:00:00+00:00",
        created_by="tester",
        members=[
            TeamMember(profile="ba", role="业务分析师", order=1, is_lead=True),
            TeamMember(profile="dataclean", role="数据清洗", order=2),
        ],
        workflow={
            "start": "业务分析师",
            "steps": [
                WorkflowStep(key="业务分析师", profile="业务分析师",
                             inputs_from=[], outputs_to=["数据清洗"]),
                WorkflowStep(key="数据清洗", profile="数据清洗",
                             inputs_from=["业务分析师"], outputs_to=[]),
            ],
        },
        assets=[],
        tools=[],
        stats={"task_count": 0, "completed_count": 0, "blocked_count": 0,
               "sessions_total": 0, "last_active": None},
        status="active",
        template_id="t-test",
        template_version="1.0",
        home_sort=0,
    )
    save_team(team, root=root)
    return team


def _seed_template(root: Path) -> None:
    """Persist a minimal TeamTemplate for list_templates() tests."""
    tpl = TeamTemplate(
        id="t-test-fixture",
        name="Test Fixture Template",
        description="unit-test",
        category="dev",
        member_template=[
            {"profile_template": "ba", "role": "BA", "is_lead": True, "order": 1}
        ],
        workflow_template={
            "start": "BA",
            "steps": [{"key": "BA", "profile": "BA"}],
        },
        clone_count=0,
        rating=4.5,
        builtin=True,
        author="test",
        tags=["test"],
        icon="🧪",
    )
    # Use the private _write_yaml helper to bypass save_team's atomic rename
    # which expects a different schema for templates.
    (root / "_templates" / "t-test-fixture.yaml").parent.mkdir(
        parents=True, exist_ok=True
    )
    payload = tpl.to_dict()
    with (root / "_templates" / "t-test-fixture.yaml").open(
        "w", encoding="utf-8"
    ) as f:
        import yaml
        yaml.safe_dump(payload, f, allow_unicode=True, sort_keys=False,
                       default_flow_style=False)


def _seed_kanban_db(path: Path, tenant: str) -> None:
    """Materialise a tiny kanban DB with a 9-status mix for `tenant`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE tasks (
            id TEXT PRIMARY KEY,
            title TEXT,
            status TEXT,
            priority INTEGER,
            assignee TEXT,
            workflow_template_id TEXT,
            started_at INTEGER,
            completed_at INTEGER,
            created_at INTEGER,
            tenant TEXT,
            last_failure_error TEXT
        );
        """
    )
    fixtures = [
        ("t_t1", "task todo",   "todo",     1, "ba", 1700000000, None,  1700000000),
        ("t_t2", "task done",   "done",     2, "ba", 1700000001, 1700000999, 1700000001),
        ("t_t3", "task done2",  "done",     3, "ba", 1700000002, 1700000888, 1700000002),
        ("t_t4", "task block",  "blocked",  4, "ba", 1700000003, None,  1700000003),
        ("t_t5", "task rev",    "review",   5, "ba", 1700000004, None,  1700000004),
        ("t_t6", "task run",    "running",  6, "ba", 1700000005, None,  1700000005),
        ("t_t7", "task tri",    "triage",   7, "ba", None,       None,  1700000007),
        ("t_t8", "task arc",    "archived", 8, "ba", None,       None,  1700000008),
    ]
    for tid, title, status, prio, asg, started, completed, created in fixtures:
        conn.execute(
            "INSERT INTO tasks (id, title, status, priority, assignee, "
            "workflow_template_id, started_at, completed_at, created_at, "
            "tenant, last_failure_error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (tid, title, status, prio, asg, "t-test", started, completed,
             created, tenant, ""),
        )
    # A task for a DIFFERENT tenant — must NOT show up under our test tenant.
    conn.execute(
        "INSERT INTO tasks (id, title, status, tenant) VALUES (?, ?, ?, ?)",
        ("t_other", "noise", "done", "phase1-99"),
    )
    conn.commit()
    conn.close()


class TeamApiTestBase(unittest.TestCase):
    """Each test gets its own tmp teams root + tmp kanban DB.

    PG is explicitly disabled here (HERMES_PG_DBNAME="") so the
    fixtures-seeded YAML path runs. Tests that want to exercise the
    real PG path live in ``test_team_pg.py`` and re-enable it via
    setUp/tearDown of their own.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.teams_root = Path(self._tmp.name) / "teams"
        self.teams_root.mkdir(parents=True, exist_ok=True)
        # Re-point the global KANBAN_* in team_api to our tmp DB.
        self._orig_root = team_api.KANBAN_ROOT
        self._orig_boards = team_api.KANBAN_BOARDS_DIR
        self._orig_current = team_api.KANBAN_CURRENT_FILE
        self.kanban_root = Path(self._tmp.name) / "kanban"
        (self.kanban_root / "boards" / "test-board").mkdir(parents=True)
        self.kanban_db = self.kanban_root / "boards" / "test-board" / "kanban.db"
        (self.kanban_root / "current").write_text("test-board", encoding="utf-8")
        team_api.KANBAN_ROOT = self.kanban_root
        team_api.KANBAN_BOARDS_DIR = self.kanban_root / "boards"
        team_api.KANBAN_CURRENT_FILE = self.kanban_root / "current"

        # Re-point teams.py at our tmp root.
        self._orig_default = teams_mod.DEFAULT_TEAMS_ROOT
        teams_mod.DEFAULT_TEAMS_ROOT = self.teams_root

        # Force PG off — this suite is YAML-only by design.
        self._orig_pg_env = os.environ.get("HERMES_PG_DBNAME")
        os.environ["HERMES_PG_DBNAME"] = ""

        # Seed.
        self.team = _seed_team("alpha", self.teams_root)
        _seed_template(self.teams_root)
        _seed_kanban_db(self.kanban_db, tenant="alpha")

    def tearDown(self) -> None:
        team_api.KANBAN_ROOT = self._orig_root
        team_api.KANBAN_BOARDS_DIR = self._orig_boards
        team_api.KANBAN_CURRENT_FILE = self._orig_current
        teams_mod.DEFAULT_TEAMS_ROOT = self._orig_default
        if self._orig_pg_env is None:
            os.environ.pop("HERMES_PG_DBNAME", None)
        else:
            os.environ["HERMES_PG_DBNAME"] = self._orig_pg_env
        self._tmp.cleanup()


class TestListTeamsSummary(TeamApiTestBase):

    def test_returns_teams_with_task_count(self):
        out = team_api.list_teams_summary()
        self.assertIn("timestamp", out)
        self.assertEqual(out["count"], 1)
        t = out["teams"][0]
        self.assertEqual(t["slug"], "alpha")
        self.assertEqual(t["status"], "active")
        # 9 task fixtures for alpha (8 main + 0 from 'other' tenant)
        self.assertEqual(t["task_count"], 8)
        # last_active_age_hours is computed from epoch ts; with our fixture
        # values (1700000000 = 2023-11-14) the gap is well-defined.
        self.assertIsNotNone(t["last_active_age_hours"])
        self.assertGreaterEqual(t["last_active_age_hours"], 0)

    def test_missing_kanban_db_degrades_gracefully(self):
        # Wipe the kanban root — module should still return teams.
        import shutil
        shutil.rmtree(self.kanban_root)
        out = team_api.list_teams_summary()
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["teams"][0]["task_count"], 0)
        self.assertIsNone(out["teams"][0]["last_active_age_hours"])


class TestTeamDetail(TeamApiTestBase):

    def test_detail_returns_workflow_and_members(self):
        d = team_api.team_detail("alpha")
        self.assertIsNotNone(d)
        self.assertEqual(d["slug"], "alpha")
        self.assertIn("workflow", d)
        self.assertEqual(d["workflow"]["start"], "业务分析师")
        self.assertEqual(len(d["workflow"]["steps"]), 2)
        self.assertEqual(len(d["members"]), 2)
        # Per-status task counts
        self.assertEqual(d["task_counts"]["done"], 2)
        self.assertEqual(d["task_counts"]["blocked"], 1)
        self.assertEqual(d["task_counts"]["running"], 1)
        # All 9 keys present
        self.assertEqual(len(d["task_counts"]), 9)

    def test_detail_missing_returns_none(self):
        self.assertIsNone(team_api.team_detail("no-such-team"))


class TestTeamTasksGrouped(TeamApiTestBase):

    def test_groups_contain_every_status(self):
        g = team_api.team_tasks_grouped("alpha")
        self.assertIsNotNone(g)
        self.assertEqual(g["slug"], "alpha")
        # All 9 buckets always present, even when empty
        for s in ("triage", "todo", "scheduled", "ready", "running",
                  "blocked", "review", "done", "archived"):
            self.assertIn(s, g["groups"])
            self.assertIn(s, g["counts"])
        # Counts must match group sizes
        for s, n in g["counts"].items():
            self.assertEqual(n, len(g["groups"][s]),
                             f"count/group mismatch in {s}")
        # Tenant filter: 'other' tenant task must NOT leak in
        all_ids = {t["id"] for bucket in g["groups"].values() for t in bucket}
        self.assertNotIn("t_other", all_ids)
        self.assertIn("t_t1", all_ids)
        self.assertIn("t_t8", all_ids)  # archived

    def test_grouped_missing_team_returns_none(self):
        self.assertIsNone(team_api.team_tasks_grouped("nope"))


class TestTeamKanbanView(TeamApiTestBase):

    def test_returns_flat_tasks_and_counts(self):
        v = team_api.team_kanban_view("alpha")
        self.assertIsNotNone(v)
        self.assertEqual(v["slug"], "alpha")
        self.assertIsInstance(v["tasks"], list)
        self.assertEqual(len(v["tasks"]), 8)  # all 8 fixtures for 'alpha'
        # Every task has the expected compact shape
        t0 = v["tasks"][0]
        for k in ("id", "title", "status", "priority", "assignee",
                  "workflow_template_id", "started_at", "last_failure_error"):
            self.assertIn(k, t0)
        # Counts should sum to len(tasks) since we keep 'archived' included
        self.assertEqual(sum(v["counts"].values()), 8)
        # All 9 keys present
        self.assertEqual(len(v["counts"]), 9)

    def test_kanban_view_missing_team_returns_none(self):
        self.assertIsNone(team_api.team_kanban_view("nope"))


class TestListTemplatesSummary(TeamApiTestBase):

    def test_returns_templates(self):
        out = team_api.list_templates_summary()
        self.assertIn("timestamp", out)
        self.assertEqual(out["count"], 1)
        t = out["templates"][0]
        self.assertEqual(t["id"], "t-test-fixture")
        self.assertEqual(t["name"], "Test Fixture Template")
        self.assertEqual(t["category"], "dev")
        self.assertEqual(t["member_count"], 1)
        self.assertEqual(t["rating"], 4.5)
        self.assertTrue(t["builtin"])


class TestKanbanDbResolution(TeamApiTestBase):

    def test_uses_current_board(self):
        # Switch the 'current' file to a non-existent board; the helper
        # should fall back through legacy + default paths without raising.
        team_api.KANBAN_CURRENT_FILE.write_text("ghost-board", encoding="utf-8")
        # We have to *also* drop the default-board fallback so the helper
        # returns None; otherwise it finds the default board file.
        import shutil
        shutil.rmtree(self.kanban_root / "boards" / "test-board")
        path = team_api._resolve_kanban_db_path()
        self.assertIsNone(path)
        # Restore the directory + DB for tearDown.
        (self.kanban_root / "boards" / "test-board").mkdir(parents=True)
        # Re-seed the DB so subsequent asserts in this test class stay valid.
        _seed_kanban_db(self.kanban_db, tenant="alpha")
        # Switch 'current' back to the seeded board.
        team_api.KANBAN_CURRENT_FILE.write_text("test-board", encoding="utf-8")
        # Verify it picks up our real DB again.
        self.assertEqual(
            team_api._resolve_kanban_db_path().resolve(),
            self.kanban_db.resolve(),
        )


if __name__ == "__main__":
    unittest.main()
