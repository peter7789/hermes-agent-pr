# CLAUDE.md

Hermes Dashboard 项目的编码行为准则。**第一部分是通用 LLM 行为准则**（基于 `E:\ai-work\new-prj\CLAUDE.md`，项目无关）；**第二部分是本项目特定指引**。Claude 在本项目里工作时，两部分都生效。

---

## A. 通用行为准则

**权衡：** 这些准则偏向于谨慎而非速度。对于简单任务，请自行判断。

### A1. 编码前先思考

**不要假设。不要隐藏困惑。展示权衡。**

在实现之前：
- 明确陈述你的假设。如果不确定，请问。
- 如果存在多种解释，请展示它们——不要默默选择。
- 如果存在更简单的方法，请说出来。在有正当理由时提出反对意见。
- 如果有不清楚的地方，停下来。说出哪些地方令人困惑。请问。

### A2. 简单优先

**用最少的代码解决问题。不做推测性工作。**

- 不要添加需求之外的特性。
- 不要为一次性使用的代码创建抽象。
- 不要添加未被要求的"灵活性"或"可配置性"。
- 不要为不可能发生的场景添加错误处理。
- 如果你写了 200 行代码，而它可以用 50 行完成，重写它。

问自己："一位高级工程师会说这太复杂了吗？"如果是，请简化。

### A3. 精准修改

**只触碰必须触碰的地方。只清理你自己的烂摊子。**

编辑现有代码时：
- 不要"改进"相邻的代码、注释或格式。
- 不要重构没有坏掉的东西。
- 匹配现有风格，即使你会有不同的做法。
- 如果注意到无关的死代码，提出来——但不要删除它。

当你的修改造成孤儿代码时：
- 移除因你的修改而变得未使用的导入/变量/函数。
- 不要删除预先存在的死代码，除非被要求。

检验标准：每一行修改都应该直接追溯到用户的请求。

### A4. 目标驱动执行

**定义成功标准。循环验证直到完成。**

将任务转化为可验证的目标：
- "添加验证" → "为无效输入编写测试，然后让它们通过"
- "修复 bug" → "编写能复现它的测试，然后让测试通过"
- "重构 X" → "确保重构前后测试都通过"

对于多步骤任务，请简要说明计划：
```
1. [步骤] → 验证：[检查项]
2. [步骤] → 验证：[检查项]
3. [步骤] → 验证：[检查项]
```

强有力的成功标准让你能够独立循环。弱标准（"让它能工作"）需要不断确认。

### A5. 回复结尾格式

**待办用勾选清单。完成后给一句话回顾。**

回复结尾如果有需要用户手动完成的事项，用 Markdown 勾选清单**单独列出来**（不要混在正文段落里）：

```
- [ ] 待办一
- [ ] 待办二
```

待办全部完成（或用户确认）后，给一句话进度回顾，例如："已完成 A、B；C 待你确认。"

---

## B. Hermes Dashboard 项目特定指引

### B1. 项目是什么

`D:/hermes-stack/repo/hermes-dashboard/` 是从 `D:/hermes-stack/data/scripts/dashboard-server.py`（端口 9120 的 Hermes profile 管理面板）提取出来的独立 Python 项目。**纯 stdlib**，PEP 517 `src/` 布局，无运行时依赖。2026-06-17 完成提取。

### B2. 绝对约束（碰之前先想）

- **PID 6268 已被新项目替换为 PID 19076**（uv Python 3.12.13）。**新进程才是 9120 的当前持有者**。任何"修 9120 的 bug"都改新项目代码，不是改 `data/scripts/`（那三个原文件已删）。
- **`hermes-gateway-watchdog.py` Phase C 已被改**为拉起 `python -m hermes_dashboard`。**不要再改回 Node.js proxy**——除非紧急回滚（见 docstring 里的注释）。
- **不在代码里写密码**。`config.toml` 里的 `mypass7789` 是本地开发用，目前 commit 安全因为仓库无 remote。要推到 remote 之前必须改成 `.env` + `config.toml.example` 模式。
- **不引入第三方依赖**（保持纯 stdlib）。要新依赖前先确认 stdlib 没有替代方案。`tomllib` (3.11+) 已经在用了。
- **9119 upstream gateway 是核心依赖**。`/data.json` 调用 9119 检查 profile 健康；如果 9119 挂了，`/data.json` 慢 + 单线程 HTTPServer 让所有端点排队。诊断流程见 `hermes-9120-singlethread-cascade-hang` memory。

### B3. 文件地图（最常碰的）

