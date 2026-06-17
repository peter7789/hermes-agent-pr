# Phase 1 Kanban Issues

> JSON 数据源：[phase1-issues.json](./phase1-issues.json)
> 设计文档：[../DESIGN.md](../DESIGN.md) · [../wireframes/README.md](../wireframes/README.md)

---

## 📊 总览

| 项 | 值 |
|----|----|
| 总 Issue 数 | **10**（1 Epic + 9 子任务）|
| 估算工时 | **45 小时** |
| 日历天数 | **10 天** |
| Profile 分布 | pm × 1 · work × 6 · test × 1 · writer × 1 |

---

## 🗓 10 天执行计划

```
Day 1    ░░░░ phase1-02 (work 后端模型)
Day 2    ░░░░ phase1-03 (work 模板 YAML)
Day 3-4  ░░░░ phase1-04 (work API 端点)  ░░░░ phase1-05 (work CLI)
Day 5-7  ░░░░ phase1-06 (work 前端 TeamView)   ← 最大块 8h
Day 8-9  ░░░░ phase1-07 (work 详情页)  ░░░░ phase1-08 (work 看板)
Day 10   ░░░░ phase1-09 (test E2E)   ░░░░ phase1-10 (writer 文档)
```

---

## 📋 Issue 详情

### phase1-01 `[Epic]` · pm · priority 0
**Phase 1: 团队视角 + 任务看板**

分解 + 派发 9 个子 issue。详见 JSON。

---

### phase1-02 `[Backend]` · work · priority 1 · 4h
**新建 hermes_cli/teams.py 数据模型**

- TeamMember / WorkflowStep / Team / TeamTemplate 4 个 dataclass
- 5 个核心函数：load / save / list / clone / list_templates
- 路径：`~/.hermes/teams/{slug}.yaml`

**验收**：
- [ ] 新建 hermes_cli/teams.py
- [ ] 4 个 dataclass 定义完整
- [ ] `load_team('nonexistent')` 返回 None 不抛异常

**技能**：`software-development` `simplify-code`

---

### phase1-03 `[Backend]` · work · priority 1 · 2h · depends: 02
**迁移 _templates/ 到 teams/_templates/ 并新建 3 个 TeamTemplate YAML**

- 新建 `D:/hermes-stack/data/teams/_templates/` 目录
- 3 个内置模板：t-data-analytics（5 profile）、t-software-dev（4 profile）、t-content-create（2 profile）
- 保留旧 `profiles/_templates/` 不动

**验收**：
- [ ] 3 个 YAML 文件能被 `list_templates()` 解析
- [ ] 旧 5 个 SOUL.md.template 完整保留

**技能**：`yaml` `config-management`

---

### phase1-04 `[Backend]` · work · priority 1 · 6h · depends: 02, 03
**在 web_server.py 添加 /teams.json 等 5 个端点**

新增端点：
1. `GET /teams.json` — 团队列表 + 任务状态聚合
2. `GET /teams/{slug}.json` — 团队详情
3. `GET /teams/{slug}/tasks.json` — 9 态任务分组
4. `GET /templates.json` — 模板列表
5. `GET /teams/{slug}/tasks/kanban.json` — Kanban 专用

**复用**：`kanban_db.list_tasks(tenant=slug)` · `kanban_db.VALID_STATUSES`

**验收**：
- [ ] 5 个端点 curl 测试通过
- [ ] 错误处理 404 友好
- [ ] 100 tasks < 200ms

**技能**：`fastapi` `python`

---

### phase1-05 `[CLI]` · work · priority 2 · 4h · depends: 02
**新建 hermes team 子命令**

6 个子命令：
- `hermes team list` — 列出所有 team
- `hermes team show <slug>` — 显示详情
- `hermes team clone <template_id> [slug]` — 从模板克隆
- `hermes team start <slug>` — 启动所有成员 gateway
- `hermes team pause <slug>` — 停止
- `hermes team archive <slug>` — 归档

**技能**：`python` `cli-design`

---

### phase1-06 `[Frontend]` · work · priority 1 · 8h · depends: 04
**在 9120 前端添加 Teams Tab + TeamView 组件** ⭐ 最大块

- 顶部 Tab：`[Dashboard] [Profile] [Teams]`
- TeamView 组件（汇总条 + 卡片网格）
- TeamCard 组件（成员头像 + 9 态 mini bar + sessions）
- EmptyState 组件（机器人 + 双 CTA）

**验收**：
- [ ] Tab 切换工作
- [ ] TeamCard 视觉与线框图一致
- [ ] 空数据显示 EmptyState

**技能**：`react` `vite` `frontend-design`

---

### phase1-07 `[Frontend]` · work · priority 2 · 6h · depends: 06
**团队详情页 /teams/{slug}**

三栏布局：成员列表 + 工作流 DAG + 任务状态柱状图 + 最近任务速览

**数据源**：
- `/teams/{slug}.json` 团队信息
- `/teams.json` task_summary
- `/teams/{slug}/tasks.json?limit=5` 最近任务

**技能**：`react` `frontend-design`

---

