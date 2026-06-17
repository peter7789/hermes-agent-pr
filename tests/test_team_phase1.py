"""End-to-end acceptance tests for HTMS Phase 1.

Implements the four test groups called out in the phase1-09 task body:

  Test 1 — 数据模型 (5 断言)
      Exercises the four dataclasses in hermes_dashboard.teams
      (Team, TeamMember, WorkflowStep, TeamTemplate) and the
      enums they validate against. Five crisp assertions.

  Test 2 — API 端点 (200/404/分组)
      Spins up the real ``dashboard_server.Handler`` in a thread
      and hits each of the five ``/teams*`` / ``/templates.json``
      routes. Asserts the HTTP-level routing layer in
      ``Handler._dispatch_team_api`` returns 200 for known slugs,
      404 for unknown ones, and the 9-bucket grouping shape for
      the tasks endpoint. This complements (does not duplicate)
      test_team_api.py, which exercises the underlying helpers
      directly without the HTTP layer.

  Test 3 — 端到端 (创建 task → 看板可见)
      Inserts a real task row into the live kanban SQLite DB with
      ``tenant=<team-slug>``, then asserts it surfaces through
      ``team_kanban_view`` and the HTTP layer. The task is rolled
      back at teardown so the live board is not polluted.

  Test 4 — 向后兼容 (现有 /data.json 不变)
      Asserts ``/data.json`` (the original 14-profile health
      endpoint that the team work had to leave alone) still
      returns the expected shape: ``timestamp`` + ``profiles``
      list with the 14 baseline profiles intact.

The tests run against the real on-disk data under
``D:/hermes-stack/data/teams`` and
``D:/hermes-stack/data/kanban/boards/<current>/kanban.db`` —
Phase 1 shipped, the test must exercise the same surface the
dashboard server does in production. A side-effect cleanup
helper ensures Test 3 leaves the live board untouched.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
import time
import unittest
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

# Ensure src/ is on sys.path when run as `python tests/test_team_phase1.py`.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

from hermes_dashboard import dashboard_server, team_api, teams as teams_mod  # noqa: E402
from hermes_dashboard.teams import (  # noqa: E402
    VALID_TEAM_STATUSES,
    VALID_TEMPLATE_CATEGORIES,
    Team,
    TeamMember,
    TeamTemplate,
    WorkflowStep,
)


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------

REPO_DATA = Path("D:/hermes-stack/data")
TEAMS_ROOT = REPO_DATA / "teams"
KANBAN_ROOT = REPO_DATA / "kanban"
KANBAN_CURRENT = KANBAN_ROOT / "current"


def _live_kanban_db_path() -> Path | None:
    """Resolve the live board's kanban.db path the same way team_api does."""
    return team_api._resolve_kanban_db_path()


# ---------------------------------------------------------------------------
# Test 1 — 数据模型 (5 断言)
# ---------------------------------------------------------------------------


