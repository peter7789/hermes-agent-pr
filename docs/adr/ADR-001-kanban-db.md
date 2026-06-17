# ADR-001: kanban_db 存储与一致性约定

- **状态**: proposed (待 pm 24h 内 ack → accepted)
- **日期**: 2026-06-17
- **决策者**: @tech-lead (tl)
- **范围**: hermes-dashboard `team_api.py` / `team_pg.py` · hermes-agent `hermes_cli/kanban_db.py` · dispatcher · `/teams*` 读端点 · v0.2-03 切 PG 端点的契约基础
- **依赖**: v0.1.0 phase1-11 PG DDL(`migrations/001_init.sql`)、PRD §2.2.3 L3 状态机、PRD §5.1 ER
- **被依赖**: v0.2-03(端点切 PG)、v0.2-05(9 态 vs 4 态协调)

> **与 `ADR-001-kanban-db-internal-conventions.md` 的关系**: 旧 ADR 锁定 SQLite 内部约定(目录布局、9 态 CHECK、`current` 文件);本 ADR 聚焦 **PG vs SQLite 双写路径与一致性**,是 v0.2 切 PG 的前置决策。两份不冲突,可共存。

---

## 背景

v0.1.0 落地后,kanban_db 的物理事实是:

| 维度 | 现状 | 痛点 |
|------|------|------|
| **存储介质** | SQLite `kanban.db`(WAL)+ PostgreSQL `htms`(12 张表,DDL 已落但**未应用、未验证**) | 两份不联通,读者各有依赖 |
| **9 态机** | PRD §2.2.3 定义 9 态,SQLite CHECK 约束已落;PG `tasks.status` 也加了相同 CHECK | 字段约束 OK,但**应用层契约**(必填字段、触发转移)未文档化 |
| **写路径** | dispatcher 走 SQLite(单一事实源) | 切 PG 后,**写哪边、谁同步、冲突谁赢** 全部空白 |
| **读路径** | dashboard `team_api` 走 YAML(team 维度);v0.1.0 末 v0.2-13 引入 `team_pg.py` 但**只 fallback**,不切主读 | 端点既不命中 PG 也不命中 SQLite,产出与"切 PG"目标错位 |

v0.2-03 计划把 `/teams*` 端点切到 PG(只读),但**没 ADR 锁定**:

1. 9 态 ↔ DB 字段的**强制必填**关系(避免字段在 9 态间漂移)
2. v0.2 阶段 PG / SQLite **写路径的优先级**(全切 / 双写 / 单写)
3. 双写一致性策略(WAL、sync worker、冲突解决)
4. 退出 v0.2 后的演进路径

**这是 v0.2-03 的前置依赖** — 不先把契约写明,v0.2-03 的 worker 会按自己理解做切流,后期返工成本高。

---

## Section 1: 9 态 → DB 字段映射

### 1.1 状态枚举(权威源)

```
{ triage, todo, scheduled, ready, running, blocked, review, done, archived }
```

- **权威定义**: PRD §2.2.3 L3 状态机(9 态 + 转移不变量)
- **DB 物理层**: SQLite `kanban_db.VALID_STATUSES`(`hermes_cli/kanban_db.py:100`)+ PG `tasks.status` CHECK(`migrations/001_init.sql:174`)
- **顺序敏感**: 9 元的**列序**与 TeamCard mini-bar 列序绑定,**禁止重排**(沿用旧 ADR-001-internal-conventions)

### 1.2 状态-字段必填矩阵

| 9 态 | `status` 字面值 | 必填字段(应用层契约) | 触发转移 | 终态? |
|------|----------------|---------------------|---------|:-----:|
| **triage** | `'triage'` | `spec_url`(指向 v1 spec) | spec flesher 落地 → `todo` | ❌ |
| **todo** | `'todo'` | `parent_id[]` + `assignee` 候选 | 所有 parents `done` → `ready` | ❌ |
| **scheduled** | `'scheduled'` | `cron`、`next_run_at` | scheduler tick 命中 → `ready` | ❌ |
| **ready** | `'ready'` | `assignee`、非空 `body` | dispatcher claim → `running` | ❌ |
| **running** | `'running'` | `claim_lock`、`claim_expires`、`worker_pid` | 30s 心跳续期;**过期** → `blocked` | ❌ |
| **review** | `'review'` | `judge_verdict`、`goal_mode=true` | human approve → `done` / reject → `ready` | ❌ |
| **done** | `'done'` | `result`、`completed_at` | (终态;管理员可强制重置) | ✅ |
| **blocked** | `'blocked'` | `block_reason`、`retry_count` | human triage → `ready`(配额内) / `archived`(超 `max_retries`) | ❌ |
| **archived** | `'archived'` | `archived_at` | (终态;30 天后冷存储) | ✅ |

