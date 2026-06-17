"""Entry point: ``python -m hermes_dashboard``.

Dispatch:
* ``python -m hermes_dashboard team <subcmd> ...``  →  :mod:`hermes_dashboard.team_cli`
* anything else  →  the dashboard server (:mod:`hermes_dashboard.dashboard_server`)

Keeping the server as the default preserves the long-standing
``python -m hermes_dashboard`` → "start the 9120 proxy" behaviour.
A new subcommand can be added by importing its ``main`` and registering
it on ``_SUBCOMMANDS``.
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

# Eagerly import subcommand modules so they self-register. The local
# import has to live next to the stdlib block (not at the bottom)
# so ruff's I001 is happy — the design intent is "any registered
# subcommand is loaded once, up front, before argv dispatch".
from . import team_cli as _team_cli  # noqa: E402,F401  (loaded for self-registration)

_server_py = Path(__file__).parent / "dashboard_server.py"

# Subcommand prefix → callable returning an int exit code.
_SUBCOMMANDS: dict[str, object] = {
    "team": _team_cli.main,
}


def _dispatch(argv: list[str]) -> int | None:
    """Return exit code if argv requests a subcommand, else None."""
    if not argv:
        return None
    head = argv[0]
    if head in {"-h", "--help"}:
        return None  # let the server (or subcommand) print its own help
    if head in _SUBCOMMANDS:
        fn = _SUBCOMMANDS[head]
        return int(fn(argv[1:]))
    return None


def main() -> None:
    argv = sys.argv[1:]
    rc = _dispatch(argv)
    if rc is not None:
        sys.exit(rc)
    # Default: run the dashboard server unchanged.
    runpy.run_path(str(_server_py), run_name="__main__")


if __name__ == "__main__":
    main()
