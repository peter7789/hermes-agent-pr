"""Tests for :mod:`hermes_dashboard.team_cli`.

These tests cover the four subcommands and their interaction with
:mod:`hermes_dashboard.teams`. The ``hermes`` CLI shim is monkey-patched
in-process so no real gateway is started/stopped, and a temporary
``HERMES_TEAMS_ROOT`` keeps the on-disk state isolated from the user's
real teams directory.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Make the package importable when pytest is run from the repo root.
_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "src"))

from hermes_dashboard import team_cli  # noqa: E402
from hermes_dashboard import teams as team_mod  # noqa: E402


def _make_template(root: Path, template_id: str = "t-fixture") -> Path:
    """Drop a minimal valid template YAML into ``_templates/``.

    Uses the same field names that :func:`teams.clone_from_template`
    reads (member_template entries with ``profile_template``).
    """
    tpl_dir = root / "_templates"
    tpl_dir.mkdir(parents=True, exist_ok=True)
    path = tpl_dir / f"{template_id}.yaml"
    path.write_text(
        """\
template:
  id: t-fixture
  name: Fixture Team
  description: A minimal fixture for CLI tests.
  category: dev
  member_template:
    - role: Lead
      profile_template: default-pm
      is_lead: true
      order: 1
    - role: Worker
      profile_template: default-work
      order: 2
  workflow_template:
    start: lead
    steps:
      - key: lead
        profile: default-pm
      - key: worker
        profile: default-work
        inputs_from: [lead]
""",
        encoding="utf-8",
    )
    return path


def _record_calls(log: list, *args, **kwargs):
    """Replacement for :func:`subprocess.run` that records invocations.

    Returns a fake CompletedProcess with rc=0 so the CLI treats the call
    as a success.
    """
    log.append((args, kwargs))
    return subprocess.CompletedProcess(
        args=args[0] if args else kwargs.get("args", []),
        returncode=0,
        stdout="",
        stderr="",
    )


class TeamCliTestBase(unittest.TestCase):
    """Common fixture: temp root, monkey-patched :func:`subprocess.run`."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="htms-cli-")
        self.root = Path(self._tmp.name)
        _make_template(self.root)
        self._env_patch = mock.patch.dict(
            os.environ, {team_mod.TEAMS_ROOT_ENV: str(self.root)}
        )
        self._env_patch.start()
        self._run_log: list = []
        # Patch subprocess.run at the team_cli module level (where it's used).
        self._run_patch = mock.patch.object(
            team_cli.subprocess, "run", side_effect=lambda *a, **k: _record_calls(self._run_log, *a, **k)
        )
        self._run_patch.start()

    def tearDown(self) -> None:
        self._run_patch.stop()
        self._env_patch.stop()
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# clone
# ---------------------------------------------------------------------------


class CloneTests(TeamCliTestBase):
    def test_clone_success(self):
        rc = team_cli.main(["clone", "t-fixture", "fixture-team"])
        self.assertEqual(rc, 0)
        # The team file must exist on disk.
        out = self.root / "fixture-team.yaml"
        self.assertTrue(out.exists())
        team = team_mod.load_team("fixture-team")
        self.assertIsNotNone(team)
        self.assertEqual(team.slug, "fixture-team")
        self.assertEqual(len(team.members), 2)
        self.assertEqual(team.status, "active")
        self.assertEqual(team.template_id, "t-fixture")

    def test_clone_unknown_template(self):
        rc = team_cli.main(["clone", "t-missing", "x"])
        self.assertEqual(rc, team_cli.EXIT_NOT_FOUND)

    def test_clone_duplicate_slug(self):
        team_mod.clone_from_template("t-fixture", "dup", owner="user")
        rc = team_cli.main(["clone", "t-fixture", "dup"])
        self.assertEqual(rc, team_cli.EXIT_CONFLICT)


# ---------------------------------------------------------------------------
# start / pause
# ---------------------------------------------------------------------------


