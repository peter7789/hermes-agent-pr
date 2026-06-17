---
type: design-doc
title: HTMS 工作流改进方案
created: 2026-06-17
owner: tech-lead (待创建)
status: proposed
related: [PRD.md, AUDIT-REPORT.md]
---

# HTMS 工作流改进方案

> **触发原因**：[AUDIT-REPORT.md §2.1 / §4.2 TR-09](../AUDIT-REPORT.md) — work profile 单点承担 6/10 任务，TR-09 高风险
> **改进依据**：用户 2026-06-17 指示 "按建议进行工作流改进"
> **适用范围**：HTMS 全生命周期（Phase 1 ~ 3 + v1.x 维护期）

---

## 1. 改进 1：拆分 work 单点任务

### 1.1 现状问题

```
Phase 1 任务分布（原 phase1-issues.json）：
  work:  6 issue  (02, 03, 04, 05, 06, 07, 08) → 实际 7 个含拆分
  pm:    1 issue  (01)
  test:  1 issue  (09)
  writer: 1 issue (10)
  
→ work 单点承担 70% 工作量，单点故障风险高
```

### 1.2 拆分方案：新建 `dev-2` profile

#### 决策：选 A 方案（新建 profile）而非 B/C

| 方案 | 评估 | 决策 |
|------|------|------|
| A. 新建 `dev-2` profile | ✅ 干净，符合"专职研发"语义；与其他 dev profile 同级别 | **采用** |
| B. 改 assistant SOUL | ❌ assistant 现有定位明确"非研发角色" | 拒绝 |
| C. 用 playground | ❌ playground 是测试沙盒，污染语义 | 拒绝 |

#### 1.2.1 dev-2 profile 职责定义

| 项 | 内容 |
|----|------|
| **Profile 名** | `dev-2` |
| **模板** | `default-developer` |
| **定位** | work 的"备份"——承担 work 在 Phase 1 中拆分出的部分 issue |
| **能力** | 与 work 完全对等（同样 SOUL.md 模板 + 同样工具集） |
| **限制** | Phase 1 仅承接 work 转交的特定 issue；不主动接新需求 |
| **退出条件** | Phase 1 完成后评估：若 work 单点风险持续，转为常驻角色 |

#### 1.2.2 work → dev-2 任务重分配矩阵

| 原 Issue | 原 Owner | 新 Owner | 拆分理由 |
|---------|----------|---------|---------|
| phase1-02 teams.py 数据模型 | work | **dev-2** | 独立模块，dev-2 可独立完成 |
| phase1-03 TeamTemplate YAML | work | **dev-2** | 纯数据建模，依赖 phase1-02 |
| phase1-04 web_server.py 5 端点 | work | **work** | 核心 API，work 保留 |
| phase1-05 `hermes team` CLI | work | **dev-2** | CLI 与 API 独立，可并行 |
| phase1-06a Tab + TeamView | work | **dev-2** | 前端基础，与后端 API 解耦 |
| phase1-06b TeamCard | work | **work** | 核心视觉组件，work 保留 |
| phase1-06c EmptyState | work | **work** | 简单组件 |
| phase1-07 详情页 | work | **dev-2** | 纯前端 |
| phase1-08 9 态 Kanban | work | **dev-2** | 纯前端 |
| **phase1-11 PG DDL** | work | **work** | 数据库关键路径，work 保留 |

**新分布**：

```
work   : 4 issue  (04, 06b, 06c, 11)
dev-2  : 5 issue  (02, 03, 05, 06a, 07, 08)  → 实际 6 个
pm     : 1 issue  (01)
test   : 1 issue  (09)
writer : 1 issue  (10)
```

**单点风险下降**：work 从 6/10 → 4/12 = 33%

#### 1.2.3 执行步骤

