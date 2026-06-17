# Omnify AI 调研摘要

> 详细分析见 [`omnify-analysis.md`](./omnify-analysis.md)（639 行 / 26 KB） · 原始数据见 [`omnify-analysis-data.json`](./omnify-analysis-data.json)

---

## 🎯 一句话定位

**"立刻解锁 AI 劳动力"** —— 一站式多智能体团队协作 SaaS，定位不是"Agent 编排工具"，而是 **"AI 员工公司"**：把"团队/员工/HR/工具/资产/任务"全部映射到现实公司的组织管理语义。

## 🧭 9 项侧边栏

首页 → 我的团队 → 历史记录 → 工具库 → 高级配置 → 人才市场 → 数字资产 → 邀请好友 → 教学文档

## 📐 核心数据模型（最值得借鉴）

```typescript
// 二级模型：template（只读）+ instance（用户克隆后，可改）
interface Executer {  // 用户从模板克隆后产生的实例
  _id: string
  executerId: string        // 拥有者
  homeSort: number          // 首页排序权重
  projectId: string         // → 关联到 TeamTemplate
  title: string
  cover: { type: "images"; items: string[] }
  tags: { tag: string; type: "text" | "service" }[]
  createdAt / lastUpdatedAt
}

interface TeamTemplate {   // 推荐团队/团队库
  name, description, cloneCount    // ★ 社交证明
  homeSort, teamSort               // ★ 双重排序
  workflow: {
    startAgent: "团队队长"          // ★ 主控
    tools: [{ name: string }]
    agents: [{                     // ★ DAG 节点
      name, avatarUrl,
      connectedAgents: string[],   // ★ 上级节点，形成 DAG
      tools: []
    }]
    canvasAgent: { ... }           // 画布完整版（含 27+ 工具）
  }
}

interface Worker {  // 单 AI 员工
  name, description, avatarUrl     // description = 完整 system prompt
}
```

## 🔁 任务状态机（8 态，可直接复用）

```
init → planning → waiting_confirm → running → (paused) → completed
                                              ↓
                                          destroyed
                                unknown（异常兜底）
```

## 🚦 UX 北极星

**3 步上手**：选团队 → 一键克隆 → 围绕业务改。
**产品哲学**："先克隆再改"、"先跑通再微调"。
**教程排序**：单员工 → 资产 → 团队 → 执行。

## ✅ Hermes 立即可借鉴（5 件）

| # | 借鉴点 | 说明 |
|---|--------|------|
| 1 | 空状态页 | "还没有团队" + 双 CTA + 引导提示 |
| 2 | 任务状态机 | 8 态直接复用 |
| 3 | 教程排序 | 4 步 onboarding：单员工 → 资产 → 团队 → 执行 |
| 4 | 萌系错误页 | 躺平机器人化解宕机尴尬 |
| 5 | Copilot 常驻 | 右侧面板随时让 HR 帮忙搭团队 |

## 🛠 中期可借鉴（5 件）

| # | 借鉴点 | 落地点 |
|---|--------|--------|
| 1 | `team_template` + `team_instance` 二级模型 | 数据库 schema |
| 2 | workflow JSON DAG 持久化 | SOUL.md 引用图 |
| 3 | MCP 服务器注册 | Skill/工具动态加载 |
| 4 | Entity First 数字资产 | 按业务对象管理而非文件类型 |
| 5 | 智能 HR 自然语言搭团队 | agent-team skill 升级 |

## 🎨 视觉风格

- **配色**：浅灰白底 + 紫色渐变主色 + 青/橙黄强调色
- **卡片**：白底 + 12px 圆角 + 微投影，3 种规格（小/中/大）
- **主题**：3 种主题（system/dark/light），按用户时区自动切换（国内时区白天浅色、夜间深色）
- **错误页**：萌系机器人插画（举牌+躺平）

## 📊 关键数字（来自实际抓取）

- 公开推荐团队：**4 个**（漫画生成、故事片、首尾帧长镜头、研究）
- 单 AI Worker：**10 个**（海报设计、广告视频导演、Tony 老师等）
- 用户执行记录样本：**15 条**（社区公开数据）
- 宣传数字：1350 万+ Worker、36 万+ 团队、3 万+ 工具能力

## 🔗 完整资源

| 文件 | 大小 | 用途 |
|------|------|------|
| `omnify-analysis.md` | 26 KB | 完整分析（11 章节） |
| `omnify-analysis-summary.md` | 3 KB | 本摘要 |
| `omnify-analysis-data.json` | 49 KB | 抓取的原始 JSON（workflow 完整定义） |

---

**调研时间**：2026-06-17 · **公司主体**：北京奥米飞科技有限公司
