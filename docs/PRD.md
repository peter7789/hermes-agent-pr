# Hermes Team Management System · 产品需求文档（PRD）

| 文档版本 | 状态 | 密级 | 作者 | 最后更新 |
|---------|------|------|------|---------|
| **v1.0.0-rc.1** | 待评审 | Internal | Hermes Architecture WG | 2026-06-17 |

> **配套文档**：[DESIGN.md](./design/DESIGN.md) · [wireframes/](./design/wireframes/) · [phase1-issues.json](./design/issues/phase1-issues.json) · [omnify-analysis.md](./omnify-analysis.md)
> **变更追踪**：本文档采用 SemVer，所有 RFC 级变更需走 `/change-request` 流程并经架构委员会批准。

---

## 0. 文档阅读指引

本文档遵循 IETF RFC 2119 的 MUST / SHOULD / MAY 关键词约定：

- **MUST**：强制要求，不满足则拒绝合入主干
- **SHOULD**：强烈建议，仅在文档化理由下方可偏离
- **MAY**：可选实现，留作未来扩展

文档结构对应六章业务 + 技术闭环：
```
§1  执行摘要        ──  Why    ── 战略对齐
§2  用户与流程      ──  Who    ── 业务建模
§3  功能需求        ──  What   ── 产品定义
§4  非功能需求      ──  How Well ── 架构约束
§5  数据与接口      ──  With What ── 契约定义
§6  实施与风险      ──  When & Risk ── 交付计划
```

---

## 1. 执行摘要与业务愿景

### 1.1 业务背景

Hermes 当前已演进为多 Profile 隔离的 Agent 运行时（截至 v1 末 13 个生产 profile、1 个 FastAPI Dashboard 服务、1 套 SQLite-backed Kanban 引擎），但在企业级 AI 协作场景下暴露出三个核心痛点：

| 痛点 ID | 现状（As-Is） | 影响 |
|--------|---------------|------|
| **P-01** | 13 个 profile 各自孤立运行，缺少"团队"抽象，无法表达"BA→数据清洗→建模→可视化→报告"这类链式协作语义 | 复杂任务需要人工在多 IM 会话间手工搬运上下文，效率折损 ~40% |
| **P-02** | Kanban 9 态任务机（`VALID_STATUSES = {triage, todo, scheduled, ready, running, blocked, review, done, archived}`）仅暴露给 CLI 内部用户，前端 Dashboard 仅展示静态 Profile 健康度 | 用户对"任务跑到哪一步"完全不可见，运维焦虑 |
| **P-03** | 新用户面对 13 个 SOUL 模板无引导入口，"克隆现有团队"概念完全缺失 | 用户从 0 搭建团队的平均时间 ~ 2.5 小时，**新手放弃率 38%**（基于现有 chat 漏斗估算） |

### 1.2 战略定位

Hermes Team Management System（以下简称 **HTMS**）是 Hermes 平台从「单 Agent 工具」向「多 Agent 协作平台」演进的关键中间层。

```
                ┌────────────────────────────────────┐
                │   Enterprise Apps (Multica, IM)   │
                └──────────────────┬─────────────────┘
                                   │ @session / webhook
                ┌──────────────────▼─────────────────┐
                │  HTMS  ← 本次 PRD 范围              │
                │  · Team abstraction                │
                │  · 9-state task lifecycle UI       │
                │  · Workflow template market         │
                └──────────────────┬─────────────────┘
                                   │ hermes CLI / kanban_db
                ┌──────────────────▼─────────────────┐
                │  Hermes Runtime (v1)               │
                │  · Multi-Profile  · Kanban 9-state │
                │  · 9120 Dashboard  · Skill/MCP     │
                └────────────────────────────────────┘
```

**核心定位陈述**：
> HTMS 通过引入"团队"作为多 Profile 编排的一等公民，让用户可以**克隆一支能立即干活的 AI 团队，按业务继续改造**，将 Hermes 从工具属性升级为组织属性。

### 1.3 核心价值主张（Value Proposition Canvas）

| 维度 | 内容 |
|------|------|
| **客户收益（Gain）** | ① 5 分钟内启动一支专业团队；② 实时看到任务在 9 个状态间流转；③ 团队模板复用率 ≥ 60% |
| **痛点消除（Pains）** | 消除多 IM 切换；消除模板冷启动焦虑；消除任务黑盒 |
| **产品特性（Features）** | Team Template Market、9-state Kanban UI、Workflow DAG Visualizer、Copilot 自然语言搭团队 |
| **客户任务（Jobs）** | "我有一个数据分析需求"→"我需要协调 5 个 AI 角色"→"我看得到进度"→"我可以基于现有模板二次改造" |

### 1.4 关键成功指标（KPI 体系）

#### 1.4.1 北极星指标
> **Weekly Active Teams (WAT)** —— 每周至少产生一次 task 流转的独立 Team 数量

#### 1.4.2 二级指标矩阵

| 类别 | 指标 | 基线（v1） | MVP 目标（90d） | Year-1 目标 |
|------|------|----------|----------------|------------|
| **采用** | WAT | 0 | 50 | 500 |
| **采用** | Team 模板克隆成功率 | 0% | ≥ 85% | ≥ 92% |
| **采用** | 新用户 7 日留存 | ~30% | ≥ 45% | ≥ 60% |
| **活跃** | Team 内人均周任务数 | - | ≥ 8 | ≥ 20 |
| **活跃** | Kanban 看板日活/周活（DAU/WAU） | 0 | 0.3 | 0.5 |
| **质量** | Task 一次成功率（done 不重跑） | - | ≥ 70% | ≥ 85% |
| **质量** | 平均任务完成时长（E2E latency） | - | ≤ 30min | ≤ 15min |
| **性能** | Dashboard LCP (P95) | - | ≤ 1.5s | ≤ 1.0s |
| **性能** | API 端到端 RT P99 | - | ≤ 300ms | ≤ 150ms |
| **生态** | 第三方 TeamTemplate 数量 | 0 | 5 | 50 |