```bash
# Step 1: 创建 dev-2 profile
bash /d/hermes-stack/data/scripts/profile-create.sh dev-2 default-developer

# Step 2: 验证 profile 加载
ls /d/hermes-stack/data/profiles/dev-2/
cat /d/hermes-stack/data/profiles/dev-2/SOUL.md | head -20

# Step 3: 在 Kanban 中重派发任务
# （原 kanban create 已执行则需手动改 assignee，或删除重建）
hermes kanban list --tenant phase1-02 --json | \
  jq '.items[] | select(.assignee == "work") | .id' | \
  xargs -I {} hermes kanban update {} --assignee dev-2

# Step 4: 更新 phase1-issues.json
# （本仓库 PR 修改 phase1-issues.json owner 字段）
```

#### 1.2.4 验收标准

- [ ] `dev-2` profile 创建成功，目录含 SOUL.md / config.yaml / sessions/
- [ ] 6 个任务 assignee 改为 `dev-2`
- [ ] dev-2 profile 接收到第一条 Kanban 任务并能正常 dispatch
- [ ] `hermes team list` 中可见 dev-2（如果 dashboard 已实现）

---

## 2. 改进 2：新增 3 个专职 Profile

### 2.1 新角色清单

| Profile | 模板 | 核心职能 | 创建优先级 |
|---------|------|---------|----------|
| **tl** | default-tl | 架构评审、技术债管理、Post-Mortem | P0（立即） |
| **designer** | default-designer | UI/UX 设计、组件库、空状态插画 | P1（Phase 2 启动前）|
| **ops-dev** | default-ops-dev | CI/CD、监控告警、灾备 | P1（Phase 1 上线前）|

### 2.2 tl（Tech Lead）创建计划

#### 何时创建：立即（Phase 1 Day 1 之前）

#### 职责：
- 评审所有跨模块 PR（phase1-04 / 06a 等）
- 维护 ADR（架构决策记录）
- 主持周会（详见 §3）

#### 创建命令：
```bash
bash /d/hermes-stack/data/scripts/profile-create.sh tl default-tl
```

#### tl 立即承担的 3 件事：
1. 评审 phase1-02 数据模型（`hermes_cli/teams.py`）
2. 评审 phase1-11 PG DDL（`migrations/001_init.sql`）
3. 评审 phase1-04 web_server.py 5 端点

### 2.3 designer 创建计划

#### 何时创建：Phase 2 Day -7（模板市场启动前 1 周）

#### 立即工作：
- 评审 phase1-06b TeamCard（视觉规范）
- 设计 phase1-06c EmptyState（萌系机器人 SVG）
- 输出 HTMS 设计 token（Tailwind config）

#### 创建命令：
```bash
bash /d/hermes-stack/data/scripts/profile-create.sh designer default-designer
```

### 2.4 ops-dev 创建计划

#### 何时创建：Phase 1 上线前 D-3（即 phase1-09 E2E 通过后）

#### 立即工作：
- 编写 `Dockerfile`（多阶段）
- 编写 `.github/workflows/ci.yml`
- 编写 `backup.sh` + cron 配置
- 配置 Prometheus + Grafana（v1.1）

#### 创建命令：
```bash
bash /d/hermes-stack/data/scripts/profile-create.sh ops-dev default-ops-dev
```

### 2.5 总体资源矩阵变化

| 角色 | Phase 1 原 | Phase 1 改进后 | 增量 |
|------|----------|--------------|------|
| pm | 0.3 FTE | 0.3 FTE | - |
| work | 1.0 FTE | 0.6 FTE | -0.4 |
| dev-2 | 0 | 0.4 FTE | +0.4 |
| test | 0.5 FTE | 0.5 FTE | - |
| writer | 0.2 FTE | 0.2 FTE | - |
| **tl** | 0（PM 兼任） | **0.3 FTE** | **+0.3** |
| **designer** | 0 | 0.1 FTE | +0.1 |
| **ops-dev** | 0 | 0.1 FTE | +0.1 |
| **合计** | 2.0 FTE | **2.5 FTE** | **+0.5** |

