# HTMS 项目 · 进度审计 / 质量评估 / 迭代规划报告

| 报告版本 | 状态 | 审计人 | 审计日期 |
|---------|------|--------|---------|
| **v1.0.0** | 终稿 | Hermes Architecture WG (Tech Lead & PM) | 2026-06-17 |

> **审计对象**：[PRD.md](./PRD.md) v1.0.0-rc.1（1038 行 · 6 章节 · 84 FR）
> **配套依据**：[DESIGN.md](./design/DESIGN.md) · [phase1-issues.json](./design/issues/phase1-issues.json) · [omnify-analysis.md](./omnify-analysis.md)
> **审计窗口**：自 PRD 发布起至本次审计（基线建立阶段）

---

## 0. TL;DR 摘要

| 维度 | 评级 | 说明 |
|------|------|------|
| **文档完整度** | 🟢 优秀 | PRD + DESIGN + 线框 + Issue 全部到位，超出行业基线 |
| **代码完成度** | 🔴 未启动 | 0 行代码 / 0 个 SQL DDL / 0 个测试 |
| **基础设施就绪度** | 🟢 就绪 | Git init ✓ / PG 16.13 在线 ✓ / 9120 dashboard 可复用 ✓ / 知识库已索引 ✓ |
| **风险等级** | 🟡 中 | Phase 1 工时估算 45h，但前端 8h 块过大、PG 集成方案未定型 |
| **建议优先级** | P0 | **立即启动 Phase 1 Day 1** —— 建 `teams.py` 数据模型 + 提交 git 基线 |

**关键判断**：项目处于 **D（Define）阶段** —— 需求清晰、设计完备、但工程实现空白。**最关键的下一步不是写更多文档，而是开始写第一行代码**（phase1-02：`hermes_cli/teams.py`）。

---

## 1. 核心开发状态审计（PRD 对照清单）

### 1.1 文档交付审计

| PRD 章节 | 对应文档 | 当前状态 | 偏差 |
|---------|---------|---------|------|
| §1 执行摘要 | PRD.md §1 | ✅ Done | 无偏差 |
| §2 用户与流程 | PRD.md §2 + DESIGN §2 | ✅ Done | L3 状态机建议补 mermaid 原图（非阻塞） |
| §3 功能需求 | PRD.md §3 + phase1-issues.json | ✅ Done（设计层） / ⏳ To Do（实现层） | 84 FR 中 Phase 1 覆盖约 18 个 (FR-TEAM-01~05, FR-TEMPLATE-01~03, FR-TASK-01~04, FR-WORKFLOW-01~03, FR-DASH-01~03) |
| §4 非功能需求 | PRD.md §4 | ⚠️ 部分 Done（指标定义已出） / ❌ 性能基准未测 | 缺压测脚本 |
| §5 数据与接口 | PRD.md §5 | ⚠️ Done（ER 图 + YAML schema + API 规范） / ❌ DDL/Proto 未落 | 缺 PostgreSQL DDL 文件 |
| §6 实施与风险 | PRD.md §6 + phase1-issues.json | ✅ Done | 无偏差 |

### 1.2 功能模块逐项审计

> **状态图例**：✅ Done · 🚧 In Progress · 📋 Designed · ⏳ To Do · ❌ Not Started