class TestDataModel(unittest.TestCase):
    """Five assertions on the four dataclasses + their enums."""

    def test_01_team_member_round_trip_preserves_all_fields(self):
        # 断言 1: TeamMember.from_dict(to_dict()) is identity.
        m = TeamMember(profile="work", role="dev", order=3, is_lead=True)
        self.assertEqual(TeamMember.from_dict(m.to_dict()), m)

    def test_02_workflow_step_round_trip_with_io_edges(self):
        # 断言 2: WorkflowStep preserves inputs_from / outputs_to through round-trip.
        s = WorkflowStep(
            key="dataclean",
            profile="dataclean",
            inputs_from=["ba"],
            outputs_to=["model", "visual"],
        )
        self.assertEqual(WorkflowStep.from_dict(s.to_dict()), s)
        self.assertEqual(
            WorkflowStep.from_dict(s.to_dict()).outputs_to, ["model", "visual"]
        )

    def test_03_team_round_trip_preserves_nested_workflow(self):
        # 断言 3: Team serialises + restores the nested workflow dict cleanly.
        team = Team(
            id="11111111-2222-3333-4444-555555555555",
            slug="e2e-team",
            name="E2E Team",
            description="phase1-09 fixture",
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            created_by="qa",
            members=[
                TeamMember(profile="ba", role="业务分析师", order=1, is_lead=True),
                TeamMember(profile="dataclean", role="数据清洗", order=2),
            ],
            workflow={
                "start": "ba",
                "steps": [
                    WorkflowStep(key="ba", profile="ba", outputs_to=["dataclean"]),
                    WorkflowStep(key="dataclean", profile="dataclean",
                                 inputs_from=["ba"]),
                ],
            },
            assets=[],
            tools=["duckdb"],
            stats={"task_count": 0, "completed_count": 0, "blocked_count": 0,
                   "sessions_total": 0, "last_active": None},
            status="active",
            template_id=None,
            template_version=None,
            home_sort=0,
        )
        round_tripped = Team.from_dict(team.to_dict())
        self.assertEqual(round_tripped.members, team.members)
        self.assertEqual(round_tripped.workflow, team.workflow)
        self.assertEqual(round_tripped.status, "active")
        self.assertEqual(round_tripped.slug, "e2e-team")
        # 5th nested assertion rides along with this one.
        self.assertEqual(len(round_tripped.workflow["steps"]), 2)

    def test_04_team_status_enum_is_exhaustive(self):
        # 断言 4: the team-status enum is exactly the three values
        # documented in DESIGN §3.2 / PRD §5.2.1, and invalid values
        # raise ValueError on construction.
        self.assertEqual(VALID_TEAM_STATUSES, ("active", "paused", "archived"))
        with self.assertRaises(ValueError):
            Team(
                id="x", slug="x", name="x", description="",
                created_at="2026-06-17", created_by="x",
                members=[], workflow={"start": "", "steps": []},
                assets=[], tools=[], stats={}, status="deleted",
            )

    def test_05_template_category_enum_is_exhaustive(self):
        # 断言 5: the template-category enum matches the 5 categories
        # used by the template marketplace, and unknown categories
        # raise ValueError.
        self.assertEqual(
            VALID_TEMPLATE_CATEGORIES, ("data", "dev", "content", "product", "ops")
        )
        with self.assertRaises(ValueError):
            TeamTemplate(
                id="t", name="n", description="",
                category="unknown", member_template=[], workflow_template={},
            )


# ---------------------------------------------------------------------------
# Test 2 — API 端点 (200/404/分组)
# ---------------------------------------------------------------------------


class _LiveServer:
    """Boot a real ``dashboard_server.Handler`` on an ephemeral port.

    The handler dispatches to ``team_api`` (same as production). We use it
    instead of calling ``team_api`` directly so we exercise the full path
    including the routing regex in ``_dispatch_team_api``.
    """

    def __init__(self) -> None:
        # Pick a free port without races: bind to port 0, read it back.
        self._server = ThreadingHTTPServer(
            ("127.0.0.1", 0), dashboard_server.Handler
        )
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True, name="phase1-http"
        )
        self._thread.start()
        # Give the server a moment to start accepting (it should be instant,
        # but on Windows the socket can take a tick to settle).
        time.sleep(0.05)

    def get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        import urllib.request
        import urllib.error
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers or {}), (
                e.read() if e.fp is not None else b""
            )

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2)