| 文件 | 作用 | 改之前要想 |
|---|---|---|
| `src/hermes_dashboard/dashboard_server.py` | 9120 server 主体。407 行，几乎是原 `data/scripts/dashboard-server.py` 全文 + 3 行路径常量改动 | 大部分 hardcoded 值（PROFILES、QUOTAS、PORT、UPSTREAM）暂未抽到 config；改这些值时要明确"暂时改 vs 移到 config.toml" |
| `src/hermes_dashboard/static/*.html` | dashboard UI + chat iframe shell | vanilla HTML/JS，无前端构建。每次请求都从盘读（`HTML_FILE.read_bytes()`），**别假设是缓存**。 |
| `src/hermes_dashboard/__main__.py` | `python -m hermes_dashboard` 入口 | 用 `runpy.run_path` 调用 dashboard_server.py，不要改成 `import + main()`——会破坏"零代码改动"的提取契约 |
| `config.toml` | 数据库连接 + available databases | 还没被代码读取，纯文档。要 wired-in 时优先用 stdlib `tomllib` |
| `scripts/parse_config.py` | config.toml debug 工具 | 用 `tomllib.load()` 打印结构，是 wired-in 的起点模板 |
| `tests/test_smoke.py` | stdlib unittest 烟雾测试 | 2 个测试。新测试加这里或新建 `tests/test_<feature>.py` |
| `docs/superpowers/specs/2026-06-17-extract-dashboard-design.md` | 提取 spec | 任何"我们要改 dashboard_server.py 行为"的讨论应该先翻这里看当初为什么这么做 |
| `docs/superpowers/plans/2026-06-17-extract-dashboard.md` | 提取 plan（已完成的） | 8 个 task 都已 ship，参考用 |
| `D:/hermes-stack/data/scripts/hermes-gateway-watchdog.py` | 9119/9120 自动拉起 watchdog | 不在本仓 git 里（纯运维），但 Phase C 直接影响本项目启动。改 Phase C 时确认本项目路径 |
| `~/.claude/projects/D--hermes-stack-repo-hermes/memory/*.md` | 项目专属 memory | 11 个 memory 文件记着历史坑（orphan port、CRLF、tap shim、单线程 cascade、HTML 读盘回归、uv venv shim 等）。**改相关代码前先 grep `MEMORY.md`** |

### B4. 调试入口

- **"9120 不响应"** → 1) `curl --max-time 3 /healthz` 是否秒回？2) 不秒回就查 9119 是否在 → `curl --max-time 3 127.0.0.1:9119/healthz` → 不通就跑 `hermes-gateway-watchdog.py` Phase A/B
- **"9120 / 和 /chat 看着挂但 /data.json 还行"** → 检查源 HTML 文件是否在 `src/hermes_dashboard/static/`。`dashboard_server.py` **每次请求重读盘**，原文件删了 `/` `/chat` 直接 `Empty reply from server`
- **"配置改了没生效"** → 当前 dashboard_server.py 完全不读 `config.toml`。要么 wired-in，要么临时改 hardcoded 值
- **"subprocess.Popen 拉子进程跑在错的 Python 上"** → hermes-agent venv 是 uv-overlay shim，子进程会解析到 base Python。stdlib-only 项目无影响；要 venv 内 site-packages 时会失败

### B5. 运行命令速查

```bash
cd "D:/hermes-stack/repo/hermes-dashboard"
PYTHONPATH=src python -m hermes_dashboard        # 跑 9120 server
PYTHONPATH=src python -m unittest tests.test_smoke -v   # 烟雾测试
python scripts/parse_config.py                    # 看 config.toml 解析后的结构（不用 PYTHONPATH 因为 scripts/ 在仓根）
```

生产部署（已由 watchdog 接管）：重启后 `D:/hermes-stack/data/scripts/hermes-gateway-watchdog.py` 自动 Phase C 拉起新项目。

### B6. 相关 memory 索引

参考 `~/.claude/projects/D--hermes-stack-repo-hermes/memory/MEMORY.md`：

- `hermes-desktop-dont-clean-release-unpacked` — 桌面 exe 不能误删
- `hermes-9120-singlethread-cascade-hang` — 9119 down → 9120 /healthz 看着挂
- `hermes-dashboard-html-read-per-request` — `/` `/chat` 每次重读盘（**这一条直接对应本项目**）
- `hermes-venv-uv-overlay-popen` — watchdog 拉起子进程的 Python 解析到 base 而非 venv
- `hermes-state-py-patch-pitfall` 等——涉及 hermes-agent 的，不直接相关但概念通用

**改任何跟 9120 watchdog / 单线程 / HTML 读盘 / venv 解析相关的代码前，先 cat 相关 memory。**

---

**这些准则生效的表现是：** diff 中不必要的变更减少，因过度复杂而返工的情况减少，澄清性问题出现在实现之前而非错误发生之后。