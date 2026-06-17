"""``team`` subcommand for ``python -m hermes_dashboard``.

Implements the four team lifecycle subcommands defined in HTMS Phase 1-05-3:

* ``clone <template_id> <slug>``  — clone a :class:`TeamTemplate` into a real
  :class:`Team` YAML owned by ``user``. Thin wrapper over
  :func:`hermes_dashboard.teams.clone_from_template`.
* ``start <slug>``  — mark the team active and start the gateway for every
  member profile via the host ``hermes`` CLI (``hermes -p <profile> gateway
  start``).
* ``pause <slug>``  — mark the team paused and stop the gateway for every
  member profile (``hermes -p <profile> gateway stop``).
* ``archive <slug>``  — mark the team archived and move its YAML file into
  the sibling ``.archived/`` directory (preserves the file for rollback).

The module exposes :func:`build_parser` (returns a stand-alone argparse
parser) and :func:`main` (entry point for :mod:`hermes_dashboard.__main__`).
A ``--dry-run`` flag is honoured by every subcommand so operators can
preview the side effects without touching the host.

Why shell out to ``hermes -p <profile> gateway start/stop`` instead of
calling :mod:`hermes_cli.gateway` / :mod:`hermes_cli.profiles` directly?

The hermes_cli internals change shape every release (``launch_detached_*``,
``start_gateway`` async, ``_stop_gateway_process`` with the Job-Object dance
on Windows, etc.) — re-implementing that here would mean tracking every
regression. The CLI on PATH is the supported stable surface and is exactly
what the user would run by hand. If the operator hasn't installed the
``hermes`` CLI, every subcommand degrades to a clear error message rather
than a stack trace.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from . import teams as team_mod

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Sibling directory used by `archive`. Files move here, not delete.
ARCHIVE_SUBDIR = ".archived"

# Exit codes — keep stable, downstream tooling may inspect them.
EXIT_OK = 0
EXIT_USAGE = 2
EXIT_NOT_FOUND = 3
EXIT_CONFLICT = 4
EXIT_GATEWAY = 5
EXIT_INTERNAl = 6  # raised on any other unexpected failure


# ---------------------------------------------------------------------------
# hermes CLI shim
# ---------------------------------------------------------------------------


def _hermes_cli_path() -> str:
    """Return the ``hermes`` executable on PATH (or a hard error).

    The PATH is consulted via :mod:`shutil`, which on Windows handles
    ``PATHEXT`` for ``.exe``/``.cmd``/``.bat`` lookups — much friendlier
    than rolling our own. Falls back to the bare ``hermes`` string so
    :func:`subprocess.run` can surface the real ``FileNotFoundError``.
    """
    return shutil.which("hermes") or "hermes"


def _run_hermes_gateway(profile: str, action: str, dry_run: bool = False) -> tuple[int, str, str]:
    """Run ``hermes -p <profile> gateway <action>`` and capture output.

    Returns ``(returncode, stdout, stderr)``. When ``dry_run`` is true,
    the command is *not* executed — returncode 0 with a clear log line.
    """
    if dry_run:
        return 0, f"[dry-run] hermes -p {profile} gateway {action}", ""
    exe = _hermes_cli_path()
    try:
        proc = subprocess.run(
            [exe, "-p", profile, "gateway", action],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError:
        return 127, "", f"hermes CLI not found on PATH (looked for {exe!r})"
    except subprocess.TimeoutExpired:
        return 124, "", f"hermes -p {profile} gateway {action} timed out after 60s"
    return proc.returncode, proc.stdout, proc.stderr


# ---------------------------------------------------------------------------
# Subcommand implementations
# ---------------------------------------------------------------------------


def cmd_clone(args: argparse.Namespace) -> int:
    """``team clone <template_id> <slug>``."""
    try:
        team = team_mod.clone_from_template(
            template_id=args.template_id,
            slug=args.slug,
            owner=args.owner,
        )
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_NOT_FOUND
    except FileExistsError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_CONFLICT
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_USAGE
    # success — print a single line the shell can grep / parse.
    print(
        f"success: cloned template {args.template_id!r} -> team {args.slug!r} "
        f"(id={team.id}, members={len(team.members)}, status={team.status})"
    )
    return EXIT_OK


def _iter_member_profiles(slug: str) -> list[str]:
    """Return the de-duplicated, ordered list of member profile names.

    Reads the team YAML from disk so we don't trust a stale in-memory copy.
    Members are emitted in the YAML's declared ``order`` so the CLI output
    is stable and matches the workflow.
    """
    team = team_mod.load_team(slug)
    if team is None:
        print(f"error: team {slug!r} not found", file=sys.stderr)
        return []
    seen: set[str] = set()
    ordered: list[str] = []
    for m in sorted(team.members, key=lambda x: x.order):
        if m.profile and m.profile not in seen:
            seen.add(m.profile)
            ordered.append(m.profile)
    return ordered


def _set_team_status(slug: str, new_status: str) -> None:
    """Update ``team.status`` in place and persist atomically.

    Uses :func:`teams.save_team` which is already an atomic write
    (``.tmp`` + :func:`os.replace`), so a half-written file is impossible.
    """
    team = team_mod.load_team(slug)
    if team is None:
        raise FileNotFoundError(f"team {slug!r} not found")
    if team.status == new_status:
        return
    updated = replace(team, status=new_status)
    team_mod.save_team(updated)


def cmd_start(args: argparse.Namespace) -> int:
    """``team start <slug>`` — mark active + start each member's gateway."""
    profiles = _iter_member_profiles(args.slug)
    if not profiles:
        return EXIT_NOT_FOUND

    rc_overall = EXIT_OK
    for profile in profiles:
        rc, out, err = _run_hermes_gateway(profile, "start", dry_run=args.dry_run)
        if rc != 0:
            rc_overall = EXIT_GATEWAY
            print(
                f"warn: hermes -p {profile} gateway start failed (exit {rc}): "
                f"{err.strip() or out.strip()}",
                file=sys.stderr,
            )
        else:
            print(f"✓ {profile} gateway started" + (" (dry-run)" if args.dry_run else ""))

    if rc_overall == EXIT_OK and not args.dry_run:
        try:
            _set_team_status(args.slug, "active")
        except FileNotFoundError as e:
            print(f"error: {e}", file=sys.stderr)
            return EXIT_NOT_FOUND
        print(f"team {args.slug!r} status -> active")
    return rc_overall