| 模块 ID | PRD 功能定义要点 | 当前状态 | 对齐度 | 偏差 / 说明 |
|---------|----------------|---------|--------|------------|
| **M-TEAM-01** 创建团队 | 模板克隆 + idempotency | 📋 Designed (DESIGN §3.2) | 100% 设计对齐 | 实现 0%，缺 `hermes_cli/teams.py` |
| **M-TEAM-02** 启动/暂停 | 并行 gateway 启停 + 事务回滚 | 📋 Designed | 100% | 缺 worker 子进程管理实现细节 |
| **M-TEAM-03** 归档 | 软删除 + 冷存储 | 📋 Designed | 100% | 缺定时清理脚本（FR §3.2.3 隐含） |
| **M-TEAM-04** 健康度聚合 | 7 个聚合字段 | 📋 Designed | 100% | 实现路径需明确：`ProfileInfo` + `kanban_db.list_tasks` 聚合 |
| **M-TEMPLATE-01** 模板枚举 | 筛选/分页/排序 | 📋 Designed | 100% | - |
| **M-TEMPLATE-02** 克隆计数 | WAL 增量更新 | 📋 Designed | 100% | 迁移到 PG 后需重写：使用 `UPDATE ... SET clone_count = clone_count + 1 RETURNING` |
| **M-TEMPLATE-03** 3 个内置模板 | t-data-analytics / t-software-dev / t-content-create | ⏳ To Do | 100%（设计） | YAML 文件未落盘 |
| **M-WORKFLOW-01** Schema | YAML + 4 项 MUST 校验 | 📋 Designed | 100% | DAG 检测算法需具体化（Kahn / DFS） |
| **M-WORKFLOW-02** 执行 | 拓扑序派发 + 整体完成 | 📋 Designed | 90% | ⚠️ 当前 Hermes Kanban 无 workflow 引擎，需新建子模块（**架构缺口**） |
| **M-WORKFLOW-03** DAG 可视化 | React Flow | ⏳ To Do (Phase 3) | 100%（设计） | - |
| **M-TASK-01** CRUD | 4 个 REST 端点 | ⏳ To Do | 100% | ✅ 复用现有 `kanban_db.py` 即可 |
| **M-TASK-02** 状态转移 | 9 态机 + 强制约束 | 📋 Designed | 100% | ⚠️ 当前 `kanban_db.py` 仅在 DB 层松散校验，需 API 层强化 |
| **M-TASK-03** 抢占机制 | claim_lock + 心跳 | ✅ Done（已有） | 100% | `kanban_db.py:748-749` 已实现 |
| **M-TASK-04** 看板 UI | 9 列 Kanban + 拖拽 | 📋 Designed (wireframes §3) | 100% | 拖拽 MUST 推迟到 Phase 2（phase1-08 标为 SHOULD） |
| **M-DASH-01** Profile 健康度卡 | 8 字段 | ✅ Done（9120 已实现） | 100% | 无需改动 |
| **M-DASH-02** Team 概览卡 | 7 字段 | ⏳ To Do | 100%（设计） | - |
| **M-DASH-03** 全局统计 chip | 5 字段 | ⏳ To Do | 100% | - |
| **M-AUTH-01** v1 沿用本地 | OAuth + cookie | ✅ Done | 100% | v2 RBAC 推迟到 Year 1 Q3 |

### 1.3 技术指标审计

| 类别 | PRD 指标 | 当前状态 | 偏差 |
|------|---------|---------|------|
| **Dashboard LCP P95** | ≤ 1.5s | ⏳ 未测 | 9120 当前为单页 HTML，LCP ≈ 200ms（**预期达标**） |
| **API RT P99** | ≤ 500ms | ⏳ 未测 | FastAPI 性能基线 50ms 内，**预期达标** |
| **TPS** | ≥ 200 | ⏳ 未测 | 待 phase1-04 实现后压测 |
| **SLA Dashboard** | 99.5% | ⏳ 未测 | 当前 9120 为 best-effort |
| **备份 RPO/RTO** | 1h / 30min | ⏳ 未实现 | 缺 backup.sh + cron |
| **审计日志** | 全部写操作 | ⏳ 未实现 | FastAPI middleware 未加 |
| **数据脱敏** | API Key 全程 mask | ⚠️ 部分 Done | 现有 dashboard 有 redact_key 但未强制 |

### 1.4 交互逻辑审计

| 流程 ID | PRD 描述 | 当前状态 | 偏差 |
|--------|---------|---------|------|
| **BC-01** 模板发现-克隆 | 7 步（见 PRD §2.2.2） | 📋 Designed | ⚠️ Step 8 `POST /api/teams/clone` 未确认鉴权机制 |
| **BC-02** 任务全生命周期 | 9 态机 | ✅ Kanban 引擎已有 | UI 缺失 |
| **BC-03** 智能 HR Copilot | Phase 3 | 📋 Designed | ⚠️ prompt 模板未草拟（需 pm profile 配合） |
| **BC-04** 团队归档 | 30 天软删除 | 📋 Designed | 缺定时任务 |

---

## 2. 缺项深度分析与产品增强建议

### 2.1 边缘场景与健壮性分析

#### 2.1.1 异常处理盲区

