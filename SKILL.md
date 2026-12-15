---
name: agent-usage
description: Local-first token usage, cost, 5-hour quota pace, subscription ROI, and context bloat tracker across 11 AI coding agents (Claude Code, Codex CLI, Cursor, Antigravity, Gemini CLI, Devin, OpenClaw, Hermes Agent, Cline / Roo Code, Aider, CC-Switch). Use when the user asks to install agent-usage, try `--demo`, connect its MCP server, check how many tokens or dollars they spent, diagnose expensive or bloated sessions, configure monthly budgets/subscriptions, or generate a shareable SVG usage card.
---

# agent-usage

Zero-dependency Python (`>= 3.9`) local telemetry tracker, web dashboard, CLI, and stdio MCP server for AI coding agents by [Huizhi AI](https://github.com/huizhi-ai). All usage files remain on the local machine.

## 1. Verify or Install

Check whether `agent-usage` is already installed:

```bash
agent-usage --version 2>/dev/null || ~/.local/bin/agent-usage --version 2>/dev/null
```

If missing, install cleanly without `uv`, `pipx`, or PyPI:

- **macOS / Linux**:
```bash
curl -fsSL https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.sh | sh
```
- **Windows (PowerShell)**:
```powershell
irm https://raw.githubusercontent.com/huizhi-ai/agent-usage/main/install.ps1 | iex
```
- **Zero-log Demo Preview**:
```bash
agent-usage --demo --summary --json
```

Or if the repository is already cloned locally:

```bash
sh install.sh --local
```

Verify the binary works and inspect detected local sources:

```bash
~/.local/bin/agent-usage --diag --json
```

## 2. Connect via MCP (`agent-usage --mcp`) or `--setup`

Safely wire `agent-usage` into local coding agents in one command (creates `.bak` backups and supports `--dry-run` / `--uninstall`):

```bash
agent-usage --setup mcp --dry-run
agent-usage --setup mcp --target auto
# Optional for Claude Code statusline & non-blocking Stop budget check hook:
agent-usage --setup statusline && agent-usage --setup hook
```

Or print manual snippets (`agent-usage --mcp-config --json`):
- **Claude Code**: `claude mcp add agent-usage -- <resolved-bin> --mcp`
- **Codex CLI**: `codex mcp add agent-usage -- <resolved-bin> --mcp`
- **Cursor / Claude Desktop / Antigravity / Cherry Studio**: add `mcp_servers_json` (`command` + `args: ["--mcp"]`) or connect to `http://127.0.0.1:8765/mcp` while the dashboard runs.

## 3. MCP Tools, Prompts & CLI Equivalents

Prefer calling MCP tools when `agent-usage` is registered; otherwise call the CLI commands directly.

| Goal | MCP Tool / Prompt / Resource | CLI Equivalent |
|---|---|---|
| Totals, 5h P90 pace, burn projection, ROI | `get_usage_summary` (`usage://summary/month`) | `agent-usage --summary --json -r month` |
| Bloat sessions, low-cache models, warnings | `diagnose_costs` (`usage://diagnostics`, prompt `bloat-audit`) | `agent-usage --summary --format md` |
| Simulate lightweight-turn model routing savings | `simulate_model_savings` (prompt `plan-roi-audit`) | `agent-usage --savings --json` |
| Drill down individual turns | `query_usage_turns` | Web `/api/events` |
| Read/set monthly budget, subscriptions, pricing | `manage_usage_config` (`usage://config`) | `agent-usage --update-pricing` |
| Generate 840x400 SVG summary card | `render_usage_card_svg` | Web `/api/share.svg` |
| Weekly review prompt / budget guard exit code | Prompt `weekly-cost-review` | `agent-usage --check --p90-pct 90` |
| Start Web Dashboard (`127.0.0.1:8765` + HTTP `/mcp`) | — | `agent-usage` (or `--daemon`) |

## 4. Interpreting Metrics for Users

- **Measured vs. Estimated**: Logs from Claude, Codex, Gemini CLI, Devin, OpenClaw, Hermes, Cline/Roo, Aider, and CC-Switch proxy have exact/reported provider token counts (`exact_turns`). Cursor / Antigravity sessions without provider token counts fall back to character-based estimates (`est_turns`). State this distinction if `est_turns > 0`.
- **Cache Efficiency**: Compute `cache_hit_pct = cache_read_tokens / (in_uncached_tokens + cache_read_tokens) * 100`. Point out `cache_saved_cost_usd` alongside spend.
- **5-Hour Rolling P90 Pace (`rolling_5h`)**: Compares the last 5 hours of usage against the user's own historical P90 5-hour burst (`p90_pct`). Warn if `p90_pct >= 80`.
- **Context Bloat (`bloated_sessions`)**: Flagged when average input context per turn reaches `>= 80k` (medium, `>= 50` turns) or `>= 120k` (high, `>= 30` turns). Recommend compacting or starting a fresh session to stop paying repeatedly for stale context.
- **Subscription ROI (`subscription_roi`)**: Only populated when the user sets monthly plan fees in `subscriptions` via `manage_usage_config` (e.g., `{"claude": 100, "cursor": 20}`). Do not fabricate plan prices; ask or inspect `usage://config` first.
