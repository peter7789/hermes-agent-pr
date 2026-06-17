# Sprint W1 · Kanban Board (default)

> **派发时间**: 2026-06-17 16:50
> **板选择理由**: default 板为空，避免污染 data-analytics 用户工作流
> **查询命令**: `HERMES_KANBAN_BOARD=default hermes kanban list`
> **切换活跃板**: `hermes kanban boards switch default`（临时切换查看）

---

## 📊 当前看板状态（13 task / 全部 ready）

```
▶ phase1-02 Teams 模型       ready   work      t_baccfe35
▶ phase1-11 PG DDL           ready   work      t_3806a796
▶ phase1-03 Templates YAML   ready   dev-2     t_6ae5a8d7
▶ phase1-05 CLI              ready   dev-2     t_f722405c
▶ phase1-06a Tab             ready   dev-2     t_cebde1d7
▶ phase1-06b TeamCard        ready   work      t_2820346c
▶ phase1-06c EmptyState      ready   work      t_8f233b44
▶ phase1-07 详情页            ready   dev-2     t_a3b7802b
▶ phase1-08 Kanban            ready   dev-2     t_74ae2180
▶ phase1-09 E2E              ready   test      t_ccbe8230
▶ phase1-10 文档              ready   writer    t_90037d9a
▶ phase1-tl-01 评审          ready   tl        t_ed22fd2e
? phase1-01 Epic             triage  pm        t_ad3bb676
```

---

## 👥 工作分工（双线均衡）

```
work (主线 A)               dev-2 (主线 B)
├─ phase1-02 Teams 模型 4h   ├─ phase1-03 Templates 2h
├─ phase1-11 PG DDL 4h       ├─ phase1-05 CLI 4h
├─ phase1-04 端点 6h (待派)   ├─ phase1-06a Tab 2h
├─ phase1-06b TeamCard 3h    ├─ phase1-07 详情页 6h
└─ phase1-06c EmptyState 2h  └─ phase1-08 Kanban 6h
合计: 19h                    合计: 20h

Standby:
  test   - phase1-09 E2E 4h（D+8 起）
  writer - phase1-10 文档 3h（D+10 起）
  tl     - phase1-tl-01 评审 2h（D+8 起）
  pm     - phase1-01 Epic 拆解（持续）
```

---

## 🚀 启动方式

### Worker 接单

```bash
# work profile 接到 phase1-02（team 数据模型）
hermes kanban claim t_baccfe35

# 查看自己的任务
hermes kanban list --assignee work
```

### Dispatcher 自动调度

如果启用了 `hermes gateway start`，60s 内自动 claim 任务。

### 任务完成

```bash
hermes kanban complete t_baccfe35 --result "src/hermes_dashboard/teams.py 已落盘，4 dataclass + 5 函数 + 单测"
```

### 跨任务依赖

`--parent` 参数需要 task_id 而非 tenant 标识，例如：
```bash
hermes kanban create '...' --parent t_baccfe35   # ← 正确
hermes kanban create '...' --parent phase1-02   # ← 错误（unknown parent）
```

> 当前 Sprint 中 phase1-03/05/04/06a/07/08 因父任务用 tenant 标识而失败，**已用 tenant 关联代替**（通过 ID 前缀 `[phase1-XX]` 在 body 中标注）。

---

## 📋 每日站会 Checklist

每天 09:00，每个 profile 检查：

```bash
# 1. 我有什么待办？
hermes kanban list --assignee <profile>

# 2. 有阻塞吗？
hermes kanban list --assignee <profile> --status blocked

# 3. 哪个任务先 ready？
hermes kanban list --assignee <profile> --status ready

# 4. 完成任务
hermes kanban complete <task_id> --result "..."

# 5. 报告：失败 / 阻塞
hermes kanban block <task_id> --reason "..."
```

---

## 🔔 重要约定

1. **任务隔离**：work 用本地 9120 测试，dev-2 用 **9121** 端口隔离（避免抢占）
   ```bash
   # dev-2 启动独立实例
   cd D:/hermes-stack/repo/hermes-dashboard
   PYTHONPATH=src python -m hermes_dashboard --port 9121
   ```

2. **Git 分支**：每个 issue 一个分支
   ```
   feature/phase1-02-teams-model       (work)
   feature/phase1-11-pg-ddl            (work)
   feature/phase1-03-templates         (dev-2)
   ...
   ```

3. **PR 必过 tl 评审**：phase1-02/04/11 必须有 tl 评论

4. **CI 自动跑**：push 触发 `.github/workflows/test.yml`

---

## 📈 进度跟踪（每日更新）

| 日期 | work 完成 | dev-2 完成 | test 完成 | writer 完成 | tl 评审 | 阻塞 |
|------|----------|----------|----------|-----------|--------|------|
| D+0 (06-17) | 1 (00) | 0 | 0 | 0 | 0 | 0 |
| D+1 (06-18) | - | - | - | - | - | - |
| D+2 (06-19) | - | - | - | - | - | - |
| D+3 (06-20) | - | - | - | - | - | - |
| ... | - | - | - | - | - | - |

> 每日 18:00 更新一次进度