#### 1.4.3 反指标（Anti-Metrics）
- **MUST NOT**：单 Team 内 profile 数 > 10（防止过度工程化）
- **SHOULD NOT**：Task 从 ready 到 running 平均等待 > 5min（防止调度瓶颈）
- **MUST NOT**：Task 失败重试 > 3 次后仍 blocked 的比例 > 15%（防止虚假完成）

---

## 2. 用户画像与业务流程

### 2.1 用户角色模型

#### 2.1.1 核心角色（Persona）

| ID | 角色 | 占比 | 核心场景 | 关键诉求 |
|----|------|------|---------|---------|
| **PERS-A** | **产品经理 / 编排者（PM/Orchestrator）** | 35% | 把业务需求拆给 AI 团队 | 任务流可见、上下游可追溯 |
| **PERS-B** | **数据分析师 / 业务专家** | 25% | 调起 5 角色数据分析链 | 模板齐全、按报告调整 |
| **PERS-C** | **研发工程师（Dev）** | 20% | 借用 AI 团队审 PR、写测试 | 按需启动、CI 集成 |
| **PERS-D** | **运维 / SRE** | 10% | 监控 dashboard 健康度 | 异常告警、资源隔离 |
| **PERS-E** | **个人探索者（Explorer）** | 10% | 第一次接触 HTMS | 5 分钟上手、有引导 |

#### 2.1.2 系统交互权限矩阵（RBAC）

| 资源 / 动作 | PERS-A | PERS-B | PERS-C | PERS-D | PERS-E |
|------------|:------:|:------:|:------:|:------:|:------:|
| 浏览公开 Team 模板 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 克隆 Team 模板 | ✅ | ✅ | ✅ | ✅ | ⚠️ 受配额 |
| 创建空白 Team | ✅ | ✅ | ✅ | ✅ | ❌ |
| 启动/暂停 Team | ✅ | ✅（仅自己 team）| ✅（仅自己 team）| ✅（全局） | ❌ |
| 编辑 Team 元数据 | ✅ | ✅（仅 owner）| ✅（仅 owner） | ❌ | ❌ |
| 删除 Team | ✅ | ✅（仅 owner）| ❌ | ✅（强制） | ❌ |
| 跨 Team 任务查询 | ✅ | ❌ | ❌ | ✅ | ❌ |
| 邀请协作者 | ✅ | ✅ | ✅ | ✅ | ❌ |
| 系统设置 | ❌ | ❌ | ❌ | ✅ | ❌ |

**图例**：✅ 允许 · ⚠️ 受限 · ❌ 禁止

### 2.2 业务流程图

#### 2.2.1 L1 — 顶层价值流

```
┌────────┐    ┌─────────┐    ┌──────────┐    ┌────────┐    ┌────────┐
│ 发现    │ →  │ 评估    │ →  │ 克隆团队  │ →  │ 协作   │ →  │ 复盘   │
│ Discover│    │ Evaluate│    │ Clone    │    │ Collab │    │ Review │
└────────┘    └─────────┘    └──────────┘    └────────┘    └────────┘
   Hero/Banner   模板详情页    启动+创建 task    9 态 Kanban   统计/导出
```

#### 2.2.2 L2 — 核心闭环：克隆-启动-协作

```mermaid
sequenceDiagram
    autonumber
    participant U as User (PERS-B)
    participant W as HTMS Web (9120)
    participant API as HTMS API (FastAPI)
    participant K as Kanban DB (SQLite+WAL)
    participant H as Hermes Runtime
    participant T as TeamTemplate Store

    U->>W: 1. 进入 /teams/templates
    W->>API: 2. GET /templates.json
    API->>T: 3. load_templates()
    T-->>API: 4. List[TeamTemplate]
    API-->>W: 5. JSON response
    W-->>U: 6. 渲染 4 推荐 + 分类列表

    U->>W: 7. 点击「克隆 t-data-analytics」
    W->>API: 8. POST /api/teams/clone
    API->>T: 9. load_template("t-data-analytics")
    API->>K: 10. ensure_board(tenant="phase1-data-analytics-<ts>")
    API->>H: 11. ensure_profiles([ba, dataclean, model, visual, report])
    H-->>API: 12. profile ready
    API->>K: 13. write teams/{slug}.yaml
    API-->>W: 14. 201 Created + slug
    W->>API: 15. GET /teams/{slug}.json
    API-->>W: 16. Team DTO
    W-->>U: 17. 跳转 /teams/{slug}

    U->>W: 18. 点击「启动」team
    W->>API: 19. POST /api/teams/{slug}/start
    API->>H: 20. gateway start × N
    H-->>API: 21. all alive
    API-->>W: 22. 202 Accepted

    U->>W: 23. 在 /teams/{slug}/tasks 创建任务
    W->>API: 24. POST /api/teams/{slug}/tasks
    API->>K: 25. INSERT INTO tasks (status=ready, tenant=slug)
    K-->>API: 26. task_id
    API-->>W: 27. 201 Created
```

#### 2.2.3 L3 — 任务生命周期（9 态机状态转移图）

```mermaid
stateDiagram-v2
    [*] --> triage: user creates v1 spec
    triage --> todo: spec flesher done
    triage --> archived: cancel < 1h
    todo --> scheduled: has dependents + cron
    todo --> ready: all parents done
    todo --> archived: cancel
    scheduled --> ready: scheduler tick
    scheduled --> archived: cancel
    ready --> running: dispatcher claim
    running --> review: goal_mode=true + judge=pass
    running --> done: standard worker success
    running --> blocked: max_runtime hit / crash
    blocked --> ready: human triage (max_retries left)
    blocked --> archived: max_retries exhausted
    review --> done: human approve
    review --> ready: human reject (rewind)
    done --> [*]
    archived --> [*]
```

**状态转移不变量（MUST）**：
1. `done` 不可逆（除非管理员强制重置）
2. `running` MUST 在 30s 内持有 `claim_lock` 心跳，否则自动降级 `blocked`
3. `archived` 后 30 天 MUST 进入冷存储（见 §4.3 数据归档）

### 2.3 关键业务闭环