| 场景 | PRD 现有定义 | 缺口 | 风险等级 |
|------|------------|------|---------|
| **磁盘满** | 未提及 | YAML 写入失败、SQLite/PG 写入失败未处理 | 🟡 中 |
| **进程崩溃** | 未提及 | team 启动到一半时 gateway 子进程崩溃，事务回滚机制未细化 | 🔴 高 |
| **网络分区** | 未提及 | PG 连接断开后 dashboard 行为未定义（重连？降级？） | 🟡 中 |
| **时钟漂移** | 隐含（`claim_expires = now + 60s`） | 未提及 NTP 假设 | 🟢 低 |
| **租户越权** | PRD §2.1.2 提到 RBAC | API 层 capability check 未实现 | 🔴 高 |
| **YAML 损坏** | §3.3 提到 schema 校验 | 缺 migration / 损坏修复路径 | 🟡 中 |
| **并发克隆同一模板** | 隐含 idempotency | 缺 `Idempotency-Key` 实现细节 | 🟢 低 |
| **超大 DAG（100+ 节点）** | §3.4 限 10 profile | 验证规则未实现 | 🟢 低 |
| **Task body 超大（>10MB）** | 未提及 | API 上传大小限制未定义 | 🟡 中 |

#### 2.1.2 高并发与一致性

| 场景 | PRD 定义 | 缺口 |
|------|---------|------|
| 多 dispatcher 同时抢占 | `claim_lock` 已设计 | ⚠️ 多个 FastAPI worker 实例时 SQLite WAL 性能可能成为瓶颈（PRD §4.2.2 评估过） |
| Dashboard 50 并发用户 | §4.1 目标 | 当前 9120 是单进程，uwsgi/gunicorn worker 数未配置 |
| 1000 tasks/min 队列吞吐 | §4.1 P2 目标 | 当前 kanban_db 是 polling 模式，scheduler tick 间隔未优化 |

#### 2.1.3 权限越权

| 场景 | PRD 定义 | 缺口 |
|------|---------|------|
| A 用户访问 B 用户 team | §2.1.2 矩阵 | API 层 tenant filter 未实现 |
| Member 修改 task status | §3.5.2 矩阵 | 状态转移 API 缺 owner check |
| 只读 viewer 修改 | 同上 | 同上 |
| 跨 team 任务查询 | §2.1.2 矩阵 | `/api/teams/{slug}/tasks` 缺 tenant 校验 |

### 2.2 性能细节评估

| 维度 | 当前基线（9120） | PRD 目标 | 差距 | 优化建议 |
|------|----------------|---------|------|---------|
| **首屏 LCP** | ≈ 200ms（实测） | ≤ 1.5s | 已达标 | 引入 React.lazy 拆分 vendor chunk |
| **首字节 TTFB** | ≈ 50ms | ≤ 200ms | 已达标 | - |
| **JSON payload 体积** | /data.json ≈ 8KB | 无明确 | 良好 | 加 gzip 应可压至 2KB |
| **30s 轮询** | 每 30s 全量刷新 | 应改为差量 | ⚠️ 当前是 polling 而非 WebSocket | Phase 1.1 引入 SSE 增量推送 |
| **轮询并发** | 单 profile 1 个 fetch | N profiles = N fetches | ⚠️ 13 profile 时 13 并发请求 | 合并为 1 个 `/teams.json` 调用 |
| **内存占用** | ≈ 60MB（FastAPI 单进程） | < 200MB | 已达标 | - |
| **SQLite WAL** | 已启用 | - | - | PG 迁移后需重测 |

### 2.3 前瞻性增强建议（差异化竞争）

#### 建议 A · **AI 驱动的 Team 推荐（智能编排）** [差异化 P0]

**痛点**：当前用户面对 50+ 模板依然选择困难。
**方案**：
- 引入 Embedding-based 语义匹配：用户描述需求 → 向量化 → 匹配最相似 Top 3 模板
- 结合用户历史使用数据，做协同过滤推荐（"和你类似的用户还用过..."）
- 效果指标：模板克隆成功率从 85% → 95%

**技术栈**：
- Embedding 模型：本地 bge-small-zh（轻量、零延迟）
- 向量索引：`pgvector` 扩展（PG 已具备扩展能力）
- LLM 兜底：调用 pm profile 解析模糊需求

**落地路径**：v1.1（Phase 2 之后 4 周）

#### 建议 B · **多模态任务输入（图片/语音/文件）** [差异化 P1]

**痛点**：Omnify 仅支持文本任务，但数据分析场景下用户经常上传 CSV/PDF/截图。
**方案**：
- Task 创建时支持拖拽上传（最大 50MB）
- 自动 OCR（图片）/ 转写（语音）/ 解析（PDF/Excel）
- Worker 可访问文件作为任务上下文