> **DB 层 vs 应用层**: `CHECK(status IN (...))` 只锁 enum 字面值;**必填字段是应用层契约** — DB 层不强制(避免 schema 频繁迁移),由 `kanban_db.update_task()` 入口统一校验。

### 1.3 不变量(MUST 遵守)

1. `done` 不可逆(除非管理员手动 `UPDATE tasks SET status='ready' WHERE id=?`)。
2. `running` 必须在 30s 内续期 `claim_expires`;**过期自动降级** `blocked`(由 `kanban_db._sweep_stale_claims()` 守护)。
3. `archived` 后 30 天 MUST 迁冷存储(详见 PRD §4.3)。
4. 任何状态转移 MUST 走 `kanban_db.transition_task()` 接口,**禁止直写** `UPDATE tasks SET status=...`(绕开审计/事件)。

### 1.4 字段映射示意(实体图)

```mermaid
erDiagram
    TASKS {
        TEXT id PK
        TEXT status "9 态 enum, CHECK 约束"
        TEXT title
        TEXT body
        TEXT assignee "ready/running 必填"
        INT priority "0-10,默认 5"
        TEXT tenant "FK→teams.slug"
        TEXT claim_lock "running 持有者 lock token"
        BIGINT claim_expires "unix epoch,30s TTL"
        INT worker_pid "running 持有者 PID"
        INT consecutive_failures "失败计数"
        TEXT cron "scheduled 必填"
        BIGINT next_run_at "scheduled 必填"
        TEXT judge_verdict "review 必填"
        TEXT block_reason "blocked 必填"
        INT retry_count "blocked 必填"
        TEXT result "done 必填"
        TIMESTAMPTZ completed_at "done 必填"
        TIMESTAMPTZ archived_at "archived 必填"
        TIMESTAMPTZ created_at
    }
    TASK_PARENT {
        TEXT task_id FK
        TEXT parent_id FK
    }
    TASKS ||--o{ TASK_PARENT : "parents"
    TASKS ||--o{ RUNS : "executes"
    RUNS {
        TEXT id PK
        TEXT task_id FK
        TEXT status "running/done/crashed/timed_out/blocked"
        TIMESTAMPTZ started_at
        TIMESTAMPTZ ended_at
        TEXT summary
        TEXT error
    }
```

> **注**: `TASK_PARENT` 多对多关系在 SQLite 用 `task_parents` 桥接表,在 PG 用 `task_dependencies` 表(在 `migrations/001_init.sql` 中尚未物化 — **v0.2 跟进项**,见 §4 演进路径)。

---

## Section 2: v0.2 写路径优先级

### 2.1 决策矩阵

| 端点类型 | v0.2 主读 | v0.2 备读 | 写路径 |
|----------|----------|----------|--------|
| **`/teams*` GET**(`/teams.json`、`/teams/{slug}.json`、`/templates.json`、`/workflows/{team}.json`、`/team-detail.html` data) | **PG**(`team_pg.py`) | YAML(`team_api.py` 本地缓存) | **只读**,无 INSERT/UPDATE |
| **`/tasks*` GET**(`/tasks.json`、`/tasks/{id}.json`) | **SQLite** | (无) | 读 SQLite,未来切 PG |
| **dispatcher write**(claim、heartbeat、transition) | **SQLite** | PG **不写**(v0.2) | 单写 SQLite |
| **dashboard 拖拽改 status**(PRD §4.5 计划) | **SQLite** | (无) | 单写 SQLite |
| **Kanban 9 态 UI 写** | **SQLite** | (无) | 单写 SQLite |

### 2.2 决策:PG 主读 + SQLite 单写(非双写)

**不引入 v0.2 双写**。原因:

1. **范围错配**: 双写需要事务协调(2PC / outbox),引入 6-8 周复杂度,远超 v0.2 目标(收尾 P0)。
2. **读侧尚未切完**: 切 PG 的目标只覆盖 `/teams*` 5 个端点;`/tasks*` 仍走 SQLite。**双写对只读端点无意义**。
3. **写侧单事实源**: dispatcher 写 SQLite 已是契约(沿用 v0.1.0 旧 ADR),切 PG 写需要把 `kanban_db.update_task()` 全栈改造,**超出 v0.2 范围**。
4. **v0.2-03 落地是"读切 PG"而非"双写"**: 看 `team_pg.py` 已实现的 fallback(YAML 兜底)— 这就是单读切流的标准范式。

### 2.3 读路径切换流程

```
GET /teams* 请求
   │
   ├─ 1. team_pg.try_list_teams()    ← 尝试 PG
   │     └─ 成功 → 返 JSON
   │     └─ 失败(None) → 走步骤 2
   │
   ├─ 2. team_api._load_teams_yaml() ← YAML 本地兜底
   │     └─ 成功 → 返 JSON
   │     └─ 失败 → 503
   │
   └─ 注意: 不再读 SQLite(team 维度 YAML 是 v0.1.0 既有 fallback,与 SQLite 解耦)
```

> **为什么不读 SQLite 做兜底**? `/teams*` 端点的事实源是 `teams` + `team_members` + `team_templates` 三个表(SQLite 里没有这些表 — SQLite 只有 Kanban 任务数据),YAML 是 v0.1.0 已有的 fallback 路径,继承即可。

### 2.4 决策矩阵

| 备选方案 | 复杂度 | 一致性 | 性能 | 选? |
|----------|:------:|:------:|:----:|:---:|
| **A. PG 主读 + SQLite 单写(本文)** | 🟢 低 | 🟡 PG 滞后 SQLite 直到 DML 触发 | 🟢 PG 索引快 | ✅ |
| B. 双写(SQLite+PG,同步) | 🔴 高(2PC) | 🟢 强一致 | 🔴 双倍写 | ❌ |
| C. 双写(SQLite+PG,异步 outbox) | 🟠 中(outbox worker) | 🟡 eventual | 🟠 额外 worker | ❌(v0.3 候选) |
| D. 全部切 PG 写 | 🔴 高(改 `kanban_db.update_task`) | 🟢 强一致 | 🟢 | ❌(v0.3 候选) |

---

## Section 3: 双写一致性策略(v0.3+ 预留接口)

> **本节是 v0.3+ 演进蓝图**,v0.2 不实现。记录在此以便 v0.2-03 切流时**不引入与未来双写冲突的硬编码**。

### 3.1 一致性目标

v0.3+ 切双写时的一致性等级:

- **SQLite**: WAL 模式(已开)→ 读不阻塞写,写不阻塞读。
- **PG**: 默认 `READ COMMITTED` + `tasks.updated_at TIMESTAMPTZ` 列(v0.3 迁移加)。
- **最终一致性窗口**: ≤ 5s(async sync worker tick)。

### 3.2 双写架构(目标态)

```mermaid
flowchart LR
    Dispatcher[dispatcher<br/>claim/heartbeat/transition] -->|INSERT/UPDATE| SQLite[(SQLite<br/>kanban.db WAL)]
    Dispatcher -.->|同请求记录<br/>outbox 表| Outbox[(outbox table<br/>SQLite 同库)]
    Outbox -->|5s tick 拉取| SyncWorker[sync_worker<br/>psycopg push]
    SyncWorker -->|INSERT ... ON CONFLICT<br/>last-write-wins| PG[(PostgreSQL<br/>htms.tasks)]
    PG -.->|反向: 写时回灌? 否| SQLite
    ReadAPI[/teams* GET/] -->|主读| PG
    ReadAPI -.->|fallback| SQLite
```

### 3.3 冲突解决

- **权威字段**: `updated_at`(v0.3 迁移加,`BIGINT` unix epoch 毫秒)。
- **冲突算法**: last-write-wins(LWW)— 写入侧 `WHERE updated_at > remote.updated_at`。
- **回滚**: 任何 LWW 失败 MUST 写入 `sync_conflicts` 表,人工 review。
- **审计**: `sync_conflicts(id, task_id, source_updated_at, target_updated_at, source_payload, target_payload, resolved_at)`。

