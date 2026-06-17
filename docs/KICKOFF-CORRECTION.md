---
type: status-report
title: HTMS 开工状态修正报告
created: 2026-06-17 16:43
status: critical
related: [PRD.md, AUDIT-REPORT.md, phase1-issues.json]
---

# HTMS 开工状态修正报告

> **触发**：执行"安排产品开发团队正式开始开发实施"时发现
> **严重度**：🔴 P0 — 派单策略需重大修订

---

## 1. 关键发现

### 1.1 PRD / AUDIT 报告中的误判

之前 PRD 和 AUDIT-REPORT.md 都基于"9120 dashboard 是外部已有服务"的假设。**这是错的**。

| 我之前的描述 | 实际情况 |
|------------|---------|
| "9120 dashboard 已实现 Profile 隔离+持久化" | ✅ 但 9120 **就是**本项目 (`src/hermes_dashboard/`) |
| "代码 0 行 / 0 个 SQL DDL" | ❌ 实际 **510 行 Python + 167 行 HTML + 35 行 YAML** |
| "0 个测试" | ❌ 有 `tests/test_smoke.py`（2 用例）|
| "无 CI/CD" | ❌ 有 `.github/workflows/test.yml`（3 个 Python 版本矩阵）|
| "无 pre-commit" | ❌ 有 `.pre-commit-config.yaml`（ruff + 标准 hooks）|
| "无 PG 集成方案" | ❌ 有 `config.toml`（PG 已配）+ `[database]` 段注释完整 |
| "FastAPI 后端"（PRD §4.4.1） | ⚠️ 当前实现是 **stdlib http.server**，FastAPI 是 v2 演进 |
| "缺 pyproject.toml/ruff/mypy" | ❌ 全部已有 |

### 1.2 实际项目结构

```
D:/hermes-stack/repo/hermes-dashboard/
├── .editorconfig              ← 跨 IDE 编辑规范
├── .git/                      ← Git 仓库（main 分支）
├── .github/workflows/test.yml ← CI（Python 3.10/3.11/3.12 矩阵）
├── .gitignore
├── .pre-commit-config.yaml    ← pre-commit（ruff + 标准 hooks）
├── CLAUDE.md                  ← AI 编码行为准则（**项目已有**）
├── LICENSE                    ← MIT
├── README.md                  ← 项目主页说明
├── config.toml                ← 实际配置（gitignored）
├── config.toml.example        ← 配置模板（已 commit）
├── docs/                      ← PRD/DESIGN/wireframes/issues/audit
├── migrations/                ← 空目录（待 phase1-11 落 DDL）
├── pyproject.toml             ← 包定义 + ruff + mypy 配置
├── scripts/parse_config.py    ← stdlib tomllib 配置调试工具
├── sprints/                   ← 空目录（待 Sprint W1）
├── src/hermes_dashboard/
│   ├── __init__.py            ← 版本号
│   ├── __main__.py            ← python -m 入口
│   ├── dashboard_server.py    ← 9120 stdlib http.server（407 行）
│   └── static/
│       ├── chat-fixed.html    ← patched chat UI
│       └── dashboard.html     ← 13-profile grid UI
└── tests/
    ├── __init__.py
    └── test_smoke.py          ← 包导入 smoke test
```

### 1.3 当前 9120 服务进程

```
PID 19076: python -m hermes_dashboard
路径: C:\Users\Administrator\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe
启动方式: 估计是 systemd / 计划任务 / 手动
```

---

## 2. AUDIT-REPORT.md 需要修订的内容

### 2.1 误判清单（已发现 12 处）

| 位置 | 原描述 | 修正 |
|------|--------|------|
| §1.1 文档交付审计 · M-DASH-01 | "✅ Done（9120 已实现）" | ✅ 正确（9120 就是本项目） |
| §1.2 模块逐项审计 · M-DASH-01 | "✅ Done（9120 已实现），无需改动" | ⚠️ 9120 是本项目，扩 Team Tab 就是在本项目加 |
| §1.2 · M-AUTH-01 | "✅ Done，沿用本地" | ✅ 正确 |
| §1.3 技术指标 · Dashboard LCP | "9120 当前为单页 HTML" | ✅ 正确（dashboard.html） |
| §1.3 · API RT P99 | "FastAPI 性能基线 50ms" | ❌ **当前是 stdlib http.server**，无 FastAPI |
| §1.3 · SLA Dashboard | "当前 9120 为 best-effort" | ✅ 正确 |
| §1.3 · 备份 RPO/RTO | "缺 backup.sh + cron" | ✅ 正确（确实没有） |
| §1.3 · 审计日志 | "FastAPI middleware 未加" | ⚠️ **是 stdlib**，需在 BaseHTTPRequestHandler 加 |
| §1.4 · BC-01 Step 8 | "POST /api/teams/clone 未确认鉴权" | ⚠️ **API 路径需修订**：应改为 `/teams` 资源下 |
| §2.2 性能 · API 端点 | "FastAPI 性能基线" | ❌ 应改为 stdlib http.server 基线 |
| §3.1 Phase 1 调整 · phase1-04 | "web_server.py 5 个端点" | ⚠️ 应改为 **dashboard_server.py 加 do_GET 处理** |
| §3.1 · phase1-06a/06b/06c | "前端 TeamView" | ✅ 正确（dashboard.html 是 static，扩即可）|
| §5.2.2 Python 规范 | "PEP 8 + Black" | ⚠️ **当前是 ruff**（pyproject.toml 已配），应改为 ruff |
| §5.2.4 DB 规范 | "用 Alembic" | ⚠️ 可保留 Alembic 作为建议 |

