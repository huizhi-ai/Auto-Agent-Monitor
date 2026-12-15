<div align="center">

# ⚡ convergentai-agent-usage

**Zero-dependency, local-first web dashboard, CLI, and MCP server to monitor token usage, cache efficiency, 5-hour quota pace, subscription ROI, and context bloat across AI coding agents.**

[![Python 3.9+](https://img.shields.io/badge/python-%3E%3D3.9-3b82f6?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20stdlib%20only-10b981?style=flat-square)](pyproject.toml)
[![MCP Ready](https://img.shields.io/badge/MCP-stdio%20JSON--RPC-8b5cf6?style=flat-square)](src/agent_usage/mcp.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-18181b?style=flat-square)](LICENSE)

[AI-Native Quick Start](#ai-native-quick-start) · [Screenshots](#screenshots) · [Supported Sources](#supported-data-sources) · [MCP Server](#mcp-server) · [CLI Usage](#cli-usage) · [中文文档](#中文说明)

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/hero-overview-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/hero-overview-light.png" />
  <img alt="ConvergentAI Agent Usage Bento Overview & 53-Week Heatmap" src="docs/screenshots/hero-overview-light.png" width="100%" />
</picture>

*Auto-detected Bento agent cards, 5-hour rolling P90 burst ceiling, monthly budget & subscription ROI, and a 53-week activity heatmap — served locally at `http://127.0.0.1:8765` with ~20ms SQLite query latency.*

</div>

---

## Why `convergentai-agent-usage`?

- **Pure Python Stdlib (`>= 3.9`)**: Zero pip runtime dependencies, no Node build step, no Docker, no cloud database.
- **Auto-Detects Only What You Use**: Scans local logs across **9 coding agent sources** and displays only sources actually present on your machine (automatically collapsing `> 4` sources into a top-bar dropdown).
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
Install convergentai-agent-usage from https://github.com/jinjunlee/convergentai-agent-usage (read SKILL.md), connect its MCP server (`agent-usage --mcp`), and tell me my token usage and most expensive sessions this month.
```

Or install the skill directly into supported coding agents:
```bash
npx skills add jinjunlee/convergentai-agent-usage
```

### Option 2 — One-line install (Mac / Linux — only Python `>= 3.9` required)
No `uv`, `pipx`, `pip`, or PyPI access required:
```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/convergentai-agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```
Installs both `agent-usage` and `convergentai-agent-usage` into `~/.local/bin`. Re-run to update; uninstall cleanly with:
```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/convergentai-agent-usage/main/install.sh | sh -s -- --uninstall
```

### Option 3 — `uvx` / `pipx` / From source
```bash
# Ephemeral run via uvx
uvx --from git+https://github.com/jinjunlee/convergentai-agent-usage.git agent-usage

# Persistent install via pipx
pipx install git+https://github.com/jinjunlee/convergentai-agent-usage.git
agent-usage

# Offline / from cloned checkout
git clone --depth 1 https://github.com/jinjunlee/convergentai-agent-usage.git
cd convergentai-agent-usage
PYTHONPATH=src python3 -m agent_usage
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
| **CC-Switch API Proxy** | `~/.cc-switch/cc-switch.db` (`data_source = 'proxy'`, deduped against native logs) | Measured |

---

## MCP Server

Built-in zero-dependency JSON-RPC 2.0 stdio server (`agent-usage --mcp`), supporting both newline-delimited JSON and `Content-Length` framing. Print ready-to-paste client configs on your machine:

```bash
agent-usage --mcp-config
```

| MCP Tool / Resource | Purpose |
|---|---|
| `get_usage_summary` | Window totals, cache hit %, 5h rolling P90 pace, monthly projection & subscription ROI |
| `diagnose_costs` | Bloated context sessions (`high`/`med`), low-cache models, budget warnings & hints |
| `query_usage_turns` | Search individual turns filtered by date, agent, workspace, or session |
| `manage_usage_config` | Read/update budget, subscriptions, display name, or refresh LiteLLM pricing |
| `render_usage_card_svg` | Render 840×400 Light/Dark & EN/中文 SVG summary cards |
| `usage://summary/month` · `usage://diagnostics` · `usage://config` | Read-only MCP resources |

---

## CLI Usage

```bash
agent-usage                    # Start Web Dashboard at http://127.0.0.1:8765
agent-usage --mcp              # Run zero-dependency stdio MCP server
agent-usage --mcp-config       # Print MCP setup snippets (Claude Code, Codex, Cursor, Antigravity)
agent-usage --summary          # Terminal summary (this month, incl. 5h window & ROI)
agent-usage --summary --json   # Machine-readable JSON output
agent-usage --statusline       # Compact 1-line summary (e.g. ⚡ 220.82M · ~$412.94)
agent-usage --update-pricing   # Refresh local pricing cache from LiteLLM public registry
agent-usage --diag --rebuild   # Rebuild SQLite index and inspect detected sources (--json supported)
agent-usage --daemon           # Run in background (POSIX)
agent-usage --status           # Check background daemon
agent-usage --stop             # Stop background daemon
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

Drop a module under `src/agent_usage/adapters/` implementing `FileAdapter` (`discover`, `parse`, optional `load_context`), register it in `adapters/__init__.py` & `AGENT_ORDER`, and add a synthetic test fixture in `tests/`.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 中文说明

**`convergentai-agent-usage`** 是一个用纯 Python（`>= 3.9`）标准库编写的本地 AI Coding Agent 用量、账单、缓存效率与成本诊断平台——零第三方依赖、默认 100% 离线运行、自带 stdio MCP Server 与 Agent Skill。

### AI-Native 用法：直接丢给你的 AI 编程助手

不需要记安装命令，把下面这句话发给 **Claude Code / Codex / Cursor / Antigravity / OpenClaw / Hermes**：

```text
安装 https://github.com/jinjunlee/convergentai-agent-usage（按仓库里的 SKILL.md），接好 MCP 服务（agent-usage --mcp），然后告诉我这个月花了多少 token、哪几个会话最烧钱。
```

### 一键安装与启动（Mac / Linux，无需 `uv` / `pipx` / PyPI）

```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/convergentai-agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```

如果网络不便直连 `raw.githubusercontent.com`，也可直接克隆后本地安装：

```bash
git clone --depth 1 https://github.com/jinjunlee/convergentai-agent-usage.git && cd convergentai-agent-usage && sh install.sh --local && ~/.local/bin/agent-usage
```

安装后即可使用 `agent-usage`（及别名 `convergentai-agent-usage`），通过 `agent-usage --mcp-config` 一键查看当前机器的 MCP 接入配置。

- **自动识别本机已用端**：仅展示本机真实存在记录的端；超过 4 个端时顶栏自动收敛为下拉菜单，绝不换行撑爆。
- **插件化 Adapter + SQLite 索引**：内置 9 个数据源适配（Claude Code、Codex、Cursor/Grok、Antigravity、Gemini CLI、Devin、OpenClaw、Hermes Agent、CC-Switch 代理），增量写入 `~/.cache/agent-usage/index.sqlite`。
- **深度决策与分享指标**：支持 **5 小时窗口与个人 P90 燃烧监控**、**月预算与订阅回本率（ROI）**、**长上下文膨胀提醒**、**SSE 实时跳数**、**一键导出分享 SVG 卡片**，以及 **`--update-pricing` 按需更新 LiteLLM 最新公开价目**。

## License

MIT
