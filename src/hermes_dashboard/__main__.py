"""Entry point: ``python -m hermes_dashboard``.

Invokes :mod:`hermes_dashboard.dashboard_server` as ``__main__`` via
:func:`runpy.run_path`, so the source file remains unchanged apart from
the path-constant update documented in the spec.
"""

from pathlib import Path
import runpy

_server_py = Path(__file__).parent / "dashboard_server.py"
runpy.run_path(str(_server_py), run_name="__main__")
