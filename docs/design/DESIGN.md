# Hermes 团队管理系统 · 设计方案

> **项目位置**：`D:/hermes-stack/repo/hermes-dashboard/`
> **基础调研**：[omnify-analysis.md](../omnify-analysis.md) · [omnify-analysis-summary.md](../omnify-analysis-summary.md) · [omnify-analysis-data.json](../omnify-analysis-data.json)
> **当前看板**：[http://127.0.0.1:9120/](http://127.0.0.1:9120/) （已实现 Profile 隔离 + 持久化）
> **设计时间**：2026-06-17

---

## 〇、TL;DR —— 现状 + 演进路径

### 0.1 Hermes 当前已具备的能力（实测）

| 能力 | 现状 | 证据 |
|------|------|------|
| **多 Profile 隔离** | ✅ 13 个 profile（work/assistant/pm/writer/ba/dataclean/model/visual/report/monitor/ops/sre/playground），每个独立 SOUL.md + 独立 sessions/ + 独立 config.yaml | `D:\hermes-stack\data\profiles\` 实测 13 目录 |
| **持久化存储** | ✅ 每个 profile 有独立 sessions/、checkpoints/、cache/、image_cache/ 等目录 | profile 目录实测 |
| **Profile 看板** | ✅ http://127.0.0.1:9120/ 暴露 13 卡 + IDLE/PID/HTTP/Sessions/Disk/Last used/Status + 30s 自动刷新 | `/data.json` 端点实测 |
| **数据 API** | ✅ `/data.json`（profile 列表 + quota）、`/quota.json`（alert 列表） | 见 §三 数据模型 |
| **Kanban 任务机** | ✅ 9 态任务状态机：triage / todo / scheduled / ready / running / blocked / review / done / archived | `kanban_db.py:100 VALID_STATUSES` |
| **Workflow 概念** | ⚠️ Task 模型有 `workflow_template_id` 字段但未实际使用 | `kanban_db.py:769` |
| **模板市场** | ✅ `_templates/` 下有 5 个 SOUL.md 模板（default-pm、default-data-ba、default-sre、default-writer、default-developer） | `D:\hermes-stack\data\profiles\_templates\` |
| **空状态/教程** | ❌ 无 | 待设计 |

### 0.2 现有看板的不足（实测发现的 8 个问题）

1. **没有团队视角** —— 13 个 profile 各自为政，看不出"哪个团队在做什么"
2. **没有任务流** —— 看板只显示磁盘/session 数，看不出"任务进行到哪一步"
3. **没有团队模板/克隆** —— 13 个 profile 都是手建的，没有"克隆团队"机制
4. **没有 Onboarding** —— 新用户进来看不懂 13 个卡片是干嘛的
5. **数据稀疏** —— 13 个 profile 中 10 个 sessions=0、Last used=— ago，纯空状态
6. **没有空状态引导** —— `playground/ba/dataclean/model/visual/report/monitor/ops/sre` 9 个都是 IDLE+stopped+空 sessions，缺"如何让这个 profile 启动"的引导
7. **没有统计/排行** —— 没有"哪个 team 跑得最多""哪些团队没人用"
8. **没有萌系错误页** —— 跟 Omnify 比，少了人情味

### 0.3 演进路径（3 个阶段）

```
Phase 1（1-2 周）: 团队视角 + 任务看板
  ↓ 在现有 9120 基础上叠加 Team 维度和 Task 状态展示
Phase 2（3-4 周）: 团队模板/克隆 + Onboarding
  ↓ 把现有 5 个 _templates 升级为可视化模板市场
Phase 3（5-8 周）: 智能 HR Copilot + 完整工作流画布
  ↓ 自然语言搭团队 + DAG 编辑器
```

---

## 一、产品定位

### 1.1 一句话定位
**"克隆一支能立即干活的 AI 团队，按你的业务继续改"**

把 Hermes 从"多 Profile 的 IM 入口"演进为"AI 团队协作平台"，对接 Omnify 的产品形态，但**保留**多 Profile 隔离执行的核心优势。

### 1.2 三个不变 + 三个新加

| 不变 | 理由 |
|------|------|
| ✅ Profile 隔离运行 | 已有 13 profile，隔离是底座 |
| ✅ 持久化存储 | sessions/、checkpoints/ 设计已被验证 |
| ✅ Kanban 任务机 | 9 态状态机已完善 |

| 新加 | 借鉴 Omnify |
|------|------------|
| 🆕 **Team 维度** | 把多个 Profile 编为一组"团队" |
| 🆕 **模板市场** | 让用户克隆现有团队而非从零搭 |
| 🆕 **任务流可视化** | 把 Kanban 状态机从 SQL 拉到 UI |

### 1.3 隐喻对齐（参考 Omnify）

| Omnify 概念 | Hermes 现状 | Hermes 演进 |
|------------|-----------|------------|
| 工作空间 | `~/.hermes` (data root) | 不变 |
| Project / Team | ❌ 无 | ✅ 新增 Team 概念：1 个 Team = N 个 Profile + 1 个共享 Kanban Board |
| Team Template | `_templates/` 下 5 个 SOUL.md | 升级为可视化模板市场 |
| Workflow (DAG) | ❌ 无 | ✅ 借用 `workflow_template_id` 字段 |
| 任务状态机 | 9 态 Kanban VALID_STATUSES | 直接复用 |
| 执行实例 | Task（kanban tasks 表） | 直接复用 |
| 数字资产 | Knowledge base (`D:\hermes-stack\knowledge\`) | 已有，挂在 Team 下 |
| 工具 | Skills、MCP | 已有 |

---

## 二、信息架构

### 2.1 侧边栏 6 项（精简 Omnify 的 9 项）

```
┌─ 侧边栏 ─────────────────────┐
│ ⌂ 首页                        │
│ 👥 我的团队          ★核心   │
│ 📋 任务看板                  │
│ 🛠 工具库（Skills/MCP）      │
│ 📚 数字资产（知识库）        │
│ ⚙ 系统设置                   │
└──────────────────────────────┘
```

**对比 Omnify 9 项**：砍掉 历史记录（合并到任务看板）、高级配置（合并到系统设置）、人才市场（合并到模板市场）、邀请好友（暂不需要）、教学文档（合并到 Onboarding）。

### 2.2 路由结构

```
/                     首页（推荐团队 + 任务速览）
/teams                团队列表（我的团队）
/teams/{id}           团队详情（成员 + 任务 + 工作流画布）
/teams/{id}/tasks     团队任务看板（Kanban 9 态）
/teams/{id}/canvas    工作流画布（DAG 编辑器）
/teams/new            新建团队（空白 or 克隆模板）
/teams/templates      模板市场（5 个内置 + 用户共享）
/tasks                全局任务看板（跨团队）
/tools                工具库（Skills + MCP）
/assets               数字资产（知识库）
/settings             系统设置
```

### 2.3 三个核心页面布局

#### 2.3.1 首页（`/`）
借鉴 Omnify"先发现再转化"漏斗：

```
┌──────────────────────────────────────────┐
│ Header: Logo | 搜索 | Profile 切换        │
├──────────────────────────────────────────┤
│ ┌─ Hero ──────────────────────────────┐ │
│ │ 标题: "立刻组建你的 AI 团队"          │ │
│ │ 副标: "13 支现成团队，一键克隆开干"   │ │
│ │ 主 CTA: 克隆推荐团队                  │ │
│ │ 次 CTA: 浏览团队库                    │ │
│ └─────────────────────────────────────┘ │
│                                          │
│ 【首屏精选团队】4 卡片                    │
│  - 软件研发团队 (work)                   │
│  - 数据分析 5 角色链 (ba→dataclean→...)   │
│  - 内容创作团队 (writer)                 │
│  - 产品设计团队 (pm)                     │
│                                          │
│ 【当前活跃任务】时间线                    │
│  - work profile: 正在跑 task #abc       │
│  - writer profile: 阻塞 task #def       │
│                                          │
│ 【团队使用排行】                          │
│  1. work - 234 sessions                  │
│  2. assistant - 56                       │
│  ...                                     │
│                                          │
│ 【我的团队】（空时显示引导）              │
│  - "还没有团队，从模板克隆一支开始吧"     │
│  - 双 CTA: 克隆团队 / 进入模板市场       │
└──────────────────────────────────────────┘
```

#### 2.3.2 团队详情（`/teams/{id}`）
对照现有 9120 dashboard + Omnify 工作流页：

```
┌─────────────────────────────────────────────┐
│ ← 返回 | Team: 软件研发团队 | 运行中 ● | ⚙  │
├──────────────┬──────────────────────────────┤
│ 【团队成员】  │ 【任务速览】                  │
│              │                              │
│ work  ●运行  │ 进行中 3                     │
│ assistant    │ 待处理 5                     │
│ test ●运行   │ 已完成 12                    │
│ + 添加成员    │                              │
│              │ 【最新任务】                  │
│ 【工作流】    │  ┌─────────────────────┐    │
│  PM→Dev→Test │  │ Task #abc            │    │
│              │  │ running · 5m         │    │
│ 【资产】      │  │ ...                  │    │
│ - 知识库      │  └─────────────────────┘    │
│ - API Key    │  ┌─────────────────────┐    │
│              │  │ Task #def            │    │
│ 【统计】      │  │ blocked · 2h         │    │
│ Sessions 234 │  │ ...                  │    │
│ Disk 167MB   │  └─────────────────────┘    │
│ Quota 95% ok │                              │
│              │ 【任务状态分布】柱状图         │
│              │ ▓▓▓░░░░░░░░ todo            │
│              │ ▓░░░░░░░░░ blocked         │
│              │ ▓▓▓▓▓▓░░░░ done            │
└──────────────┴──────────────────────────────┘
```

#### 2.3.3 任务看板（`/teams/{id}/tasks`）
直接复用 Kanban 9 态：

```
┌─ Backlog ─┬─ Todo ─┬─ Ready ─┬─ Running ─┬─ Review ─┬─ Done ─┐
│ [卡片]    │ [卡片] │ [卡片]  │ [卡片]     │ [卡片]   │ [卡片]  │
│ triage    │ todo   │ ready   │ running    │ review   │ done    │
│ scheduled │        │         │ ⏱ 5m       │ 🟡 待审  │ ✓ 2h   │
└───────────┴────────┴─────────┴────────────┴──────────┴─────────┘
```

---

## 三、数据模型（核心）

### 3.1 现有模型梳理（已读源码）

#### Profile（已有，9120 暴露）
```typescript
// hermes_cli/profiles.py ProfileInfo
{
  name: string                              // "work" / "ba" / "pm" ...
  path: Path                                // "D:/hermes-stack/data/profiles/work"
  is_default: bool
  gateway_running: bool
  model?: string                            // "minimax/MiniMax-M3"
  provider?: string
  has_env: bool
  skill_count: number                       // 0
  alias_name?: string
  distribution_name?: string
  distribution_version?: string
  distribution_source?: string
  description: string                       // 1-2 句，来自 SOUL.md
  description_auto: bool                    // true=LLM 自动生成未审
}
```

#### Task（已有，kanban_db.py）
```python
@dataclass
class Task:
    id: str
    title: str
    body: Optional[str]
    assignee: Optional[str]                  # → Profile name
    status: str                             # 9 态
    priority: int
    created_by: Optional[str]
    created_at: int
    started_at: Optional[int]
    completed_at: Optional[int]
    workspace_kind: str
    workspace_path: Optional[str]
    claim_lock: Optional[str]
    claim_expires: Optional[int]
    worker_pid: Optional[int]
    workflow_template_id: Optional[str]     # ★ 已有，未启用
    current_step_key: Optional[str]         # ★ 已有，未启用
    consecutive_failures: int = 0
    last_failure_error: Optional[str] = None
    max_runtime_seconds: Optional[int] = None
    last_heartbeat_at: Optional[int] = None
    current_run_id: Optional[int] = None
    skills: Optional[list] = None           # 注入给 worker
    model_override: Optional[str] = None
    max_retries: Optional[int] = None
    goal_mode: bool = False
    goal_max_turns: Optional[int] = None
    session_id: Optional[str] = None
    branch_name: Optional[str] = None
    result: Optional[str] = None
    idempotency_key: Optional[str] = None
    tenant: Optional[str] = None
```

#### Profile 看板 JSON（已有，9120 `/data.json`）
```json
{
  "timestamp": "2026-06-17T06:09:23Z",
  "dashboard_listening": true,
  "profiles": [
    {
      "name": "work",
      "pid": null,
      "alive": false,
      "http": 401,
      "sessions": 1,
      "disk_mb": 167,
      "last_session_age_hours": 571,
      "quota": {
        "max_sessions": 200,
        "max_disk_mb": 5000,
        "session_status": "ok",
        "disk_status": "ok"
      }
    }
  ]
}
```

### 3.2 新增数据模型

#### Team（新）
```yaml
# ~/.hermes/teams/{slug}.yaml
team:
  id: "uuid"
  slug: "data-analytics"
  name: "数据分析 5 角色链"
  description: "从业务需求到分析报告的完整链路"
  created_at: "2026-06-17T..."
  created_by: "user"
  
  # 团队成员（Profile 引用）
  members:
    - profile: "ba"
      role: "业务分析师"        # 在团队中的角色名
      order: 1
      is_lead: true            # 队长
    - profile: "dataclean"
      role: "数据清洗"
      order: 2
    - profile: "model"
      role: "建模分析"
      order: 3
    - profile: "visual"
      role: "可视化"
      order: 4
    - profile: "report"
      role: "报告撰写"
      order: 5
  
  # 模板来源（克隆来源）
  template_id: null            # 或 "t-data-analytics"
  template_version: "1.0"
  
  # 工作流（DAG，对应 Task.workflow_template_id）
  workflow:
    start: "ba"               # 起始角色
    steps:
      - key: "ba"
        profile: "ba"
        inputs_from: []
        outputs_to: ["dataclean"]
      - key: "dataclean"
        profile: "dataclean"
        inputs_from: ["ba"]
        outputs_to: ["model"]
      # ... 
  
  # 共享资源
  assets: ["knowledge/data-dict.md"]    # 团队专属知识库
  tools: ["duckdb", "excel-mcp"]        # 团队启用工具
  
  # 统计（计算字段，缓存）
  stats:
    task_count: 23
    completed_count: 18
    blocked_count: 2
    sessions_total: 156
    last_active: "2026-06-17T..."
  
  # 状态
  status: "active"             # active / paused / archived
```

#### TeamTemplate（新）
```yaml
# ~/.hermes/teams/_templates/{slug}.yaml
template:
  id: "t-data-analytics"
  name: "数据分析 5 角色链"
  description: "BA → 数据清洗 → 建模 → 可视化 → 报告"
  category: "data"            # data / dev / content / product / ops
  icon: "📊"
  
  # 模板团队成员（profile 占位符）
  member_template:
    - role: "业务分析师"
      profile_template: "default-data-ba"
      is_lead: true
    - role: "数据清洗"
      profile_template: "default-data-ba"   # 实际中可不同模板
    # ...
  
  # 模板工作流
  workflow_template:
    start: "业务分析师"
    steps: [...]
  
  # 社交证明（借鉴 Omnify）
  clone_count: 12
  rating: 4.8
  
  # 来源
  builtin: true               # true=内置 / false=用户共享
  author: "system"
  tags: ["data", "analytics", "5-role"]
```

#### Dashboard API 扩展（升级 9120）
```json
{
  "timestamp": "...",
  "dashboard_listening": true,
  
  // 已有：profiles
  "profiles": [...],
  
  // 新增：teams 视图
  "teams": [
    {
      "id": "uuid",
      "slug": "data-analytics",
      "name": "数据分析 5 角色链",
      "status": "active",
      "member_count": 5,
      "running_profiles": 1,
      "task_summary": {
        "todo": 2, "ready": 1, "running": 1,
        "review": 0, "done": 18, "blocked": 2
      },
      "sessions_total": 156,
      "last_active": "..."
    }
  ],
  
  // 新增：tasks 视图（按团队聚合）
  "tasks_by_team": {
    "data-analytics": {
      "triage": [...], "todo": [...], "ready": [...],
      "running": [...], "blocked": [...], "review": [...], "done": [...]
    }
  },
  
  // 新增：templates 视图
  "templates": [
    {
      "id": "t-data-analytics", "name": "...", "clone_count": 12,
      "category": "data", "icon": "📊"
    }
  ],
  
  // 已有：quota
  "quota_alerts": []
}
```

### 3.3 与 Omnify 数据模型对照

| Omnify | Hermes 演进 | 状态 |
|--------|------------|------|
| `TeamTemplate` | `TeamTemplate` YAML | ✅ 新建 |
| `Executer` (用户克隆实例) | `Team` YAML + 独立 Kanban Board | ✅ 新建 |
| `Worker` | `Profile` + SOUL.md | ✅ 已有 |
| `workflow` (DAG) | `Team.workflow` YAML | ✅ 新建 |
| `workflow_template_id` | `Task.workflow_template_id` | ⚠️ 已有，未启用 |
| `workflow.connectedAgents` | `Team.workflow.steps[].inputs_from` | ✅ 新建 |
| `workflow.tools` | `Team.tools` | ✅ 新建 |
| 8 态状态机 | 9 态 VALID_STATUSES | ✅ 已有，更细 |
| `cloneCount` | `TeamTemplate.clone_count` | ✅ 新建 |
| `homeSort/teamSort` | `Team.home_sort` | ✅ 新建 |
| `cover` | `Team.cover` | ✅ 新建 |
| `tags[]` | `TeamTemplate.tags[]` | ✅ 新建 |

---

## 四、Phase 1 设计：团队视角 + 任务看板（1-2 周）

### 4.1 目标
**保留 9120 dashboard 的所有功能**，叠加 Team 维度。不破坏现有 profile 隔离。

### 4.2 新增端点（在现有 `/data.json` 之外）

```
GET  /data.json                 已有，扩展 profiles 字段
GET  /teams.json                新：所有 Team 列表
GET  /teams/{slug}.json         新：单个 Team 详情
GET  /teams/{slug}/tasks.json   新：Team 下所有任务（按状态分组）
GET  /templates.json            新：所有模板列表
POST /api/teams                 新：创建 Team（空白 or 克隆）
POST /api/teams/{slug}/start    新：启动 Team（启动所有成员 profile 的 gateway）
POST /api/teams/{slug}/pause    新：暂停
DELETE /api/teams/{slug}        新：归档
```

### 4.3 文件结构

```
D:/hermes-stack/data/
├── profiles/                          已有
│   ├── work/                          已有 profile 隔离
│   ├── pm/
│   └── ...
├── teams/                             新
│   ├── _templates/                    新（= 旧 _templates/ 上移）
│   │   ├── t-data-analytics.yaml      新
│   │   ├── t-software-dev.yaml
│   │   ├── t-content-create.yaml
│   │   └── ...
│   ├── data-analytics.yaml            新（用户克隆的 team 实例）
│   ├── mobile-app.yaml
│   └── ...
├── kanban.db                          已有（SQLite）
│
└── team_create.sh → ~/.hermes/bin/profile-create.sh 已有
    team_clone.sh                       新：克隆团队
    team_template.sh                    新：管理模板
```

### 4.4 核心实现细节

#### 4.4.1 Team YAML 加载
```python
# hermes_cli/teams.py （新文件）
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
import yaml

@dataclass
class TeamMember:
    profile: str             # 引用 ProfileInfo.name
    role: str                # 在团队中的角色名
    order: int
    is_lead: bool = False

@dataclass
class WorkflowStep:
    key: str                 # = member role
    profile: str
    inputs_from: List[str]   # 上游 step keys
    outputs_to: List[str]    # 下游 step keys

@dataclass
class Team:
    id: str
    slug: str
    name: str
    description: str
    created_at: str
    created_by: str
    members: List[TeamMember]
    template_id: Optional[str]
    template_version: Optional[str]
    workflow: dict           # {start: str, steps: List[WorkflowStep]}
    assets: List[str]
    tools: List[str]
    stats: dict
    status: str              # active / paused / archived
    home_sort: int = 0       # 首页排序

def load_team(slug: str, root: Path = None) -> Team:
    """从 ~/.hermes/teams/{slug}.yaml 加载"""
    ...

def list_teams(root: Path = None) -> List[Team]:
    """列出所有 active team"""
    ...

def save_team(team: Team, root: Path = None) -> None:
    """保存"""
    ...

def clone_from_template(template_id: str, slug: str, owner: str,
                       root: Path = None) -> Team:
    """从模板克隆新 team
    1. 读取 _templates/{template_id}.yaml
    2. 为每个 member 创建对应 profile（如不存在，复制 _templates 中的 profile 模板）
    3. 创建独立 Kanban board（或复用 default + tenant=slug）
    4. 写 teams/{slug}.yaml
    """
    ...
```

#### 4.4.2 团队视图 API（扩展 9120）
```python
# 在 hermes_cli/web_server.py 添加
@app.get("/teams.json")
async def teams_json():
    """列出所有 teams + 每个 team 的 task 状态聚合"""
    teams = list_teams()
    result = []
    for team in teams:
        # 聚合 task 状态（直接查 kanban DB）
        task_summary = aggregate_task_status_by_tenant(team.slug)
        # 聚合 profile 状态（已存在 ProfileInfo）
        members = [load_profile_info(m.profile) for m in team.members]
        running = sum(1 for m in members if m.gateway_running)
        result.append({
            "id": team.id,
            "slug": team.slug,
            "name": team.name,
            "status": team.status,
            "member_count": len(members),
            "running_profiles": running,
            "task_summary": task_summary,
            "sessions_total": sum(m.sessions_count for m in members),
            "last_active": max((m.last_used for m in members if m.last_used), default=None),
        })
    return {"teams": result, "templates": list_templates_summary()}

@app.get("/teams/{slug}/tasks.json")
async def team_tasks(slug: str):
    """Team 下所有任务，按 9 态分组"""
    tasks = kanban_db.list_tasks(tenant=slug)
    grouped = {s: [] for s in VALID_STATUSES}
    for t in tasks:
        grouped[t.status].append(task_to_dict(t))
    return {"team": slug, "tasks": grouped, "total": len(tasks)}
```

#### 4.4.3 前端：复用 9120 React/Vite，加 Team Tab
```typescript
// web/src/TeamView.tsx
function TeamView() {
  const { data } = useFetch('/teams.json', { refresh: 30_000 });
  return (
    <div className="team-grid">
      <SummaryBar profiles={data.profiles.length}
                  teams={data.teams.length}
                  running={data.profiles.filter(p => p.alive).length}
                  disk={formatBytes(sumDisk(data.profiles))} />
      <TeamGrid teams={data.teams}
                onClick={(t) => navigate(`/teams/${t.slug}`)} />
    </div>
  );
}

function TeamCard({ team }: { team: Team }) {
  return (
    <div className="team-card">
      <div className="team-header">
        <h3>{team.name}</h3>
        <StatusDot status={team.status} />
      </div>
      <div className="team-members">
        {team.members.slice(0, 6).map(m => (
          <Avatar key={m.profile} profile={m.profile} />
        ))}
      </div>
      <TaskBar summary={team.task_summary} />
      <div className="team-meta">
        <span>{team.sessions_total} sessions</span>
        <span>{timeAgo(team.last_active)}</span>
      </div>
      <button onClick={() => startTeam(team.slug)}>启动</button>
    </div>
  );
}
```

### 4.5 Phase 1 验收标准

- [ ] `/teams.json` 端点返回 ≥ 1 个示例 team（基于现有 13 profile 自动生成"全栈研发 team"）
- [ ] 9120 主页新增"团队"Tab，与"Profile"Tab 并列
- [ ] Team 卡片显示：成员数、运行中 profile 数、任务状态分布柱图、最后活跃时间
- [ ] 点击 Team 卡片进入 `/teams/{slug}`，显示成员详情 + 任务速览
- [ ] Task 看板页 `/teams/{slug}/tasks.json` 返回 9 态分组任务
- [ ] 团队模板目录 `~/.hermes/teams/_templates/` 含 ≥ 3 个 YAML（从现有 5 个 SOUL 模板推导）
- [ ] 现有 9120 主页 100% 向后兼容（profiles tab 数据不变）

---

## 五、Phase 2 设计：模板市场 + Onboarding（3-4 周）

### 5.1 目标
让用户从"看到 13 个看不懂的 profile"变成"克隆一支能立即干活的团队"。

### 5.2 模板市场页（`/teams/templates`）

借鉴 Omnify "推荐团队" 4 卡设计：

```
┌─ 模板市场 ──────────────────────────────────────┐
│ 搜索 [____________]  筛选 [全部 ▾] [数据 ▾] [开发 ▾]│
│                                                    │
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐      │
│ │ 📊     │ │ 💻     │ │ ✍️      │ │ 📋     │      │
│ │数据5角色│ │软件研发│ │内容创作│ │产品设计│      │
│ │★ 12    │ │★ 8     │ │★ 5     │ │★ 3     │      │
│ │[克隆] │ │[克隆] │ │[克隆] │ │[克隆] │      │
│ └────────┘ └────────┘ └────────┘ └────────┘      │
│                                                    │
│ 【我的团队】(空时显示引导)                         │
│ "还没有团队，从模板克隆一支开始吧"                  │
│ [浏览模板] [新建空白团队]                          │
└────────────────────────────────────────────────────┘
```

### 5.3 Onboarding 流程（4 段）

直接复用 Omnify 教程排序（**单员工 → 资产 → 团队 → 执行**）：

```
Step 1: 单员工体验
  - 选一个 profile（如 work），发个简单问题
  - 看到 SOUL.md 决定它的行为
  - CTA: "试试资产库"

Step 2: 数字资产
  - 添加一条业务术语到知识库
  - 让 work profile 引用 @knowledge 看看是否用上
  - CTA: "试试团队协作"

Step 3: 克隆团队（核心！）
  - 引导用户克隆一个推荐模板
  - 展示团队成员列表
  - CTA: "试试任务执行"

Step 4: 任务执行
  - 在团队内创建一个简单 task
  - 看它在 9 态间流转
  - CTA: "进入我的团队"
```

### 5.4 空状态设计（Omnify "还没有团队" 借鉴）

```tsx
// 现有 9 个空 profile 状态时显示
<EmptyState
  icon="🤖"  // 或 ASCII art 躺平机器人
  title="还没有团队"
  description="招聘你的第一个团队，统一项目、知识库和自动化流程，把所有协作都放在一个地方管理。"
  primaryCTA={{ label: "克隆推荐团队", action: navigate('/teams/templates') }}
  secondaryCTA={{ label: "进入团队库", action: navigate('/teams') }}
  hint="支持从模板克隆 · 一键克隆完整团队 · 后续可随时调整配置"
/>
```

### 5.5 萌系错误页

```tsx
// public/error-turtles.svg (或 ASCII)
function SystemDownPage() {
  return (
    <div className="system-down">
      <ASCIIArt text={`
        ╭─╮ ╭─╮ ╭─╮
        │X│ │X│ │+│   ← 三只躺平的机器人
        ╰┬╯ ╰┬╯ ╰┬╯
         ╰───╯
      `} />
      <h1>用户太多系统崩了，请稍后再试</h1>
      <p>也可能是系统升级，将会有新功能，敬请期待！</p>
      <Link to="/">返回首页</Link>
    </div>
  );
}
```

---

## 六、Phase 3 设计：智能 HR + 工作流画布（5-8 周）

### 6.1 智能 HR Copilot

借鉴 Omnify 的 Copilot，但用 agent-team skill 作为后端：

```typescript
// web/src/Copilot.tsx
function CopilotPanel({ teamSlug }: { teamSlug: string }) {
  const [messages, setMessages] = useState<Message[]>([]);
  
  async function send(text: string) {
    // 调用后端 copilot 端点
    const res = await fetch(`/api/teams/${teamSlug}/copilot`, {
      method: 'POST',
      body: JSON.stringify({ message: text })
    });
    const { reply, suggestions } = await res.json();
    setMessages(m => [...m, { role: 'user', text }, { role: 'assistant', text: reply, suggestions }]);
  }
  
  return (
    <aside className="copilot-panel">
      <h3>智能 HR</h3>
      <MessageList messages={messages} />
      <SuggestionChips onSelect={send} />
      <Composer onSend={send} placeholder="描述你想要的团队..." />
    </aside>
  );
}
```

```python
# 后端
@app.post("/api/teams/{slug}/copilot")
async def copilot(slug: str, req: CopilotRequest):
    """调 agent-team skill 解析意图 + 推荐"""
    team = load_team(slug)
    prompt = build_copilot_prompt(team, req.message)
    # 用 pm profile（或一个专门的 hr profile）作为 LLM 后端
    result = await run_hermes_agent(
        profile="pm",
        prompt=prompt,
        tools=["list_templates", "list_profiles", "load_team"]
    )
    return {"reply": result.reply, "suggestions": result.suggestions}
```

### 6.2 工作流画布（`/teams/{slug}/canvas`）

借鉴 Omnify 工作流页（左侧成员 + 中央 DAG + 右侧 Copilot）：

```
┌─────────────────────────────────────────────────┐
│ ← 返回 | Team: 软件研发团队 | 💾保存 | ▶执行    │
├──────────────┬──────────────────┬────────────────┤
│ 【团队成员】  │ 【DAG 画布】      │ 【智能 HR】     │
│              │                  │                │
│ pm ●队长    │   ┌───┐           │ 用户: 给我加   │
│ work        │   │pm │           │ 一个 tester    │
│ test        │   └─┬─┘           │                │
│ + 添加成员   │     ↓             │ Copilot: 建议  │
│              │   ┌───┐           │ 添加 test      │
│              │   │wrk│           │ profile...    │
│              │   └─┬─┘           │ [应用] [取消]  │
│              │     ↓             │                │
│              │   ┌───┐           │ ──────────    │
│              │   │tst│           │ 输入: ___     │
│              │   └───┘           │                │
└──────────────┴──────────────────┴────────────────┘
```

DAG 用 React Flow 渲染，节点 = Profile，边 = `inputs_from` 关系。

### 6.3 任务状态机映射

Omnify 8 态 → Hermes 9 态的映射：

| Omnify | Hermes Kanban | 说明 |
|--------|--------------|------|
| init | triage | 初始 |
| planning | todo | 生成规划中（在 todo 中） |
| waiting_confirm | ready | 待确认（在 ready 中） |
| running | running | 执行中 |
| paused | blocked | 暂停（人为阻塞） |
| completed | done | 已完成 |
| destroyed | archived | 已取消 |
| unknown | blocked | 异常（标注 last_failure_error） |

> 注意：Omnify 的 `planning` 是单独一态，Hermes 把"生成规划中"也归在 `todo` 里。如有需要可新增 `planning` 态（参考 `kanban_db.py:1079` 注释中已有此枚举）。

---

## 七、与现有代码的对接点

### 7.1 直接复用（无需改动）

| 现有 | 用途 |
|------|------|
| `hermes_cli/profiles.py:ProfileInfo` | Team 成员信息源 |
| `hermes_cli/profiles.py:get_profile_dir()` | 解析 profile 路径 |
| `hermes_cli/profiles.py:create_wrapper_script()` | 已有 wrapper 机制 |
| `hermes_cli/web_server.py:9120 路由` | dashboard FastAPI |
| `hermes_cli/kanban_db.py:Task/VALID_STATUSES` | 任务数据源 |
| `D:\hermes-stack\data\profiles\_templates\` | Profile 模板源 |
| `D:\hermes-stack\data\knowledge\` | 数字资产源 |
| 9120 现有 React/Vite 前端 | 可扩展 |

### 7.2 需要扩展（轻微改动）

| 文件 | 改动 |
|------|------|
| `hermes_cli/web_server.py` | 新增 `/teams.json`、`/templates.json` 等端点 |
| `hermes_cli/dashboard_auth/audit.py` | 可能需要扩展审计范围 |
| `scripts/profile-create.sh` | 添加 `--from-team-template` 参数 |
| `~/.hermes/data/scripts/` | 新增 `team-clone.sh`、`team-list.sh` |

### 7.3 需要新建

| 文件 | 用途 |
|------|------|
| `hermes_cli/teams.py` | Team 数据模型 + 加载/保存/克隆 |
| `hermes_cli/team_templates.py` | TeamTemplate 模型 + 管理 |
| `D:\hermes-stack\data\teams\_templates\*.yaml` | 3-5 个内置 TeamTemplate |
| `web/src/TeamView.tsx` | 团队视图组件 |
| `web/src/TeamDetail.tsx` | 团队详情页 |
| `web/src/TaskBoard.tsx` | Kanban 看板 |
| `web/src/Canvas.tsx` | 工作流画布（React Flow） |
| `web/src/Copilot.tsx` | 智能 HR 面板 |
| `web/src/EmptyState.tsx` | 空状态组件 |
| `web/src/Onboarding.tsx` | 4 段引导 |

---

## 八、关键技术决策

### 8.1 存储：用 YAML 还是 SQLite？

**决策：Team 用 YAML，Task 继续用 SQLite**

理由：
- Team 是低频变更的配置式数据 → YAML 易编辑、易版本控制、易 diff
- Task 是高频变更的运行数据 → SQLite 已有索引、并发安全、查询快
- 跟现有 `_templates/SOUL.md.template` 风格一致（已用 YAML/Markdown）

### 8.2 Profile 与 Team 的关系

**决策：Team 是 Profile 的逻辑分组，不替代 Profile**

理由：
- Profile 是**运行隔离单元**（独立 sessions/、独立 SOUL.md），不能拆
- Team 是**协作编排单元**（一组 Profile + 工作流 + 共享资产），可以新建/归档
- 一个 Profile 可以属于多个 Team（如 `work` 既在"软件研发 team"又在"移动端 team"）

### 8.3 团队克隆：新建 Profile 还是引用已有？

**决策：默认引用，已知重名时新建**

理由：
- 5 个 SOUL 模板都是给"分析"类用的，克隆时如果 ba profile 已存在，直接引用比新建更省事
- 仅当用户要"独立改造"才新建独立 profile（提供 `--isolated` 选项）

### 8.4 任务看板：单 Kanban 还是多 Board？

**决策：单 Kanban + tenant 字段**

理由：
- `kanban_db.py` 已支持 `tenant` 字段
- 多 board 需要维护多个 SQLite 文件，运维成本高
- 单 board + tenant 过滤查询足够快（SQLite 有索引）

### 8.5 工作流画布：自研 vs React Flow

**决策：用 React Flow**

理由：
- 开源、活跃维护、社区成熟
- 支持拖拽、DAG、节点自定义
- 跟现有 Vite/React 技术栈一致
- 自研成本高（5-8 周工作量大）

---

## 九、迁移路径与时间表

### Phase 1（Week 1-2）：团队视角 + 任务看板

| Day | 任务 |
|-----|------|
| 1-2 | 新建 `hermes_cli/teams.py`，定义 Team/TeamTemplate 数据类 |
| 3   | 把 `_templates/` 下 5 个 SOUL 模板升级为 3 个 TeamTemplate YAML |
| 4-5 | 写 `load_team()` / `list_teams()` / `clone_from_template()` |
| 6   | 在 9120 web_server.py 添加 `/teams.json`、`/teams/{slug}.json`、`/teams/{slug}/tasks.json` |
| 7-8 | 前端 TeamView.tsx + TeamCard 组件，集成到 9120 主页 |
| 9-10 | 测试：克隆、启动、归档，验证现有 9120 功能不退化 |

**交付物**：
- 9120 主页可切换 Profile/Team 两个 Tab
- Team 卡片显示成员数 + 任务状态分布
- 一键克隆命令：`hermes team clone t-data-analytics`

### Phase 2（Week 3-4）：模板市场 + Onboarding

| Day | 任务 |
|-----|------|
| 1-2 | 模板市场页 `/teams/templates` |
| 3   | Onboarding 4 段引导组件 |
| 4-5 | EmptyState 组件（萌系插画） |
| 6   | 集成到 9120 主页（首次访问触发） |
| 7-8 | 完善统计/排行（按 sessions 排） |
| 9-10 | 测试 + 文档 |

**交付物**：
- `/teams/templates` 可浏览 + 克隆
- 首次访问 4 段引导
- 萌系错误页 + 空状态

### Phase 3（Week 5-8）：智能 HR + 工作流画布

| Day | 任务 |
|-----|------|
| 1-2   | Copilot 后端：`/api/teams/{slug}/copilot` 端点 + agent-team 集成 |
| 3-5   | Copilot 前端面板（右侧常驻） |
| 6-8   | React Flow 集成，画布组件 |
| 9-10  | DAG 拖拽编辑、保存到 Team.workflow |
| 11-13 | 任务流可视化（在画布上看 task 流转） |
| 14-16 | E2E 测试、文档、视频 |

**交付物**：
- 智能 HR Copilot 自然语言搭团队
- DAG 画布编辑工作流
- 任务流实时显示在画布上

---

## 十、风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| **9120 dashboard 已有 13 profile 用户依赖** | 改 UI 会打破习惯 | Phase 1 严格向后兼容，新功能做 Tab 叠加 |
| **多 Profile 启动性能** | 5 角色 team 启动慢 | 懒启动：只在 task 派发到该 profile 时启动 gateway |
| **YAML 并发写** | 团队状态可能冲突 | 加文件锁，或迁移到 SQLite teams 表 |
| **模板市场冷启动** | 用户看不到热门模板 | 内置 3-5 个高质量模板，自带 sample data |
| **萌系插画设计成本** | Phase 2 可能延期 | 先用 ASCII art 占位，后期替换 SVG |
| **React Flow 学习曲线** | Phase 3 拖期 | 先用简化版 DAG（无拖拽、纯展示），后期再加编辑 |

---

## 十一、对照 Omnify 的 5 件必做（最终清单）

| # | Omnify 借鉴点 | Hermes Phase | 落地点 |
|---|------------|-------------|--------|
| 1 | **空状态页** "还没有团队" + 双 CTA | Phase 2 | `EmptyState.tsx` |
| 2 | **任务状态机** 8 态 | Phase 1 | 已有 9 态，直接复用 |
| 3 | **教程排序** 4 段 | Phase 2 | `Onboarding.tsx` |
| 4 | **萌系错误页** 躺平机器人 | Phase 2 | `SystemDownPage.tsx` |
| 5 | **Copilot 常驻** 智能 HR | Phase 3 | `Copilot.tsx` + 后端 |

---

## 十二、参考资源

### 现有源码
- `D:/hermes-stack/repo/hermes/hermes_cli/profiles.py` — Profile 模型 + 1782 行
- `D:/hermes-stack/repo/hermes/hermes_cli/kanban_db.py` — Task 模型 + 9 态状态机
- `D:/hermes-stack/repo/hermes/hermes_cli/web_server.py` — 9120 FastAPI 服务
- `D:/hermes-stack/data/profiles/_templates/` — 5 个 Profile 模板
- `D:/hermes-stack/data/scripts/profile-create.sh` — Profile 创建脚本
- `D:/hermes-stack/workspace/team-prompt-template.md` — 团队 prompt 模板

### 调研文档
- `D:/hermes-stack/repo/hermes-dashboard/docs/omnify-analysis.md` — Omnify 完整分析
- `D:/hermes-stack/repo/hermes-dashboard/docs/omnify-analysis-data.json` — Omnify 真实 JSON 数据

### 设计参考
- Omnify 8 态：`init / planning / waiting_confirm / running / paused / destroyed / completed / unknown`
- Hermes 9 态：`triage / todo / scheduled / ready / running / blocked / review / done / archived`

---

**下一步建议**：从 Phase 1 Day 1 开始：新建 `hermes_cli/teams.py`，先定义数据类。