> **资源增量**：+25%，但单点风险从 6/10 降到 4/12，长期收益显著

---

## 3. 改进 3：建立 4 角色周会机制（SOP）

### 3.1 周会时间表

| 项 | 值 |
|----|---|
| **频率** | 每周一次 |
| **时间** | 周一 09:00 - 09:30（30 min） |
| **形式** | 异步为主（Kanban 评论 + IM 通知），同步可选 |
| **主持** | tl（轮值，首期由 pm 兼任） |
| **必到** | pm / work / dev-2 / test / writer |
| **可选** | designer / ops-dev / 用户 |

### 3.2 周会议程模板（30 分钟）

| 时间 | 议题 | 负责人 | 输出 |
|------|------|--------|------|
| 0-5 min | 上周完成回顾 | pm | done 列表 |
| 5-10 min | 本周进行中 | pm | in-progress 列表 + 阻塞项 |
| 10-15 min | 风险预警 | tl | 风险登记表更新 |
| 15-20 min | 架构决策复盘 | tl | 新增 ADR / 过期 ADR |
| 20-25 min | 跨角色协调 | 全员 | 依赖关系调整 |
| 25-30 min | 下周计划 + OKR | pm | 下周 Sprint 任务清单 |

### 3.3 周报模板（与 SOP 配套）

存放位置：`docs/sprints/W{n}/REPORT.md`

```markdown
# Sprint W{n} 周报 ({start_date} ~ {end_date})

## 完成（Done）
- [x] phase1-XX [owner] 标题
- [x] ...

## 进行中（In Progress）
- [ ] phase1-YY [owner] 标题 (50%)
- [ ] ...

## 阻塞（Blocked）
- ⚠️ phase1-ZZ [owner] 阻塞原因

## 风险预警
- TR-XX [P0] 描述

## 架构决策
- ADR-NNN 标题（接受/拒绝）

## 跨角色协调
- 协调事项描述

## 下周计划
- phase1-AA [owner] 标题 (Xh)
- ...

## KPI 跟踪
| 指标 | 上周 | 本周 | 趋势 |
|------|------|------|------|
| 完成 issue 数 | - | X | ↑ |
| 代码量 | - | +YYY | ↑ |
| 覆盖率 | - | ZZ% | → |
| P0 风险数 | - | N | ↓ |
```

### 3.4 周会召开流程（自动化）

#### 触发：
- 每个周一 08:30 自动给 tl 派 Cron 任务
- tl 用 `agent-team` skill 拉周报 + 召集会议

#### Cron 配置（tl 负责）：

```bash
# /d/hermes-stack/data/cron/weekly-standup.cron
# 每周一 08:30 触发
30 8 * * 1 /d/hermes-stack/data/scripts/weekly-standup.sh
```

#### `weekly-standup.sh` 伪代码：

```bash
#!/bin/bash
# 1. 拉上周 Kanban 状态
hermes kanban list --status done --since 7d > /tmp/last_week_done.json
hermes kanban list --status running > /tmp/current_running.json

# 2. 生成周报草稿
python3 <<EOF
import json
done = json.load(open('/tmp/last_week_done.json'))
running = json.load(open('/tmp/current_running.json'))
# ... 渲染周报模板
EOF

# 3. 通知 tl profile
hermes send -p tl "本周 standup 报告已生成：/d/hermes-stack/data/sprints/W{N}/REPORT.md"
```

### 3.5 周会议事规则

| 规则 | 说明 |
|------|------|
| **1 人 1 议题** | 每个 issue 只允许 1 个 owner，避免责任分散 |
| **5 分钟超时熔断** | 单议题超 5 分钟强制 defer 到下周 |
| **阻塞项必出方案** | 每个 blocked issue 必须有 proposed solution |
| **决策当场定** | 周会做出的决策不再反复，例外需 ADR 推翻 |
| **会议纪要 24h 内出** | 当天出纪要，异步确认 |

---