### phase1-08 `[Frontend]` · work · priority 2 · 6h · depends: 06
**任务看板 /teams/{slug}/tasks (9 态 Kanban)**

- 横向 8 列布局（done 默认折叠）
- 卡片：ID + title + priority + assignee + worker/error
- 10s 轮询刷新

**技能**：`react` `frontend-design` `kanban`

---

### phase1-09 `[Test]` · test · priority 1 · 4h · depends: 04, 06
**端到端测试：克隆 → 启动 → 任务 → 看板**

4 组测试：
- Test 1：数据模型（5 个断言）
- Test 2：API 端点（200/404/分组）
- Test 3：端到端（创建 task → 看板可见）
- Test 4：向后兼容（现有 /data.json 不变）

**验收**：4 组全过 · 覆盖率 ≥ 80% · E2E < 30s

**技能**：`pytest` `integration-testing`

---

### phase1-10 `[Writer]` · writer · priority 2 · 3h · depends: 09
**Phase 1 用户文档**

- `D:/hermes-stack/data/teams/README.md`：用户文档（6 个 CLI 命令）
- 3 个内置模板说明
- `docs/concepts/team.md`：概念文档

**技能**：`documentation` `user-guide`

---

## 🚀 快速执行（10 个 kanban 命令）

```bash
# 01: Epic (PM 拆解后投递)
hermes kanban create '[Epic] Phase 1: 团队视角 + 任务看板' \
  --body '<见 phase1-issues.json phase1-01 body>' \
  --assignee pm --priority 0 \
  --skill writing-plans --skill agent-team \
  --tenant phase1-01 --triage

# 02-10: 子任务（自动派发到对应 profile）
hermes kanban create '[Backend] 新建 hermes_cli/teams.py 数据模型' \
  --assignee work --priority 1 \
  --skill software-development --skill simplify-code \
  --tenant phase1-02

hermes kanban create '[Backend] 迁移 _templates/ 到 teams/_templates/...' \
  --assignee work --priority 1 \
  --skill yaml --skill config-management \
  --tenant phase1-03 --parent phase1-02

hermes kanban create '[Backend] 在 web_server.py 添加 /teams.json 等 5 个端点' \
  --assignee work --priority 1 \
  --skill fastapi --skill python \
  --tenant phase1-04 --parent phase1-02 --parent phase1-03

hermes kanban create '[CLI] 新建 hermes team 子命令' \
  --assignee work --priority 2 \
  --skill python --skill cli-design \
  --tenant phase1-05 --parent phase1-02

hermes kanban create '[Frontend] 在 9120 前端添加 Teams Tab + TeamView 组件' \
  --assignee work --priority 1 \
  --skill react --skill vite --skill frontend-design \
  --tenant phase1-06 --parent phase1-04

hermes kanban create '[Frontend] 团队详情页 /teams/{slug}' \
  --assignee work --priority 2 \
  --skill react --skill frontend-design \
  --tenant phase1-07 --parent phase1-06

hermes kanban create '[Frontend] 任务看板 /teams/{slug}/tasks (9 态 Kanban)' \
  --assignee work --priority 2 \
  --skill react --skill frontend-design --skill kanban \
  --tenant phase1-08 --parent phase1-06

hermes kanban create '[Test] 端到端测试：克隆 → 启动 → 任务 → 看板' \
  --assignee test --priority 1 \
  --skill pytest --skill integration-testing \
  --tenant phase1-09 --parent phase1-04 --parent phase1-06

hermes kanban create '[Writer] Phase 1 用户文档' \
  --assignee writer --priority 2 \
  --skill documentation --skill user-guide \
  --tenant phase1-10 --parent phase1-09
```

---

## 📈 依赖图

```
phase1-01 (Epic · pm)
   └─ phase1-02 (Backend 模型 · work) ──────┐
        ├─ phase1-03 (TeamTemplate YAML) ──┤
        │                                  │
        ├─ phase1-05 (CLI)                  │
        │                                  │
        └─ phase1-04 (API 端点) ────────────┤
                                           │
                                           ├─ phase1-06 (前端 TeamView) ──┐
                                           │                              │
                                           │                              ├─ phase1-07 (详情页)
                                           │                              │
                                           │                              └─ phase1-08 (看板)
                                                                              │
                                                                              ├─ phase1-09 (E2E)
                                                                              │
                                                                              └─ phase1-10 (文档)
```

---

## 🎯 风险与缓解

| 风险 | 缓解 |
|------|------|
| work profile 单点承担 6/10 任务 | 部分任务可由 assistant profile 接手 |
| 前端 8h 块太大 | 拆成：TeamView(4h) + TeamCard(2h) + EmptyState(2h) 三子 PR |
| 向后兼容风险 | 现有 /data.json 必须 0 改动，phase1-09 Test 4 严格断言 |
| YAML schema 漂移 | phase1-03 用 jsonschema 校验（可选） |

---

## 📂 文件清单

```
docs/design/issues/
├── README.md              # 本文件（人读）
└── phase1-issues.json     # 机读（喂 kanban / dashboard）
```

---

**下一步**：PM 审阅 → 决定是否调整 → 执行 `hermes kanban create` 投递 → 监控 10 天完成。
