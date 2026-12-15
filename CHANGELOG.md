# Changelog

All notable changes to `agent-usage` are documented in this file.

## [0.7.0] - 2026-12-15

### Added
- **2 New Agent Adapters (11 Total Sources)**: Cline / Roo Code (`tasks/*/ui_messages.json`) and Aider (`.aider.chat.history.md`).
- **Built-in Demo Mode (`--demo`)**: Run `agent-usage --demo` (or `--demo --summary`) with a sanitized in-memory synthetic dataset even on machines with zero local agent logs.
- **Windows Support (`install.ps1`)**: Native PowerShell installer/uninstaller and cross-platform CI matrix (`windows-latest`, `macos-latest`, `ubuntu-22.04` Python 3.9, `ubuntu-latest` Python 3.11/3.13).
- **Community & Governance Docs**: Added `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, GitHub Issue/PR templates, automated tag release workflow, and comparison matrix in README.

### Changed & Fixed
- **Loopback Security Guard**: `server.py` now validates `Host` and `Origin` headers on loopback (`127.0.0.1` / `localhost` / `[::1]`), blocking DNS rebinding and cross-site POST requests with HTTP `403`.
- **Modular Frontend Split**: Separated `static/index.html` into `index.html`, `styles.css`, and `app.js` while keeping zero Node/build dependencies.
- **Cross-Platform Slug Decoding**: Fixed `decode_workspace_slug` POSIX slash preservation on Windows.

## [0.6.0] - 2026-12-15

### Added
- **Zero-Friction Setup (`--setup`)**: Safely wire or uninstall MCP (`--target claude|codex|cursor|antigravity|all`), Claude `statusLine`, and non-blocking `Stop` hooks with `.bak` backups and `--dry-run`.
- **MCP Prompts & Streamable HTTP**: Added `prompts/list` / `prompts/get` (`weekly-cost-review`, `bloat-audit`, `plan-roi-audit`), `simulate_model_savings` tool, and HTTP `/mcp` on the dashboard port.
- **Cost Advisor (`--savings`, `--check`, `--ask`, `--format md`)**: Lightweight-turn routing savings estimator, Cron/hook exit-code threshold guard, Markdown audit output, and Web UI "AI Audit" modal with zero-key prompt copy.
- **Ecosystem Manifests & CI**: Added `.claude-plugin/`, `.mcp.json`, `server.json`, and GitHub Actions CI.

### Fixed
- Removed outer CSS border around `#sharePreviewImg` inside `#shareModal` so exported SVG card previews display a clean single rounded border.

## [0.5.0] - 2026-12-15

### Changed
- Transferred repository to [`huizhi-ai/agent-usage`](https://github.com/huizhi-ai/agent-usage), added full Simplified Chinese landing page (`README.zh-CN.md`), and refreshed showcase screenshots.

## [0.3.0] - 2026-12-14

### Added
- Zero-dependency stdio MCP server (`agent-usage --mcp`, `--mcp-config`), `SKILL.md`, `llms.txt`, and `--diag --json`.

## [0.2.0] - 2026-12-14

### Added
- Initial public release: 9 local agent adapters, SQLite incremental index (`index.sqlite`), Bento overview, 5h P90 burst meter, subscription ROI, context bloat hints, SSE live stream, `/api/share.svg`, and `install.sh`.