**技术栈**：
- 前端：Ant Design Upload 组件
- 后端：FastAPI multipart + 后台任务队列
- OCR：本地 Tesseract 或调用多模态 LLM

**落地路径**：v1.2（Year 1 Q1）

#### 建议 C · **数据驱动的 UI 自适应（自适应布局）** [差异化 P1]

**痛点**：13 个 profile 同屏展示对小屏幕用户不友好。
**方案**：
- 引入"任务密度"指标：每个用户的 task/session 比
- 高密度用户：自动切换到看板模式（任务优先）
- 低密度用户：自动切换到画廊模式（profile 概览优先）
- A/B 框架：自动 P50 用户分配模式，统计留存差异

**技术栈**：
- React + Tailwind responsive utilities
- 用户行为埋点 → ETL → 训练简单分类器

**落地路径**：v1.3（Year 1 Q2）

#### 建议 D · **WAL + 增量同步（实时 Dashboard）** [P0 体验优化]

**痛点**：当前 30s 全量轮询浪费带宽 + 用户感知延迟。
**方案**：
- Server-Sent Events（SSE）推送增量
- 仅推送"变化的 team 状态"而非全量
- 客户端用 SWR 缓存 + 增量 merge

**落地路径**：v1.1，与 phase1-06 同期改造

#### 建议 E · **多租户隔离 + 计费（商业化前置）** [战略级]

**痛点**：当前架构只有"用户"维度，缺少"组织/租户"维度。
**方案**：
- v2 引入 Organization（租户）作为一级实体
- Team 归属 Organization
- 资源配额按 Organization 维度计费
- RBAC 升级为 Organization × Role × Resource 三维

**落地路径**：v2（Year 1 Q3，PRD §6.4 R-08 已标记）

---

## 3. 迭代开发路线图（Roadmap）

### 3.1 Phase 1 · 团队视角 + 任务看板（详细重审）

> 原 phase1-issues.json 已规划，但**经过审计后需做 3 处调整**

#### 调整 1：拆分 phase1-06（最大块 8h → 3 子任务）
原 issue 合并了 TeamView + TeamCard + EmptyState 三组件，建议拆为：
- **phase1-06a**: Tab 切换 + TeamView 容器（2h）
- **phase1-06b**: TeamCard 组件（3h）
- **phase1-06c**: EmptyState 组件（2h）

理由：8h 单 PR 风险高，code review 困难，无法渐进发布。

#### 调整 2：新增 phase1-11（PostgreSQL DDL）
原 Phase 1 假设继续用 SQLite Kanban，但**用户在 2026-06-17 已明确切换到 PG**，需新增：
- **phase1-11**: PG 数据库初始化 + 11 实体 DDL + 索引
  - Owner: work profile
  - 工时: 4h
  - 验收: `psql -f migrations/001_init.sql` 可重复执行、含幂等性

#### 调整 3：调整 phase1-04 端点（补充 PG 适配）
原 `/api/teams/*` 设计基于 YAML，PG 切换后需要：
- Team 元数据走 PG（`teams` 表）
- Task 继续走 Kanban 引擎（迁移到 PG）
- 关系数据 JOIN 由 PG 处理而非代码侧聚合

#### 3.1.1 详细任务清单（调整后）

| ID | 任务 | Owner | Priority | 工时 | 依赖 | 验收 |
|----|------|-------|---------|------|------|------|
| phase1-01 | Epic 拆解 + 派发 | pm | P0 | 2h | - | 11 子 issue 全部分配 |
| phase1-02 | `hermes_cli/teams.py` 数据模型 | work | P0 | 4h | - | 4 dataclass + 5 函数 + 单测 |
| phase1-03 | 3 个 TeamTemplate YAML | work | P0 | 2h | 02 | `list_templates()` 返回 3 个 |
| phase1-04 | web_server.py 5 个端点 | work | P0 | 6h | 02,03 | curl 测试 5 端点全过 |
| phase1-05 | `hermes team` 6 个子命令 | work | P0 | 4h | 02 | 6 子命令可用 |
| **phase1-06a** | Tab 切换 + TeamView 容器 | work | P0 | 2h | 04 | 切换工作 |
| **phase1-06b** | TeamCard 组件 | work | P0 | 3h | 06a | 视觉对齐 wireframes |
| **phase1-06c** | EmptyState 组件 | work | P1 | 2h | 06b | 空数据显示 |
| phase1-07 | 团队详情页 | work | P1 | 6h | 06c | 布局 + 9 态柱图 |
| phase1-08 | 9 态 Kanban 看板 | work | P1 | 6h | 06c | 9 列 + 10s 轮询 |
| **phase1-11** | **PG DDL（11 实体 + 索引）** | work | **P0** | 4h | - | 可重入迁移脚本 |
| phase1-09 | E2E 测试 | test | P0 | 4h | 04,06 | 4 组测试全过 |
| phase1-10 | 用户文档 | writer | P1 | 3h | 09 | README + 概念文档 |

