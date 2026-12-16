<div align="center">

# ⚡ Auto Agent Monitor

**Zero-dependency, local-first web dashboard, CLI, and MCP server to monitor token usage, cache efficiency, 5-hour quota pace, subscription ROI, and context bloat across AI coding agents.**

[![Huizhi AI](https://img.shields.io/badge/by-Huizhi%20AI-18181b?style=flat-square)](https://github.com/huizhi-ai)
[![CI](https://github.com/huizhi-ai/agent-usage/actions/workflows/ci.yml/badge.svg)](https://github.com/huizhi-ai/agent-usage/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-%3E%3D3.9-3b82f6?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20stdlib%20only-10b981?style=flat-square)](pyproject.toml)
[![MCP Ready](https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8b5cf6?style=flat-square)](src/agent_usage/mcp.py)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-52525b?style=flat-square)](LICENSE)

**English** · [简体中文 (README.zh-CN.md)](README.zh-CN.md) · [页内中文速览](#中文说明)

<br />

[AI-Native Quick Start](#ai-native-quick-start) · [Screenshots](#screenshots) · [Supported Sources](#supported-data-sources) · [MCP Server](#mcp-server) · [CLI Usage](#cli-usage)

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/hero-overview-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/hero-overview-light.png" />
  <img alt="agent-usage Bento Overview & 53-Week Heatmap" src="docs/screenshots/hero-overview-light.png" width="100%" />
</picture>

*Auto-detected Bento agent cards, 5-hour rolling P90 burst ceiling, monthly budget & subscription ROI, and a 53-week activity heatmap — served locally at `http://127.0.0.1:8765` with ~20ms SQLite query latency.*

</div>

---

## Why `agent-usage`?

- **Pure Python Stdlib (`>= 3.9`)**: Zero pip runtime dependencies, no Node build step, no Docker, no cloud database.
- **Auto-Detects Only What You Use**: Scans local logs across **11 coding agent sources** and displays only sources actually present on your machine (automatically collapsing `> 4` sources into a top-bar dropdown).
- **Zero-Log `--demo` Mode & Hardened Localhost**: Preview everything immediately with `agent-usage --demo`, while local HTTP endpoints reject DNS-rebinding (`Host`) and cross-origin (`Origin`) attacks with `403`.
- **AI-Native by Design**: Ships with a zero-dependency **stdio MCP server** (`agent-usage --mcp`), ready-to-paste `--mcp-config`, [`SKILL.md`](SKILL.md), and [`llms.txt`](llms.txt) so your AI coding agent can install and analyze your spend directly.
- **SQLite Incremental Index (`index.sqlite`)**: Avoids re-parsing multi-gigabyte JSONL histories on every launch; streams live updates via SSE (`/api/stream`).
- **Actionable Cost Intelligence**:
  - **5-Hour Rolling Window & Self-Calibrated P90**: Real-time burst ceiling, reset countdown, and 15-minute burn pace
  - **Subscription Plan ROI**: Compare equivalent API value against monthly plan fees (e.g. `Claude Code $376/$100 · 3.8x`)
  - **Context Bloat Diagnostic**: Highlights long sessions with high average per-turn input (`>= 80k` / `120k`) where compacting or starting fresh stops repeat spend
  - **Git Worktree Collapsing**: Merges ephemeral Antigravity / Cursor / Git worktree branches into a single logical project
  - **Shareable SVG Cards**: One-click 840×400 `/api/share.svg` cards in Light/Dark and English/中文

---

## AI-Native Quick Start

### Option 1 — Let your AI Agent handle everything
Paste this prompt into **Claude Code**, **Codex**, **Cursor**, **Antigravity**, **OpenClaw**, or **Hermes**:

```text
Install agent-usage from https://github.com/huizhi-ai/agent-usage (read SKILL.md), connect its MCP server (`agent-usage --mcp`), and tell me my token usage and most expensive sessions this month.
```

Or install the skill directly into supported coding agents:
```bash
npx skills add huizhi-ai/agent-usage
```

### Option 2 — One-line install (Mac / Linux / Windows — only Python `>= 3.9` required)
No `uv`, `pipx`, `pip`, or PyPI access required:

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.ps1 | iex; agent-usage
```
Installs into `~/.local/bin/agent-usage` (POSIX) or `%LOCALAPPDATA%\agent-usage\bin\agent-usage.cmd` (Windows). Re-run to update; pass `--uninstall` (`-Uninstall` on Windows) to remove cleanly.

### Option 3 — Instant Demo / `uvx` / From source
```bash
# Try full dashboard & analytics immediately with built-in synthetic demo data (no local logs needed)
agent-usage --demo

# Ephemeral run via uvx from GitHub
uvx --from git+https://github.com/huizhi-ai/agent-usage.git agent-usage --demo

# Persistent install via pipx
pipx install git+https://github.com/huizhi-ai/agent-usage.git
agent-usage

# Offline / from cloned checkout
git clone --depth 1 https://github.com/huizhi-ai/agent-usage.git
cd agent-usage
PYTHONPATH=src python3 -m agent_usage --demo
```

---

## Screenshots

### Multi-Model Daily Trend, 24-Hour Activity & Cost Breakdown (Dark Mode)
<p align="center">
  <img alt="Dark Mode Multi-Model Daily Trend, 24-Hour Activity & Model Breakdown" src="docs/screenshots/analytics-dark.png" width="100%" />
</p>

### Worktree Merging, Context Bloat Diagnostics & Live Event Table
<p align="center">
  <img alt="Workspace Ranking with Merge Worktrees, Top Sessions Context Bloat Badge, and Call Events Table" src="docs/screenshots/diagnostics-light.png" width="100%" />
</p>

### Shareable SVG Summary Cards (`/api/share.svg`)
Export directly from the dashboard or via the `render_usage_card_svg` MCP tool in Light/Dark and English/中文:

<table>
  <tr>
    <td width="50%" align="center">
      <img alt="Share Card Light" src="docs/screenshots/share-card-light.svg" width="100%" />
      <br /><sub><b>Light Theme SVG Card</b></sub>
    </td>
    <td width="50%" align="center">
      <img alt="Share Card Dark" src="docs/screenshots/share-card-dark.svg" width="100%" />
      <br /><sub><b>Dark Theme SVG Card</b></sub>
    </td>
  </tr>
</table>

<details>
<summary><b>Preview Light vs. Dark Bento Overview side by side</b></summary>
<br />
<table>
  <tr>
    <td width="50%" align="center">
      <img alt="Overview Light Mode" src="docs/screenshots/hero-overview-light.png" width="100%" />
      <br /><sub><b>Light Overview</b></sub>
    </td>
    <td width="50%" align="center">
      <img alt="Overview Dark Mode" src="docs/screenshots/hero-overview-dark.png" width="100%" />
      <br /><sub><b>Dark Overview</b></sub>
    </td>
  </tr>
</table>
</details>

---

## How It Compares

| Capability | **`agent-usage`** | Single-Agent CLI Counters | Docker / Cloud Observability Stacks |
|---|---|---|---|
| **Runtime & Dependencies** | Pure Python `>= 3.9` stdlib (`0` deps) | Node / Rust / Python packages | Docker, DB, OTel collector, cloud account |
| **Multi-Agent Coverage** | **11 local sources** auto-detected & deduped | 1–2 agents at a time | Only instrumented/proxied gateways |
| **100% Local Privacy** | Prompts & files stay on `127.0.0.1` (Host/Origin guarded) | Mostly local | Often requires proxy or cloud upload |
| **Diagnostics & Economics** | 5h P90 pace, Plan ROI, Context Bloat, Model Savings | Raw token/cost totals only | Dashboard charts, little ROI/bloat logic |
| **AI-Native Interface** | Built-in stdio + HTTP MCP, `SKILL.md`, `--setup mcp` | CLI flags only | REST API / manual wiring |
| **Zero-Log Evaluation** | Built-in synthetic `agent-usage --demo` | Needs live logs | Needs traffic replay |

---

## Supported Data Sources

| Agent / Source | Local Store | Token Source |
|---|---|---|
| **Claude Code** | `~/.claude/projects/**/*.jsonl` | Measured |
| **Codex CLI** | `~/.codex/sessions/**/*.jsonl` & `state_5.sqlite` | Measured |
| **Cursor / Grok Build** | `~/.cursor/projects/`, `~/.grok/`, `state.vscdb` (macOS/Linux/Win) | Measured + Est. fallback |
| **Antigravity** | `~/.gemini/antigravity/brain/`, `conversation_summaries.db` | Measured + Est. fallback |
| **Gemini CLI** | `~/.gemini/tmp/*/chats/*.json[l]` (`$GEMINI_CLI_HOME`) | Measured |
| **Devin CLI / Desktop** | `~/.local/share/devin/cli/sessions.db` (deduped by message ID) | Measured |
| **OpenClaw** | `~/.openclaw/agents/*/sessions/*.jsonl` (`$SESSIONS_DIR`) | Measured |
| **Hermes Agent** | `~/.hermes/state.db` & `profiles/*/state.db` | Measured |
| **Cline / Roo Code** | IDE `globalStorage` (`saoudrizwan.claude-dev` / `rooveterinaryinc.roo-cline`, `$CLINE_TASKS_DIR`) | Measured |
| **Aider** | `.aider.chat.history.md` (`~`, `~/code`, `~/projects`, `~/src`, `$AIDER_CHAT_HISTORY_FILE`) | Reported summary |
| **CC-Switch API Proxy** | `~/.cc-switch/cc-switch.db` (`data_source = 'proxy'`, deduped against native logs) | Measured |

---

## MCP Server

Built-in zero-dependency JSON-RPC 2.0 server supporting **stdio** (`agent-usage --mcp`, newline & `Content-Length` framing) and **Streamable HTTP** (`http://127.0.0.1:8765/mcp` while the Web Dashboard runs). Auto-wire local coding agents safely with `.bak` backups, or print manual snippets:

```bash
agent-usage --setup mcp --dry-run          # Preview changes across Claude, Codex, Cursor, Antigravity
agent-usage --setup mcp --target auto      # Safely register MCP server into detected clients
agent-usage --setup statusline             # Optional: wire Claude Code statusLine
agent-usage --mcp-config                   # Print copyable CLI commands & mcpServers JSON
```

| MCP Primitive | Purpose |
|---|---|
| `get_usage_summary` | Window totals, cache hit %, 5h rolling P90 pace, monthly projection & subscription ROI |
| `diagnose_costs` | Bloated context sessions (`high`/`med`), low-cache models, budget warnings & hints |
| `simulate_model_savings` | Estimate savings by routing short, low-output flagship turns to faster sibling models |
| `query_usage_turns` | Search individual turns filtered by date, agent, workspace, or session |
| `manage_usage_config` | Read/update budget, subscriptions, display name, or refresh LiteLLM pricing |
| `render_usage_card_svg` | Render 840×400 Light/Dark & EN/中文 SVG summary cards |
| Prompts: `weekly-cost-review` · `bloat-audit` · `plan-roi-audit` | Ready-to-run slash audit prompts for MCP clients |
| Resources: `usage://summary/month` · `usage://diagnostics` · `usage://config` | Read-only structured MCP resources |

---

## CLI Usage

```bash
agent-usage                    # Start Web Dashboard (http://127.0.0.1:8765) + HTTP /mcp + AI Audit modal
agent-usage --demo             # Try dashboard, CLI, or --summary/--savings with built-in synthetic data
agent-usage --mcp              # Run zero-dependency stdio MCP server
agent-usage --setup mcp        # Safely wire MCP into Claude Code / Codex / Cursor / Antigravity (--uninstall supported)
agent-usage --summary          # Terminal summary (supports --json or --format md)
agent-usage --savings          # Simulate lightweight-turn model routing savings (--json / --format md)
agent-usage --ask "..."        # Ask AI/offline advisor about your usage (auto-detects OpenAI / Anthropic / Ollama)
agent-usage --check --p90-pct 90 --budget-pct 90  # Exit 2 on alert for hooks/cron
agent-usage --statusline       # Compact 1-line summary (e.g. ⚡ 220.82M · ~$412.94)
agent-usage --update-pricing   # Refresh local pricing cache from LiteLLM public registry
agent-usage --diag --rebuild   # Rebuild SQLite index and inspect detected sources (--json supported)
agent-usage --daemon           # Run in background (POSIX) · --status / --stop
```

---

## Configuration (`~/.config/agent-usage/config.json`)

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
Custom pricing rates map `[uncached_input, cache_read, output]` per 1M tokens in USD, overriding LiteLLM cache and bundled [`pricing.json`](src/agent_usage/pricing.json).

## Adding a New Agent Adapter

Drop a module under `src/agent_usage/adapters/` implementing `FileAdapter` (`discover`, `parse`, optional `load_context`), register it in `adapters/__init__.py` & `AGENT_ORDER`, and add a synthetic test fixture in `tests/`. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines, [SECURITY.md](SECURITY.md) for security reporting, and [CHANGELOG.md](CHANGELOG.md) for release notes.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 中文说明

> 完整图文版中文主页请看：[**README.zh-CN.md（含截图展示与全量文档）**](README.zh-CN.md)

**`agent-usage`**（[Huizhi AI](https://github.com/huizhi-ai) 开源）是一款纯 Python（`>= 3.9`）标准库构建的本地 AI Coding Agent 用量、账单、缓存效率与成本诊断工具——**零第三方依赖**、**默认 100% 离线运行**、原生内置 **stdio MCP Server** 与 **Agent Skill**。

### 核心能力一览
- **自动识别本机已用端**：自动发现本机真实存在的 Agent 日志与代理库，仅显示已使用的端（超过 4 个端时顶栏自动切换为下拉筛选，不换行撑爆）。
- **11 个本地数据源全覆盖**：Claude Code、Codex CLI、Cursor / Grok Build、Antigravity、Gemini CLI、Devin CLI/桌面端、OpenClaw、Hermes Agent、Cline / Roo Code、Aider、CC-Switch 代理（`proxy` 记录自动与原生日志去重）。
- **免日志秒体验与本地安全加固**：支持 `agent-usage --demo` 一键预览全量功能，本地服务默认校验 `Host` / `Origin`（防止 DNS 重绑定与跨站请求）。
- **深度成本与效率分析**：
  - **5 小时滚动窗口 & 个人 P90 预警**：实时监控突发用量水位与重置倒计时
  - **订阅套餐 ROI**：结合订阅月费自动核算等效 API 价值与回本倍数
  - **长上下文膨胀诊断**：标出高轮次且平均单轮上下文过大的会话，辅助及时压缩或重开
  - **Git Worktree 自动归并 & 一键导出 SVG 卡片**（`/api/share.svg`，支持深浅色与中英双语）

### AI-Native 用法（推荐：让 Agent 自己装并查询）
直接把下面这句话发给 **Claude Code / Codex / Cursor / Antigravity / OpenClaw / Hermes**：
```text
安装 https://github.com/huizhi-ai/agent-usage（按仓库里的 SKILL.md），接好 MCP 服务（agent-usage --mcp），然后告诉我这个月花了多少 token、哪几个会话最烧钱。
```
或直接安装技能：`npx skills add huizhi-ai/agent-usage`

### 命令行安装与体验（无需 `uv` / `pipx` / PyPI）
```bash
# Mac / Linux 一键安装并打开看板（仅需 Python >= 3.9）
curl -fsSL https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage

# 没有本地日志也能立即体验演示数据：
agent-usage --demo
```
Windows (PowerShell)：
```powershell
irm https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.ps1 | iex; agent-usage
```
卸载：`curl -fsSL https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.sh | sh -s -- --uninstall`（Windows 加 `-Uninstall`）。

### 常用 CLI 与 MCP 能力

| 命令 / MCP 工具 | 用途说明 |
|---|---|
| `agent-usage` / `--daemon` / `--stop` | 启动本地 Web 看板（`127.0.0.1:8765`）及后台守护进程管理 |
| `agent-usage --mcp` / `--setup mcp` | 启动 stdio MCP Server（另在看板 `/mcp` 提供 Streamable HTTP 端点，支持 6 个工具 + 3 个 Prompts + 3 个资源），或一键备份并接入各端配置 |
| `agent-usage --mcp-config` | 打印适用于 Claude Code、Codex、Cursor、Antigravity 等客户端的 MCP 接入配置 |
| `agent-usage --savings` / `--check` | 评估轻量轮次切模型可省金额，或对月预算 / 5h P90 进行自动化阈值检查（超限返回退出码 `2`） |
| `agent-usage --ask "..."` | 用自然语言提问本地账单（自动识别 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / 本地 Ollama，无 Key 时自动离线诊断） |
| `agent-usage --summary` / `--format md` / `--json` | 终端打印本月摘要、Markdown 审计简报或结构化 JSON |
| `agent-usage --diag --rebuild` / `--update-pricing` | 重建 `~/.cache/agent-usage/index.sqlite` 索引缓存，或按需同步 LiteLLM 最新单价 |

> 更多配置文件说明（`~/.config/agent-usage/config.json`）、数据源目录对照表、截图与扩展新 Adapter 指南，请阅读完整中文文档：[**README.zh-CN.md**](README.zh-CN.md)。

## License

[Apache-2.0](LICENSE)

<div align="center">

# Huizhi AI Lab · About Us
汇智 AI 创新部 · 关于我们

**A small team in China building AI applications — focused on putting AI to work in real scenarios, for everyone. Open source, issues welcome.**

**Lightweight, local-first developer tools & AI-native instrumentation built in pure standard libraries.**





我们是来自中国的AI应用小团队——专注让AI在真实场景中发挥作用，普惠每一个人。开源项目，欢迎交个朋友。

基于纯标准库构建的轻量级、本地优先的开发者工具与AI原生仪表盘。
</div>
