# 概念：Team（团队）

> 配合 [../user/README.md](../user/README.md) 一起阅读：
> README 讲"怎么用"，本文档讲"为什么这样设计"。

## 1. Team vs Profile 边界

| 维度 | Profile | Team |
|------|---------|------|
| 比喻 | 员工 | 部门/项目组 |
| 数量 | 单进程、单 `SOUL.md`、单 `sessions/` 目录 | 一组 Profile 的编排 |
| 配置 | `~/.hermes/profiles/{name}/` | `D:/hermes-stack/data/teams/{slug}.yaml` |
| 状态 | `alive`（gateway 是否启动）| `active` / `paused` / `archived` |
| 启动方式 | `hermes gateway start <name>` | `hermes-dashboard team start <slug>`（批量） |
| 实体关系 | 独立运行时 | 引用 1+ 个 Profile 作为 member |

**核心不变量**：

1. Profile 是**单例**——同一时刻只能被一个 team 的 task 通过 `claim_lock` 抢占
2. Team YAML 只保存**编排元数据**（成员顺序、谁是 lead、工作流 DAG），不复制 Profile 实体
3. `archive` 一个 Team 不会删除其引用的 Profile（Profile 仍可被其他 team 使用）

## 2. 9 态任务机

```
                ┌──────────────────────────────────────────────────────┐
                │                                                      │
   user 创建     ▼                                                      │
   v1 spec  ┌─────────┐   flesher   ┌──────┐   has dependents   ┌──────────┐
   ────────▶│  triage  │────────────▶│ todo │───+ cron ─────────▶│scheduled │
            └────┬────┘             └──┬───┘   │                └────┬─────┘
                 │                     │       │                     │
                 │ cancel <1h          │ no parents               │ scheduler tick
                 ▼                     ▼                           ▼
            ┌──────────┐           ┌──────┐                     ┌──────┐
            │ archived │◀──────────│ ready│◀────────────────────│ready │
            └──────────┘   cancel  └──┬───┘                     └──────┘
                 ▲                    │ dispatcher claim
                 │                    ▼
                 │               ┌─────────┐
                 │  max_runtime  │ running │
                 │ ◀──────────── └────┬────┘
                 │                    │
                 │                    ├── goal_mode pass ──▶ review ──▶ done
                 │                    ├── standard success ──────────▶ done
                 │                    └── crash/timeout    ──────────▶ blocked
                 │                                                   │
                 │                       human triage (重试未耗尽)    │
                 └────────────────────────────────────▶ ready ◀──────┘
```

**转移不变量**（见 PRD §2.2.3）：

- `done` / `archived` 是**终态**——只有 admin 强制重置才能改
- `running` MUST 在 30s 内持有 `claim_lock` 心跳；超时自动降级 `blocked`
- `archived` 30 天后 MUST 进入冷存储（见 §4）

完整 9×9 转移矩阵见 [PRD.md §3.5 FR-TASK-02](../PRD.md)。

## 3. 多 Team 共享 Profile 策略

默认推荐**共享**而不是克隆。理由：

- Profile 是**重资源**（独立 sessions 目录、独立 SOUL.md、独立 gateway）
- 团队协作的真实需求是**复用能力**而不是**复制能力**
- 一个 Profile 被 2 个 Team 引用时，靠 `claim_lock`（见 `kanban_db.py` 已实现）串行化任务

**三种共享模式**：

| 模式 | 适用 | 做法 |
|------|------|------|
| **同模板多队** | 多支分析团队同时跑 | 都用 `t-data-analytics` 克隆，成员 profile 共享 |
| **跨模板复用** | 让软件研发队借用 writer | 模板 YAML 里 `member_template` 直接列 `default-writer` |
| **临时编组** | 一次性项目 | 不创建 Team，用 `kanban` 直接派 task 给现有 profile |

**约束**：

- 单 Team 内 profile 数 ≤ 10（PRD §1.4.3 反指标 R-01）
- 一个 Profile 同一时刻只服务一个 task（由 Kanban 引擎 `claim_lock` 保证）
- Team 归档不影响 Profile 引用计数

## 4. 归档与冷存储

**归档触发**：

1. 用户主动 `hermes-dashboard team archive <slug>`
2. 30 天无活跃（`stats.last_active` < 30d）的 team 由定时任务自动归档（Phase 2 引入）

**归档动作**（PRD §3.2 FR-TEAM-03）：

```
active/paused team
       │
       │ archive
       ▼
~/.hermes/teams/.archived/{YYYY-MM}/{slug}.yaml
       │
       │ 关联 Kanban board 冻结为只读
       │ archived_retention_days=90 后清理（可配）
       ▼
       冷存储（v2 迁 OSS；v1 直接软删除）
```

**回滚**：归档 90 天内可手工从 `.archived/{YYYY-MM}/` 移回根目录重
新 `start`。90 天后 YAML 文件被清理，**不可恢复**（建议归档前手动备份）。

**对关联数据的影响**：

- Team YAML 的 task 引用**保留**（soft link，board_id 还在）
- 关联 Kanban board 改为只读；不允许创建新 task
- Profile 不受影响，可被其他 Team 继续使用

---

**相关文档**：[用户 README](../user/README.md) · [PRD §3.2 团队管理](../PRD.md) ·
[AUDIT §2.1 边缘场景](../AUDIT-REPORT.md)