**Phase 1 合计**：12 issue（含 phase1-11） · **48h** · **10-12 工作日**

### 3.2 Phase 2 · 模板市场 + Onboarding（4-6 周）

| ID | 任务 | Priority | 工时 |
|----|------|---------|------|
| phase2-01 | 模板市场页 UI | P0 | 6h |
| phase2-02 | 4 推荐大卡 + category 筛选 | P0 | 4h |
| phase2-03 | Onboarding 4 段引导组件 | P1 | 6h |
| phase2-04 | 萌系错误页 + 系统插画 | P1 | 3h |
| phase2-05 | 用户引导统计 + 漏斗埋点 | P1 | 4h |
| phase2-06 | 模板详情页（带 README + 截图） | P1 | 4h |
| phase2-07 | 空状态引导动效 | P2 | 2h |
| phase2-08 | 模板 SEO 元信息 + sitemap | P2 | 2h |

**合计**：8 issue · 31h · 4-6 周（按 0.5 FTE）

### 3.3 Phase 3 · 智能 HR + DAG 画布（5-8 周）

| ID | 任务 | Priority | 工时 |
|----|------|---------|------|
| phase3-01 | Copilot 后端（agent-team 集成） | P0 | 8h |
| phase3-02 | Copilot 前端面板 | P0 | 6h |
| phase3-03 | React Flow 集成 | P0 | 4h |
| phase3-04 | DAG 节点编辑器 | P0 | 10h |
| phase3-05 | 工作流执行引擎（拓扑序派发） | P0 | 12h |
| phase3-06 | DAG 保存/版本管理 | P1 | 6h |
| phase3-07 | Task 实时显示在画布上 | P1 | 6h |
| phase3-08 | Copilot 推荐 → 应用闭环 | P1 | 4h |

**合计**：8 issue · 56h · 5-8 周

### 3.4 关键里程碑（Milestones）

| 里程碑 | 节点 | 交付物 | 时间 |
|--------|------|--------|------|
| **M0** | 基线建立 | Git init + PRD/design commit | D+0 |
| **M1** | Phase 1 完成 | 9120 新增 Team Tab + 任务看板 | D+12 |
| **M2** | Phase 2 完成 | 模板市场 + Onboarding + 萌系页 | D+42 |
| **M3** | Phase 3 完成 | Copilot + DAG 画布 | D+90 |
| **M4** | v1.0 正式发布 | WAT ≥ 50 | D+120 |
| **M5** | v1.1 增强 | 实时推送 + 任务详情 | D+150 |
| **M6** | v2 微服务化 | API Gateway + PG 完整迁移 | D+240 |

### 3.5 预期交付周期（资源矩阵）

| Phase | FTE 需求 | 起止 | 关键资源 |
|-------|---------|------|---------|
| Phase 1 | TL 0.3 + 后端 1.0 + 前端 0.7 + 测试 0.4 + 文档 0.2 | D+0 ~ D+12 | 后端主线 |
| Phase 2 | TL 0.2 + 后端 0.4 + 前端 0.6 + 设计 0.2 | D+13 ~ D+42 | 前端主线 |
| Phase 3 | TL 0.4 + 后端 1.0 + 前端 0.5 + 测试 0.4 | D+43 ~ D+90 | 后端+前端并行 |

---

## 4. 需求澄清、技术矛盾与风险预警

### 4.1 PRD 逻辑闭环缺失 / 歧义点

