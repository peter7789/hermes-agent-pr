# Omnify AI (beta.omnifyai.cn) 深度分析报告

> **调研对象**：https://beta.omnifyai.cn/projects/home（实际是登录后的"我的团队"页）
> **技术栈**：Next.js 15 (App Router) + React Server Components 流式渲染 + i18next + Ant Design 风格 UI
> **后端**：阿里云 OSS 资源（`adminfiles2026.oss-cn-beijing.aliyuncs.com`、`terra.omnifyai.cn`）+ ruoyi_img 路径
> **公司主体**：北京奥米飞科技有限公司（京ICP备2025152902号-1）
> **调研时间**：2026-06-17
> **作者**：Hermes 默认 Profile

---

## 一、产品定位（Product Positioning）

### 1.1 一句话定位
**"立刻解锁 AI 劳动力"** —— 一句话把产品定在"虚拟员工团队 SaaS"上，而不是"Agent 编排工具"或"对话式 AI 平台"。

### 1.2 三个核心隐喻
Omnify 的整套产品语言都围绕**"公司组织管理"**这个隐喻展开：

| 现实世界概念 | Omnify AI 中的映射 |
|------------|------------------|
| 公司 | 工作空间（workspace） |
| 团队 | 多智能体协作组（Multi-Agent Team） |
| 员工 | AI Worker（智能体） |
| 队长 / 主控 | startAgent |
| 招聘 | Clone 团队模板 |
| 员工简历 | Worker 详情（instructions / 简介 / 优秀成果 / 绑定实体） |
| 工具 | 公开/私有工具库（PublicTools / PrivateTools/MCP） |
| 知识资产 | 数字资产（按"实体 Entity First"管理） |
| OKR / 任务 | 项目（Project）+ 执行任务（Execute） |
| 钉钉/飞书群 | 执行历史（HistoryPage） |
| HR | 智能HR Copilot（基于自然语言搭团队） |
| 培训文档 | 教学文档（Tutorial Library） |

### 1.3 三步上手的 UX 哲学
从首页文案可直接读出产品的 UX 北极星指标是 **"提高团队克隆率"**：

```
首页最重要的不是讲清所有能力，
而是尽快让用户完成第一次克隆。
```

**3 步上手（flowSteps）**：
1. **选一个最像你的团队** —— 首屏只放 4 个精选团队，降低选择负担
2. **一键克隆到我的团队** —— 克隆后直接生成私有团队，省去重复搭建
3. **围绕业务再继续改** —— 进入工作流或执行页后，再改目标/角色/知识库/工具

**3 个产品理由（reasons）**：
- 先给用户**可复制的答案**（用户先看到能直接用的答案）
- 先拿到一支**能工作的团队**（角色、流程、能力一起带过去）
- 先**跑通，再微调**（先跑通一版，再继续微调）

### 1.4 宣传数字（proofStats）
- 1350 万+ 社区 Worker 数量
- 36 万+ 社区团队数量
- 3 万+ 工具能力数量

> 这些数字大概率包含国内整体社区（参考用），不必当真。但说明产品定位是"平台 + 生态"。

---

## 二、信息架构（IA / 导航）

### 2.1 侧边栏菜单（Menus，9 项）
完整提取自 i18n `AppLayout.Menus`：

| Key | 中文 | 功能定位 |
|-----|------|---------|
| Home | 首页 | 推荐团队 + 执行示例 + 推荐 Agent 三大区块 |
| Projects | **我的团队** | `/projects/home`，核心工作台 |
| history | 历史记录 | 团队执行 + 单人执行记录 |
| tools | 工具库 | 公开/托管工具 + 私有工具 |
| manage | 高级配置 | Webhook、API Key、密钥轮换 |
| people | 人才市场 | 浏览/导入/购买 AI Worker |
| asset | 数字资产 | Entity First 实体资产管理 |
| invite | 邀请好友 | 海报+二维码+积分激励 |
| tutorial | 教学文档 | 4 段视频教程 |

**菜单可借鉴之处**：把"我的团队（Projects）"放在第二位而非第一位，是有意为之——首页用于发现和拉新，Projects 才是留存核心。

### 2.2 路由结构（推断）
```
/                           → 首页（营销+推荐）
/home                       → 首页（同 / ）
/projects/home              → 我的团队（登录后）
/projects/{executerId}      → 工作流/执行详情页（307→/home 需登录）
/projects/detail/{_id}      → 团队执行结果详情（307→/home 需登录）
/history                    → 历史记录
/tools, /manage, /people    → 工具/配置/人才市场
/asset                      → 数字资产
/invite                     → 邀请
/tutorial                   → 教学
/login                      → 登录（手机号+密码）
```