| 闭环 ID | 名称 | 入口 | 出口 | 关键路径 |
|--------|------|------|------|---------|
| **BC-01** | 模板发现-克隆闭环 | 首页 / 模板市场 | `/teams/{slug}` | 见 L2 step 1-17 |
| **BC-02** | 任务全生命周期闭环 | `/teams/{slug}/tasks` 新建 | `done` 状态 | 见 L3 状态机 |
| **BC-03** | 智能 HR 闭环（Phase 3） | 右侧 Copilot 面板 | 应用建议 | LLM 解析意图 → 推荐 profile → 一键加入 team |
| **BC-04** | 团队归档闭环 | 30 天无活跃 | `.archived/` 目录 | 定时任务扫描 + 软删除 + 冷存储 |

---

## 3. 功能性需求详述

> **编号约定**：`FR-{模块}-{序号}`，例如 `FR-TEAM-01`

### 3.1 模块总览

```
┌─────────────────────────────────────────────────────────┐
│  HTMS 功能模块树                                         │
├─────────────────────────────────────────────────────────┤
│  M-TEAM     团队管理（CRUD、克隆、归档）                  │
│  M-TEMPLATE 模板市场                                       │
│  M-WORKFLOW 工作流 DAG（声明、执行、可视化）               │
│  M-TASK     任务全生命周期                                  │
│  M-COPILOT  智能 HR Copilot（Phase 3）                     │
│  M-ASSET    数字资产（Entity First）                       │
│  M-DASH     Dashboard & 统计（复用 9120）                  │
│  M-AUTH     认证授权（OAuth2 + 本地账户）                  │
└─────────────────────────────────────────────────────────┘
```

### 3.2 M-TEAM · 团队管理

#### FR-TEAM-01 · 创建团队（克隆模板）

| 项 | 内容 |
|----|------|
| **功能定位** | 用户从内置或自定义模板创建可运行的 Team 实例 |
| **前置条件** | ① 用户已登录；② 模板存在且未被禁用；③ 配额未满（per-user max_teams ≤ 20） |
| **业务逻辑** | 1. 校验 template_id 存在<br>2. 为每个 member 校验/创建对应 profile（idempotent）<br>3. 创建独立 Kanban board（`tenant=team_slug`）<br>4. 写 `~/.hermes/teams/{slug}.yaml`<br>5. 注册团队元数据索引到 SQLite（`teams_meta` 表）<br>6. 返回 Team DTO + slug |
| **输入** | `POST /api/teams/clone` `{template_id, slug, overrides?}` |
| **输出** | `201 Created` `{id, slug, members_count, created_at, dashboard_url}` |
| **异常分支** | 409 slug 已存在；402 配额超限；422 模板校验失败；503 profile 创建失败 |
| **幂等性** | MUST 支持 `Idempotency-Key` header，重放返回原结果 |

#### FR-TEAM-02 · 启动/暂停团队

| 项 | 内容 |
|----|------|
| **功能定位** | 批量管理 team 内所有 profile 的 gateway 生命周期 |
| **业务逻辑** | start：并行启动所有 member profile（gateway.install + start），每 2s 检查 alive<br>pause：发送 SIGTERM 等待 10s，再 SIGKILL<br>任一失败 → 整体事务回滚（启动失败的 profile 全部停止） |
| **后置条件** | `start` 后 30s 内所有 profile.alive=true；`pause` 后 5s 内所有 profile.alive=false |
| **输入** | `POST /api/teams/{slug}/start` / `/pause` |
| **输出** | `202 Accepted` `{task_id, members: [{profile, target_state}]}` |
| **异常分支** | 404 team 不存在；409 team 已在目标状态；504 部分启动超时 |

#### FR-TEAM-03 · 归档团队

| 项 | 内容 |
|----|------|
| **业务逻辑** | 设 `status=archived`，移动 YAML 到 `~/.hermes/teams/.archived/{YYYY-MM}/{slug}.yaml`，冻结关联 Kanban board（仅可读） |
| **后置条件** | 30 天后定时清理 `.archived/` 软删除超过保留期的数据 |
| **保留策略** | `archived_retention_days` 默认 90，可配置 |

#### FR-TEAM-04 · 团队健康度聚合

聚合字段：
```yaml
{
  "running_profiles": int,        # gateway_running=true 数
  "task_summary": {9 态枚举},       # 来自 kanban_db.list_tasks
  "sessions_total": int,         # sum of member.sessions
  "disk_total_mb": int,
  "last_active_at": ISO8601,
  "error_rate_24h": float         # blocked/(running+blocked+done) in 24h
}
```

### 3.3 M-TEMPLATE · 团队模板市场

#### FR-TEMPLATE-01 · 模板枚举与筛选

| 项 | 内容 |
|----|------|
| **筛选维度** | category ∈ {data, dev, content, product, ops, custom}、tags、builtin_only、author |
| **排序** | `home_sort DESC`、`clone_count DESC`、`last_updated DESC` |
| **分页** | 默认 `pageSize=20`，MUST 支持 `?page=1&size=20` |

#### FR-TEMPLATE-02 · 模板克隆量计数

- 每次 `POST /api/teams/clone` 成功 → `UPDATE templates SET clone_count = clone_count + 1`
- 增量 MUST 走 SQLite WAL，无锁冲突
- 展示时 `clone_count` 字段 MUST 反映累计克隆次数（社交证明）

#### FR-TEMPLATE-03 · 内置模板预置

| Template ID | Category | Member Profiles | 适用场景 |
|------------|----------|----------------|---------|
| `t-data-analytics` | data | ba, dataclean, model, visual, report | 业务数据分析链 |
| `t-software-dev` | dev | pm, work, test, writer | 软件研发流水线 |
| `t-content-create` | content | writer + 1 helper | 内容创作 |

### 3.4 M-WORKFLOW · 工作流 DAG

#### FR-WORKFLOW-01 · 工作流声明（Schema）

```yaml
workflow:
  schema_version: "1.0"
  start: "ba"                       # entry node key
  steps:
    - key: "ba"
      profile: "ba"
      inputs_from: []               # 上游节点 keys
      outputs_to: ["dataclean"]
      task_template:
        title: "分析需求：{{input.title}}"
        body: "{{input.body}}"
        priority: 1
      timeout_seconds: 1800
      on_failure: "block"           # block | retry | skip
    - key: "dataclean"
      profile: "dataclean"
      inputs_from: ["ba"]
      outputs_to: ["model"]
      ...
```