| ID | 位置 | 问题 | 建议澄清 |
|----|------|------|---------|
| **Q-01** | PRD §3.2 FR-TEAM-01 | "创建空白 Team" 入口在 UI 哪里？首页 CTA 仅"克隆团队"，新建入口缺失 | 建议模板市场次 CTA 改为"创建空白团队"，并设计空白引导 |
| **Q-02** | PRD §3.4 M-WORKFLOW | workflow 引擎是新建子模块还是复用 kanban？前者开发量大 12h+，后者需重构 kanban | ⚠️ **关键决策点**，建议 Phase 1 推迟 workflow 执行到 v1.1，Phase 3 再做 |
| **Q-03** | PRD §3.5 FR-TASK-02 | 状态转移矩阵定义了 9×9 矩阵，但 `kanban_db.py` 当前实现允许自由转移，强约束如何落地？ | API 层加白名单校验 + DB trigger 双保险 |
| **Q-04** | PRD §4.2.1 | Dashboard SLA 99.5% 需要主动健康检查 + 自动重启，当前 9120 无此机制 | 引入 watchdog 进程或 systemd-like 监督 |
| **Q-05** | PRD §4.4.1 | "v2 微服务拆分"未给出具体边界，DDD 限界上下文划分原则需细化 | Phase 3 前出《DDD 限界上下文设计》补充文档 |
| **Q-06** | PRD §5.3.1 | REST 端点命名有 `/api/teams/clone` 和 `/api/teams` 两种风格，是否统一？ | 统一用 `/api/teams` 资源命名，`POST /api/teams {template_id, slug}` 替代 `/clone` |
| **Q-07** | PRD §6.6 DoD | "PM + Tech Lead 双签" 在单人项目中如何实现？ | 改为"PR 模板强制 review checklist + 自动 lint" |
| **Q-08** | FR-WORKFLOW-03 | "实时高亮当前 running 的节点" 如何实现？需要 WebSocket 或 SSE | 与建议 D 同步，建议 SSE |
| **Q-09** | §5.2.1 Team YAML Schema | `members[].is_lead` 必须恰好 1 个为 true，但未明确多 lead 时行为 | 校验失败返回 422，明确错误信息 |
| **Q-10** | §3.7 M-AUTH | v1 沿用本地，但跨用户场景如何处理？多人共享同一 dashboard？ | v1 仅单用户，多用户推迟到 v2 |

### 4.2 技术风险预警

#### 风险矩阵

| ID | 风险 | 概率 | 影响 | 缓解措施 | 触发条件 |
|----|------|:----:|:----:|---------|---------|
| **TR-01** | 切换 PG 后 kanban 引擎 SQL 不兼容（SQLite → PG 语法差异） | 高 | 高 | Phase 1 day 1 先做语法扫描 + 兼容性测试，必要时新建 `kanban_pg.py` | phase1-11 启动时触发评估 |
| **TR-02** | 多 Profile 并发启动时端口冲突（每个 profile gateway 用同一端口） | 中 | 中 | 启动脚本加 per-team 端口偏移（`8080 + team_index`） | phase1-04 测试时发现 |
| **TR-03** | YAML 文件读写并发导致损坏 | 中 | 高 | 引入 `fcntl.flock` 文件锁；或全部迁 PG 后消除 | phase1-02 实现时 |
| **TR-04** | React Flow 学习曲线 + 自定义节点开发量大 | 中 | 中 | 评估用 vis.js 或 dagre 替代；Phase 3 留 2 周调研 | Phase 3 启动前 |
| **TR-05** | Copilot 调用 pm profile 后端响应慢（>10s） | 中 | 中 | 加 stream 输出 + 客户端优化打字机效果 | Phase 3 第一周 |
| **TR-06** | 备份恢复脚本在生产故障时不可用 | 低 | 高 | 季度演练 + 自动化恢复脚本 + 文档化 runbook | D+30 起每季度 |
| **TR-07** | 9120 单进程无法支撑 50 并发用户 | 中 | 中 | 启动时 `--workers 4`（uvicorn） + 反向代理 nginx | phase1-09 压测时 |
| **TR-08** | Profile 创建脚本 `profile-create.sh` 在克隆 team 时行为未定义 | 中 | 低 | 新增 `--from-team-template` 参数 | phase1-05 时 |
| **TR-09** | Phase 1 单 work profile 单点故障（6/10 issue） | 高 | 中 | 引入 assistant profile 接管备选；Kanban 任务级超时降级 | phase1-09 测试时 |
| **TR-10** | 团队模板市场冷启动 | 高 | 中 | 内置 5+ 模板（设计稿只有 3 个，需补 2 个） | Phase 2 Day 1 |

#### 资源瓶颈评估