## 4. 改进 4：补充 _templates/README.md + profile-create.sh

### 4.1 _templates/README.md（已完成）

新增 3 个模板说明 + profile 映射表，已更新（见 `_templates/README.md`）

### 4.2 profile-create.sh（待 patch）

当前脚本内嵌硬编码模板列表，需要更新：

```bash
# 当前（line 5）:
# 模板可选：default-developer | default-pm | default-writer | default-data-ba | default-sre

# 改为：
# 模板可选：default-developer | default-pm | default-writer | default-data-ba |
#           default-sre | default-tl | default-designer | default-ops-dev
```

### 4.3 执行步骤（Phase 1 启动前必须完成）

```bash
# Step 1: patch profile-create.sh
# （patch 模板列表注释）

# Step 2: 创建 4 个新 profile
bash /d/hermes-stack/data/scripts/profile-create.sh tl default-tl
bash /d/hermes-stack/data/scripts/profile-create.sh dev-2 default-developer
# designer / ops-dev 推迟到对应 Phase 启动前

# Step 3: 验证
ls /d/hermes-stack/data/profiles/ | sort

# Step 4: 更新 knowledge base
# （在 knowledge/concepts/HTMS-项目位置与知识库权威源.md 中追加团队结构）
```

---

## 5. 完整执行时间表

| 阶段 | 时间 | 工作 | Owner |
|------|------|------|-------|
| **D+0** | 2026-06-17 (今天) | patch profile-create.sh + 创建 dev-2 / tl | work |
| **D+0** | 2026-06-17 (今天) | 更新 phase1-issues.json 拆分 assignee | pm |
| **D+0** | 2026-06-17 (今天) | 创建 cron + weekly-standup.sh | tl |
| **D+1** | 2026-06-18 | 第一次周会（异步版） | tl |
| **D+1** | 2026-06-18 | dev-2 启动 phase1-02 | dev-2 |
| **D+1** | 2026-06-18 | work 启动 phase1-11 | work |
| **D+7** | 2026-06-24 | 第二次周会 | tl |
| **D+12** | Phase 1 完成 | designer profile 创建（前置 Phase 2） | pm |
| **D+12** | Phase 1 完成 | ops-dev profile 创建 | pm |
| **D+12** | Phase 1 完成 | 评估 dev-2 是否保留 | tl + pm |

---

## 6. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|------|:----:|:----:|------|
| dev-2 profile 与 work 冲突（两个 dev 改同一文件） | 中 | 中 | Git 分支隔离 + PR review 必过 |
| tl 兼任 pm 角色导致时间不足 | 中 | 中 | Phase 1 早期兼任，Phase 2 拆出来 |
| 周会流于形式 | 中 | 中 | 强制输出"周报 + 下周计划"两份文档 |
| designer / ops-dev 创建后无任务 | 低 | 低 | 推迟到对应 Phase 启动前 1 周创建 |

---

## 7. 验收清单

### 7.1 文档验收
- [x] `_templates/default-tl/SOUL.md.template` 创建
- [x] `_templates/default-designer/SOUL.md.template` 创建
- [x] `_templates/default-ops-dev/SOUL.md.template` 创建
- [x] `_templates/README.md` 更新
- [x] 本文档（WORKFLOW-IMPROVEMENTS.md）创建

### 7.2 Profile 创建验收（待执行）
- [ ] `tl` profile 创建成功
- [ ] `dev-2` profile 创建成功
- [ ] 2 个 profile 在 dashboard 9120 中可见
- [ ] `hermes team list` 输出含 dev-2 / tl

### 7.3 工作流改进验收（待执行）
- [ ] phase1-issues.json owner 字段更新（work → dev-2 × 6）
- [ ] Kanban 中 6 个任务 assignee 已改
- [ ] Cron 任务 `weekly-standup` 已创建
- [ ] 第一次周报（W1）已生成

---

**END OF WORKFLOW-IMPROVEMENTS.md**