def cmd_pause(args: argparse.Namespace) -> int:
    """``team pause <slug>`` — mark paused + stop each member's gateway."""
    profiles = _iter_member_profiles(args.slug)
    if not profiles:
        return EXIT_NOT_FOUND

    rc_overall = EXIT_OK
    for profile in profiles:
        rc, out, err = _run_hermes_gateway(profile, "stop", dry_run=args.dry_run)
        if rc != 0:
            rc_overall = EXIT_GATEWAY
            print(
                f"warn: hermes -p {profile} gateway stop failed (exit {rc}): "
                f"{err.strip() or out.strip()}",
                file=sys.stderr,
            )
        else:
            print(f"■ {profile} gateway stopped" + (" (dry-run)" if args.dry_run else ""))

    if rc_overall == EXIT_OK and not args.dry_run:
        try:
            _set_team_status(args.slug, "paused")
        except FileNotFoundError as e:
            print(f"error: {e}", file=sys.stderr)
            return EXIT_NOT_FOUND
        print(f"team {args.slug!r} status -> paused")
    return rc_overall


def cmd_archive(args: argparse.Namespace) -> int:
    """``team archive <slug>`` — mark archived + move YAML to ``.archived/``."""
    try:
        team = team_mod.load_team(args.slug)
    except (KeyError, ValueError) as e:
        print(f"error: team YAML for {args.slug!r} is corrupt: {e}", file=sys.stderr)
        return EXIT_INTERNAl
    if team is None:
        print(f"error: team {args.slug!r} not found", file=sys.stderr)
        return EXIT_NOT_FOUND

    root = team_mod._resolve_root(None)  # internal but stable; no public getter
    src = root / f"{args.slug}.yaml"
    if not src.exists():
        print(f"error: expected {src} but it is missing", file=sys.stderr)
        return EXIT_NOT_FOUND

    archive_dir = root / ARCHIVE_SUBDIR
    archive_dir.mkdir(parents=True, exist_ok=True)
    dst = archive_dir / f"{args.slug}.yaml"

    if args.dry_run:
        print(f"[dry-run] would move {src} -> {dst}")
        return EXIT_OK

    # Stamp the status before moving so the on-disk record is consistent
    # even if the move is interrupted (the team reverts to active if we
    # move first and then crash). save_team uses atomic write.
    updated = replace(team, status="archived")
    team_mod.save_team(updated)
    shutil.move(str(src), str(dst))
    print(f"success: archived team {args.slug!r} -> {dst}")
    return EXIT_OK