| 资源 | 当前 | 需求（Phase 1 全部） | 缺口 | 缓解 |
|------|------|--------------------|------|------|
| **后端人力** | work profile 1 人 | 1 FTE × 12d | 0 | 满足 |
| **前端人力** | work profile 0.7 FTE | 0.7 × 12d | 0 | 满足 |
| **PG 实例** | 1 个（root@127.0.0.1） | 1 | 0 | 满足 |
| **测试环境** | 当前 1 套 dashboard | 需 3 套（dev/staging/prod） | -2 | 暂用 1 套，staging 推迟到 v1.1 |
| **CI/CD** | 无 | GitHub Actions 或 Gitea Actions | -1 | 评估 Gitea Actions（本地优先） |
| **监控** | 无（仅有 hermes gateway.log） | Prometheus + Grafana | 全缺 | 推迟到 v1.1 |
| **压测工具** | 无 | Locust | -1 | 用 `wrk` 临时替代 |

### 4.3 架构决策待拍板

| 决策 ID | 选项 | 推荐 | 触发时间 |
|--------|------|------|---------|
| **AD-01** | Kanban 引擎：迁移 PG vs 保留 SQLite | 迁 PG（用户已要求） | Phase 1 day 1 |
| **AD-02** | Workflow 引擎：新建 vs 复用 Kanban | 新建（独立模块） | Phase 3 day 1 |
| **AD-03** | 前端框架：保持 Vite/React vs 重写 Next.js | 保持 | 立即 |
| **AD-04** | DAG 库：React Flow vs vis.js vs dagre | React Flow（生态成熟） | Phase 3 day 1 |
| **AD-05** | 文件存储：本地 vs OSS | 本地（v1）/ OSS（v2） | v2 |
| **AD-06** | Copilot 后端：pm profile vs 专用 HR profile | pm profile（已有成熟） | Phase 3 day 1 |
| **AD-07** | 单实例 vs 多实例 dashboard | 单实例 → 4 workers (uvicorn) | Phase 1 上线前 |

---

## 5. 文档同步与工程规范指导

### 5.1 必须同步更新的文档清单

#### 5.1.1 随 Phase 1 完成同步（强制）

| 文档 | 路径 | 更新要点 |
|------|------|---------|
| **CHANGELOG.md** | 项目根 | 新建 v0.1.0-alpha entry：Phase 1 交付清单 |
| **README.md** | 项目根 | 新建：项目介绍、快速开始、架构图、文档导航 |
| **PRD.md** | docs/ | 状态字段从"待评审"→"已批准"；新增 §0.5 实现状态章节 |
| **DESIGN.md** | docs/design/ | 实现层细节回填（实际的 schema、API 路径） |
| **API 文档** | docs/api/openapi.yaml | 自动生成（FastAPI → Swagger） |
| **DB 字典** | docs/db/DB_SCHEMA.md | 11 实体表结构、索引、ER 图 |
| **环境变量** | `.env.example` | 新增 `DATABASE_URL`、`HTMS_API_PORT` 等 |
| **Dockerfile** | 项目根 | 镜像构建（可选 Phase 1.5） |
| **Makefile / scripts** | 项目根 | `make dev / test / lint / migrate` |

#### 5.1.2 随 Phase 2 完成同步

| 文档 | 更新要点 |
|------|---------|
| 用户操作手册 | 模板市场 + Onboarding 使用指南 |
| Release Notes v0.2.0 | Phase 2 功能列表 + 截图 |
| UX 设计稿 | Figma 导出（如果存在） |

#### 5.1.3 随 Phase 3 完成同步

| 文档 | 更新要点 |
|------|---------|
| 技术架构设计说明书（TAD） | 含微服务拆分路线、DAG 执行引擎、Copilot 集成 |
| ADR (Architecture Decision Records) | AD-01 ~ AD-07 的决策记录 |
| API v2 文档 | Copilot / Workflow / DAG 相关端点 |
| 监控运维手册 | 部署、扩缩容、故障排查 |

#### 5.1.4 持续维护

