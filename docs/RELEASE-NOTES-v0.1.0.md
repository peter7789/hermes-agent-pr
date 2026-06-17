# HTMS v0.1.0 Release Notes

> **版本**：v0.1.0（初始发布 · pre-release）
> **日期**：2026-06-17
> **范围**：Phase 1 — 团队视角 + 任务看板
> **配套文档**：[PRD.md](./PRD.md) · [AUDIT-REPORT.md](./AUDIT-REPORT.md) · [phase1-issues.json](./design/issues/phase1-issues.json)

## TL;DR

Phase 1 **未达成可发布状态**。13 个 issue 中 **8 个有产出、4 个未完成、1 个未启动**；所有产出都还散落在 worker scratch 空间与未提交的工作树中，**没有任何 PR 合并到 main**。本文档如实记录现状，并明确列出阻断发布的问题与下一步动作。

## 1. 13 Issue 实际状态

| # | Issue | Assignee | 文件 | Commit | 单测 | 状态 |
|---|-------|----------|------|--------|------|------|
| 00 | Git 基线 | work | — | `4ebd8f6` ✅ | — | ✅ **DONE** |
| 01 | Epic 拆解 | pm | `phase1-issues.json` (294 行) | `4ebd8f6` ✅ | — | ✅ **DONE** |
| 02 | teams.py 数据模型 | work | `src/hermes_dashboard/teams.py` (417 行) | ❌ 未提交 | `tests/test_teams.py` (282 行) — **未跑** | 🟡 产出就绪，未合 |
| 11 | PG DDL | work | `migrations/001_init.sql` (285 行) | ❌ 未提交 | — | 🟡 产出就绪，未合 |
| 03 | 3 个 TeamTemplate | dev-2 | `data/teams/_templates/t-*.yaml` ×3 | ❌ data/ 在仓库外 | — | 🟡 产出就绪，未合 |
| 05 | CLI 6 子命令 | dev-2 | ❌ `cli.py` 不存在 | ❌ 分支无提交 | — | 🔴 **未完成** |
| 04 | 5 个 Team 端点 | work | ⚠️ `dashboard_server.py` 未追加 /teams 路由 | ❌ 未提交 | — | 🔴 **未完成** |
| 06a | Teams Tab 切换 | dev-2 | `dashboard.html` 增量（unstaged） | ❌ 未提交 | — | 🟡 产出就绪，未合 |
| 06b | TeamCard 组件 | work | `dashboard.html` 内（unstaged） | ❌ 未提交 | — | 🟡 产出就绪，未合 |
| 06c | EmptyState 组件 | work | `dashboard.html` 内（unstaged） | ❌ 未提交 | — | 🟡 产出就绪，未合 |
| 07 | team-detail.html | dev-2 | `static/team-detail.html` (780 行) | `68f1bb4` (branch) | — | 🟡 分支就绪，未合 |
| 08 | team-kanban.html | dev-2 | `static/team-kanban.html` (663 行) | ❌ 未追踪 | — | 🟡 产出就绪，未合 |
| 09 | E2E 测试 | test | ❌ `test_team_phase1.py` 不存在（仅有 `test_teams.py` 单测） | ❌ 未提交 | — | 🔴 **未完成** |
| 10 | 用户文档 | writer | `docs/user/README.md` (✅) · `docs/concepts/team.md` (❌ 缺失) | ❌ 未提交 | — | 🟠 **半完成** |
| tl-01 | 架构评审 | tl | ❌ 无评审记录 | n/a | n/a | 🔴 **未启动** |

**图例**：✅ Done · 🟡 代码就绪未合 · 🟠 部分完成 · 🔴 未完成/未启动

## 2. 各 Task 实际产出明细

### 2.1 phase1-00 Git baseline — ✅
- **commit**：`4ebd8f6 docs: kickoff baseline — PRD + DESIGN + AUDIT + workflow improvements`
- **文件**：11 个文档全部入仓
- **可验证**：`git log --oneline | grep 4ebd8f6` 命中

### 2.2 phase1-01 Epic 拆解 — ✅
- **文件**：`docs/design/issues/phase1-issues.json`（294 行）
- **产出**：13 个 issue 卡片 + execution_order + 44.5h 估算 + 双线分工
- **配套**：`sprints/W1/KANBAN_BOARD.md`（200 行，3 个 KICKOFF 经验坑记录）

