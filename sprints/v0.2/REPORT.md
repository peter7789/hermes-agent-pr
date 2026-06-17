# Sprint W2 周报 (2026-06-17 ~ 2026-06-30)

> **Phase**: v0.2 — P0 收尾 + 9/4 态协调
> **目标**: 14 天内修复 v0.1.0 全部 P0 阻断 + 1 个 P1 状态机协调 = 5 issue
> **Git 基线**: `d3bdf2e` (v0.1.0 release commit)
> **Kanban board**: `default`（5 issue 已派发，详见 KANBAN_BOARD.md）
> **前置依赖**: v0.1.0 release notes 识别出 9 项限制，v0.2 选 5 项关键修复

## 5 Issue 派发映射

| Issue ID | 标题 | task_id (派发后回填) | assignee | 优先级 | 估时 | 状态 |
|----------|------|---------------------|----------|:------:|:----:|------|
| v0.2-01 | ThreadingHTTPServer 升级 | t_ee1d64f4 | work | **P0** | 2h | 🔴 ready |
| v0.2-02 | /team-kanban.html + /team-detail.html 路由 | t_669a9a60 | work | **P0** | 3h | 🔴 ready |
| v0.2-03 | 端点切 PG（psycopg connection） | t_4f42c31c | work | **P0** | 6h | 🔴 ready |
| v0.2-04 | ADR-001 kanban_db 内部约定 | t_c27b7e6f | tl | **P0** | 4h | 🔴 ready |
| v0.2-05 | 9 态 vs 4 态协调 | t_bbcf4fea | work+tl | **P1** | 4h | 🔴 ready |

> 5 issue 总计 19h 工作量；work 承担 3 issue（11h），tl 承担 1.5 issue（8h，05 联合），pm 持续协调。

---

## 团队结构（v0.2）

| Profile | FTE | 承担任务数 | 状态 |
|---------|:---:|:---------:|------|
| pm | 0.3 | 协调 + 进度汇总 | active |
| **work** | 1.0 | **3** (01, 02, 03) | active |
| **tl** | 0.5 | **1.5** (04 独立, 05 联合) | active |
| dev-2 | 0.0 | — | standby（无 v0.2 任务）|
| test | 0.0 | — | standby（无 v0.2 任务）|
| writer | 0.0 | — | standby（无 v0.2 任务）|

## 完成（Done）

_（待填写）_

## 进行中（In Progress）

### work 主线（3 issue）
- [ ] **v0.2-01** [work] ThreadingHTTPServer 升级 (D+0-1, 2h) - 0%
- [ ] **v0.2-02** [work] /team-*.html 路由挂载 (D+1-2, 3h) - 0%
- [ ] **v0.2-03** [work] 端点切 PG (D+2-7, 6h) - 0%

### tl 主线（1.5 issue）
- [x] **v0.2-04** [tl] ADR-001 kanban_db 存储与一致性约定 (D+0-2, 4h) - 100%
  - 提交: `4389252` on `feature/v0.2-04-adr-001`
  - 产物: `docs/adr/ADR-001-kanban-db.md` (264 行, 2 Mermaid 图, 4 Section 全覆盖)
  - 决策: v0.2 PG 主读 + SQLite 单写(非双写);v0.3+ 双写蓝图已留接口
  - 待 pm 24h ack → accepted
- [ ] **v0.2-05** [tl + work] 9 态 vs 4 态协调 (D+3-5, 4h) - 0%

## 阻塞（Blocked）

_（待填写）_

## 风险预警

| ID | 描述 | 概率 | 影响 | 缓解 |
|----|------|:----:|------|------|
| v0.2-R01 | dashboard_server.py 不重写限制下加 ThreadingHTTPServer，需小重构 | 中 | v0.2-01 可能拖到 3h | work 先做 patch，tl 评审 |
| v0.2-R02 | /team-*.html 静态文件路由与 chat-proxy 冲突 | 中 | v0.2-02 阻塞 1 | 复用现有 static handler 模式 |
| v0.2-R03 | 切 PG 后 SQLite 写路径未迁移，可能双写不一致 | 高 | v0.2-03 阻塞 2 | 保留 SQLite 写回退，灰度切读 |
| v0.2-R04 | ADR-001 涉及 PRD §2.2.3 9 态机定义，可能推翻 v0.1 既有代码 | 中 | 整个 sprint 推迟 | tl 先出草案，pm 评审后实施 |
| v0.2-R05 | 9 态 vs 4 态协调需 work+tl 同步，时间窗口窄 | 中 | v0.2-05 阻塞 3 | work 出 migration 草案，tl 当天出 ADR 结论 |