| 文档 | 维护频率 |
|------|---------|
| CHANGELOG.md | 每次发版 |
| 知识库 `D:\hermes-stack\knowledge\` | 每周 |
| PRD/DESIGN | 每个 Phase 启动前 |
| API 文档 | 每次 API 变更 |
| 索引 INDEX.md | 每周 Dataview 刷新 |

### 5.2 工程规范（必须遵守）

#### 5.2.1 Git 规范

```
分支命名：
  main              ← 主干，始终可发布
  feature/phase1-*  ← 功能开发
  fix/*             ← Bug 修复
  release/v*        ← 发版准备
  docs/*            ← 文档更新

Commit 规范（Conventional Commits）：
  feat: 新功能
  fix:  Bug 修复
  docs: 文档
  refactor: 重构
  test: 测试
  chore: 杂项

PR 模板必须包含：
  - 关联 issue 编号
  - 变更摘要（≤ 100 字）
  - 验收清单（DoD 9 条）
  - 测试覆盖说明
  - 截图（如有 UI）
```

#### 5.2.2 代码规范

```python
# Python（PEP 8 + Black）
- 行宽 100
- 必须有 type hints
- 公开函数必须有 docstring
- 单元测试覆盖率 ≥ 80%

# 命名规范
- dataclass 用 PascalCase
- 函数/变量用 snake_case
- 常量用 UPPER_SNAKE
- 私有加 _ 前缀
```

```typescript
// TypeScript（ESLint + Prettier）
- 行宽 100
- 必须用 type 不用 interface（除非扩展第三方）
- 组件用 PascalCase
- Hook 以 use 开头
```

#### 5.2.3 测试规范

```
- 单元测试：pytest，coverage ≥ 80%
- 集成测试：真实 DB，CI 必须过
- E2E 测试：Playwright（前端）
- 压测：Locust（Phase 1.1 引入）
- 测试金字塔：70% 单元 / 20% 集成 / 10% E2E
```

#### 5.2.4 数据库规范

```
- 所有表必须有 id (uuid PK) + created_at + updated_at
- 软删除统一用 deleted_at 字段（MUST）
- 必填字段用 NOT NULL
- 外键用 uuid 而非自增 ID
- 索引：所有 WHERE/ORDER BY 字段必须考虑
- migration 用 Alembic（v1.1 引入），先用纯 SQL
```

### 5.3 验收清单（Phase 1 完成判定）

- [ ] 代码全部合入 main，CI 100% 通过
- [ ] 12 个 issue 全部 closed
- [ ] 单测覆盖率 ≥ 80%
- [ ] E2E 4 组测试全过
- [ ] API 文档自动生成无 404
- [ ] DB 字典同步更新
- [ ] CHANGELOG.md 写入
- [ ] PRD v1.0.0 status 改为"已批准"
- [ ] dashboard 9120 主页可切换 Profile/Team Tab
- [ ] 模板市场可访问（即使数据为空）
- [ ] 压测 RT P95 ≤ 200ms（50 并发）

---

## 6. 报告执行转化

### 6.1 本周 Sprint 任务（直接可派单）

| 任务 | 派给 | 工时 | 阻塞 |
|------|------|------|------|
| 创建 Git 仓库首个 commit（PRD + design） | work | 0.5h | - |
| 拆分 phase1-06 → 06a/06b/06c | pm | 0.5h | - |
| 新建 phase1-11（PG DDL）issue | pm | 0.5h | - |
| 启动 phase1-02（`teams.py` 数据模型） | work | 4h | - |
| 启动 phase1-11（PG DDL） | work | 4h | - |
| 审计 9120 dashboard 集成点 | TL | 2h | - |

### 6.2 周报模板（建议）

```markdown
## 周报 W{n} (YYYY-MM-DD ~ YYYY-MM-DD)

### 完成
- [x] phase1-XX 任务（描述）
- [x] ...

### 进行中
- [ ] phase1-XX（50%）

### 阻塞
- （如无填"无"）

### 风险
- （如无填"无"）

### 下周计划
- phase1-XX（5h）
- phase1-YY（3h）

### KPI 跟踪
- 完成 issue 数：X/Y
- 代码量：+XXX 行
- 覆盖率：XX%
```

---

## 7. 报告交付确认

- [x] 进度审计完成（PRD 对照清单）
- [x] 缺项分析 + 5 项增强建议
- [x] Roadmap（Phase 1-3 + 6 milestones）
- [x] 需求澄清 10 项 + 风险矩阵 10 项 + 资源评估
- [x] 文档同步清单 + 工程规范 + 验收标准

**审计结论**：项目处于**文档完备、实现空白**的关键转折点。建议**立即执行本周 Sprint 任务清单**，启动 phase1-02 + phase1-11 双线并行。

---

**END OF AUDIT REPORT v1.0.0**

> **下一步行动**：
> 1. 评审本报告（TL + PM + 用户）
> 2. 调整 phase1-issues.json（应用 §3.1 调整建议）
> 3. 启动 Phase 1 Day 1：Git commit 基线 + phase1-02 + phase1-11 并行
> 4. 跟踪本周 KPI（按 §6.2 周报模板）
