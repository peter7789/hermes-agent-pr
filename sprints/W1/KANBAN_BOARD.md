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

---

## ⚠️ 启动经验教训（2026-06-17 实测）

### 坑 #1：`--skill` 必须是合法 skill 名

`hermes kanban create --skill python` **不会失败**（创建成功），但 dispatcher spawn worker 时立即报 `Error: Unknown skill(s): python` 退出。

合法 skill 名：
- `plan`, `spike`, `writing-plans`（software-development）
- `markdown-viewer`, `markdown-viewer`（builtin）
- `kanban-worker`（built-in，dispatcher 自动加）
- 用 `hermes skills list` 看完整列表

**解决**：创建任务**不传 `--skill`**（worker 用默认技能集）。

### 坑 #2：`max-retries: 2 (default)` 实际 effective_limit 是 1

第 1 次 spawn fail 后，dispatcher 把 `effective_limit` 设为 1，**立即 gave_up**。要恢复用 `hermes kanban unblock <task_id>`，要改 max_retries 必须**重新创建**任务（`edit` 只支持已完成任务）。

### 坑 #3：dispatcher 不在 9119 gateway 里

- `hermes gateway start` 是 **IM gateway**（Telegram/微信），不是 kanban dispatcher
- 真正的 kanban dispatcher 是 `hermes kanban daemon`（deprecated，但仍可用）
- 或者**手动** `hermes kanban dispatch`（一次性 tick）

### 坑 #4：9120 dashboard **就是**本项目 `src/hermes_dashboard`

不是外部 Hermes stack 服务！项目自带 stdlib http.server + 8080/9120 多端口。

### 实际可用的启动流程（验证通过 2026-06-17 17:21）

```bash
# 1. 创建任务（不传 --skill）
HERMES_KANBAN_BOARD=default hermes kanban create '...' --assignee work --priority 1 --tenant phase1-XX

# 2. 手动 dispatch（spawn 11 个 worker）
HERMES_KANBAN_BOARD=default hermes kanban dispatch

# 3. 30s 后看 worker log
tail -f /d/hermes-stack/data/kanban/logs/<task_id>.log

# 4. 看任务状态
HERMES_KANBAN_BOARD=default hermes kanban list
```

### 当前活跃 worker（17:22 实测）

```
t_dc756d13 (work phase1-02)        → ls + 读 PRD，准备建 teams.py
t_793c71dc (work phase1-11)        → search phase1 issues + json
t_f571cb52 (dev-2 phase1-03)       → 检查 target dir 不存在，找上下文
t_a16139fc (writer phase1-10)      → 列 docs/ + knowledge/ 找文档
t_e4adb9bd (tl phase1-tl-01)       → 自己写 Python 脚本查 kanban DB
... 6 个其他
```

**所有 11 个 worker 真正在工作**（用 SOUL.md 角色定位 + 自己的工具集）。

