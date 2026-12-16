<div align="center">

# ⚡ agent-usage

**纯 Python 标准库、零第三方依赖、本地优先的 AI Coding Agent 用量看板、CLI 与 MCP Server——统一追踪 Token 消耗、缓存命中率、5 小时窗口配额节奏、订阅回本率（ROI）与长上下文膨胀诊断。**

[![Huizhi AI](https://img.shields.io/badge/by-Huizhi%20AI-18181b?style=flat-square)](https://github.com/huizhi-ai)
[![CI](https://github.com/huizhi-ai/agent-usage/actions/workflows/ci.yml/badge.svg)](https://github.com/huizhi-ai/agent-usage/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-%3E%3D3.9-3b82f6?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20stdlib%20only-10b981?style=flat-square)](pyproject.toml)
[![MCP Ready](https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8b5cf6?style=flat-square)](src/agent_usage/mcp.py)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-52525b?style=flat-square)](LICENSE)

[English](README.md) · **简体中文**

[AI-Native 上手](#ai-native-快速开始) · [界面截图](#界面截图) · [支持的数据源](#支持的数据源) · [MCP 服务](#mcp-server) · [命令行大全](#cli-命令行用法) · [配置文件](#配置文件)

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/hero-overview-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/hero-overview-light.png" />
  <img alt="agent-usage Bento 总览与 53 周活跃热力图" src="docs/screenshots/hero-overview-light.png" width="100%" />
</picture>

*自动识别本机已使用的 Agent 并生成 Bento 卡片、5 小时滚动 P90 燃烧上限、月预算与订阅回本率（ROI）以及 53 周热力图——本地 `http://127.0.0.1:8765` 秒开，SQLite 查询延迟约 ~20ms。*

</div>


---

## 核心特性

- **纯 Python 标准库（`>= 3.9`）**：零第三方 pip 依赖、无需 Node 构建、无需 Docker、无需云端数据库。
- **自动识别本机已用端**：自动扫描 **11 类主流本地 Agent 日志与代理数据库**，仅展示本机真实存在记录的端；超过 4 个端时顶栏自动收敛为下拉菜单，绝不换行撑爆。
- **零日志秒体验（`--demo`）与安全加固**：无本地日志时直接跑 `agent-usage --demo` 体验完整界面与 AI 审计；本地 HTTP 服务默认校检 `Host` / `Origin` 阻断 DNS 重绑定与 CSRF（返回 `403`）。
- **原生 AI-Native 设计**：内置零依赖 **stdio MCP Server**（`agent-usage --mcp`）、一键输出配置（`--mcp-config`）、标准 [`SKILL.md`](SKILL.md) 与 [`llms.txt`](llms.txt)，让你的 AI 编程助手自己安装、诊断并回答用量问题。
- **SQLite 增量索引（`index.sqlite`）**：增量解析本地文件与数据库并写入轻量 SQLite 索引，告别每次打开重复扫全量历史日志；支持 `/api/stream` SSE 实时刷新。
- **100% 本地与隐私安全**：数据默认只在本地 `127.0.0.1` 读取分析，提示词、代码和对话内容绝不出本机（仅在手动执行 `--update-pricing` 时请求 LiteLLM 公开模型单价表）。
- **面向决策的深度成本洞察**：
  - **5 小时滚动窗口与个人 P90 燃烧监控**：自动按历史 5 小时窗口校准你的 P90 峰值线，实时展示剩余重置倒计时与 15 分钟消费速率
  - **订阅套餐回本率（ROI）**：填写月费（如 Claude `$100`、Codex `$20`）即可算出对应等效 API 价值与回本倍数（如 `3.8x`）
  - **长上下文膨胀诊断**：自动标出高轮次且平均单轮上下文过大的会话（`>= 80K` 中等 / `>= 120K` 严重），提醒及时 `/compact` 或新开会话止损
  - **Git Worktree 自动合并**：把 Antigravity / Cursor / Git 多分支 worktree 目录自动归并到同一个逻辑项目下排行
  - **一键分享 SVG 战报卡片**：支持浅/深主题、中/英双语的 840×400 `/api/share.svg` 卡片

---

## AI-Native 快速开始

### 方式一：直接丢给你的 AI 编程助手（零手动配置）
不用自己折腾命令，直接把下面这句话发给 **Claude Code**、**Codex**、**Cursor**、**Antigravity**、**OpenClaw** 或 **Hermes**：

```text
安装 https://github.com/huizhi-ai/agent-usage（按仓库里的 SKILL.md），接好 MCP 服务（agent-usage --mcp），然后告诉我这个月花了多少 token、哪几个会话最烧钱。
```

或直接通过 Agent Skills 安装技能：
```bash
npx skills add huizhi-ai/agent-usage
```

### 方式二：一键安装并启动（Mac / Linux / Windows，仅需 Python `>= 3.9`）
无需 `uv`、`pipx`、`pip` 或 PyPI 网络：

**macOS / Linux：**
```bash
curl -fsSL https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```

**Windows (PowerShell)：**
```powershell
irm https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.ps1 | iex; agent-usage
```
POSIX 默认装入 `~/.local/bin/agent-usage`，Windows 默认装入 `%LOCALAPPDATA%\agent-usage\bin\agent-usage.cmd`；卸载只需附加 `--uninstall`（Windows 加 `-Uninstall`）。

### 方式三：免日志 Demo / `uvx` / 源码离线运行
```bash
# 直接使用内置脱敏演示数据打开完整看板与 AI 诊断（不依赖本机日志）
agent-usage --demo

# 使用 uvx 免安装体验
uvx --from git+https://github.com/huizhi-ai/agent-usage.git agent-usage --demo

# 使用 pipx 持久安装
pipx install git+https://github.com/huizhi-ai/agent-usage.git
agent-usage

# 克隆仓库本地安装或直接运行（适合内网/离线环境）
git clone --depth 1 https://github.com/huizhi-ai/agent-usage.git
cd agent-usage
PYTHONPATH=src python3 -m agent_usage
# 或本地安装到 ~/.local/bin/agent-usage：
sh install.sh --local && ~/.local/bin/agent-usage
```

---

## 界面截图

### 暗色模式：30 天多模型趋势、24 小时活跃分布与模型费用拆解
<p align="center">
  <img alt="暗色模式多模型日趋势、24 小时分布与模型拆解" src="docs/screenshots/analytics-dark.png" width="100%" />
</p>

### 浅色模式：Worktree 归并排行、长上下文膨胀标记与实时调用明细表
<p align="center">
  <img alt="工作区合并排行、长上下文膨胀标记与调用明细表" src="docs/screenshots/diagnostics-light.png" width="100%" />
</p>

### 一键导出双色矢量 SVG 战报卡片（`/api/share.svg`）
可在 Web 看板点击分享导出，也可由 AI Agent 调用 `render_usage_card_svg` 工具直接生成（支持深浅色与中英文）：

<table>
  <tr>
    <td width="50%" align="center">
      <img alt="浅色主题 SVG 分享卡片" src="docs/screenshots/share-card-light.svg" width="100%" />
      <br /><sub><b>浅色主题 SVG 卡片</b></sub>
    </td>
    <td width="50%" align="center">
      <img alt="深色主题 SVG 分享卡片" src="docs/screenshots/share-card-dark.svg" width="100%" />
      <br /><sub><b>深色主题 SVG 卡片</b></sub>
    </td>
  </tr>
</table>

<details>
<summary><b>对比查看浅色 / 暗色总览 Bento 首页</b></summary>
<br />
<table>
  <tr>
    <td width="50%" align="center">
      <img alt="浅色总览视图" src="docs/screenshots/hero-overview-light.png" width="100%" />
      <br /><sub><b>浅色总览（Light Overview）</b></sub>
    </td>
    <td width="50%" align="center">
      <img alt="暗色总览视图" src="docs/screenshots/hero-overview-dark.png" width="100%" />
      <br /><sub><b>暗色总览（Dark Overview）</b></sub>
    </td>
  </tr>
</table>
</details>

---

## 对比同类方案

| 对比维度 | **`agent-usage`** | 单端 CLI 计数工具 | Docker / 云端可观测方案 |
|---|---|---|---|
| **运行依赖** | 纯 Python `>= 3.9` 标准库（`0` 第三方依赖） | 需 Node / Rust / 多包依赖 | 需 Docker、外部数据库、OTel 或云账号 |
| **多端覆盖** | **11 类本地 Agent 与代理** 自动识别并去重 | 通常仅覆盖 1–2 个工具 | 需自行挂载代理或接入埋点 |
| **本地隐私安全** | 数据纯本地读取，`127.0.0.1` 校验 `Host`/`Origin` | 多数本地 | 常需流量中转或云端托管 |
| **成本诊断深度** | 5h P90 节奏、订阅回本率、上下文膨胀、模型路由省钱模拟 | 仅原始 Token / 费用汇总 | 偏向监控图表，缺少省钱诊断 |
| **AI-Native 能力** | 原生 stdio + HTTP MCP、`SKILL.md`、`--setup mcp` | 纯 CLI 命令 | 手动对接 API |
| **零门槛试用** | 内置脱敏 `agent-usage --demo` 一键体验 | 依赖本机已有真实日志 | 需造流或演示环境 |

---

## 支持的数据源

| Agent / 来源 | 本机数据位置 | Token 计量方式 |
|---|---|---|
| **Claude Code** | `~/.claude/projects/**/*.jsonl` | 原生实测（Measured） |
| **Codex CLI** | `~/.codex/sessions/**/*.jsonl` 与 `state_5.sqlite` | 原生实测（Measured） |
| **Cursor / Grok Build** | `~/.cursor/projects/`、`~/.grok/`、`state.vscdb`（macOS/Linux/Win） | 实测 + 字符估算兜底 |
| **Antigravity** | `~/.gemini/antigravity/brain/`、`conversation_summaries.db` | 实测 + 字符估算兜底 |
| **Gemini CLI** | `~/.gemini/tmp/*/chats/*.json[l]`（支持 `$GEMINI_CLI_HOME`） | 原生实测（Measured） |
| **Devin CLI / 桌面端** | `~/.local/share/devin/cli/sessions.db`（按消息 ID 增量去重） | 原生实测（Measured） |
| **OpenClaw** | `~/.openclaw/agents/*/sessions/*.jsonl`（支持 `$SESSIONS_DIR`） | 原生实测（Measured） |
| **Hermes Agent** | `~/.hermes/state.db` 与 `profiles/*/state.db` | 原生实测（Measured） |
| **Cline / Roo Code** | IDE `globalStorage`（`saoudrizwan.claude-dev` / `rooveterinaryinc.roo-cline`，支持 `$CLINE_TASKS_DIR`） | 原生实测（Measured） |
| **Aider** | `.aider.chat.history.md`（扫描 `~`、`~/code`、`~/projects`、`~/src` 等，支持 `$AIDER_CHAT_HISTORY_FILE`） | 对话摘要解析（Reported） |
| **CC-Switch API 代理** | `~/.cc-switch/cc-switch.db`（`data_source = 'proxy'`，自动与原生日志去重） | 原生实测（Measured） |

---

## MCP Server

内置纯标准库 JSON-RPC 2.0 服务，同时支持 **stdio**（`agent-usage --mcp`，兼容换行 JSON 与 `Content-Length`）与 **Streamable HTTP**（Web 看板运行时挂载于 `http://127.0.0.1:8765/mcp`）。支持一键备份并幂等写入本机客户端配置，或手动打印片段：

```bash
agent-usage --setup mcp --dry-run      # 预览即将写入 Claude / Codex / Cursor / Antigravity 的改动
agent-usage --setup mcp --target auto  # 安全备份原配置并一键注册 MCP（支持 --uninstall 卸载）
agent-usage --setup statusline         # 可选：一键挂载 Claude Code 状态栏（另支持 --setup hook）
agent-usage --mcp-config               # 打印可执行命令与 mcpServers JSON
```

| MCP 能力原语 | 功能说明 |
|---|---|
| `get_usage_summary` | 查询指定时间窗（今日/本周/本月/7天/30天/全部）汇总、缓存命中率、5h P90、月末预测与订阅 ROI |
| `diagnose_costs` | 识别长上下文膨胀会话（`high`/`med`）、低缓存命中率高消费模型、预算预警与优化建议 |
| `simulate_model_savings` | 评估将轻量短回复轮次从旗舰模型（如 Opus / GPT-5 / Pro）切至快小模型可省金额 |
| `query_usage_turns` | 按日期、Agent、工作区或会话反查单轮调用 Token 与逐轮估算花费 |
| `manage_usage_config` | 读取/更新月预算、订阅月费、看板展示名称或触发 LiteLLM 单价库更新 |
| `render_usage_card_svg` | 直接生成 840×400 浅/深色、中/英文 SVG 战报卡片 |
| Prompts：`weekly-cost-review` · `bloat-audit` · `plan-roi-audit` | 开箱即用的周期复盘、膨胀体检与 ROI 评估斜杠模板 |
| Resources：`usage://summary/month` · `usage://diagnostics` · `usage://config` | 只读 MCP Resources（本月汇总 / 诊断报告 / 本机配置） |



---

## CLI 命令行用法

```bash
agent-usage                    # 启动 Web 看板（http://127.0.0.1:8765，含「AI 诊断」抽屉与 HTTP /mcp）
agent-usage --demo             # 使用内置脱敏示例数据运行看板、--summary 或 --savings（无需本机日志）
agent-usage --mcp              # 启动零依赖 stdio MCP Server
agent-usage --setup mcp        # 一键接入 Claude Code / Codex / Cursor / Antigravity（支持 --dry-run / --uninstall）
agent-usage --mcp-config       # 输出各端 MCP 接入配置（支持 --json）
agent-usage --summary          # 终端打印本月摘要（支持 --json 或 --format md 输出审计简报）
agent-usage --savings          # 评估轻量轮次模型路由省钱空间（支持 --json / --format md）
agent-usage --ask "..."        # 自然语言问答（自动识别 OpenAI / Anthropic / 本地 Ollama，无 Key 时自动离线分析）
agent-usage --check --p90-pct 90 --budget-pct 90  # 超限返回退出码 2，适合 Cron 或 Stop Hook
agent-usage --statusline       # 单行紧凑摘要（如 ⚡ 220.82M · ~$412.94）
agent-usage --update-pricing   # 从 LiteLLM 公开价格库刷新本地单价缓存
agent-usage --diag --rebuild   # 重建 SQLite 索引缓存并检查数据源（支持 --json）
agent-usage --daemon           # 后台守护进程运行（POSIX），配合 --status / --stop 管理
```

---

## 配置文件

配置文件默认路径：`~/.config/agent-usage/config.json`

```json
{
  "monthly_budget_usd": 500.0,
  "merge_worktrees": true,
  "display_name": "",
  "subscriptions": {
    "claude": 100.0,
    "cursor": 20.0
  },
  "model_rates": {
    "my-custom-model": [1.5, 0.15, 7.5]
  }
}
```
- `subscriptions`：填入各端订阅月费（美元），前端与 MCP 会自动计算套餐回本率（ROI）。
- `model_rates`：自定义单价按 `[未缓存输入, 缓存读取, 输出]`（美元 / 1M tokens）配置，优先级高于 LiteLLM 缓存与内置 [`pricing.json`](src/agent_usage/pricing.json)。

---

## 扩展新的 Agent 适配器

只需在 `src/agent_usage/adapters/` 下新增实现 `FileAdapter`（`discover`、`parse`，可选 `load_context`）的模块，在 `adapters/__init__.py` 与 `AGENT_ORDER` 注册，并在 `tests/` 添加脱敏单测夹具即可。更多规范与安全/版本信息请见 [CONTRIBUTING.md](CONTRIBUTING.md)、[SECURITY.md](SECURITY.md) 与 [CHANGELOG.md](CHANGELOG.md)。

## 运行测试

```bash
python3 -m unittest discover -s tests -v
```

## 开源协议

[Apache-2.0](LICENSE)