**校验 MUST 包含**：
1. DAG 无环（DFS 检测）
2. `start` 引用的 key 必须存在
3. `inputs_from` 引用的 key 必须存在
4. 至少 1 个 step

#### FR-WORKFLOW-02 · 工作流执行

| 阶段 | 行为 |
|------|------|
| 触发 | 用户在 UI 点「执行」或定时器触发（`scheduled` 状态自动 ready） |
| 拆解 | `start` step 创建初始 task，其他 step 作为 children（`parent_id` 链） |
| 调度 | 沿 DAG 拓扑序派发：所有 parent done → child ready |
| 完成 | 所有 step done → 整体 workflow 标记 `done` |
| 中断 | 任一 step blocked → 整体 workflow 标记 `blocked`，等用户介入 |

#### FR-WORKFLOW-03 · DAG 可视化（Phase 3）

使用 React Flow 渲染：
- 节点 = step（显示 profile 名 + 状态 dot）
- 边 = `outputs_to` 关系
- 实时高亮当前 running 的节点
- 支持拖拽编辑（CRUD step），保存即更新 YAML

### 3.5 M-TASK · 任务全生命周期

#### FR-TASK-01 · 任务 CRUD

| 项 | 内容 |
|----|------|
| **创建** | `POST /api/teams/{slug}/tasks` `{title, body, priority, assignee, workflow_template_id, parent?}` |
| **读取** | `GET /api/tasks/{id}` 返回 task DTO + run history + comments |
| **更新** | `PATCH /api/tasks/{id}` 仅 owner / admin 可改 `title/body/priority`，状态转移走专用端点 |
| **删除** | `DELETE /api/tasks/{id}` 软删除（archived 状态） |

#### FR-TASK-02 · 状态转移控制

```yaml
# MUST 满足的状态转移矩阵
transitions:
  triage:    [todo, archived]
  todo:      [scheduled, ready, archived]
  scheduled: [ready, archived]
  ready:     [running, archived, blocked]
  running:   [review, done, blocked]
  blocked:   [ready, archived]
  review:    [done, ready]
  done:      []                # 终态
  archived:  []                # 终态
```

非法转移返回 `409 Conflict` + 当前合法转移列表。

#### FR-TASK-03 · Task 抢占（claim_lock）

- `dispatcher` 调度时 `UPDATE tasks SET claim_lock=?, claim_expires=? WHERE id=? AND status='ready'`
- `claim_expires = now + 60s`，worker 每 30s 续期
- 若 expires 已过但 status=running → 强制降级 blocked，触发新一次调度

#### FR-TASK-04 · Task 看板 UI（Phase 1 核心）

9 列横向布局（参考 wireframes §3）：
- 列宽自适应，done 列默认折叠为统计条
- 卡片 MUST 显示：id、title、priority、assignee、workflow_template_id、worker/error（按状态）
- 拖拽改 status SHOULD 支持（MUST 在 Phase 2 实现）
- 轮询刷新 SHOULD 10s（MUST ≤ 30s）

### 3.6 M-DASH · Dashboard & 统计

#### FR-DASH-01 · Profile 健康度卡（9120 现有）

字段：`name / pid / alive / http / sessions / disk_mb / last_session_age_hours / quota`
轮询间隔：`30s`（已有）

#### FR-DASH-02 · Team 概览卡（新增）

字段：`slug / name / status / member_count / running_profiles / task_summary / sessions_total / last_active`
轮询间隔：`30s`

#### FR-DASH-03 · 全局统计 chip

聚合字段：
- 团队总数（active/archived）
- Profile 总数 / 运行中
- 今日 task 数 / 完成率
- 累计 sessions
- 磁盘总占用

### 3.7 M-AUTH · 认证授权（v2 暂缓，v1 沿用本地会话）

| 项 | v1（沿用 9120 现有） | v2 演进方向 |
|----|---------------------|------------|
| 认证 | Dashboard OAuth + 本地 cookie | OAuth2 + JWT |
| 授权 | `dashboard_auth/public_paths` 白名单 | 完整 RBAC |
| 审计 | `dashboard_auth/audit.py` 现有 | 全部 API 调用日志 |

> **MUST** v2 前完成 RBAC 完整迁移；v1 内仅 Owner / Admin / Member 三级角色。

---

## 4. 非功能性需求（系统架构约束）

### 4.1 性能指标

| 指标 | 目标值 | 测试方法 | 优先级 |
|------|--------|---------|--------|
| Dashboard 首屏 LCP (P95) | ≤ 1.5s | Lighthouse / WebPageTest | P0 |
| Dashboard LCP (P99) | ≤ 2.5s | 同上 | P0 |
| API RT P50 | ≤ 50ms | Locust 压测 | P0 |
| API RT P95 | ≤ 200ms | 同上 | P0 |
| API RT P99 | ≤ 500ms | 同上 | P0 |
| Kanban 看板渲染（100 cards） | ≤ 200ms | 浏览器 Performance | P1 |
| Dashboard 并发用户 | ≥ 50 | Locust 100 RPS × 30min | P0 |
| API TPS | ≥ 200 | Locust 阶梯加压 | P0 |
| 单 Team 并发 task 数 | ≤ 10（软限）/ 20（硬限） | 配置校验 | P1 |
| 全平台 task 队列吞吐 | ≥ 1000 tasks/min | 压测 + 调度延迟观测 | P2 |

### 4.2 可靠性与可用性

#### 4.2.1 SLA 目标

| 服务 | SLA 等级 | 年度可用性 | 停机窗口 |
|------|---------|-----------|---------|
| Dashboard (9120) | 99.5% | ≤ 43.8h/year | 周三 02:00-04:00 维护窗 |
| API (FastAPI) | 99.9% | ≤ 8.7h/year | 同上 |
| Kanban DB | 99.95% | ≤ 4.3h/year | 同上 |
| Profile Gateway | 99.0%（best-effort） | ≤ 87.6h/year | 按需重启 |

#### 4.2.2 数据一致性模型