## 架构决策（ADR）

- **ADR-2026-001（v0.2 草案）**: kanban_db 表结构 + 9 态机字段映射 + 写路径优先级（PG 主 / SQLite 备份）
  - 由 v0.2-04 产出，由 v0.2-03 实施，由 v0.2-05 收尾
- **ADR-2026-002（v0.2 草案）**: 9 态 vs 4 态 UI 折叠策略
  - 由 v0.2-05 产出，pm 拍板

## 跨角色协调

- work → tl：v0.2-01 完成后通知 tl 评审 ThreadingHTTPServer 改动
- tl → work：v0.2-04 ADR-001 草稿 D+2 出，work 据此启动 v0.2-03
- work ↔ tl：v0.2-05 联合开发，work 出 migration 脚本，tl 出 ADR-002 结论
- pm → 全员：每日 18:00 同步进度（基于 kanban_show 聚合）

## 不做（Out of Scope）

- ❌ 不重写 dashboard_server.py（v0.2 限制）
- ❌ 不引入新依赖（除 psycopg 已加外）
- ❌ 不做 phase1-04 (5 个 Team 端点) — 那是 Phase 1 收尾，不在 v0.2 范围
- ❌ 不做 phase1-05 (CLI 6 子命令) — 同上
- ❌ 不做 E2E 测试 — 留 v0.3
- ❌ 不做 TL 评审 phase1-02/04/11 — 留 v0.1.1 hotfix
- ❌ 不做归档与冷存储 — 留 v0.3
- ❌ 不做拖拽看板 / DAG 可视化 / FastAPI 替换 / 性能压测 — 留 v0.3+ / Year 1

## 验收标准

- [ ] 5 个 issue 全部 `kanban_complete` 成功
- [ ] v0.2-01 验证：并发 ≥ 50 RPS 不阻塞（`ab -n 1000 -c 50 http://127.0.0.1:9120/`）
- [ ] v0.2-02 验证：`/team-kanban.html` 与 `/team-detail.html` 浏览器直开 200
- [ ] v0.2-03 验证：所有 `/teams*` 端点走 PG connection，SQLite 写回退保留
- [ ] v0.2-04 验证：ADR-001.md 落 `docs/adr/`，含字段映射表 + 写路径决策
- [ ] v0.2-05 验证：9 态 vs 4 态 UI 折叠规则在 `team-kanban.html` 实装，截图归档
- [ ] Sprint W2 文档完整（REPORT + KANBAN_BOARD + RELEASE-NOTES-v0.2.0.md）

## 下周计划（W3 预留）

| 日期 | 任务 |
|------|------|
| D+0 (06-17) | pm 派 5 issue，work 启动 01，tl 启动 04 |
| D+1 (06-18) | work 完成 01，启动 02；tl 继续 04 |
| D+2 (06-19) | work 完成 02，启动 03；tl 出 ADR-001 草稿 |
| D+3-5 (06-20~22) | work 推进 03，tl 启动 05 联合 work |
| D+6-7 (06-23~24) | 03 收尾，05 收尾，pm 启动 v0.2.0 release notes |
| D+8 (06-25) | v0.2.0 发布 + Sprint W2 总结 |

## KPI 跟踪

| 指标 | v0.1.0 | v0.2.0 目标 | 趋势 |
|------|--------|------------|------|
| P0 阻断数 | 4 | 0 | ↓ 关键 |
| API 并发能力 | 1 (单线程) | ≥ 50 RPS | ↑ |
| 静态页路由完整度 | 0% (全 404) | 100% | ↑ |
| 9 态机 UI 完整度 | 50% (UI 写死) | 100% (动态) | ↑ |
| ADR 数 | 0 | 2 | ↑ |
| 工作流改进生效 | dev-2 + tl profile | + ADR 流程 | ↑ |

---

> **本 Sprint 维护者**：pm profile · **下次更新**：D+2 进度同步