### 2.3 顶层页面模块（i18n sections，共 27 个）
```
Home           首页文案/CTA/流程/reasons/community cards
HomeHero       首页 Hero 区
Execute        执行页（任务运行/状态展示）
Common         通用文案
Sources        资料源引用
OpenCommunity  社区团队广场
PublicTools    公开工具库
PrivateTools   私有工具（MCP 服务器）
ProjectSettings 项目设置（名称/ID/密钥/API Key/Webhook）
Profile        个人资料
EntityList     实体列表（团队成员管理）
WorkerDetail   Worker 详情（简历/系统指令/成果/绑定实体）
Copilot        智能HR 对话
ComposeBoxCopilot  智能HR 输入框
NoTeam         空状态（"还没有团队"）
Auth           登录/注册
Invite         邀请好友
WechatShareGuide 微信分享引导
CommonLoading  通用加载
Thinking       思考中动效
AppLayout      全局布局/菜单
Menus          侧边栏菜单文案
Theme          主题切换（system/dark/light，按时区自动切换）
Activity       活动任务（积分激励）
Guide          首次打开引导（tour）
HistoryPage    历史记录
AssetPage      数字资产
Talents        人才市场/对话
LangSwitch     语言切换
```

---

## 三、视觉设计（Visual Design）

### 3.1 配色与基调
- **背景**：浅灰白 + 大面积留白（清爽、突出卡片）
- **主色调**：紫色渐变（"AI" 字样的紫蓝渐变）
- **强调色**：青色 + 亮橙黄（卡片角标、CTA 按钮）
- **卡片**：白底 + 微圆角（12px 左右） + 浅投影
- **Hero 区**：左文右图，左侧大标题"立刻解锁 AI 劳动力" + 双 CTA（登录/注册、教学文档）

### 3.2 首页四大区块

```
┌────────────────────────────────────────────────┐
│ Header: Logo | 标题 | 登录注册 | 教学文档        │
├────────────────────────────────────────────────┤
│  轮播图 + 通知 tabs（活动/更新/公告）             │
│  (8 张 panel-item 小圆点切换)                     │
├────────────────────────────────────────────────┤
│ 【团队执行示例】4 列卡片网格                      │
│  - 缩略图 + 标题 + 日期                          │
│  - 右上角"浏览完整团队库"按钮                    │
├────────────────────────────────────────────────┤
│ 【推荐团队】2x2 大卡                            │
│  - 大封面图 + 团队名 + 一键开始按钮              │
│  - 团队成员头像圆圈展示                          │
│  - 描述文案                                     │
├────────────────────────────────────────────────┤
│ 【推荐单AI员工】4 列卡片网格                     │
│  - 大封面图 + 立即使用按钮                       │
│  - 名称 + 完整描述（多行）                       │
├────────────────────────────────────────────────┤
│ 【社区团队】3 张高复用卡片（热门/高复用/新上架） │
├────────────────────────────────────────────────┤
│ 【Omnify AI 教学视频】4 段教程（左栏侧 + 右视频）│
├────────────────────────────────────────────────┤
│ 【让首页先把用户送进"我的团队"】最终 CTA        │
│  + 统计数字（1350万/36万/3万）+ Footer           │
└────────────────────────────────────────────────┘
```

### 3.3 卡片设计细节（3 种卡型）

#### A. 团队执行示例卡（小型）
```
┌──────────────────┐
│                  │
│   16:9 缩略图    │
│                  │
├──────────────────┤
│ 标题（截断 1行）  │
│ 日期 2026/6/15    │
└──────────────────┘
```

#### B. 推荐团队卡（大型）
```
┌────────────────────────────┐
│                            │
│   团队封面（banner）        │
│   ┌──────────────┐         │
│   │ 一键开始按钮  │         │
│   └──────────────┘         │
├────────────────────────────┤
│ 团队名        (推荐角标)    │
│ 一句话描述                  │
│ ┌─┐┌─┐┌─┐┌─┐              │
│ │ ││ ││ ││ │ = 成员头像圈   │
│ └─┘└─┘└─┘└─┘              │
└────────────────────────────┘
```