### 2.3 phase1-02 Team 数据模型 — 🟡
- **文件**：`src/hermes_dashboard/teams.py` (417 行)
- **结构**：4 dataclass（`TeamMember` / `WorkflowStep` / `Team` / `TeamTemplate`）+ 5 函数（`load_team` / `list_teams` / `save_team` / `clone_from_template` / `list_templates`）
- **单测**：`tests/test_teams.py` (282 行)，覆盖 load/save/list/clone + 4 dataclass 序列化，使用 `tmp_path` 隔离真实 `D:/hermes-stack/data/teams`
- **🚨 阻断 bug**：`import yaml` — `pyproject.toml` 的 `dependencies` 缺少 `PyYAML`，当前 `from hermes_dashboard import teams` 直接报 `ModuleNotFoundError`
- **修复**：`pyproject.toml` 加 `PyYAML>=6.0`；或把 yaml I/O 替换为 `tomllib`（toml 是 stdlib 3.11+）

### 2.4 phase1-11 PostgreSQL DDL — 🟡
- **文件**：`migrations/001_init.sql` (285 行)
- **结构**：12 张表（users, teams, team_members, team_templates, workflows, workflow_steps, tasks, runs, comments, attachments, assets, asset_bindings），全 `IF NOT EXISTS` 幂等
- **⚠️ 与 issue 描述偏差**：issue 标 11 实体，DDL 落了 12 张（DDL 头部注释解释了为什么不能合并 assets+asset_bindings — 会破坏 PRD §5.1 ER 的多对多关系）。建议 issue body 跟 DDL 同步改
- **依赖**：`pyproject.toml` 已加 `psycopg[binary]>=3.1`（unstaged）
- **未验证**：本机 `PGPASSWORD=mypass7789 psql -h 127.0.0.1 -U root -d htms -f migrations/001_init.sql` 实际未跑

### 2.5 phase1-03 TeamTemplate YAML — 🟡
- **文件**：
  - `D:/hermes-stack/data/teams/_templates/t-data-analytics.yaml` (72 行) — ba→dataclean→model→visual→report
  - `D:/hermes-stack/data/teams/_templates/t-software-dev.yaml` (65 行) — pm→work→test→writer
  - `D:/hermes-stack/data/teams/_templates/t-content-create.yaml` (48 行)
- **注意**：路径在 `D:/hermes-stack/data/teams/` 而**非仓库内** — 不入 git 追踪，部署需手动同步
- **未验证**：`teams.list_templates()` 实际未跑（受 phase1-02 PyYAML bug 阻塞）

### 2.6 phase1-04 dashboard_server.py 5 端点 — 🔴
- **未完成**：`src/hermes_dashboard/dashboard_server.py` (407 行) 仍是 v0 基线，**未追加 /teams 路由**
- **影响**：前端 `dashboard.html` 调到 `/teams.json` 会 404
- **Kanban 状态**：`t_ccbe8230` (phase1-04) running 中

### 2.7 phase1-05 CLI 6 子命令 — 🔴
- **未完成**：`src/hermes_dashboard/cli.py` 不存在
- **分支**：`feature/phase1-05-cli` 在 main 上**没有领先 commit**（空的）
- **拆解记录**：实际 Kanban 把它切成 3 个子任务（`phase1-05-1` 框架已 done、`phase1-05-2` list/show running、`phase1-05-3` clone/start/pause/archive running），所以 issue 的"6 子命令"在 Kanban 里是 3 张卡
- **影响**：writer 文档里写的 6 个 CLI 命令（`hermes team list/show/clone/start/pause/archive`）目前一条都用不了

### 2.8 phase1-06a/b/c Teams Tab + TeamCard + EmptyState — 🟡
- **文件**：`src/hermes_dashboard/static/dashboard.html`（unstaged 工作树）
- **diff 概要**：
  - 新增 `.tabs` / `.tab.active` / `.tab-panel` 容器
  - 新增 3 个面板（Dashboard / Profile / Teams）
  - 新增 `.team-card` 基础样式（含 active/paused/archived 状态色）
  - 新增 `.empty-state` 富版样式（icon/title/desc/hint/ctas）
  - JS：`renderEmptyState()` 通用函数
- **未验证**：浏览器实测未做（6c 的 Kanban 备注里写"浏览器实测 3 处 EmptyState 正确渲染"，但本机没复现）

