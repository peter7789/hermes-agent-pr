"""Unit tests for hermes_dashboard.teams — phase1-02 acceptance.

Covers load_team / list_teams / save_team / clone_from_template /
list_templates + the 4 dataclass serializers. Uses tmp_path so the
real D:/hermes-stack/data/teams is never touched.
"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Ensure src/ is on sys.path when run as `python tests/test_teams.py`.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

from hermes_dashboard import teams as teams_mod  # noqa: E402
from hermes_dashboard.teams import (  # noqa: E402
    Team,
    TeamMember,
    TeamTemplate,
    WorkflowStep,
    clone_from_template,
    list_teams,
    list_templates,
    load_team,
    save_team,
)


def _make_team(
    slug: str = "test-team",
    name: str = "Test Team",
    status: str = "active",
    home_sort: int = 0,
) -> Team:
    return Team(
        id="11111111-2222-3333-4444-555555555555",
        slug=slug,
        name=name,
        description="unit-test fixture",
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        created_by="tester",
        members=[
            TeamMember(profile="ba", role="业务分析师", order=1, is_lead=True),
            TeamMember(profile="dataclean", role="数据清洗", order=2),
        ],
        workflow={
            "start": "ba",
            "steps": [
                WorkflowStep(
                    key="ba", profile="ba", inputs_from=[], outputs_to=["dataclean"]
                ),
                WorkflowStep(
                    key="dataclean", profile="dataclean",
                    inputs_from=["ba"], outputs_to=[],
                ),
            ],
        },
        assets=["knowledge/test.md"],
        tools=["duckdb"],
        stats={"task_count": 5, "completed_count": 3, "blocked_count": 0,
               "sessions_total": 12, "last_active": None},
        status=status,
        template_id=None,
        template_version=None,
        home_sort=home_sort,
    )


def _write_template(tpl_dir: Path, tpl_id: str = "t-test") -> TeamTemplate:
    tpl = TeamTemplate(
        id=tpl_id,
        name="Test Template",
        description="unit-test template",
        category="data",
        member_template=[
            {"role": "BA", "profile_template": "default-data-ba", "is_lead": True},
            {"role": "Analyst", "profile_template": "default-data-analyst"},
        ],
        workflow_template={
            "start": "BA",
            "steps": [
                {"key": "BA", "profile": "default-data-ba",
                 "inputs_from": [], "outputs_to": ["Analyst"]},
                {"key": "Analyst", "profile": "default-data-analyst",
                 "inputs_from": ["BA"], "outputs_to": []},
            ],
        },
        clone_count=0,
        rating=0.0,
        builtin=True,
        author="tester",
        tags=["test"],
        icon="🧪",
    )
    payload = tpl.to_dict()
    path = tpl_dir / f"{tpl_id}.yaml"
    path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False),
                    encoding="utf-8")
    return tpl


class TestDataclassRoundTrip(unittest.TestCase):
    def test_team_member_round_trip(self):
        m = TeamMember(profile="work", role="Dev", order=3, is_lead=True)
        self.assertEqual(
            TeamMember.from_dict(m.to_dict()),
            m,
        )

    def test_workflow_step_round_trip(self):
        s = WorkflowStep(key="x", profile="work", inputs_from=["a"], outputs_to=["b"])
        self.assertEqual(WorkflowStep.from_dict(s.to_dict()), s)

    def test_team_round_trip_preserves_fields(self):
        team = _make_team()
        round_tripped = Team.from_dict(team.to_dict())
        self.assertEqual(round_tripped.id, team.id)
        self.assertEqual(round_tripped.slug, team.slug)
        self.assertEqual(round_tripped.members, team.members)
        self.assertEqual(round_tripped.workflow, team.workflow)
        self.assertEqual(round_tripped.status, team.status)
        self.assertEqual(round_tripped.home_sort, team.home_sort)

    def test_team_status_validation(self):
        with self.assertRaises(ValueError):
            Team(
                id="x", slug="x", name="x", description="",
                created_at="2026-06-17", created_by="x",
                members=[], workflow={"start": "", "steps": []},
                assets=[], tools=[], stats={}, status="deleted",
            )

    def test_template_category_validation(self):
        with self.assertRaises(ValueError):
            TeamTemplate(
                id="t", name="n", description="", category="unknown-cat",
                member_template=[], workflow_template={},
            )


class TestLoadSaveList(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self._temp_dir_name())
        self.addCleanup(self._cleanup)

    def _temp_dir_name(self) -> str:
        import tempfile
        return tempfile.mkdtemp(prefix="teams_test_")

    def _cleanup(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_load_team_missing_returns_none(self):
        # Acceptance: load_team('nonexistent') returns None, not raises.
        result = load_team("nonexistent", root=self.tmp)
        self.assertIsNone(result)

    def test_save_then_load_round_trips(self):
        team = _make_team(slug="data-analytics")
        save_team(team, root=self.tmp)
        loaded = load_team("data-analytics", root=self.tmp)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, team.id)
        self.assertEqual(loaded.members, team.members)
        self.assertEqual(loaded.workflow, team.workflow)

    def test_list_teams_skips_archived(self):
        save_team(_make_team(slug="active-a", home_sort=2), root=self.tmp)
        save_team(_make_team(slug="active-b", home_sort=1), root=self.tmp)
        save_team(_make_team(slug="archived-c", status="archived"), root=self.tmp)

        teams = list_teams(root=self.tmp)
        slugs = [t.slug for t in teams]
        self.assertIn("active-a", slugs)
        self.assertIn("active-b", slugs)
        self.assertNotIn("archived-c", slugs)
        # Sorted by home_sort
        self.assertEqual(teams[0].slug, "active-b")
        self.assertEqual(teams[1].slug, "active-a")

    def test_list_teams_empty_dir_returns_empty(self):
        self.assertEqual(list_teams(root=self.tmp), [])

    def test_invalid_slug_rejected(self):
        with self.assertRaises(ValueError):
            save_team(_make_team(slug="../escape"), root=self.tmp)


class TestTemplates(unittest.TestCase):
    def setUp(self):
        import shutil
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(prefix="teams_tpl_test_"))
        (self.tmp / "_templates").mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def test_list_templates_empty(self):
        self.assertEqual(list_templates(root=self.tmp), [])

    def test_list_templates_returns_all(self):
        _write_template(self.tmp / "_templates", "t-aaa")
        _write_template(self.tmp / "_templates", "t-bbb")
        tpls = list_templates(root=self.tmp)
        self.assertEqual([t.id for t in tpls], ["t-aaa", "t-bbb"])
        for t in tpls:
            self.assertEqual(t.category, "data")
            self.assertTrue(t.builtin)


class TestCloneFromTemplate(unittest.TestCase):
    def setUp(self):
        import shutil
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(prefix="teams_clone_test_"))
        (self.tmp / "_templates").mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def test_clone_creates_team(self):
        _write_template(self.tmp / "_templates", "t-data-analytics")
        team = clone_from_template("t-data-analytics", "my-team", "alice", root=self.tmp)

        self.assertEqual(team.slug, "my-team")
        self.assertEqual(team.created_by, "alice")
        self.assertEqual(team.status, "active")
        self.assertEqual(team.template_id, "t-data-analytics")
        self.assertEqual(len(team.members), 2)
        # First member is the lead
        self.assertTrue(team.members[0].is_lead)
        self.assertEqual(team.members[0].order, 1)
        # Workflow preserved
        self.assertEqual(team.workflow["start"], "BA")
        self.assertEqual(len(team.workflow["steps"]), 2)
        # On-disk file exists
        self.assertTrue((self.tmp / "my-team.yaml").exists())

    def test_clone_missing_template_raises(self):
        with self.assertRaises(FileNotFoundError):
            clone_from_template("t-does-not-exist", "x", "alice", root=self.tmp)

    def test_clone_duplicate_slug_raises(self):
        _write_template(self.tmp / "_templates", "t-x")
        clone_from_template("t-x", "dup", "alice", root=self.tmp)
        with self.assertRaises(FileExistsError):
            clone_from_template("t-x", "dup", "bob", root=self.tmp)

    def test_cloned_team_is_loadable(self):
        _write_template(self.tmp / "_templates", "t-y")
        clone_from_template("t-y", "loaded", "alice", root=self.tmp)
        loaded = load_team("loaded", root=self.tmp)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.created_by, "alice")
        self.assertEqual(loaded.template_id, "t-y")


class TestEnvOverride(unittest.TestCase):
    def test_env_var_overrides_default_root(self):
        import os
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="teams_env_test_"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        old = os.environ.get(teams_mod.TEAMS_ROOT_ENV)
        os.environ[teams_mod.TEAMS_ROOT_ENV] = str(tmp)
        try:
            save_team(_make_team(slug="env-team"), root=None)
            self.assertTrue((tmp / "env-team.yaml").exists())
        finally:
            if old is None:
                os.environ.pop(teams_mod.TEAMS_ROOT_ENV, None)
            else:
                os.environ[teams_mod.TEAMS_ROOT_ENV] = old


if __name__ == "__main__":
    unittest.main()