#### C. 推荐单 AI 员工卡（中型）
```
┌──────────────────┐
│ ┌──────────────┐ │
│ │  立即使用      │ │  ← 右上角悬浮
│ │              │ │
│ │   Agent封面   │ │
│ └──────────────┘ │
│ Agent 名          │
│ 详细描述（多行）   │
└──────────────────┘
```

### 3.4 主题系统
支持 3 种主题（`system/dark/light`），按用户时区自动切换：
```js
var timeZone = (locale === 'zh') ? 'Asia/Shanghai' : 'America/New_York';
effectiveTheme = getThemeByTimeZone(timeZone);
```
**借鉴点**：用时区而非系统偏好推断主题 —— 默认国内用户白天用浅色、夜间用深色，国际用户反之。这是一个**很贴心**的细节。

### 3.5 国际化
- 默认 zh / en 双语
- 切换语言会自动调整时区推断

---

## 四、数据模型（最核心！）

这是从 RSC 流中解码出的真实数据结构，对设计 Hermes 团队管理系统**最有价值**。

### 4.1 团队执行记录（selectExecuterList）

**API 形态**（分页）：
```json
{
  "items": [...],
  "total": 20,
  "pageNum": 1,
  "pageSize": 20,
  "totalPages": 1
}
```

**单条记录**（用户从模板克隆后产生的执行实例）：
```typescript
interface Executer {
  _id: string;             // 执行实例记录 ID（UUID）
  executerId: string;      // 执行者（用户）ID，ObjectId 风格
  executerSort: number;    // 在执行者列表内的排序
  homeSort: number;        // 在首页的展示权重（数字越大越靠前）
  tags: Array<{ tag: string; type: "text" | "service" }>;
  createdAt: string;       // ISO datetime
  lastUpdatedAt: string;
  projectId: string;       // 所属项目模板 ID
  title: string;           // 用户起的执行名（默认 = 项目模板名）
  cover: { type: "images"; items: string[] };  // 封面图
}
```

### 4.2 推荐团队（topChoices）

```typescript
interface TeamChoice {
  _id: string;
  name: string;             // "漫画生成团队"
  description: string;      // 一句话描述
  cloneCount: number;       // 累计克隆数（社交证明）
  homeSort: number;         // 首页排序权重
  teamSort: number;         // 团队库内排序
  tags: Array<{ tag: string; type: "text" | "service" }>;
  createdAt: string;
  lastUpdatedAt: string;
  projectId: string;
  executerId: string;
  cover: { type: "images"; items: string[] };
  teamCover: { type: "images"; items: string[] };  // 团队专用封面

  // 核心：工作流定义
  workflow: {
    startAgent: string;     // "团队队长"
    tools: Array<{ name: string }>;  // 团队级工具
    agents: Array<{
      name: string;         // "漫画-漫画生成师"
      avatarUrl: string;    // 头图
      connectedAgents: string[];  // 上级节点名（形成 DAG）
      tools: Array<{ name: string }>;
    }>;
    canvasAgent: {          // 画布编辑器配置（更完整版本）
      startAgent: string;
      tools: Array<{ name: string }>;  // 27+ 个工具
      agents: Array<Agent>;
    };
  };
}
```

### 4.3 推荐 Worker（recommendAgents）

```typescript
interface Worker {
  _id: string;
  name: string;             // "海报设计师"
  description: string;      // 完整系统指令 prompt
  avatarUrl: string;
  // 注意：单个 Worker 没有 workflow，只是"员工档案"
}
```

### 4.4 任务状态机（HistoryPage.status）

```typescript
enum TaskStatus {
  init = "初始",                       // 已创建，未启动
  planning = "生成规划中",              // 队长正在拆解任务
  waiting_confirm = "待确认",           // 等用户审批执行计划
  running = "执行中",                   // 子 Agent 在跑
  paused = "已暂停",                    // 用户主动暂停
  destroyed = "已取消",                 // 已废弃
  completed = "已完成",                 // 正常结束
  unknown = "未标注状态",               // 异常
}
```

### 4.5 教程体系（tutorials，4 段）

| Order | Title | Focus | 备注 |
|------|------|------|------|
| 01 | 单员工教学 | 基础入门 | 从单 Worker 开始 |
| 02 | 资产库 | 知识管理 | 沉淀可复用知识 |
| 03 | 克隆、创建团队教学 | 团队协作 | 克隆与调整 |
| 04 | 任务执行教学 | 任务流程 | 完整任务从发起到完成 |