### 2.2 派单策略重大修正

#### 原 phase1-issues.json 的"问题"

```json
{
  "phase1-02": "[Backend] 新建 hermes_cli/teams.py 数据模型",
  "phase1-04": "[Backend] 在 web_server.py 添加 /teams.json 等 5 个端点",
  ...
}
```

**问题**：
1. **不存在** `hermes_cli/teams.py` —— 应该建在 `src/hermes_dashboard/teams.py`
2. **不存在** `web_server.py` —— 应该改 `src/hermes_dashboard/dashboard_server.py`
3. **FastAPI 假设不成立** —— 当前 stdlib http.server，添加路由用 `do_GET` if-elif
4. **没用 pyproject.toml** —— 应该 `pip install -e ".[dev]"` 而非裸跑
5. **CI 路径需对应** —— GitHub workflow 在 `.github/workflows/test.yml`

---

## 3. 修正后的 Phase 1 派单策略

### 3.1 新文件路径约定

```
HTMS 项目根: D:/hermes-stack/repo/hermes-dashboard/
代码包:       src/hermes_dashboard/
测试:         tests/
迁移:         migrations/
Sprint:       sprints/W1/ ...
```

### 3.2 修正后的 11 个 issue（按依赖顺序）

| ID | 任务 | Owner | 文件位置 | 工时 |
|----|------|-------|---------|------|
| **phase1-00** | Git 基线 commit | work | 根 | 0.5h |
| **phase1-02** | Team 数据模型 | work | `src/hermes_dashboard/teams.py` (新建) | 4h |
| **phase1-11** | PG DDL（11 实体）| work | `migrations/001_init.sql` | 4h |
| **phase1-03** | 3 个 TeamTemplate YAML | dev-2 | `data/teams/_templates/*.yaml` | 2h |
| **phase1-05** | `hermes-dashboard team` CLI | dev-2 | `src/hermes_dashboard/cli.py`（新建）| 4h |
| **phase1-04** | dashboard_server.py 加 5 端点 | work | `src/hermes_dashboard/dashboard_server.py` | 6h |
| **phase1-06a** | dashboard.html 加 Tab | dev-2 | `src/hermes_dashboard/static/dashboard.html` | 2h |
| **phase1-06b** | TeamCard 组件 | work | 同上 | 3h |
| **phase1-06c** | EmptyState 组件 | work | 同上 | 2h |
| **phase1-07** | 团队详情页 `/teams/{slug}` | dev-2 | `static/team-detail.html` (新建) | 6h |
| **phase1-08** | 9 态 Kanban 看板 | dev-2 | `static/team-kanban.html` (新建) | 6h |
| **phase1-09** | E2E 测试 | test | `tests/test_team_phase1.py` | 4h |
| **phase1-10** | 用户文档 | writer | `docs/user/` | 3h |
| **phase1-tl-01** | 架构评审 phase1-02/11/04 | tl | PR 评论 | 2h |

**合计**：13 issue · **44.5h** · **11 工作日**

### 3.3 双线并行（D+1 起）

```
D+0 (今天):
  ├─ work: phase1-00 (commit 基线)
  └─ pm:   phase1-01 (Epic 拆解 + 派发)

D+1:
  ├─ work (主线 A): phase1-02 teams.py + phase1-11 PG DDL (双 PR)
  └─ dev-2 (主线 B): phase1-03 TeamTemplate YAML

D+2:
  ├─ work: phase1-02 收尾 + phase1-11 收尾
  ├─ dev-2: phase1-05 CLI 启动
  └─ tl: 评审 phase1-02 / phase1-11

D+3-4:
  ├─ work: phase1-04 dashboard_server.py 端点
  ├─ dev-2: phase1-06a Tab 切换 + phase1-05 继续
  └─ test: phase1-09 准备测试 fixture

D+5-7:
  ├─ work: phase1-06b TeamCard + 06c EmptyState
  ├─ dev-2: phase1-07 详情页 + phase1-08 看板（并行）
  └─ tl: 评审 phase1-04

D+8-9:
  └─ test: phase1-09 E2E（需 phase1-04/06 完成）

D+10:
  └─ writer: phase1-10 文档

D+11:
  └─ tl + pm: Sprint W1 验收 + 总结
```

