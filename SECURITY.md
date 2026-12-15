# Security Policy

## Privacy & Local-First Design

- `agent-usage` reads local AI coding agent session logs and SQLite stores strictly on your machine.
- The Web Dashboard binds exclusively to loopback `127.0.0.1` and enforces `Host` and `Origin` header validation to guard against DNS rebinding and cross-site request forgery (CSRF).
- Prompt contents and source code are **never** uploaded anywhere:
  - `--update-pricing` fetches only the public LiteLLM model pricing JSON table.
  - `--ask` / `/api/ask` sends only aggregated telemetry counts/costs (no raw prompt text) when an explicit LLM API key or local Ollama instance is configured; otherwise it runs 100% offline.

## Supported Versions

Only the latest release on `main` receives security fixes.

## Reporting a Vulnerability

Please **do not** disclose security vulnerabilities publicly in regular issues before a fix is ready.

- Preferred: open a **Private Vulnerability Reporting** advisory on GitHub (`Security -> Advisories -> New draft security advisory`) in [`huizhi-ai/agent-usage`](https://github.com/huizhi-ai/agent-usage/security).
- Include reproduction steps, affected component (`server.py`, `setup.py`, `mcp.py`, `install.sh` / `install.ps1`), and impact.