> **设计哲学**：教程顺序是 `单员工 → 资产 → 团队 → 执行`，强迫用户先理解"一个 Worker 怎么用"，再扩到团队。

### 4.6 引导（Guide.workflow）

首次打开工作流时的 tour 步骤：
1. **list** —— "团队成员列表"：左侧是当前团队成员区域
2. **input** —— "先描述你想组建的团队"：右侧输入，Copilot 给推荐
3. **firstActionCard** —— "Copilot 已给出推荐卡片"：返回推荐后查看
4. **apply** —— "邀请或应用这个推荐"：点击把成员邀请进团队
5. **market** —— "也可以去人才市场补充成员"：备选入口

---

## 五、核心业务流程

### 5.1 团队克隆流程（最关键）
```
[首页 / OpenCommunity]
   ↓ 用户点"立即克隆" / "一键开始"
   ↓ 未登录 → toast("请先登录") → 弹登录框
   ↓ 登录成功
   ↓
[POST /api/team/clone] { projectId }
   ↓
[创建 Executer 记录 + 复制 workflow]
   ↓
[toast("克隆成功 · 已为你生成新团队，正在进入工作流页面")]
   ↓
[路由跳转 → /projects/{executerId}]
   ↓
[工作流/执行页面]
```

### 5.2 智能HR Copilot 流程
```
[进入"我的团队" → 点击 Copilot 入口]
   ↓
[Copilot 聊天界面]
   ↓ 用户说："我想要一个能做短视频的团队"
   ↓
[后端解析意图 → 匹配 Worker 模板库]
   ↓
[返回推荐卡片（Worker 列表）]
   ↓
[用户点"邀请进团队"]
   ↓
[写入 team.agents[]  → 更新 workflow]
```

### 5.3 任务执行流程
```
[工作流画布] 用户点"开始执行"
   ↓
[task.status: init]
   ↓ 队长（startAgent）收到任务
   ↓
[task.status: planning]  队长拆解，生成子任务 DAG
   ↓
[task.status: waiting_confirm] 等用户确认计划
   ↓ 用户确认
   ↓
[task.status: running] 按 DAG 调度子 Agent
   ↓ 子 Agent 完成 → 写回结果
   ↓
[task.status: completed] 汇总输出
```

### 5.4 数字资产管理流程（Entity First）
```
[数字资产页]
   ↓
[实体列表（Entity List）：先查实体]
   ↓ 实体 = 一类对象（如"金融研报""竞品公司""产品规格"）
   ↓
[点击实体 → 资产列表：文件/链接/片段]
   ↓
[Worker 可以"绑定实体"获得知识]
```

> 这个 "Entity First" 是**很反直觉但很聪明**的设计 —— 不是按文件类型分（PDF/Word），而是按业务对象分。Worker 通过绑定实体获取知识，比 RAG 更精准。

---

## 六、功能模块详细设计

### 6.1 我的团队（Projects / 工作流画布）
**布局**（Guide.workflow 暗示）：
```
┌──────────────────────────────────────────┐
│ [Sidebar]  │  [Workflow Canvas]            │
│            │                                │
│ 团队成员列表 │  中央画布（DAG 视图）           │
│ - 队长       │  - 节点 = Agent               │
│ - Worker A   │  - 边 = connectedAgents       │
│ - Worker B   │                                │
│ - 添加成员    │  右侧：                       │
│              │  ┌──────────────────┐         │
│              │  │ Copilot 输入框   │         │
│              │  │ "请描述你的团队" │         │
│              │  └──────────────────┘         │
└──────────────────────────────────────────┘
```

**核心交互**：
- 左侧团队成员列表可拖拽排序、设置主代理、启用/禁用
- 中央画布是可视化 DAG 编辑器
- 右侧是智能 HR Copilot，自然语言交互
- Worker 详情：系统指令 / 简历 / 简介 / 优秀成果 / 绑定实体

### 6.2 工具库（PublicTools + PrivateTools）

**PublicTools（托管工具）**：
- tablist：工具配置选项
- tools：工具库
- hosted：托管工具库（官方）
- custom：可用工具（用户自配）
- webhook：Webhook（BETA）

**PrivateTools（私有 MCP）**：
- 添加自定义 MCP 服务器
- 字段：服务器名称、服务器 URL
- 列表：搜索 + counts（`{servers} 台服务器 • {tools} 个工具`）
- **核心：开启后这些服务器在"构建"视图对智能体可用**