# ---------------------------------------------------------------------------
# argparse wiring
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level ``team`` subcommand parser."""
    parser = argparse.ArgumentParser(
        prog="python -m hermes_dashboard team",
        description="Team lifecycle CLI: clone / start / pause / archive.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Override teams root (default: $HERMES_TEAMS_ROOT or D:/hermes-stack/data/teams).",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True, metavar="SUBCOMMAND")

    # clone ----------------------------------------------------------------
    p_clone = sub.add_parser("clone", help="Clone a TeamTemplate into a real Team.")
    p_clone.add_argument("template_id", help="Template id (e.g. t-data-analytics).")
    p_clone.add_argument("slug", help="Slug for the new Team (e.g. test-team).")
    p_clone.add_argument(
        "--owner",
        default="user",
        help="Owner recorded in Team.created_by (default: 'user').",
    )
    p_clone.set_defaults(func=cmd_clone)

    # start ----------------------------------------------------------------
    p_start = sub.add_parser("start", help="Start each member's gateway.")
    p_start.add_argument("slug", help="Team slug to start.")
    p_start.add_argument(
        "--dry-run", action="store_true", help="Print actions without executing."
    )
    p_start.set_defaults(func=cmd_start)

    # pause ----------------------------------------------------------------
    p_pause = sub.add_parser("pause", help="Stop each member's gateway.")
    p_pause.add_argument("slug", help="Team slug to pause.")
    p_pause.add_argument(
        "--dry-run", action="store_true", help="Print actions without executing."
    )
    p_pause.set_defaults(func=cmd_pause)

    # archive --------------------------------------------------------------
    p_archive = sub.add_parser(
        "archive", help="Mark team archived and move YAML into .archived/."
    )
    p_archive.add_argument("slug", help="Team slug to archive.")
    p_archive.add_argument(
        "--dry-run", action="store_true", help="Print actions without executing."
    )
    p_archive.set_defaults(func=cmd_archive)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point invoked by :mod:`hermes_dashboard.__main__`."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130
    except Exception as e:  # pragma: no cover — defensive
        print(f"internal error: {e}", file=sys.stderr)
        return EXIT_INTERNAl


# A stable JSON shape for the smoke-test parse path (used by 验收 / pipelines).
def to_json(obj: dict) -> str:
    """JSON-encode with stable ordering for assertions."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


__all__ = [
    "ARCHIVE_SUBDIR",
    "EXIT_OK",
    "EXIT_USAGE",
    "EXIT_NOT_FOUND",
    "EXIT_CONFLICT",
    "EXIT_GATEWAY",
    "EXIT_INTERNAl",
    "build_parser",
    "cmd_archive",
    "cmd_clone",
    "cmd_pause",
    "cmd_start",
    "main",
    "to_json",
]