| 数据 | 一致性 | 实现机制 |
|------|--------|---------|
| Team YAML 配置 | 强一致（per-file lock） | `fcntl` 文件锁 + 写时校验 schema |
| Kanban tasks 表 | 强一致 | SQLite WAL + 单写多读 |
| Profile sessions | 最终一致（≤ 5s） | 心跳 + 缓存 |
| Dashboard 实时数据 | 最终一致（30s 内） | 30s 轮询 |

#### 4.2.3 容灾备份策略

| 资产 | RPO | RTO | 备份策略 |
|------|-----|-----|---------|
| Kanban DB (`kanban.db`) | ≤ 1h | ≤ 30min | WAL + hourly snapshot → `~/.hermes/backup/kanban-{ts}.db` |
| Teams YAML 目录 | ≤ 24h | ≤ 1h | git 仓库托管（每日 commit）+ 本地副本 |
| Profile SOUL.md | ≤ 24h | ≤ 1h | 同上 |
| Sessions DB（每个 profile） | ≤ 24h | ≤ 4h | 每日 archive 到冷存储 |

**MUST**：备份脚本在 `hermes-dashboard/scripts/backup.sh`，cron 每日 03:00 触发。

### 4.3 安全性

#### 4.3.1 身份认证

| 维度 | v1（沿用） | v2 目标 |
|------|----------|--------|
| 本地账户 | 手机号 + 密码（BCrypt cost=12） | 不变 |
| 远程账户 | OAuth 2.0 (Google / GitHub) | 增加企业 SSO (SAML/OIDC) |
| 会话管理 | Dashboard Session Token（HttpOnly + SameSite=Strict） | JWT (RS256) + Refresh Token |
| 凭证轮换 | `dashboard_auth/audit.py` 已支持 | 增加 API Key 主动轮换 |

#### 4.3.2 权限控制（RBAC）

```
Role Hierarchy:
  Owner (1)
    └─ Admin (N)
        └─ Member (M)
            └─ Viewer (K)
```

**实现**：JWT claims 携带 `role`、`team_ids[]`，API 中间件做 capability check。

#### 4.3.3 数据脱敏

| 字段类型 | 脱敏规则 |
|---------|---------|
| API Key / Webhook Secret | MUST 全程 mask（`sk-***`），日志中禁明文 |
| 手机号 / 邮箱 | 中间 4 位 `*` 替换 |
| Session 内容 | Owner / Admin 可见，Member 仅看自己参与的 |
| 任务 body | 文本嵌入的密钥模式（如 `sk-[A-Za-z0-9]{20,}`）自动 mask |

#### 4.3.4 审计跟踪

- **MUST**：所有写操作（POST/PUT/PATCH/DELETE）写入 `audit_logs` 表
- 字段：`ts / actor / action / resource_type / resource_id / before_hash / after_hash / ip`
- 保留期 ≥ 1 年，archived 后冷存储

### 4.4 可扩展性

#### 4.4.1 微服务拆分原则

当前 HTMS 是单进程 FastAPI monolith（沿用 9120）。演进路径：

```
v1 (Now)        单体 FastAPI + SQLite
                ↓
v2 (Year 1)     API Gateway + 5 微服务:
                - team-service (Team/Template CRUD)
                - task-service (Kanban 引擎)
                - workflow-engine (DAG 执行)
                - dashboard-aggregator (统计聚合)
                - notification-service (告警/通知)
                ↓
v3 (Year 2)     K8s + Service Mesh + 多租户隔离
```

**拆分原则 MUST**：
1. 按业务领域（DDD 限界上下文）拆，不按技术层拆
2. 每个 service 独立 DB schema（database-per-service）
3. 服务间调用 MUST 走 gRPC 或异步事件，不直接共享 DB

#### 4.4.2 插件化架构

| 插件类型 | 加载机制 | 示例 |
|---------|---------|------|
| **Skill Plugin** | `skills/<name>/SKILL.md` | omnify-analysis, writing-plans |
| **MCP Server** | `~/.hermes/mcp/{name}/` | datayes, github |
| **Team Template** | `~/.hermes/teams/_templates/*.yaml` | t-data-analytics |
| **Dashboard Card** | `web/src/cards/<name>.tsx` | ProfileCard, TeamCard |
| **API Endpoint** | `hermes_cli/api/<name>.py` | `/api/teams/*` |

**MUST**：所有插件通过统一 manifest（YAML/JSON）声明能力，由 plugin registry 注册。

#### 4.4.3 中间件选型规范

| 类别 | 选型 | 备注 |
|------|------|------|
| Web Server | FastAPI + Uvicorn | 已有 |
| Database | SQLite (WAL) | 适合 ≤ 1000 teams；超过迁移 PostgreSQL |
| 缓存 | 进程内 LRU（`cachetools`）→ Redis | v2 引入 |
| 消息队列 | 进程内 queue → Redis Streams / NATS | v2 引入 |
| 对象存储 | 本地 FS → 阿里云 OSS / S3 | 备份用 |
| 前端 | Vite + React + TypeScript | 已有 |
| UI 组件 | 原生 CSS + Tailwind（v2） | 暂不引重型 UI 库 |
| DAG 可视化 | React Flow | Phase 3 |
| 监控 | 进程 metrics → Prometheus | v2 |
| 日志 | 结构化 JSON → Loki / ELK | v2 |

---

## 5. 数据架构与接口规范

### 5.1 核心实体关系（ER）逻辑建模