class StartPauseTests(TeamCliTestBase):
    def setUp(self) -> None:
        super().setUp()
        team_mod.clone_from_template("t-fixture", "lifecycle", owner="user")

    def test_start_invokes_hermes_for_each_member(self):
        rc = team_cli.main(["start", "lifecycle"])
        self.assertEqual(rc, 0)
        # Two members in the fixture -> two hermes calls.
        actions = [c[0][0] for c in self._run_log]
        self.assertEqual(len(actions), 2)
        # The 5th element of each argv should be "start" (hermes -p X gateway start).
        # Format: [exe, -p, profile, gateway, action]
        # argparse passes the -p/profile as separate items.
        self.assertTrue(all(a[3] == "gateway" and a[4] == "start" for a in actions))
        self.assertIn("default-pm", " ".join(actions[0]))
        self.assertIn("default-work", " ".join(actions[1]))
        # Team status flipped to active.
        self.assertEqual(team_mod.load_team("lifecycle").status, "active")

    def test_pause_invokes_hermes_stop(self):
        rc = team_cli.main(["pause", "lifecycle"])
        self.assertEqual(rc, 0)
        actions = [c[0][0] for c in self._run_log]
        self.assertEqual(len(actions), 2)
        self.assertTrue(all(a[4] == "stop" for a in actions))
        self.assertEqual(team_mod.load_team("lifecycle").status, "paused")

    def test_start_dry_run_skips_hermes_and_status_change(self):
        rc = team_cli.main(["start", "lifecycle", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertEqual(self._run_log, [])  # no real subprocess calls
        # Status must NOT have changed.
        self.assertEqual(team_mod.load_team("lifecycle").status, "active")

    def test_start_missing_team(self):
        rc = team_cli.main(["start", "nope"])
        self.assertEqual(rc, team_cli.EXIT_NOT_FOUND)


# ---------------------------------------------------------------------------
# archive
# ---------------------------------------------------------------------------


class ArchiveTests(TeamCliTestBase):
    def test_archive_moves_file_to_subdir(self):
        team_mod.clone_from_template("t-fixture", "old", owner="user")
        src = self.root / "old.yaml"
        self.assertTrue(src.exists())
        rc = team_cli.main(["archive", "old"])
        self.assertEqual(rc, 0)
        # Source gone, archive present, status flipped.
        self.assertFalse(src.exists())
        archived = self.root / team_cli.ARCHIVE_SUBDIR / "old.yaml"
        self.assertTrue(archived.exists())
        loaded = team_mod.Team.from_dict(
            __import__("yaml").safe_load(archived.read_text(encoding="utf-8"))
        )
        self.assertEqual(loaded.status, "archived")
        # list_teams() skips archived so it must not return the team.
        self.assertNotIn("old", [t.slug for t in team_mod.list_teams()])

    def test_archive_missing_team(self):
        rc = team_cli.main(["archive", "ghost"])
        self.assertEqual(rc, team_cli.EXIT_NOT_FOUND)

    def test_archive_dry_run_does_not_move(self):
        team_mod.clone_from_template("t-fixture", "keep", owner="user")
        src = self.root / "keep.yaml"
        rc = team_cli.main(["archive", "keep", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertTrue(src.exists())


# ---------------------------------------------------------------------------
# argparser shape
# ---------------------------------------------------------------------------


class ParserShapeTests(unittest.TestCase):
    def test_help_lists_all_four_subcommands(self):
        parser = team_cli.build_parser()
        # Walk the dest=subcommand subparser actions.
        for action in parser._actions:  # type: ignore[attr-defined]
            if getattr(action, "choices", None):
                names = set(action.choices.keys())
                self.assertEqual(
                    names,
                    {"clone", "start", "pause", "archive"},
                    f"unexpected subcommand set: {names}",
                )
                return
        self.fail("parser has no subparsers")

    def test_clone_requires_two_positional_args(self):
        parser = team_cli.build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["clone", "only-one"])


if __name__ == "__main__":
    unittest.main()
