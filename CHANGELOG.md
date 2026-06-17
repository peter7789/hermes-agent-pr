# Changelog

All notable changes to **Hermes Dashboard** (HTMS) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **项目定位**：HTMS = Hermes Team Management System。HTMS 把 Hermes 平台里
> "各自独立运行的 Profile"组合成**一支可以协作的 AI 团队**。
> 本文件聚焦**代码/产品状态**；细节见 [docs/RELEASE-NOTES-v0.1.0.md](docs/RELEASE-NOTES-v0.1.0.md)，
> 概念边界见 [docs/concepts/team.md](docs/concepts/team.md)（v0.1.0 缺失，待补）。

---

## [Unreleased]

### Planned
- v0.1.1 hotfix：PyYAML 依赖补齐；phase1-06/07/08 工作树 commit 到 main
- v0.2.0：完成 phase1-04（API 端点）、phase1-05（CLI 6 子命令）、phase1-09（E2E）
- TL 评审（phase1-tl-01）补齐

---

## [0.1.0] - 2026-06-17 · INITIAL RELEASE (pre-release)

> **⚠️ Pre-release 状态**：代码大部分就绪但**未合并到 main**。生产部署前
> 需完成 v0.1.1 hotfix。详见 [RELEASE-NOTES-v0.1.0.md](docs/RELEASE-NOTES-v0.1.0.md)。

### Added

#### TEAM 模块 — 🟡 数据层就绪 / API 未接
- `src/hermes_dashboard/teams.py`（417 行）：4 dataclass（`TeamMember` / `WorkflowStep` / `Team` / `TeamTemplate`）+ 5 函数（`load_team` / `list_teams` / `save_team` / `clone_from_template` / `list_templates`）
- YAML 持久化（`D:/hermes-stack/data/teams/{slug}.yaml` + `_templates/{id}.yaml`）
- 环境变量 `HERMES_TEAMS_ROOT` 覆盖默认 root
- `VALID_TEAM_STATUSES = (active, paused, archived)`
- 🚧 `import yaml` 缺依赖：需 `pip install PyYAML`

#### TEMPLATE 模块 — 🟡 3 内置模板就绪
- `D:/hermes-stack/data/teams/_templates/t-data-analytics.yaml`：ba → dataclean → model → visual → report
- `D:/hermes-stack/data/teams/_templates/t-software-dev.yaml`：pm → work → test → writer
- `D:/hermes-stack/data/teams/_templates/t-content-create.yaml`：writer + helper
- `VALID_TEMPLATE_CATEGORIES = (data, dev, content, product, ops)`
- ⚠️ 模板目录在仓外（`D:/hermes-stack/data/`），不入 git 追踪

#### WORKFLOW 模块 — 🟡 字段定义就绪
- `WorkflowStep` dataclass（key, profile, inputs_from, outputs_to）含 YAML 序列化
- 🚧 运行时派发引擎（拓扑序 / Kahn / DFS）：**v0.2.0**
- 🚧 DAG 可视化（React Flow, FR-WORKFLOW-03）：**v0.3.0**

#### TASK 模块 — 🟡 9 态 UI 就绪 / CRUD 端点未接
- `src/hermes_dashboard/static/team-kanban.html`（663 行）：横向 8 列 Kanban + filter bar + 10s 轮询
- 卡片字段：ID / title / priority / assignee / workflow_template_id；running 卡显示 worker+时长；blocked 卡显示 last_failure_error
- 9 态对齐 `kanban_db.VALID_STATUSES`
- 🚧 任务创建 / 评论 / 抢占端点：**v0.2.0**
- 🚧 拖拽改状态（SHOULD → MUST）：**v0.3.0**

#### DASH 模块 — 🟡 Tab 切换 + TeamCard + EmptyState 增量就绪
- `src/hermes_dashboard/static/dashboard.html` 增量：
  - 顶部 3 Tab 切换（Dashboard / Profile / Teams）
  - `.team-card` 组件（active/paused/archived 三态色 + hover transform）
  - `.empty-state` 富版组件（icon/title/desc/hint/ctas/compact 变体）
  - `renderEmptyState()` 通用 JS 函数
- 🚧 `/teams.json` 端点 404（phase1-04 未完成）
- ✅ `/data.json` `/quota.json` 向后兼容未破坏

#### AUTH 模块 — ✅ 沿用 v0，无变化
- 本地 cookie auth
- v2 RBAC 推迟到 Year 1 Q3

### Infrastructure
- `migrations/001_init.sql`（285 行）：12 张表 DDL（users, teams, team_members, team_templates, workflows, workflow_steps, tasks, runs, comments, attachments, assets, asset_bindings），全 `IF NOT EXISTS` 幂等
- ⚠️ 与 phase1-11 issue 描述偏差：issue 标 11 实体，DDL 落了 12（合并 assets+asset_bindings 会破坏 ER 多对多）
- `pyproject.toml` 加 `psycopg[binary]>=3.1`（uncommitted）
- 🚧 缺 `PyYAML` 依赖（导致 `teams.py` import 失败）
- `src/hermes_dashboard/static/team-detail.html`（780 行）：3 列布局（成员+DAG+资产 / 9 态柱图 / 最近任务）
- `docs/user/README.md`（10 KB）：含项目介绍、5 分钟快速开始、3 模板说明、6 CLI 命令、9 态看板、FAQ

### Tests
- `tests/test_teams.py`（282 行）：单元测试覆盖 5 函数 + 4 dataclass 序列化，使用 `tmp_path` 隔离真实 data 目录
- 🚧 `tests/test_team_phase1.py`（E2E 4 组）：**未完成**
- ⚠️ `pytest` 未在本环境验证（缺 `pytest` 包）

### Documentation
- `docs/PRD.md`（v1.0.0-rc.1，1038 行）：6 章节 + 84 FR
- `docs/design/DESIGN.md`：架构设计
- `docs/design/wireframes/README.md`：UI 线框
- `docs/design/issues/phase1-issues.json`（294 行）：13 issue 拆解 + execution_order
- `docs/AUDIT-REPORT.md`（v1.0.0，559 行）：进度审计
- `docs/KICKOFF-CORRECTION.md`（279 行）：开工状态修正
- `docs/RELEASE-NOTES-v0.1.0.md`（220 行）：本次发布说明
- `sprints/W1/KANBAN_BOARD.md`（200 行）：Sprint 看板 + 3 个 KICKOFF 经验坑
- 🚧 `docs/concepts/team.md`：**缺失**，phase1-10 未完成

### Known Limitations (v0.1.0 不修复)
- PyYAML 依赖缺失 → `teams.py` 不可用
- `/teams*.json` 端点不存在 → 前端 Teams Tab / 详情 / Kanban 全 404
- CLI 6 子命令未实装 → 文档承诺的命令用不了
- E2E 测试缺失 → 无回归保护
- TL 架构评审缺失 → 02/04/11 设计无人把关
- 9120 单线程 → 并发阻塞
- 性能压测未跑 → PRD §4 KPI 全部未验证

---

## 版本对照

| 版本 | 日期 | 主要变更 | 状态 |
|------|------|---------|------|
| **Unreleased** | — | v0.1.1 hotfix + v0.2.0 功能 | 计划 |
| **0.1.0** | 2026-06-17 | Phase 1 初始（团队 + 模板 + 任务看板 + DDL） | 🟡 pre-release |
| **0.0.0** | 2026-06-17 | 9120 dashboard v0 baseline（13 profile 静态展示） | ✅ shipped (commit 4ebd8f6 之前) |

---

[Unreleased]: #unreleased
[0.1.0]: #010---2026-06-17--initial-release-pre-release