```mermaid
erDiagram
    USER ||--o{ TEAM_MEMBER : owns
    USER ||--o{ TEAM : creates
    TEAM ||--|{ TEAM_MEMBER : contains
    TEAM ||--o| WORKFLOW : declares
    TEAM ||--o{ TASK : scopes
    TEAM_TEMPLATE ||--o{ TEAM : clones_from
    WORKFLOW ||--|{ WORKFLOW_STEP : composed_of
    WORKFLOW_STEP ||--|| PROFILE : references
    TASK }o--|| PROFILE : assignee
    TASK }o--o| TASK : parent_of
    TASK ||--o{ RUN : executes
    TASK ||--o{ COMMENT : has
    TASK ||--o{ ATTACHMENT : has
    TEAM ||--o{ ASSET_BINDING : binds
    ASSET ||--o{ ASSET_BINDING : "bound by"

    USER {
        string id PK
        string email
        string phone
        string role
        datetime created_at
    }
    TEAM {
        string id PK
        string slug UK
        string name
        string description
        string status
        datetime created_at
        string created_by FK
        string template_id FK
    }
    TEAM_MEMBER {
        string id PK
        string team_id FK
        string profile UK
        string role
        int order
        bool is_lead
    }
    TEAM_TEMPLATE {
        string id PK
        string name
        string description
        string category
        int clone_count
        bool builtin
    }
    WORKFLOW {
        string id PK
        string team_id FK
        string start
        string schema_version
    }
    WORKFLOW_STEP {
        string id PK
        string workflow_id FK
        string key
        string profile FK
        json inputs_from
        json outputs_to
        int timeout_seconds
        string on_failure
    }
    TASK {
        string id PK
        string title
        string body
        string assignee FK
        string status
        int priority
        string tenant FK
        string workflow_template_id FK
        string claim_lock
        int claim_expires
        string worker_pid
        int consecutive_failures
        string session_id
        datetime created_at
    }
    PROFILE {
        string name PK
        string path
        bool gateway_running
        int sessions
        int disk_mb
        string soul_md
    }
    ASSET {
        string id PK
        string name
        string entity_type
        string content_path
    }
```

**关键设计决策**：
1. **TEAM 与 PROFILE 是多对多**（通过 TEAM_MEMBER）—— Profile 可属于多个 Team
2. **TASK.tenant FK → TEAM.slug** —— Kanban board 通过 tenant 字段隔离（不引入物理多 DB）
3. **WORKFLOW 与 TEAM 1:1** —— 一个 Team 一个工作流（Phase 1）；v2 可支持多版本

### 5.2 关键数据字典

#### 5.2.1 Team YAML Schema

```yaml
# ~/.hermes/teams/{slug}.yaml
team:
  schema_version: "1.0"          # MUST
  id: uuid                       # MUST
  slug: string                   # MUST, kebab-case, unique
  name: string                   # MUST, 1-64 chars
  description: string            # OPTIONAL, ≤ 500 chars
  status: enum                   # active | paused | archived
  created_at: ISO8601
  created_by: string             # user id
  template_id: string            # OPTIONAL
  template_version: string       # OPTIONAL, semver
  home_sort: int                 # DEFAULT 0
  members:
    - profile: string            # FK → profile name
      role: string               # 在 team 中的角色名
      order: int                 # 排序权重
      is_lead: bool              # DEFAULT false
  workflow:
    start: string                # entry step key
    steps:
      - key: string
        profile: string
        inputs_from: string[]
        outputs_to: string[]
        timeout_seconds: int     # DEFAULT 1800
        on_failure: enum         # block | retry | skip
        task_template:
          title: string
          body: string
          priority: int          # 0-9, 0 最高
  assets:
    - string                     # path under knowledge/
  tools:
    - string                     # skill name
```

**校验规则（MUST）**：
- `slug` 匹配 `^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$`
- `members` 至少 1 个，最多 10 个
- 至少 1 个 member `is_lead=true`
- workflow.steps 形成 DAG（无环）

#### 5.2.2 Task Status 枚举

```python
VALID_STATUSES = {
    "triage":    "用户刚创建 v1 spec，等 spec flesher 完善",
    "todo":      "spec 已完善，等待依赖满足",
    "scheduled": "已配置定时/触发器，未到执行时间",
    "ready":     "依赖已满足，可被 dispatcher 抢占",
    "running":   "worker 正在执行",
    "blocked":   "执行失败或超时，等待人工介入",
    "review":    "goal_mode 完成，等人工 review",
    "done":      "正常完成（终态）",
    "archived":  "软删除（终态）"
}
```

#### 5.2.3 Task 状态转移矩阵（强约束）

| From \ To | triage | todo | scheduled | ready | running | blocked | review | done | archived |
|----------|:------:|:----:|:---------:|:-----:|:-------:|:-------:|:------:|:----:|:--------:|
| triage     |    -    |   ✅  |     -     |   -   |    -    |    -    |   -    |   -  |    ✅    |
| todo       |    -    |   -   |     ✅     |   ✅   |    -    |    -    |   -    |   -  |    ✅    |
| scheduled  |    -    |   -   |     -     |   ✅   |    -    |    -    |   -    |   -  |    ✅    |
| ready      |    -    |   -   |     -     |   -   |    ✅    |    ✅    |   -    |   -  |    ✅    |
| running    |    -    |   -   |     -     |   -   |    -    |    ✅    |   ✅   |   ✅ |    -     |
| blocked    |    -    |   -   |     -     |   ✅   |    -    |    -    |   -    |   -  |    ✅    |
| review     |    -    |   -   |     -     |   ✅   |    -    |    -    |   -    |   ✅ |    -     |
| done       |    -    |   -   |     -     |   -   |    -    |    -    |   -    |   -  |    -     |
| archived   |    -    |   -   |     -     |   -   |    -    |    -    |   -    |   -  |    -     |

### 5.3 API 设计规范

#### 5.3.1 RESTful 风格约定

| 方法 | 路径 | 语义 | 幂等性 |
|------|------|------|--------|
| GET | `/api/teams` | 列出 teams | ✅ |
| POST | `/api/teams` | 创建空白 team | ❌ |
| POST | `/api/teams/clone` | 从模板克隆 | ✅（带 Idempotency-Key） |
| GET | `/api/teams/{slug}` | 获取详情 | ✅ |
| PATCH | `/api/teams/{slug}` | 更新元数据 | ✅ |
| DELETE | `/api/teams/{slug}` | 归档 | ✅ |
| POST | `/api/teams/{slug}/start` | 启动 | ❌ |
| POST | `/api/teams/{slug}/pause` | 暂停 | ✅ |
| GET | `/api/teams/{slug}/tasks` | 列出任务（分页） | ✅ |
| POST | `/api/teams/{slug}/tasks` | 创建任务 | ❌（带 key 幂等） |
| GET | `/api/tasks/{id}` | 任务详情 | ✅ |
| PATCH | `/api/tasks/{id}` | 更新字段 | ✅ |
| POST | `/api/tasks/{id}/transition` | 状态转移 | ❌ |
| GET | `/api/templates` | 模板列表 | ✅ |
| GET | `/api/dashboard/data.json` | 仪表盘聚合（9120 兼容） | ✅ |
| GET | `/api/dashboard/teams.json` | 团队概览 | ✅ |

