# agent-usage

> Zero-dependency, local-first web dashboard and CLI to monitor token usage, cache efficiency, subscription ROI, 5-hour burn pace, and estimated costs across AI coding agents.

[中文说明](#中文说明)

## Highlights

- **Zero External Dependencies**: Runs purely on the Python standard library (`>= 3.9`) — no Node build step, no Docker, no cloud database.
- **SQLite Event Index (`index.sqlite`)**: Incremental file/DB syncing stores normalized events in a lightweight SQLite index instead of re-parsing full JSONL histories on startup.
- **Pluggable Adapter Architecture**: Clean `src/agent_usage/adapters/` registry supporting **9 local sources** out of the box.
- **Auto-Detected Local Agents**: Only displays agents actually present on your machine (and automatically switches the top filter into a compact dropdown when `> 4` agents are detected so the navigation bar never overflows).
- **AI-Native (Zero-Dependency MCP + Agent Skill)**: Built-in stdio MCP Server (`agent-usage --mcp`), ready-to-paste `--mcp-config`, standard [`SKILL.md`](SKILL.md), and [`llms.txt`](llms.txt) so Claude Code, Codex, Cursor, Antigravity, OpenClaw, and Hermes can install and query your usage directly.
- **100% Local & Private**: Reads local session logs and SQLite stores on `127.0.0.1`; prompts, code, and usage stay on your machine (network is only touched if you explicitly run `--update-pricing`).
- **Actionable Insights**:
  - **5-Hour Rolling Window & Self-Calibrated P90 Burn Monitor**: Track active window tokens, reset countdown, and 15-minute burn pace
  - **Monthly Burn Rate & Budget Bar**: Daily average pace, end-of-month linear projection, and optional monthly budget alert
  - **Subscription ROI**: Configure monthly plan costs (`subscriptions`) to see equivalent API value vs. plan cost (`e.g. 10.9× ROI`)
  - **Context Bloat Diagnostic**: Highlights long sessions with high average per-turn context where compacting or starting fresh saves tokens
  - **Shareable SVG Card**: One-click `/api/share.svg` summary card (with 28-week mini heatmap, Light/Dark & ZH/EN) for READMEs or sharing
  - **Real-Time SSE Updates**: Live browser updates via `/api/stream` whenever local agent files change
  - **Full Drilldowns & Bilingual UI**: 53-week heatmap, 24h distribution, Worktree merge toggle, CSV export, and **中文 / English** switcher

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

## Quick Start

### AI-Native Quick Start — Let your AI Agent handle everything
Paste this prompt into **Claude Code**, **Codex**, **Cursor**, **Antigravity**, **OpenClaw**, or **Hermes**:

```text
Install agent-usage from https://github.com/jinjunlee/agent-usage (read SKILL.md), connect its MCP server (`agent-usage --mcp`), and tell me my token usage and most expensive sessions this month.
```

Or install the skill directly into supported coding agents:
```bash
npx skills add jinjunlee/agent-usage
```

### One-line install (Mac / Linux — only Python `>= 3.9` required)
No `uv`, `pipx`, `pip`, or PyPI access required:
```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```
To update later, re-run the installer; to uninstall:
```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/agent-usage/main/install.sh | sh -s -- --uninstall
```

### Run with `uv` or `pipx` (Mac / Linux / Windows)
If you already have `uv` (`brew install uv`) or `pipx` (`brew install pipx && pipx ensurepath`):
```bash
uvx --from git+https://github.com/jinjunlee/agent-usage.git agent-usage
# or
pipx install git+https://github.com/jinjunlee/agent-usage.git
agent-usage
```

### Run from source / offline install
```bash
git clone --depth 1 https://github.com/jinjunlee/agent-usage.git
cd agent-usage
PYTHONPATH=src python3 -m agent_usage
# or install locally to ~/.local/bin/agent-usage without touching Python packages:
sh install.sh --local && ~/.local/bin/agent-usage
```

## CLI Usage

```bash
agent-usage                    # Start Web Dashboard at http://127.0.0.1:8765
agent-usage --mcp              # Start zero-dependency stdio MCP server
agent-usage --mcp-config       # Print copyable MCP config for Claude / Codex / Cursor / Antigravity
agent-usage --summary          # Terminal summary (this month, incl. 5h window & ROI)
agent-usage --summary --json   # Machine-readable JSON output
agent-usage --statusline       # Compact 1-line summary (e.g. ⚡ 1.44B · ~$437.65)
agent-usage --update-pricing   # Refresh local pricing cache from LiteLLM public registry
agent-usage --diag --rebuild   # Rebuild SQLite index cache and inspect detected sources (--json supported)
agent-usage --daemon           # Run in background (POSIX)
agent-usage --status           # Check background daemon
agent-usage --stop             # Stop background daemon
```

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

Drop a small module under `src/agent_usage/adapters/` implementing `FileAdapter` (`discover`, `parse`, optional `load_context`), register it in `adapters/__init__.py` & `AGENT_ORDER`, and add a synthetic test fixture in `tests/`.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 中文说明

纯 Python 标准库（`>= 3.9`）构建的本地 AI Coding Agent 统一用量看板与 CLI，无需任何第三方依赖、默认完全离线运行。

### AI-Native 用法：直接丢给你的 AI 编程助手（内置零依赖 MCP + Skill）

不想手动折腾终端，直接把下面这句话发给 **Claude Code / Codex / Cursor / Antigravity / OpenClaw / Hermes**：

```text
安装 https://github.com/jinjunlee/agent-usage（按仓库里的 SKILL.md），接好 MCP 服务（agent-usage --mcp），然后告诉我这个月花了多少 token、哪几个会话最烧钱。
```

或者手动一条命令导出当前机器的 MCP 接入配置：

```bash
agent-usage --mcp-config
```

内置 MCP Tools：`get_usage_summary`、`diagnose_costs`（长上下文膨胀/低缓存命中率/P90预警）、`query_usage_turns`、`manage_usage_config`、`render_usage_card_svg`。

### 快速安装（推荐，无需预先安装 `uv` / `pipx`）

```bash
curl -fsSL https://raw.githubusercontent.com/jinjunlee/agent-usage/main/install.sh | sh && ~/.local/bin/agent-usage
```

如果网络不便直连 `raw.githubusercontent.com`，也可直接克隆后本地安装：

```bash
git clone --depth 1 https://github.com/jinjunlee/agent-usage.git && cd agent-usage && sh install.sh --local && ~/.local/bin/agent-usage
```

若本机已安装 `uv` / `pipx`，也可使用 `uvx --from git+https://github.com/jinjunlee/agent-usage.git agent-usage`。

- **自动识别本机已用端**：仅展示本机真实存在记录的端；超过 4 个端时顶栏自动收敛为下拉菜单，绝不换行撑爆。
- **插件化 Adapter + SQLite 索引**：内置 9 个数据源适配（含 Claude Code、Codex、Cursor/Grok、Antigravity、Gemini CLI、Devin、OpenClaw、Hermes Agent、CC-Switch 代理），增量写入 `~/.cache/agent-usage/index.sqlite`。
- **深度决策与分享指标**：支持 **5 小时窗口与个人 P90 燃烧监控**、**月预算与订阅回本率（ROI）**、**长上下文膨胀提醒**、**SSE 实时跳数**、**一键导出分享 SVG 卡片**，以及 **`--update-pricing` 按需更新 LiteLLM 最新公开价目**。

## License

MIT
