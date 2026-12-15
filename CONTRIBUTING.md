# Contributing to `agent-usage`

Contributions, bug reports, and new Agent Adapters are warmly welcomed! This project is intentionally **zero-dependency pure Python (`>= 3.9`)** with no Node build pipeline so anyone can hack on it in seconds.

## Quick Local Setup

```bash
git clone https://github.com/huizhi-ai/agent-usage.git
cd agent-usage
python3 -m unittest discover -s tests -v
# Try the UI immediately with built-in sanitized synthetic data:
PYTHONPATH=src python3 -m agent_usage --demo
```

## Project Layout

- `src/agent_usage/adapters/` — One small module per local AI agent (`FileAdapter` or incremental SQLite parser)
- `src/agent_usage/aggregator.py` — Window slicing, P90 5-hour pace, burn projection, ROI, bloat heuristics
- `src/agent_usage/advisor.py` — Lightweight-turn routing savings, Markdown audit, `--check`, `--ask`
- `src/agent_usage/mcp.py` — Zero-dependency JSON-RPC 2.0 MCP server (stdio + Streamable HTTP `/mcp`)
- `src/agent_usage/server.py` — `127.0.0.1` HTTP server with `Host` / `Origin` validation & SSE `/api/stream`
- `src/agent_usage/static/` — Zero-build UI split cleanly into `index.html`, `styles.css`, `app.js`

## Adding a New Agent Adapter (10 Minutes)

1. Create `src/agent_usage/adapters/<key>.py`:
   - Implement `discover() -> list[Path]` and `parse(fpath: Path, ctx: dict | None = None) -> list[tuple]`.
   - Event tuple format: `(ts_epoch, agent_key, model, session_id, cwd, in_uncached, cache_read, out_tokens, is_estimated)`.
2. Register the key in `src/agent_usage/config.py` (`AGENT_ORDER` and `AGENT_LABELS`).
3. Register `ADAPTER` in `src/agent_usage/adapters/__init__.py` (`FILE_ADAPTERS`) and display metadata in `src/agent_usage/static/app.js` (`AGENT_CARD_INFO`).
4. Add a **100% synthetic test fixture** in `tests/` verifying exact token split and edge cases. **Never commit real user logs, company project names, or personal paths.**

## Pull Request Checklist

- [ ] Pure Python `>= 3.9` standard library only (`dependencies = []`)
- [ ] `python3 -m unittest discover -s tests -v` passes
- [ ] New adapters or MCP tools include synthetic unit tests
- [ ] README / `SKILL.md` updated if CLI flags or sources changed
