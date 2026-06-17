# Hermes Dashboard · 用户手册

> HTMS（Hermes Team Management System）的用户入口。本文档面向 Hermes Dashboard
> 的**管理员、团队领导、新人 onboarding**。
>
> 完整产品定义见 [PRD.md §1-6](../PRD.md)；概念与边界见
> [concepts/team.md](../concepts/team.md)；本仓库根目录的
> [README.md](../../README.md) 描述如何启动 9120 服务。

---

## 1. 这是什么

HTMS 把 Hermes 平台里"各自独立运行的 Profile"组合成**一支可以协作的 AI 团队**。

| 维度 | 旧（v1） | 新（HTMS Phase 1） |
|------|----------|------------------|
| 单位 | 13 个独立 Profile | 一个 Team = 多个 Profile + 1 个工作流 |
| 调度 | 用户手工拉起 | 一键 `start` 整队，`pause`/`archive` 整队 |
| 任务进度 | 黑盒 | 9 态 Kanban 看板实时可见 |
| 新用户上手 | 平均 2.5h | 5 分钟克隆一支现成团队 |

> 一句话：**克隆一支能立即干活的 AI 团队，按你的业务继续改造**。

---

## 2. 5 分钟快速开始

### 2.1 流程图

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ 选模板    │ →  │ 克隆团队  │ →  │ 启动团队  │ →  │ 创建任务  │
│ 3 内置+  │    │ 自动建   │    │ gateway  │    │ 9 态看板 │
│ 社区贡献  │    │ 1 队     │    │ alive    │    │ 实时刷新 │
└──────────┘    └──────────┘    └──────────┘    └──────────┘
   t-data-…       clone          start            create task
   t-software-    ↓              ↓                ↓
   t-content-     data/teams/    gateway 8080     /teams/{slug}/tasks
                  {slug}.yaml    × N 个 profile