### 3.4 失败降级

- **PG 写失败**: outbox 标记 `pending_retry`,下个 tick 重试 3 次;仍失败 → 告警 + 进入人工队列。
- **PG 读失败**: `/teams*` 切 SQLite(YAML 不含任务数据,**不适用**,需 v0.3 切 `/tasks*` 时同步实现 SQLite fallback)。
- **sync worker 死亡**: 监控 `last_sync_at`,> 30s 无心跳 → P1 告警。

### 3.5 v0.3+ 准入条件(go/no-go)

- [ ] v0.2 `/teams*` PG 端点上线 ≥ 2 周,fallback 率 < 1%
- [ ] `kanban_db.update_task()` 全量单测覆盖 ≥ 90%
- [ ] PG DDL 与 SQLite schema 通过 `schema_diff.py` 自检
- [ ] outbox 表迁移脚本就绪 + 回滚脚本验证

---

## Section 4: 未来 v0.3+ 演进

### 4.1 演进路线图

| 版本 | 目标 | 关键动作 | 风险 |
|------|------|---------|------|
| **v0.2**(当前) | 读切 PG,写单 SQLite | 落本 ADR;`team_pg.py` 5 端点切主;fallback 监控 | PG 延迟高(YAML fallback) |
| **v0.3** | 切 PG 主写,去 SQLite | 引入 outbox 双写;`kanban_db.update_task()` 改写双后端;LWW 解决 | 双写一致性 bug;2 周压测 |
| **v0.4** | 去 SQLite,单 PG | dispatcher 写直接走 PG;`kanban.db` 物理删除;旧数据归档 | 旧端点依赖 SQLite 路径 |
| **v0.5** | 引入 Redis 缓存 | `/teams*` 命中 Redis(TTL 5s);sync worker 同步缓存 | 缓存与 DB 不一致 |

### 4.2 v0.3 关键迁移项

1. **新增列**: `tasks.updated_at BIGINT NOT NULL DEFAULT 0`(LWW 必需)
2. **新增表**: `outbox(id, task_id, op, payload, created_at, synced_at, retry_count)`
3. **新增表**: `sync_conflicts`(见 §3.3)
4. **抽象层**: 引入 `kanban_db.protocol.KanbanBackend`,SQLite/PG 双实现(沿用旧 ADR-001 迁移路径第 2 步)
5. **统一 `DEFAULT_BOARD`**(旧 ADR §迁移路径 P0): `"default"` 全局生效

### 4.3 v0.5 缓存层(预告)

- **Redis key**: `kanban:task:{id}`(JSONB)、`kanban:tenant:{slug}:summary`(聚合)
- **TTL**: 5s(写后失效用 pub/sub)
- **淘汰**: LRU 100k keys
- **一致性**: 强一致读穿透 Redis → PG;cache aside 模式

### 4.4 反模式(供 reviewer 拒稿用)

❌ 在 v0.2 引入双写(超出范围,引入未验证的复杂度)
❌ `/teams*` 读 SQLite 做 fallback(team 维度 SQLite 无表)
❌ 跳过 `kanban_db.update_task()` 直写 DB(绕 CHECK 约束)
❌ 把 `current` 文件(SQLite 内部)与 PG 切流耦合(关注点不同)
❌ 9 态顺序重排(撕裂 TeamCard mini-bar)

---

## 决策日志

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-17 | v0.2 proposed | 初稿:9 态映射 + v0.2 单写 + v0.3+ 双写蓝图 | @tl |

## 评审清单(reviewer 用)

- [ ] 9 态字段必填矩阵与 PRD §2.2.3 一致
- [ ] v0.2 不引入双写,符合"读切 PG"目标
- [ ] `/teams*` fallback 路径(YAML)与 `team_pg.py` 实现一致
- [ ] v0.3 演进路径与旧 ADR-001-internal-conventions §迁移路径 不冲突
- [ ] Mermaid 状态图(本 ADR §1.4 实体图 + PRD §2.2.3 stateDiagram-v2)可渲染
- [ ] 反模式清单覆盖常见误用