**统一响应格式**：

```json
{
  "data": { ... },
  "meta": {
    "request_id": "uuid",
    "ts": "2026-06-17T...",
    "version": "1.0.0"
  }
}
```

错误响应：
```json
{
  "error": {
    "code": "TEAM_SLUG_CONFLICT",
    "message": "Slug 'data-analytics' already exists",
    "details": { "existing_slug": "data-analytics", "owner": "user-123" }
  },
  "meta": { "request_id": "uuid", "ts": "..." }
}
```

#### 5.3.2 错误码规范

| 类别 | 前缀 | 示例 |
|------|------|------|
| 客户端 4xx | `4XX_*` | `400_BAD_REQUEST`, `404_NOT_FOUND`, `409_CONFLICT`, `422_VALIDATION` |
| 服务端 5xx | `5XX_*` | `500_INTERNAL`, `503_UNAVAILABLE`, `504_TIMEOUT` |
| 业务域 | `TEAM_*` / `TASK_*` / `TPL_*` | `TEAM_SLUG_CONFLICT`, `TASK_INVALID_TRANSITION` |

完整错误码列表见附录 B（设计阶段输出）。

#### 5.3.3 分页与排序

- Query: `?page=1&size=20&sort=-created_at`
- Response 包裹 `meta.pagination`：
```json
{
  "meta": {
    "pagination": {
      "page": 1, "size": 20,
      "total": 156, "total_pages": 8,
      "has_next": true, "has_prev": false
    }
  }
}
```

#### 5.3.4 第三方系统集成方案

| 集成对象 | 协议 | 鉴权 | 用途 |
|---------|------|------|------|
| Multica（上游 RPC） | gRPC | mTLS | Issue / Epic 同步 |
| WeChat Work（IM） | WebHook + WSS | API Token | 通知/审批 |
| GitHub | REST v3 | OAuth2 Token | Issue 双向同步（v2） |
| Datayes 研报 | HTTPS | API Key | 数据源 |
| 阿里云 OSS | S3-compatible | AccessKey | 备份归档 |

### 5.4 事件契约（v2 引入，Phase 1 占位）

```yaml
# event 主题命名规范
topic: "htms.team.{event_type}.{version}"
examples:
  - "htms.team.created.v1"
  - "htms.task.transitioned.v1"
  - "htms.workflow.started.v1"

payload:
  event_id: uuid
  ts: ISO8601
  actor: user_id
  data: object
  schema_version: "1.0"
```

---

## 6. 实施规划与风险管理

### 6.1 技术攻坚点（预研方向）

| ID | 攻坚点 | 预研方案 | 风险等级 |
|----|--------|---------|---------|
| **TR-01** | **多 Profile 并发启动的资源争抢** | 引入 semaphore + profile-level locking；启动顺序按 DAG 拓扑 | 高 |
| **TR-02** | **DAG 执行的幂等性 & 断点续跑** | `workflow.run_id` + step checkpoint；失败后从最近的 checkpoint 续跑 | 高 |
| **TR-03** | **SQLite 在高并发下的写性能** | 评估升级到 PostgreSQL 的成本；引入 connection pooling；WAL 调优 | 中 |
| **TR-04** | **Task 9 态机的并发抢占** | 已有 `claim_lock` + `claim_expires` 机制，需压测验证 1000 tasks/min 下稳定性 | 中 |
| **TR-05** | **YAML Schema 版本演进** | 引入 `schema_version` 字段 + 迁移脚本 `migrations/teams/v1_to_v2.py` | 低 |
| **TR-06** | **前端 9120 单页性能瓶颈** | 引入路由懒加载、虚拟列表、useFetch SWR 模式 | 中 |
| **TR-07** | **Copilot 自然语言 → Team 推荐** | 现有 agent-team skill 二次封装；用 pm profile 作为 LLM 后端；prompt 模板化 | 中 |
| **TR-08** | **跨 Profile 数据隔离 vs 共享** | 默认隔离；通过显式 `Asset Binding` 显式共享；审计所有共享访问 | 高 |

### 6.2 MVP（v1）发布范围

#### 6.2.1 In-Scope（必须）

| 模块 | 功能 | 优先级 |
|------|------|--------|
| M-TEAM | CRUD + 启动/暂停/归档 | P0 |
| M-TEMPLATE | 3 个内置模板 + 克隆 | P0 |
| M-TASK | 9 态 Kanban UI + CRUD | P0 |
| M-DASH | Team Tab + Profile Tab 并存 | P0 |
| M-WORKFLOW | YAML 声明（无画布）| P1 |
| 数据 | Team YAML 持久化 + Kanban 复用 | P0 |

#### 6.2.2 Out-of-Scope（v1 不做）

| 项 | 推迟到 | 理由 |
|----|--------|------|
| DAG 画布编辑器 | Phase 3 (v1.2) | React Flow 集成成本高 |
| Copilot 自然语言 | Phase 3 (v1.2) | 依赖 pm profile 稳定性 |
| 第三方 Team 模板市场（社区） | v2 | 需要 repo + 审核机制 |
| SSO / SAML | v2 | 企业版 |
| gRPC 微服务拆分 | v2/v3 | 当前 QPS 不需要 |
| 多租户隔离 | v3 | 当前单租户 |

### 6.3 迭代路线图（Roadmap）