> 借鉴要点：支持 MCP 是关键 —— Worker 的能力由"工具集"决定，而不是写死在 prompt 里。

### 6.3 项目设置（ProjectSettings）
- **项目名称**：用户起的显示名
- **项目 ID**：唯一标识
- **项目密钥**：用于对 Webhook 签名
- **轮换密钥**：会失效所有现有签名
- **API 密钥**：用于对 Rowboat API 身份验证

> 注意：他们后端叫 **Rowboat**（可能是开源项目 fork 自 rowboat）。

### 6.4 邀请好友（Invite）
- 邀请人 +500 积分，好友 +300 积分
- 海报 + 二维码 + 邀请码
- 累计邀请数和积分展示

### 6.5 教学文档（Tutorials）
- 4 段视频，按使用顺序排列
- 每段有 focus 标签和 tagline 一句话

### 6.6 智能 HR（Copilot）
- 独立会话管理（newChat / history / backToChat）
- "（空会话）"占位符
- "共 X 条（第 Y 页）"翻页提示
- 引导文案："请先点击团队已完善按钮完成团队组建，再进入工作台"

### 6.7 数字资产（AssetPage）
- Entity First 理念
- 实体列表 + 实体下资产
- 操作：查询/重置/刷新/多选/全选/创建实体/上传文件
- 实体可绑定到 Worker（WorkerDetail.bindEntity）

---

## 七、错误与空状态

### 7.1 系统级错误页
发现一个非常有趣的错误页（截图中机器人躺平的图案）：
- **文案**："用户太多系统崩了，请稍后再试 / 也可能是系统升级，将会有新功能，敬请期待！"
- **设计**：四只机器人站着的举牌 + 两只躺平的萌系插画

> 借鉴：用**萌系插画**化解宕机尴尬，比通用 500 错误页体验好 100 倍。

### 7.2 空状态（NoTeam）
- 标题：还没有团队
- 描述：招聘你的第一个团队，统一项目、知识库和自动化流程
- 主 CTA：招聘团队 / 次 CTA：进入社区
- 提示：支持从社区团队招聘 · 一键克隆完整团队 · 后续可随时调整配置

### 7.3 Toast 文案
- 请先登录：登录后即可把该团队克隆到你的团队列表
- 克隆成功：已为你生成新团队，正在进入工作流页面
- 克隆失败：稍后再试，或前往社区团队页手动克隆
- 招聘失败，请稍后再试

---

## 八、可借鉴的关键设计原则

### 8.1 产品哲学
1. **"先克隆再改"** —— 不让用户从空白画布开始
2. **"先跑通再微调"** —— MVP 优先
3. **3 步内上手** —— 严格的操作步数控制
4. **社区驱动** —— 排行榜、克隆数、热门标签

### 8.2 信息架构
1. **9 项侧边栏**，我的团队放第二位（首页用于发现）
2. **27 个 i18n section**，每页独立维护
3. **教程就是 4 步**：单员工 → 资产 → 团队 → 执行

### 8.3 数据模型
1. **`project`（模板）与 `executer`（用户克隆实例）分离** —— 模板只读，实例可改
2. **workflow 是纯 JSON DAG**：`startAgent` + `agents[]` + `connectedAgents[]`，可序列化、可版本化、可迁移
3. **两个层级的 workflow**：`workflow`（运行版）和 `canvasAgent`（画布配置版），后者含完整工具列表
4. **`cloneCount` 作为社交证明** —— 关键传播指标
5. **`homeSort` + `teamSort` 双重排序** —— 同一团队在不同页面用不同权重
6. **tags 用 `{tag, type}` 结构** —— 支持 text 和 service（服务调用）两种标签类型

### 8.4 交互细节
1. **Copilot 始终在右侧** —— 用户可以随时让 HR 帮忙
2. **MCP 服务器作为私有工具** —— 支持用户自带能力
3. **Entity First 资产** —— 比按文件类型分组更符合业务直觉
4. **按时区自动切换主题** —— 用户无需手动操作
5. **萌系错误页** —— 化解系统宕机尴尬

### 8.5 Hermes 团队管理系统可以照搬的部分

