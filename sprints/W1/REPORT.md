# Sprint W1 周报 (2026-06-17 ~ 2026-06-27)

> **Phase**: Phase 1 — 团队视角 + 任务看板
> **目标**: 11 天内完成 13 issue + 1 已完成基线 = 14 总数
> **Git 基线**: commit `4ebd8f6` (2026-06-17 16:46)
> **Kanban board**: `default`（13 issue 已派发，详见 KANBAN_BOARD.md）

## 已派 Kanban 任务 ID 映射

| Issue ID | task_id | assignee | 当前状态 |
|----------|---------|----------|---------|
| phase1-01 Epic | t_ad3bb676 | pm | triage |
| phase1-02 Teams 模型 | t_baccfe35 | work | ready |
| phase1-11 PG DDL | t_3806a796 | work | ready |
| phase1-03 Templates YAML | t_6ae5a8d7 | dev-2 | ready |
| phase1-05 CLI | t_f722405c | dev-2 | ready |
| phase1-06a Tab | t_cebde1d7 | dev-2 | ready |
| phase1-06b TeamCard | t_2820346c | work | ready |
| phase1-06c EmptyState | t_8f233b44 | work | ready |
| phase1-07 详情页 | t_a3b7802b | dev-2 | ready |
| phase1-08 Kanban | t_74ae2180 | dev-2 | ready |
| phase1-09 E2E | t_ccbe8230 | test | ready |
| phase1-10 文档 | t_90037d9a | writer | ready |
| phase1-tl-01 评审 | t_ed22fd2e | tl | ready |

---

## 团队结构

| Profile | FTE | 承担任务数 | 状态 |
|---------|:---:|:---------:|------|
| pm | 0.3 | 1 (Epic 拆解) | active |
| **work** | 1.0 | **5** (02, 04, 06b, 06c, 11) | active |
| **dev-2** | 1.0 | **5** (03, 05, 06a, 07, 08) | active |
| test | 0.5 | 1 (09) | standby until D+8 |
| writer | 0.2 | 1 (10) | standby until D+10 |
| tl | 0.3 | 1 (评审) | standby until D+8 |

## 完成（Done）
- [x] **phase1-00** [work] Git 基线 commit `4ebd8f6` (D+0, 0.5h)

## 进行中（In Progress）

### work 主线 A
- [ ] **phase1-02** [work] Team 数据模型 (D+1, 4h) - 0%
- [ ] **phase1-11** [work] PG DDL (D+1, 4h) - 0%
- [ ] **phase1-04** [work] dashboard_server.py 端点 (D+3-4, 6h) - 0%
- [ ] **phase1-06b** [work] TeamCard (D+5, 3h) - 0%
- [ ] **phase1-06c** [work] EmptyState (D+6, 2h) - 0%

### dev-2 主线 B
- [ ] **phase1-03** [dev-2] 3 TeamTemplate YAML (D+1, 2h) - 0%
- [ ] **phase1-05** [dev-2] team CLI (D+2, 4h) - 0%
- [ ] **phase1-06a** [dev-2] Tab 切换 (D+3, 2h) - 0%
- [ ] **phase1-07** [dev-2] 团队详情页 (D+5-7, 6h) - 0%
- [ ] **phase1-08** [dev-2] 9 态 Kanban (D+5-7, 6h) - 0%

### Standby
- [ ] **phase1-09** [test] E2E (D+8-9, 4h)
- [ ] **phase1-10** [writer] 文档 (D+10, 3h)
- [ ] **phase1-tl-01** [tl] 评审 (D+8-9, 2h)

## 阻塞（Blocked）

_（待填写）_

## 风险预警

| ID | 描述 | 概率 | 缓解 |
|----|------|:----:|------|
| CR-01 | 9120 端口冲突（work/dev-2 都用 9120 测试）| 中 | dev-2 用 9121 隔离 |
| CR-05 | 9120 单线程，50 并发会卡 | 中 | 后续换 ThreadingHTTPServer |
| TR-01 | PG SQLite 语法差异 (task 11) | 高 | 显式 SQL 重写 |

## 架构决策（ADR）

- **ADR-2026-001**: 9120 dashboard 后端从 stdlib http.server 演进到 FastAPI（v2 计划）
- **ADR-2026-002**: Team 模板用 YAML 持久化，Task 走 Kanban 引擎

## 跨角色协调

- work ↔ dev-2：Git 分支隔离（work → feature/api-*，dev-2 → feature/ui-*）
- work → tl：phase1-02/04/11 提交 PR 后通知 tl 评审
- dev-2 → test：phase1-04/06 完成后通知 test 准备 fixture

## 下周计划

| 日期 | 任务 |
|------|------|
| D+1 (06-18) | work 启动 02+11，dev-2 启动 03 |
| D+2 (06-19) | work 收尾，dev-2 启动 05 |
| D+3-4 (06-20~21) | 核心 API + 前端 Tab |
| D+5-7 (06-22~24) | 前端组件 + 详情页 + 看板 |
| D+8-9 (06-25~26) | E2E + tl 评审 |
| D+10 (06-27) | 文档 |
| D+11 (06-28) | Sprint 总结 |

## KPI 跟踪

| 指标 | 上周 | 本周 | 趋势 |
|------|------|------|------|
| 完成 issue 数 | 0 | 1/15 (6.7%) | ↑ |
| 代码量 (LoC) | 510 | +待定 | - |
| 测试覆盖率 | N/A | +待定 | - |
| P0 风险数 | 6 | 6 | → |
| 工作流改进生效 | - | ✅ dev-2 + tl profile 已建 | ↑ |
