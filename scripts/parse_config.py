#!/usr/bin/env python
"""Print the parsed structure of `config.toml` from the project root.

Useful as:
  - a smoke test that the config file parses cleanly
  - a debug tool to see what the runtime config currently looks like
  - a starter template for code that wants to consume config.toml via stdlib
    `tomllib` (Python ≥ 3.11) or `tomli` (Python < 3.11 — add to
    `[project.dependencies]` if needed).

Usage:
    python scripts/parse_config.py
    python scripts/parse_config.py --path /path/to/config.toml

Exit codes:
    0 — parsed and printed OK
    1 — config file missing
    2 — config file is invalid TOML
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path


DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.toml"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--path",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"path to config.toml (default: {DEFAULT_CONFIG})",
    )
    args = parser.parse_args()

    path: Path = args.path
    if not path.exists():
        print(f"error: config file not found at {path}", file=sys.stderr)
        return 1

    try:
        with path.open("rb") as f:
            cfg = tomllib.load(f)
    except tomllib.TOMLDecodeError as exc:
        print(f"error: invalid TOML in {path}: {exc}", file=sys.stderr)
        return 2

    print(f"# Parsed {path}")
    print(f"# (showing top-level keys, then full structure)")
    print()
    print(f"sections: {sorted(cfg.keys())}")
    print()
    for section, body in cfg.items():
        print(f"[{section}]")
        if isinstance(body, dict):
            for key, value in body.items():
                print(f"  {key} = {value!r}")
        else:
            print(f"  {body!r}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())