| Omnify 元素 | 建议在 Hermes 中实现 |
|------------|-------------------|
| project + executer 二级模型 | `team_template` + `team_instance` |
| workflow DAG JSON | 存为 SOUL.md 引用图 |
| cloneCount | 改"使用次数"或"克隆次数" |
| homeSort/teamSort | 改"置顶权重" |
| Copilot | 现有的 `agent-team` skill 已是雏形 |
| NoTeam 空状态 | 新用户首次进入时的引导 |
| 教程 4 段 | 4 段 onboarding 视频/文档 |
| 任务状态机 8 态 | 直接复用 |
| MCP 服务器 | 支持任意 Skill/MCP 作为 Worker 工具 |
| 错误页插画 | 用 ASCCI art 替代 |

---

## 九、技术栈推测

| 层 | 选型 | 证据 |
|----|------|------|
| 前端框架 | Next.js 15 (App Router) | `/_next/static/chunks/*` 路径 |
| 渲染 | React Server Components + 流式 | `self.__next_f.push([1,"..."])` RSC 协议 |
| 国际化 | next-intl 或自研 | messages 树结构 |
| 状态管理 | SWR / TanStack Query (推测) | 数据获取模式像 RSC + client cache |
| 画布 | React Flow / 自研 DAG | workflow.connectedAgents 是经典 DAG |
| 实时 | WebSocket（推测） | Talents.history 有 connectionDisconnected 错误 |
| 后端 | Node.js（推测 Rowboat fork） | ProjectSettings 提到 "Rowboat API" |
| 对象存储 | 阿里云 OSS | adminfiles2026.oss-cn-beijing.aliyuncs.com |
| 文件服务 | 自建 filemodel 服务 | terra.omnifyai.cn/filemodel/file |
| Agent 引擎 | 自研多 Agent 框架 | workflow 描述完全契合 LangGraph / Autogen |

---

## 十、对 Hermes 团队管理系统的具体建议

### 10.1 立即可借鉴的 5 件事
1. **空状态页**：照搬"还没有团队" + 双 CTA + 提示语模式
2. **3 步上手**：把首页 CTA 收敛到 3 步内
3. **任务状态机**：直接复用 8 态（init/planning/waiting_confirm/running/paused/destroyed/completed/unknown）
4. **教程排序**：单员工 → 资产 → 团队 → 执行
5. **萌系错误页**：用 ASCII art 躺平机器人

### 10.2 中期可借鉴的 5 件事
1. **`team_template` + `team_instance` 二级模型**
   ```python
   # team_template（不可变）
   class TeamTemplate:
       name: str
       workflow: dict  # {startAgent, agents[], connectedAgents[]}
       cover: str
       tags: list

   # team_instance（用户克隆后）
   class TeamInstance:
       template_id: str
       owner_id: str
       workflow: dict  # 可独立修改
       home_sort: int
       clone_count: int
   ```
2. **workflow JSON DAG 持久化**：存为独立文件 `workflow.json`，便于版本控制和迁移
3. **Copilot 作为右侧常驻面板**：用户随时让 HR 帮忙
4. **支持 MCP 服务器注册**：Worker 能力 = 内置 tools + 用户 MCP
5. **Entity First 资产**：按业务对象管理而非按文件类型

### 10.3 长期可借鉴的 3 件事
1. **首页"先发现再转化"漏斗**：Hero → 推荐团队 → 推荐 Worker → 教程 → 统计 → CTA
2. **社会证明机制**：每个团队展示克隆数 + 排行榜
3. **萌系错误页**：专门画一组机器人 IP 用作状态插画

### 10.4 Hermes 当前已有但需要打磨的部分
根据 memory 和现状：
- ✅ 已有 5 角色流程（ba→dataclean→model→visual→report）
- ✅ 已有 agent-team skill
- ✅ 已有 SOUL.md profile 机制
- ❌ 没有统一的"我的团队"工作台
- ❌ 没有任务状态机 UI
- ❌ 没有团队克隆/模板机制
- ❌ 没有空状态引导
- ❌ 没有教程体系

---

## 十一、附：关键证据文件

调研过程中提取的数据已保存：
- `D:\Users\Administrator\projects_home.html`（完整页面源码，312KB）
- `D:\Users\Administrator\data_clean.json`（解析后的核心数据，26KB）
- `D:\Users\Administrator\rsc_decoded_0.txt`（RSC 解码后全文，31KB）

可以直接用这些数据验证报告中的所有论断。

---

**报告完。下一步建议**：用户可基于本文档第 10 节，立即开始为 Hermes 实现"空状态 + 任务状态机 + 教程排序"三项最易落地的工作。
