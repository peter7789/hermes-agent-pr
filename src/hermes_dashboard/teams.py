"""Team and TeamTemplate data model for HTMS Phase 1.

Loads/saves teams and templates from YAML files on disk.

Layout (defaults — can be overridden via env or ``root`` arg)::

    D:/hermes-stack/data/teams/{slug}.yaml
    D:/hermes-stack/data/teams/_templates/{id}.yaml

The four dataclasses follow DESIGN.md §3.2 + §4.4.1. Five core functions:
``load_team``, ``list_teams``, ``save_team``, ``clone_from_template``,
``list_templates``. All functions are pure I/O — no DB, no network — so
the rest of the dashboard (9120 server, future CLI) can call them
synchronously without awaiting on async drivers.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

DEFAULT_TEAMS_ROOT = Path("D:/hermes-stack/data/teams")
TEAMS_ROOT_ENV = "HERMES_TEAMS_ROOT"


def _resolve_root(root: Path | None) -> Path:
    """Resolve the teams root directory.

    Order: explicit ``root`` arg > ``$HERMES_TEAMS_ROOT`` env > default.
    The directory is created (with ``_templates`` subdir) if missing so
    first-time reads don't fail.
    """
    if root is not None:
        chosen = Path(root)
    else:
        env = os.environ.get(TEAMS_ROOT_ENV)
        chosen = Path(env) if env else DEFAULT_TEAMS_ROOT
    chosen.mkdir(parents=True, exist_ok=True)
    (chosen / "_templates").mkdir(parents=True, exist_ok=True)
    return chosen


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

VALID_TEAM_STATUSES = ("active", "paused", "archived")
VALID_TEMPLATE_CATEGORIES = ("data", "dev", "content", "product", "ops")


@dataclass
class TeamMember:
    """A team member — references an existing Profile by name."""

    profile: str
    role: str
    order: int
    is_lead: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TeamMember:
        return cls(
            profile=str(data["profile"]),
            role=str(data["role"]),
            order=int(data.get("order", 0)),
            is_lead=bool(data.get("is_lead", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class WorkflowStep:
    """One node in the team workflow DAG."""

    key: str
    profile: str
    inputs_from: list[str] = field(default_factory=list)
    outputs_to: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowStep:
        return cls(
            key=str(data["key"]),
            profile=str(data["profile"]),
            inputs_from=[str(x) for x in data.get("inputs_from", []) or []],
            outputs_to=[str(x) for x in data.get("outputs_to", []) or []],
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Team:
    """A running team instance — a clone of a TeamTemplate owned by a user."""

    id: str
    slug: str
    name: str
    description: str
    created_at: str
    created_by: str
    members: list[TeamMember]
    workflow: dict[str, Any]  # {start: str, steps: list[WorkflowStep]}
    assets: list[str]
    tools: list[str]
    stats: dict[str, Any]
    status: str
    template_id: str | None = None
    template_version: str | None = None
    home_sort: int = 0

    def __post_init__(self) -> None:
        if self.status not in VALID_TEAM_STATUSES:
            raise ValueError(
                f"Team.status must be one of {VALID_TEAM_STATUSES}, got {self.status!r}"
            )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Team:
        team_raw = data.get("team") if isinstance(data, dict) and "team" in data else data
        if not isinstance(team_raw, dict):
            raise ValueError(f"Team YAML must be a mapping, got {type(team_raw).__name__}")
        members_raw = team_raw.get("members", []) or []
        workflow_raw = team_raw.get("workflow", {}) or {}
        steps_raw = workflow_raw.get("steps", []) or []
        return cls(
            id=str(team_raw["id"]),
            slug=str(team_raw["slug"]),
            name=str(team_raw["name"]),
            description=str(team_raw.get("description", "")),
            created_at=str(team_raw["created_at"]),
            created_by=str(team_raw.get("created_by", "user")),
            members=[TeamMember.from_dict(m) for m in members_raw],
            workflow={
                "start": str(workflow_raw.get("start", "")),
                "steps": [WorkflowStep.from_dict(s) for s in steps_raw],
            },
            assets=[str(x) for x in team_raw.get("assets", []) or []],
            tools=[str(x) for x in team_raw.get("tools", []) or []],
            stats=dict(team_raw.get("stats", {}) or {}),
            status=str(team_raw.get("status", "active")),
            template_id=team_raw.get("template_id"),
            template_version=team_raw.get("template_version"),
            home_sort=int(team_raw.get("home_sort", 0)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "team": {
                "id": self.id,
                "slug": self.slug,
                "name": self.name,
                "description": self.description,
                "created_at": self.created_at,
                "created_by": self.created_by,
                "members": [m.to_dict() for m in self.members],
                "template_id": self.template_id,
                "template_version": self.template_version,
                "workflow": {
                    "start": self.workflow.get("start", ""),
                    "steps": [s.to_dict() for s in self.workflow.get("steps", [])],
                },
                "assets": list(self.assets),
                "tools": list(self.tools),
                "stats": dict(self.stats),
                "status": self.status,
                "home_sort": self.home_sort,
            }
        }


@dataclass
class TeamTemplate:
    """A reusable team blueprint in the template marketplace."""

    id: str
    name: str
    description: str
    category: str
    member_template: list[dict[str, Any]]
    workflow_template: dict[str, Any]
    clone_count: int = 0
    rating: float = 0.0
    builtin: bool = False
    author: str = "system"
    tags: list[str] = field(default_factory=list)
    icon: str = ""

    def __post_init__(self) -> None:
        if self.category not in VALID_TEMPLATE_CATEGORIES:
            raise ValueError(
                f"TeamTemplate.category must be one of {VALID_TEMPLATE_CATEGORIES}, "
                f"got {self.category!r}"
            )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TeamTemplate:
        tpl_raw = (
            data.get("template") if isinstance(data, dict) and "template" in data else data
        )
        if not isinstance(tpl_raw, dict):
            raise ValueError(
                f"TeamTemplate YAML must be a mapping, got {type(tpl_raw).__name__}"
            )
        return cls(
            id=str(tpl_raw["id"]),
            name=str(tpl_raw["name"]),
            description=str(tpl_raw.get("description", "")),
            category=str(tpl_raw.get("category", "dev")),
            member_template=list(tpl_raw.get("member_template", []) or []),
            workflow_template=dict(tpl_raw.get("workflow_template", {}) or {}),
            clone_count=int(tpl_raw.get("clone_count", 0)),
            rating=float(tpl_raw.get("rating", 0.0)),
            builtin=bool(tpl_raw.get("builtin", False)),
            author=str(tpl_raw.get("author", "system")),
            tags=[str(x) for x in tpl_raw.get("tags", []) or []],
            icon=str(tpl_raw.get("icon", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "template": {
                "id": self.id,
                "name": self.name,
                "description": self.description,
                "category": self.category,
                "icon": self.icon,
                "member_template": list(self.member_template),
                "workflow_template": dict(self.workflow_template),
                "clone_count": self.clone_count,
                "rating": self.rating,
                "builtin": self.builtin,
                "author": self.author,
                "tags": list(self.tags),
            }
        }


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------


def _slug_to_path(slug: str, root: Path) -> Path:
    if not slug or "/" in slug or "\\" in slug or ".." in slug:
        raise ValueError(f"Invalid team slug: {slug!r}")
    return root / f"{slug}.yaml"


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        loaded = yaml.safe_load(f)
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ValueError(f"{path} did not parse to a mapping (got {type(loaded).__name__})")
    return loaded


def _write_yaml(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, allow_unicode=True, sort_keys=False, default_flow_style=False)


def load_team(slug: str, root: Path | None = None) -> Team | None:
    """Load a team by slug. Returns None if the YAML is absent (per acceptance)."""
    try:
        path = _slug_to_path(slug, _resolve_root(root))
    except ValueError:
        return None
    if not path.exists():
        return None
    return Team.from_dict(_read_yaml(path))


def list_teams(root: Path | None = None) -> list[Team]:
    """List all active teams (skip ``archived``). Sorted by ``home_sort`` then slug."""
    base = _resolve_root(root)
    teams: list[Team] = []
    for path in sorted(base.glob("*.yaml")):
        try:
            team = Team.from_dict(_read_yaml(path))
        except (KeyError, ValueError, yaml.YAMLError) as e:
            # Bad YAML shouldn't take down the dashboard; skip with a marker.
            print(f"[teams] skip {path.name}: {e}")
            continue
        if team.status == "archived":
            continue
        teams.append(team)
    teams.sort(key=lambda t: (t.home_sort, t.slug))
    return teams


def save_team(team: Team, root: Path | None = None) -> None:
    """Persist a Team to ``{root}/{slug}.yaml`` atomically."""
    base = _resolve_root(root)
    path = _slug_to_path(team.slug, base)
    tmp = path.with_suffix(path.suffix + ".tmp")
    _write_yaml(tmp, team.to_dict())
    os.replace(tmp, path)


def list_templates(root: Path | None = None) -> list[TeamTemplate]:
    """List all built-in + user TeamTemplates. Sorted by id."""
    base = _resolve_root(root)
    templates: list[TeamTemplate] = []
    tpl_dir = base / "_templates"
    if not tpl_dir.exists():
        return templates
    for path in sorted(tpl_dir.glob("*.yaml")):
        try:
            templates.append(TeamTemplate.from_dict(_read_yaml(path)))
        except (KeyError, ValueError, yaml.YAMLError) as e:
            print(f"[teams] skip template {path.name}: {e}")
            continue
    templates.sort(key=lambda t: t.id)
    return templates


def clone_from_template(
    template_id: str,
    slug: str,
    owner: str,
    root: Path | None = None,
) -> Team:
    """Clone a TeamTemplate into a real Team owned by ``owner``.

    The cloned Team is auto-assigned a fresh UUID, current ISO timestamp,
    status='active', and home_sort=0. ``member_template`` entries are
    expanded into ``TeamMember`` rows with sequential ``order`` values.
    Raises ``FileNotFoundError`` if the template doesn't exist and
    ``FileExistsError`` if a team with the same slug already exists.
    """
    base = _resolve_root(root)

    # 1. Load template
    tpl_path = base / "_templates" / f"{template_id}.yaml"
    if not tpl_path.exists():
        raise FileNotFoundError(f"Template not found: {template_id} (looked in {tpl_path})")
    template = TeamTemplate.from_dict(_read_yaml(tpl_path))

    # 2. Reject if slug already taken
    team_path = _slug_to_path(slug, base)
    if team_path.exists():
        raise FileExistsError(f"Team slug already exists: {slug} ({team_path})")

    # 3. Expand member_template → TeamMember list
    members: list[TeamMember] = []
    for idx, m_tpl in enumerate(template.member_template, start=1):
        if not isinstance(m_tpl, dict):
            continue
        members.append(
            TeamMember(
                profile=str(m_tpl.get("profile_template", m_tpl.get("profile", ""))),
                role=str(m_tpl.get("role", "")),
                order=int(m_tpl.get("order", idx)),
                is_lead=bool(m_tpl.get("is_lead", False)),
            )
        )

    # 4. Expand workflow_template.steps → WorkflowStep list
    raw_steps = (template.workflow_template or {}).get("steps", []) or []
    steps = [
        WorkflowStep(
            key=str(s.get("key", "")),
            profile=str(s.get("profile", s.get("key", ""))),
            inputs_from=[str(x) for x in s.get("inputs_from", []) or []],
            outputs_to=[str(x) for x in s.get("outputs_to", []) or []],
        )
        for s in raw_steps
        if isinstance(s, dict)
    ]
    workflow = {
        "start": str((template.workflow_template or {}).get("start", "")),
        "steps": steps,
    }

    # 5. Materialize the Team
    team = Team(
        id=str(uuid.uuid4()),
        slug=slug,
        name=template.name,
        description=template.description,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        created_by=owner,
        members=members,
        template_id=template.id,
        template_version="1.0",
        workflow=workflow,
        assets=[],
        tools=[],
        stats={
            "task_count": 0,
            "completed_count": 0,
            "blocked_count": 0,
            "sessions_total": 0,
            "last_active": None,
        },
        status="active",
        home_sort=0,
    )
    save_team(team, root=base)
    return team