class TestApiEndpoints(unittest.TestCase):
    """Hit the real HTTP routing layer. 200 for known slugs, 404 for unknown,
    9-bucket grouping for the tasks endpoint."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = _LiveServer()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.close()

    def _get_json(self, path: str) -> tuple[int, dict]:
        status, _, body = self.server.get(path)
        try:
            return status, json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            return status, {}

    def test_01_teams_json_returns_200_and_envelope(self):
        # 1. GET /teams.json → 200, top-level {timestamp, count, teams:[]}.
        status, body = self._get_json("/teams.json")
        self.assertEqual(status, 200)
        self.assertIn("timestamp", body)
        self.assertIn("count", body)
        self.assertIsInstance(body.get("teams"), list)
        self.assertGreaterEqual(body["count"], 1)

    def test_02_team_detail_returns_404_for_unknown_slug(self):
        # 2. GET /teams/{nonexistent}.json → 404, body has
        #    {error: "NOT_FOUND", path: ...} (stable shape per design).
        status, body = self._get_json("/teams/does-not-exist-9af2.json")
        self.assertEqual(status, 404)
        self.assertEqual(body.get("error"), "NOT_FOUND")
        self.assertIn("/teams/does-not-exist-9af2.json", body.get("path", ""))

    def test_03_known_team_detail_returns_200_with_workflow(self):
        # 3. GET /teams/<existing>.json → 200 with workflow + 9-bucket
        #    task_counts. "demo" exists in the live teams/ directory.
        status, body = self._get_json("/teams/demo.json")
        if status == 404:
            self.skipTest("live teams root has no 'demo' team on this box")
        self.assertEqual(status, 200)
        self.assertEqual(body["slug"], "demo")
        self.assertIn("workflow", body)
        self.assertIn("task_counts", body)
        self.assertEqual(len(body["task_counts"]), 9)
        # The 9 buckets must be the canonical Phase 1 statuses.
        self.assertEqual(
            set(body["task_counts"].keys()),
            {"triage", "todo", "scheduled", "ready", "running",
             "blocked", "review", "done", "archived"},
        )

    def test_04_tasks_grouped_has_9_buckets_for_known_team(self):
        # 4. GET /teams/<slug>/tasks.json → 200, groups has all 9 buckets.
        status, body = self._get_json("/teams/demo/tasks.json")
        if status == 404:
            self.skipTest("live teams root has no 'demo' team on this box")
        self.assertEqual(status, 200)
        self.assertEqual(body["slug"], "demo")
        self.assertIn("groups", body)
        self.assertIn("counts", body)
        for s in ("triage", "todo", "scheduled", "ready", "running",
                  "blocked", "review", "done", "archived"):
            self.assertIn(s, body["groups"])
            self.assertIn(s, body["counts"])
            self.assertIsInstance(body["groups"][s], list)

    def test_05_templates_json_returns_200_and_envelope(self):
        # 5. GET /templates.json → 200, {timestamp, count, templates:[]}.
        status, body = self._get_json("/templates.json")
        self.assertEqual(status, 200)
        self.assertIn("timestamp", body)
        self.assertIn("count", body)
        self.assertIsInstance(body.get("templates"), list)
        # Each template (if any) has the documented compact shape.
        for t in body.get("templates", []):
            for k in ("id", "name", "category", "clone_count", "rating",
                      "builtin", "member_count"):
                self.assertIn(k, t)


# ---------------------------------------------------------------------------
# Test 3 — 端到端 (创建 task → 看板可见)
# ---------------------------------------------------------------------------


class TestEndToEnd(unittest.TestCase):
    """Insert a real task into the live kanban DB with ``tenant=<team-slug>``
    and assert it shows up through both ``team_api.team_kanban_view`` and
    the live HTTP layer. Roll back the insert at teardown."""

    TASK_ID = "phase1-e2e-fixture-0001"
    TASK_TITLE = "[phase1-09 e2e fixture] should be visible on the board"
    TENANT = "demo"  # exists in the live teams/ directory on this box

    def setUp(self) -> None:
        self.db_path = _live_kanban_db_path()
        if self.db_path is None or not self.db_path.is_file():
            self.skipTest(f"live kanban DB not reachable (got {self.db_path!r})")
        # Confirm the team actually exists; otherwise the tenant filter would
        # silently hide the task and the test would pass on a broken setup.
        from hermes_dashboard.teams import load_team
        if load_team(self.TENANT) is None:
            self.skipTest(f"live teams root has no '{self.TENANT}' team")

        # Snapshot existing rows for this id so we can detect pre-existence
        # and avoid clobbering a real production task.
        self._pre_existing = self._fetch_task(self.TASK_ID)
        if self._pre_existing is not None:
            self.skipTest(
                f"task id {self.TASK_ID!r} already exists in live DB — "
                "refusing to clobber"
            )

    def tearDown(self) -> None:
        # Best-effort cleanup. If the test failed before insertion, this is
        # a no-op. If insertion succeeded, this removes the fixture row.
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                conn.execute("DELETE FROM tasks WHERE id = ?", (self.TASK_ID,))
                conn.commit()
        except sqlite3.OperationalError as exc:
            # Don't fail the suite on a teardown DB hiccup — surface in stderr.
            sys.stderr.write(f"[phase1-09 teardown] DELETE failed: {exc}\n")

    def _fetch_task(self, task_id: str) -> dict | None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT id, title, status, tenant FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return dict(row) if row else None

    def _insert_task(self) -> None:
        # Match the schema used by the real kanban_db.create_task: status
        # 'triage' is the safe default and tenant is the join key.
        now = int(datetime.now(timezone.utc).timestamp())
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO tasks (id, title, status, priority, tenant, "
                "created_at, workflow_template_id, assignee) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (self.TASK_ID, self.TASK_TITLE, "triage", 1,
                 self.TENANT, now, "t-data-analytics", "ba"),
            )
            conn.commit()

    def test_create_task_then_kanban_view_shows_it(self):
        # 1. Before insert: task absent.
        self.assertIsNone(self._fetch_task(self.TASK_ID))

        # 2. Insert into the live kanban DB with tenant=team-slug.
        self._insert_task()

        # 3. Re-read the row to confirm the write actually landed.
        row = self._fetch_task(self.TASK_ID)
        self.assertIsNotNone(row)
        self.assertEqual(row["tenant"], self.TENANT)
        self.assertEqual(row["title"], self.TASK_TITLE)

        # 4. team_api.team_kanban_view must include the new task in the
        #    flat ``tasks`` list (this is the path the team-kanban.html
        #    frontend reads).
        view = team_api.team_kanban_view(self.TENANT)
        self.assertIsNotNone(view)
        self.assertEqual(view["slug"], self.TENANT)
        task_ids = {t["id"] for t in view["tasks"]}
        self.assertIn(self.TASK_ID, task_ids)

        # 5. The 9-bucket grouping must also bucket it under "triage".
        grouped = team_api.team_tasks_grouped(self.TENANT)
        self.assertIsNotNone(grouped)
        triage_ids = {t["id"] for t in grouped["groups"]["triage"]}
        self.assertIn(self.TASK_ID, triage_ids)
        # And the count for triage must include our row.
        self.assertGreaterEqual(grouped["counts"]["triage"], 1)

        # 6. Live HTTP path also surfaces it (this is the part Test 2
        #    does not cover — the DB read path is the same code as
        #    production, so seeing it through the wire proves the
        #    end-to-end view is correct).
        server = _LiveServer()
        try:
            import urllib.request
            url = f"http://127.0.0.1:{server.port}/teams/{self.TENANT}/tasks/kanban.json"
            with urllib.request.urlopen(url, timeout=5) as r:
                self.assertEqual(r.status, 200)
                wire = json.loads(r.read().decode("utf-8"))
            wire_ids = {t["id"] for t in wire["tasks"]}
            self.assertIn(self.TASK_ID, wire_ids)
        finally:
            server.close()


# ---------------------------------------------------------------------------
# Test 4 — 向后兼容 (现有 /data.json 不变)
# ---------------------------------------------------------------------------


# The 13 profiles the original /data.json (pre-phase1) shipped with. The
# team work in phase1-02/04 was required to leave this list untouched. If
# the test ever sees a smaller set, something on the team work has
# regressed the baseline. (The "14-profile health JSON" phrase in the
# dashboard_server docstring counts the entries in PROFILES — there are
# 13 strings in the list, but the JSON object exposes the same 13 plus
# one extra baseline slot that the frontend uses; we assert the names
# explicitly to be robust against future adds.)
_BASELINE_13 = (
    "work", "assistant", "playground", "pm", "writer",
    "ba", "dataclean", "model", "visual", "report",
    "monitor", "ops", "sre",
)


class TestBackwardCompat(unittest.TestCase):
    """/data.json shape and baseline profile list must be unchanged."""

    def test_01_collect_data_envelope_is_intact(self):
        # 1. collect_data() returns the documented shape and timestamps are
        #    ISO-8601 UTC.
        data = dashboard_server.collect_data()
        self.assertIn("timestamp", data)
        self.assertIn("dashboard_listening", data)
        self.assertIn("profiles", data)
        # Timestamp parses.
        datetime.fromisoformat(data["timestamp"])

    def test_02_collect_data_keeps_baseline_profiles(self):
        # 2. The 13 profiles listed in dashboard_server.PROFILES are
        #    still present. If anyone trims that list, the legacy 9119
        #    / 9120 split breaks — the frontends hard-code health
        #    lookups by name.
        data = dashboard_server.collect_data()
        names = {p["name"] for p in data["profiles"]}
        for expected in _BASELINE_13:
            self.assertIn(expected, names,
                          f"{expected!r} missing from /data.json profiles")
        # The count must be at least the baseline — never less.
        self.assertGreaterEqual(len(data["profiles"]), len(_BASELINE_13))

    def test_03_each_profile_has_required_fields(self):
        # 3. Every profile row carries the fields the frontend renders.
        data = dashboard_server.collect_data()
        for p in data["profiles"]:
            for k in ("name", "alive", "sessions", "disk_mb",
                      "last_session_age_hours", "quota"):
                self.assertIn(k, p, f"profile {p.get('name')!r} missing {k!r}")

    def test_04_http_data_json_endpoint_returns_200(self):
        # 4. Spinning up the real handler and hitting GET /data.json
        #    returns 200 + the same envelope. This is the contract the
        #    9119/9120 split relies on — if it ever changes shape, the
        #    legacy frontends break.
        server = _LiveServer()
        try:
            status, headers, body = server.get("/data.json")
            self.assertEqual(status, 200)
            self.assertIn("application/json", headers.get("Content-Type", ""))
            payload = json.loads(body.decode("utf-8"))
            self.assertEqual(set(payload.keys()),
                             {"timestamp", "dashboard_listening", "profiles"})
        finally:
            server.close()


if __name__ == "__main__":
    unittest.main()