### 2.9 phase1-07 team-detail.html — 🟡
- **文件**：`src/hermes_dashboard/static/team-detail.html` (780 行)
- **commit**：`68f1bb4 feat(static): add team-detail.html for /teams/{slug}` 在 `feature/phase1-07-team-detail` 分支
- **结构**：topbar + 状态 stats 条 + 3 列布局（成员+DAG+资产 / 9 态柱图 / 最近任务）
- **占位数据**：内置 `data-analytics` / `software-dev` 两个 slug 的 mock 数据
- **自检**：commit message 写"JSDOM 14/14 + not-found 4/4 通过"

### 2.10 phase1-08 team-kanban.html — 🟡
- **文件**：`src/hermes_dashboard/static/team-kanban.html` (663 行)
- **状态**：在 `main` 的未追踪文件（??）— 还未 add
- **结构**：横向 8 列 Kanban + filter bar + 10s 轮询

### 2.11 phase1-09 E2E 测试 — 🔴
- **未完成**：`tests/test_team_phase1.py` 不存在
- **替代**：`tests/test_teams.py` 是 phase1-02 的**单元测试**（282 行），**不是** E2E
- **Kanban 状态**：`t_ccbe8230` (phase1-09) running 中

### 2.12 phase1-10 用户文档 — 🟠
- **完成**：`docs/user/README.md` (10388 字节) — 含项目介绍、5 分钟快速开始、3 模板说明、6 CLI 命令、9 态看板、FAQ
- **缺失**：`docs/concepts/team.md`（目录为空）
- **Kanban 状态**：`t_7fbc26f4` (phase1-10-r4) running 中

### 2.13 phase1-tl-01 架构评审 — 🔴
- **未启动**：无任何 review comment
- **Kanban 状态**：`t_ed22fd2e` (phase1-tl-01-r2) running，但实际未产出

## 3. 已知限制（v0.1.0 不修复，v0.2.0 处理）

| 限制 | 影响 | 优先级 |
|------|------|--------|
| **PyYAML 缺依赖** | `teams.py` 不可用，所有依赖它的功能（CLI、API、模板）都跑不起来 | **P0** |
| **无 /teams 路由** | 前端 Teams Tab / 详情页 / Kanban 全 404 | **P0** |
| **CLI 缺失** | 文档承诺的 6 命令一条都不可用 | **P0** |
| **E2E 缺失** | 无回归保护，重构风险高 | **P1** |
| **TL 评审缺失** | phase1-02/04/11 的 P0 设计问题无人把关（参见 AUDIT §2.3） | **P0** |
| **dashboard 单线程** | 9120 stdlib http.server 一次只服务一个请求，并发场景会阻塞 | **P1** |
| **端点不全** | task 详情 / 任务创建 / 任务评论端点未实现（仅看板展示） | **P1** |
| **未做性能压测** | PRD §4 承诺的 LCP P95 ≤ 1.5s / TPS ≥ 200 / API P99 ≤ 500ms 全部未测 | **P1** |
| **多 team 共享 profile** | `clone_from_template` 没有引用计数去重，N 个 team 克隆会启 N 套 gateway | **P2** |
| **归档与冷存储** | `archive` 子命令存在但 .archived/ 迁移逻辑未实装（受 phase1-05-3 blocking） | **P2** |

## 4. 升级路径到 v0.2.0

**短期（v0.1.0 → v0.1.1 hotfix，目标 D+3）**
1. `pyproject.toml` 补 `PyYAML>=6.0`，同步锁文件
2. 把 phase1-06a/b/c 的 dashboard.html diff commit 到 main
3. 把 `feature/phase1-07-team-detail` 合到 main
4. 把 `team-kanban.html` add + commit
5. 把 `tests/test_teams.py` add + commit
6. 跑通 `pytest tests/`，修复任何 failure

**中期（v0.2.0，2 周内）**
1. 完成 phase1-04（5 个端点 + 404 处理）
2. 完成 phase1-05（CLI 6 子命令）
3. 完成 phase1-09（E2E 4 组）
4. 完成 phase1-10（补 `concepts/team.md`）
5. tl-01 完成 02/04/11 三 PR 评审，至少 1 个 approve
6. CI 加 ruff + mypy gate，PR 必须过