```

### 2.2 操作步骤

**Step 1 · 选模板**

```bash
# 列出全部可用模板（内置 + 自定义）
python -m hermes_dashboard team list-templates
```

返回 3 个内置模板（详见 §3）。

**Step 2 · 克隆团队**

```bash
# 用 t-data-analytics 模板克隆一支新团队，slug 自定（必须小写、唯一）
python -m hermes_dashboard team clone t-data-analytics data-analytics-001
```

系统会：
1. 校验模板存在（不存在 → `FileNotFoundError`，CLI 友好提示）
2. 校验 slug 未占用（已存在 → `FileExistsError`，CLI 友好提示）
3. 为每个 member 实例化 Profile 配置
4. 写 `D:/hermes-stack/data/teams/data-analytics-001.yaml`
5. 自动分配 `id`（UUID）、`status=active`、`home_sort=0`

**Step 3 · 启动团队**

```bash
# 启动团队下所有 profile 的 gateway
python -m hermes_dashboard team start data-analytics-001
```

预期 30 秒内全部 `profile.alive=true`（详见 PRD §3.2 FR-TEAM-02）。

**Step 4 · 创建第一个 task**

```bash
# 打开浏览器访问：
# http://127.0.0.1:9120/teams/data-analytics-001/tasks/new
# 填入 title / body / priority → 提交
# 任务进入 9 态 Kanban 的第一列：triage
```

10 秒后自动刷新看板，task 沿 `triage → todo → scheduled → ready → running`
流转，完成后到 `done`（终态）。

---

## 3. 团队模板市场

Phase 1 预置 **3 个内置模板**（`builtin: true`，不可删除）：

| Template ID | 分类 | 角色链 | 适用场景 |
|-------------|------|--------|----------|
| `t-data-analytics` | data | ba → dataclean → model → visual → report | 业务数据分析、研报、BI 看板 |
| `t-software-dev` | dev | pm → work → test → writer | 软件研发流水线（需求→开发→测试→文档） |
| `t-content-create` | content | writer + 1 helper | 文章、博客、营销文案、剧本 |

**如何选模板**：

- 看**入口任务**：接到"分析上个月 GMV"→ 选 `t-data-analytics`
- 看**协作人数**：单兵作业 2 角色起步（`t-content-create`），多角色 5+ 选数据链
- 看**内置工具**：模板里 `tools` 字段提示会启用哪些 MCP（`duckdb`、`excel-mcp` 等）

**社交证明**：每个模板显示累计 `clone_count`（克隆次数）和 `rating`（评分），
排序按 `home_sort DESC` → `clone_count DESC` → `last_updated DESC`（见
PRD §3.3 FR-TEMPLATE-01）。

---

## 4. 6 个 CLI 命令

> CLI 由 `src/hermes_dashboard/cli.py` 提供（Phase 1 任务 phase1-05）；
> 数据层已就绪（`src/hermes_dashboard/teams.py` 4 dataclass + 5 函数）。

| 命令 | 作用 | 常用场景 |
|------|------|----------|
| `hermes-dashboard team list` | 列出所有 active 团队 | 启动前看自己有哪些队 |
| `hermes-dashboard team show <slug>` | 显示团队详情（成员/工作流/状态） | 调试某团队配置 |
| `hermes-dashboard team clone <template_id> [slug]` | 从模板克隆新团队 | 5min quickstart 第 2 步 |
| `hermes-dashboard team start <slug>` | 启动团队下所有 profile gateway | 准备接任务前 |
| `hermes-dashboard team pause <slug>` | 暂停团队（SIGTERM 10s → SIGKILL） | 暂时不用，保留配置 |
| `hermes-dashboard team archive <slug>` | 归档团队（移动到 `.archived/{YYYY-MM}/`） | 30 天以上不用 |

**全局选项**：

```bash
--teams-root PATH    # 自定义团队数据根目录（默认 D:/hermes-stack/data/teams）
--help               # 列出全部子命令与示例
```

> Phase 1 早期版本可能没有完整 CLI；可直接调用数据层：
> `python -c "from hermes_dashboard.teams import list_teams, list_templates; print(list_templates())"`

---

## 5. 9 态 Kanban 看板使用

看板地址：`http://127.0.0.1:9120/teams/{slug}/tasks`

### 5.1 9 个状态

| 状态 | 颜色 | 进入条件 | 退出条件 |
|------|------|----------|----------|
| `triage` | 灰 | 用户创建 v1 spec | spec flesher 完成 → `todo`；取消 → `archived` |
| `todo` | 蓝 | spec 明确 | 有 cron + 依赖 → `scheduled`；无依赖 → `ready` |
| `scheduled` | 紫 | 含定时或上游依赖 | 调度器 tick → `ready` |
| `ready` | 青 | 父任务全部 done | dispatcher 抢占 → `running` |
| `running` | 绿 | worker 领取 | 完成 → `done`；超时 → `blocked` |
| `review` | 黄 | `goal_mode=true` + judge pass | 人工 approve → `done`；reject → `ready` |
| `done` | 灰绿 | worker 标准成功 | 终态（不可逆） |
| `blocked` | 红 | 需人工介入 | 人工处理后 → `ready`（如重试次数未耗尽） |
| `archived` | 深灰 | 取消或归档 | 终态（30 天后进冷存储） |

### 5.2 看板操作

- **自动刷新**：10 秒一次全量轮询（Phase 2 计划改 SSE 增量推送）
- **筛选**：按 `assignee`（profile）、`priority`（1-3）、`created_at` 范围
- **拖拽改状态**：Phase 2 引入（Phase 1 仅可看，状态由调度器控制）
- **点击 task**：跳详情页（Phase 1.1 引入抽屉 + 评论）

完整状态机见 [PRD.md §2.2.3](../PRD.md) 和 [concepts/team.md §2 9 态任务机](../concepts/team.md)。

---

## 6. 常见问题（FAQ）