### 3.4 Git 分支策略

```
main (受保护，需 PR)
├── feature/phase1-00-baseline          (work)
├── feature/phase1-02-teams-model      (work)
├── feature/phase1-11-pg-ddl           (work)
├── feature/phase1-03-templates        (dev-2)
├── feature/phase1-05-cli              (dev-2)
├── feature/phase1-04-endpoints        (work)
├── feature/phase1-06a-tabs            (dev-2)
├── feature/phase1-06b-teamcard        (work)
├── feature/phase1-06c-emptystate      (work)
├── feature/phase1-07-detail          (dev-2)
├── feature/phase1-08-kanban           (dev-2)
└── feature/phase1-09-e2e              (test)
```

---

## 4. 立即可执行的下一步（修正版）

### 4.1 修订 documents（PR-1）

修改以下文件，让 PRD/Issues 与现实一致：
- [ ] `docs/PRD.md` §4.4.1：明确 FastAPI 是 v2，当前 stdlib
- [ ] `docs/PRD.md` §5.3.1：API 路径改为适配 stdlib http.server
- [ ] `docs/AUDIT-REPORT.md` §1.1/1.3：删除"9120 是外部项目"假设
- [ ] `docs/design/issues/phase1-issues.json`：13 个任务路径全部修正
- [ ] `docs/design/WORKFLOW-IMPROVEMENTS.md`：删掉"新建 hermes_cli/teams.py" 等错误路径

### 4.2 派发到 Kanban（PR-2）

13 条 `hermes kanban create` 命令（替换原 phase1-issues.json 中的命令示例）。

### 4.3 Git 基线（PR-0）

```bash
cd D:/hermes-stack/repo/hermes-dashboard
git add -A
git commit -m "chore: baseline — PRD + design + audit + workflow improvements"
git log --oneline
```

---

## 5. 风险登记（新增）

| ID | 风险 | 概率 | 影响 | 缓解 |
|----|------|:----:|:----:|------|
| **CR-01** | 9120 当前是项目自带，但 PRD 写的"扩展 9120"路径可能与现有 9120 端口冲突 | 中 | 中 | work 用本地 9120 测试，dev-2 用 9121 端口隔离 |
| **CR-02** | stdlib http.server 缺中间件机制，鉴权/审计/限流需手写 | 高 | 中 | 抽象 `Handler.middleware()` 方法，phase1-04 加基线 |
| **CR-03** | 当前 dashboard.html 是手写 HTML，没用 Vite/React | 高 | 中 | phase1-06a 保留静态 HTML 路径，v1.1 评估 React 引入 |
| **CR-04** | pyproject.toml 没声明 httpx/asyncpg 等依赖 | 高 | 低 | phase1-11 引入 psycopg2-binary 或 asyncpg |
| **CR-05** | 9120 单线程模型，50 并发用户会卡 | 中 | 中 | 用 `ThreadingHTTPServer` 替换 `HTTPServer` |
| **CR-06** | 项目 README 写"无外部依赖，stdlib only"，但要接 PG 必须引入 psycopg | 高 | 低 | 更新 README + pyproject.toml |

---

## 6. 修正后的资源评估

| 角色 | 原估算 | 修正后 | 备注 |
|------|--------|--------|------|
| work | 4 issue | 4 issue | 仍承担核心 API + DDL + 视觉 |
| dev-2 | 5 issue | 5 issue | YAML/CLI/前端独立 |
| pm | 1 issue | 1 issue | 文档修订 + 派发 |
| test | 1 issue | 1 issue | E2E |
| writer | 1 issue | 1 issue | 文档 |
| **tl** | **0** | **1 issue** | **新增**：架构评审 |
| 合计 | 12 issue | **13 issue** | +1 tl |

**新增 FTE**：+0.3（tl 评审）

---

## 7. 验收清单（修正后）

- [ ] Git 基线 commit 完成（main 分支）
- [ ] AUDIT-REPORT.md §1 修订并 commit
- [ ] phase1-issues.json 路径全部修正
- [ ] 13 个 kanban issue 派发成功（`hermes kanban list --assignee work` 显示 4 条）
- [ ] phase1-02 + phase1-11 双 PR 创建
- [ ] smoke test 仍通过（`python -m unittest tests.test_smoke`）
- [ ] CI 矩阵测试通过（push 触发）
- [ ] Sprint W1 目录创建（`sprints/W1/REPORT.md` 模板就绪）
- [ ] 第一次周报生成（cron `weekly-standup` 或手动）

---

**END OF KICKOFF-CORRECTION.md**

> **下一步**：
> 1. 我先做 §4.1 修订 + §4.3 commit 基线
> 2. 然后发 kanban 命令派单（你按需执行）
> 3. work / dev-2 双线开工