**长期（v0.3.0 - v1.0，季度节奏）**
- 多 team 共享 profile 策略
- 拖拽看板（phase1-08 SHOULD → MUST）
- DAG 可视化（FR-WORKFLOW-03）
- FastAPI 替换 stdlib http.server（PRD §4.4.1）
- 性能压测达标 / 备份 RPO RTO / 审计日志 / 数据脱敏

## 5. 模块状态总览（CHANGELOG 摘要）

| 模块 | v0 状态 | v0.1.0 状态 | 说明 |
|------|---------|-------------|------|
| **TEAM** | 无 | 🟡 数据模型就绪，端点未接 | 4 dataclass + 5 函数，但 API 路由缺失 |
| **TEMPLATE** | 无 | 🟡 3 内置模板就绪 | YAML 在 data/ 仓外 |
| **WORKFLOW** | 无 | 🟡 字段定义就绪，执行引擎未做 | 仅 dataclass，运行时派发逻辑待 v0.2 |
| **TASK** | DB 9 态机 | 🟡 9 态 Kanban UI 就绪，CRUD 端点缺 | team-kanban.html 已落，API 未接 |
| **DASH** | 9120 Profile grid | 🟡 Tab 切换 + TeamCard + EmptyState 增量就绪 | 全部 unmerged |
| **AUTH** | 本地 cookie | ✅ 沿用无变化 | v2 RBAC 推迟到 Year 1 Q3 |

## 6. 升级/安装说明（给真要试用 v0.1.0 的人）

> **警告**：当前 v0.1.0 处于"代码就绪未合"状态，**不建议生产使用**。

如果只是要本地看 UI：
```bash
cd D:/hermes-stack/repo/hermes-dashboard
# 1) 装依赖（注意 PyYAML 还没在 pyproject 里）
pip install -e ".[dev]" PyYAML
# 2) 启动 dashboard（仍然是 v0 的 9120，没有 /teams 路由）
PYTHONPATH=src python -m hermes_dashboard --port 9120
# 3) 浏览器看
#    http://127.0.0.1:9120/static/dashboard.html  ← 新的 tab 切换在这里
#    http://127.0.0.1:9120/static/team-detail.html ← 详情页（占位数据）
#    http://127.0.0.1:9120/static/team-kanban.html ← 看板（占位数据）
#    http://127.0.0.1:9120/teams.json  ← ⚠️ 404
```

要跑单测：
```bash
cd D:/hermes-stack/repo/hermes-dashboard
pip install pytest
PYTHONPATH=src pytest tests/test_teams.py -v
```

要执行 PG DDL：
```bash
PGPASSWORD=mypass7789 psql -h 127.0.0.1 -U root -d postgres -c "CREATE DATABASE htms;"
PGPASSWORD=mypass7789 psql -h 127.0.0.1 -U root -d htms -f migrations/001_init.sql
```

## 7. PR 清单（待 PO 决策是否合并）

> **未自动合并** —— 按 body 要求列给 PO。

| 分支 / 文件 | 关联 issue | 评审状态 | 建议 |
|-------------|-----------|---------|------|
| `feature/phase1-07-team-detail` (commit 68f1bb4) | phase1-07 | 未评审 | **等 tl-01 完成后合** |
| `main` 工作树 untracked: `migrations/001_init.sql`, `src/hermes_dashboard/teams.py`, `src/hermes_dashboard/static/team-kanban.html`, `tests/test_teams.py` | phase1-02/11/08 | 未评审 | **建议先建 PR 而非直接 push** |
| `main` 工作树 uncommitted: `pyproject.toml` (psycopg), `dashboard.html` (Tab/TeamCard/EmptyState) | phase1-06a/06b/06c/11 | 未评审 | **同上** |
| `D:/hermes-stack/data/teams/_templates/*.yaml` | phase1-03 | n/a（仓外） | **建议改 teams.py 支持仓库内 templates 目录** |

## 8. 致谢与署名

- **PM / Issue 拆解**：pm profile
- **Backend (teams.py / DDL / API 端点)**：work profile
- **Data (Templates)**：dev-2 profile
- **Frontend (Tab / TeamCard / EmptyState / detail / kanban)**：work + dev-2
- **Test (unit)**：work profile
- **Writer (user README)**：writer profile
- **TL 评审**：🔴 未完成

---

**本文档维护者**：pm profile · **下次更新**：v0.1.1 hotfix 完成后