### Q1. 克隆时报 `FileExistsError: Team slug already exists`？
slug 全局唯一。两种解决：
- 换一个 slug（如 `data-analytics-002`）
- 用 `hermes-dashboard team show <slug>` 看是否已有同名团队

### Q2. 启动后 profile 还是 `alive=false`？
依次排查：
1. `gateway` 进程是否在 PATH 中（`which hermes`）
2. 端口冲突：检查 `D:/hermes-stack/data/teams/{slug}.yaml` 里 member 的端口分配
3. 日志位置：`~/.hermes/logs/{profile}.log`
4. 重试：`hermes-dashboard team pause <slug>` 后再 `start`

### Q3. 9 态看板上的 task 一直停在 `blocked` 怎么办？
看 task 卡片的 `last_failure_error` 字段。常见原因：
- 父任务失败：检查依赖链上的 task 状态
- Worker 超时：调高 `timeout_seconds`（见 PRD §3.4 workflow schema）
- 重试耗尽：`hermes kanban comment <id> "人工介入：xxx"` 后手动 `ready`

### Q4. 多团队能共用同一个 Profile 吗？
可以，**Profile 是单例，Team 是消费方**。详见
[concepts/team.md §3 多 Team 共享 Profile 策略](../concepts/team.md)。
同一时刻一个 Profile 只能服务一个 active 任务（受 `claim_lock` 保护）。

### Q5. 如何彻底删除一个团队？
**不要直接删 YAML**。正确流程：
1. `hermes-dashboard team archive <slug>`（移到 `.archived/{YYYY-MM}/`）
2. 90 天后保留策略会自动清理（`archived_retention_days=90`，可配）
3. 提前清理：从 `.archived/` 找到 yaml，手动删除（**不可恢复**）

### Q6. 模板里 `member_template` 的 `profile_template` 字段怎么填？
它是**占位符**（如 `default-data-ba`），克隆时被实例化为真实 profile。
真实 profile 来自 `~/.hermes/profiles/`；不存在的模板占位会触发 503。

---

## 7. 文档导航

| 我想了解… | 看这里 |
|----------|--------|
| 什么是 Team、Profile、Workflow | [concepts/team.md](../concepts/team.md) |
| 9 态机详细转移规则 | [concepts/team.md §2](../concepts/team.md) |
| 多团队共享 Profile 策略 | [concepts/team.md §3](../concepts/team.md) |
| 团队归档与冷存储 | [concepts/team.md §4](../concepts/team.md) |
| 完整产品定义（84 FR） | [PRD.md](../PRD.md) |
| 开发进度与风险 | [AUDIT-REPORT.md](../AUDIT-REPORT.md) |
| 如何启动 9120 | [README.md](../../README.md) |

---

## 8. 已知限制（Phase 1）

> 本节直接引用 [AUDIT-REPORT.md §2.1](../AUDIT-REPORT.md) 边缘场景分析。
> 文中所述"已实现/未实现"状态以 main 分支当前代码为准。

- **大 DAG（>10 节点）**：当前限制由 PRD §6.4 R-01 反指标规定，UI 拖拽编辑推迟到 v1.1
- **task 拖拽改状态**：Phase 1 仅可读，拖拽推迟到 Phase 2
- **多人协作（多用户共享 dashboard）**：v1 仅单用户，多用户推迟到 v2（见 PRD §4.4 Q-10）
- **实时推送**：当前 10s 轮询，WebSocket/SSE 推迟到 v1.1（PRD §4.4 Q-08）
- **第三方模板市场**：v2 才上线（PRD §6.2.2）
- **Copilot 自然语言搭团队**：Phase 3 才引入（PRD §3.2 M-COPILOT）

如果上述限制影响你的使用场景，请在 issue 中标注 `phase1-feedback` 标签。

---

**END OF USER README**

> 反馈渠道：在 Phase 1 issue 列表里创建子任务，标题前缀 `[Writer] doc:`。
> 本文档版本：v0.1.0（Phase 1）