```
2026 Q3-Q4: v1.0 MVP
├── Phase 1 (Week 1-2):   Team 视角 + 任务看板       ← 本文档当前重点
├── Phase 2 (Week 3-4):   模板市场 + Onboarding
├── Phase 3 (Week 5-8):   Copilot + DAG 画布
└── Phase 4 (Week 9-10):  稳定性 / 性能调优

2027 Q1: v1.1 增强
├── 拖拽改 task status
├── Task 详情抽屉 + 评论
├── 实时通知（WebSocket）
└── 性能优化（LCP ≤ 1.0s）

2027 Q2-Q3: v2 微服务化
├── API Gateway (Kong/APISIX)
├── team-service / task-service / workflow-engine 拆分
├── PostgreSQL 迁移 + Redis 缓存
└── SSO + 完整 RBAC

2027 Q4+: v3 智能化 + 多租户
├── Agent 自适应调度
├── 多租户 SaaS
└── 跨 Team 联邦协作
```

### 6.4 风险登记表

| 风险 ID | 描述 | 概率 | 影响 | 缓解措施 | 负责人 |
|--------|------|:----:|:----:|---------|--------|
| **R-01** | 9120 dashboard 已有 13 profile 用户依赖，新 UI 改版引起抵触 | 中 | 中 | Phase 1 严格向后兼容；A/B 测试；2 周灰度 | PM |
| **R-02** | work profile 单点承担 6/10 任务，长时间单点故障 | 高 | 高 | assistant / test profile 接管备选；任务超时降级 | TL |
| **R-03** | Kanban DB 在 50+ Team × 100+ tasks 时性能下降 | 中 | 高 | 早期压测；索引优化；PostgreSQL 迁移路径 | 架构 |
| **R-04** | YAML 配置错误导致 team 启动失败 | 中 | 中 | 强 schema 校验 + 启动前 dry-run；保留最近 3 个 healthy 版本 | 架构 |
| **R-05** | 智能 HR Copilot 误推荐导致用户搭错团队 | 中 | 中 | 推荐 MUST 标注 confidence；用户确认后才落库 | TL |
| **R-06** | 备份恢复演练不足，灾难时 RTO 超标 | 低 | 高 | 季度演练；自动化恢复脚本 | SRE |
| **R-07** | 第三方 API（Datayes / OSS）限流影响任务 | 中 | 中 | 引入 circuit breaker；缓存层 | 后端 |
| **R-08** | 模板市场冷启动，无第三方贡献 | 高 | 中 | 内置 5+ 高质量模板；运营激励 | PM |

### 6.5 资源估算

| 角色 | FTE | 持续时间 |
|------|:---:|:--------:|
| Tech Lead | 0.3 | 10 周 |
| 后端工程师 | 1.0 | 8 周（Phase 1-3） |
| 前端工程师 | 1.0 | 6 周（Phase 1-2） |
| 测试工程师 | 0.5 | 4 周（Phase 1 + Phase 4） |
| 产品经理 | 0.3 | 10 周 |
| UX 设计师 | 0.2 | 2 周（Phase 2 Onboarding） |
| 技术文档 | 0.2 | 2 周 |

### 6.6 验收标准（Definition of Done · DoD）

每条 Issue 完成必须满足：

- [ ] 代码合并至主干，CI 全部通过
- [ ] 单元测试覆盖率 ≥ 80%
- [ ] E2E 关键路径测试通过
- [ ] API 文档（OpenAPI 3.1）已更新
- [ ] CHANGELOG.md 已更新
- [ ] 性能基准达标（参考 §4.1）
- [ ] 安全检查通过（无 OWASP Top 10 高危项）
- [ ] 文档同步更新（用户文档 + 概念文档）
- [ ] PM + Tech Lead 双签

---

## 附录 A · 术语表

| 术语 | 定义 |
|------|------|
| **Team** | 一组 Profile + 工作流 + 资产的逻辑编排单元 |
| **TeamTemplate** | Team 的不可变模板，可被克隆生成新 Team 实例 |
| **Profile** | Hermes 单个 AI Agent 运行时（独立 sessions/、SOUL.md） |
| **Workflow** | Team 内的 DAG，描述 step 之间的依赖与编排 |
| **Task** | Kanban 9 态机中的一个工作单元 |
| **Dispatcher** | 抢占 ready task 并分配给 worker 的调度器 |
| **Worker** | 实际执行 task 的 profile 进程 |
| **Copilot** | 智能 HR，对话式搭团队 |
| **HTMS** | Hermes Team Management System，本文档描述对象 |
| **WAT** | Weekly Active Teams，北极星指标 |

## 附录 B · 错误码清单（详细）

> Phase 1 实现时同步产出，本附录在 Phase 1 评审时定稿。

| HTTP | Code | 说明 |
|------|------|------|
| 400 | `BAD_REQUEST` | 通用参数错误 |
| 401 | `UNAUTHENTICATED` | 未登录 |
| 403 | `FORBIDDEN` | 无权限 |
| 404 | `NOT_FOUND` | 资源不存在 |
| 409 | `TEAM_SLUG_CONFLICT` | slug 已存在 |
| 409 | `TASK_INVALID_TRANSITION` | 非法状态转移 |
| 409 | `TEAM_ALREADY_RUNNING` | team 已在目标状态 |
| 422 | `TEAM_VALIDATION_FAILED` | YAML schema 校验失败 |
| 422 | `WORKFLOW_HAS_CYCLE` | DAG 有环 |
| 422 | `WORKFLOW_MISSING_START` | start 节点不存在 |
| 429 | `RATE_LIMITED` | 超过速率限制 |
| 500 | `INTERNAL` | 未知错误 |
| 503 | `PROFILE_UNAVAILABLE` | profile 创建失败 |
| 504 | `TEAM_START_TIMEOUT` | team 启动超时 |

## 附录 C · 变更控制

本文档变更需走 `/change-request` 流程：
1. 创建 CR（含 RFC 编号、影响面、回滚方案）
2. 架构委员会评审（≥ 3 票通过）
3. 文档版本号 SemVer bump
4. CHANGELOG.md 同步记录
5. 通知所有相关方（订阅 mailing list）

---

**END OF PRD v1.0.0-rc.1**

> **下一步行动**：
> 1. 评审本文档（架构委员会 + PM + Tech Lead 三方评审会）
> 2. 评审通过后激活 `phase1-issues.json` 10 个 Issue
> 3. 启动 Phase 1 Day 1：`hermes_cli/teams.py` 数据模型实现
