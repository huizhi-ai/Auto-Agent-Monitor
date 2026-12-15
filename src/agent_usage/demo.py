"""Fast deterministic in-memory demo dataset for `agent-usage --demo`."""

from __future__ import annotations

import datetime as dt
import math
import random


def generate_demo_dataset() -> tuple[list[tuple], dict[str, str], dict]:
    """Generate ~400 sanitized multi-agent events, titles, and demo config completely in memory."""
    rng = random.Random(2026)
    now_dt = dt.datetime.now().astimezone().replace(minute=25, second=0, microsecond=0)
    now_ts = now_dt.timestamp()

    projects = [
        "~/code/agent-usage",
        "~/.cursor/worktrees/mcp-gateway/feat-oauth",
        "~/.cursor/worktrees/mcp-gateway/fix-cache",
        "~/code/nextjs-ai-starter",
        "~/code/rust-edge-worker",
        "~/code/eval-harness",
    ]

    events: list[tuple] = []
    titles: dict[str, str] = {
        "claude:cl-refactor-mcp": "MCP Streamable HTTP & Advisor Refactor",
        "codex:cx-demo-0": "Zero-Dep Windows Installer Tests",
        "gemini_cli:gem-demo-0": "Streaming Chart Aggregation",
        "openclaw:oc-demo-0": "Nightly Repo Health Sweep",
        "ccswitch:cc-demo-0": "OpenRouter Fallback Tuning",
    }

    for day_off in range(180, -1, -1):
        day_dt = now_dt - dt.timedelta(days=day_off)
        if day_off > 14 and day_dt.weekday() == 6 and rng.random() < 0.5:
            continue
        sessions_n = 2 if day_off > 14 else 3
        for s_idx in range(sessions_n):
            hour = rng.choices([9, 10, 11, 14, 15, 16, 20, 21], weights=[6, 12, 12, 9, 14, 13, 10, 9])[0]
            base_dt = day_dt.replace(hour=hour, minute=rng.randint(2, 50))
            if day_off == 0 and base_dt.timestamp() > now_ts - 5.2 * 3600:
                base_dt = now_dt - dt.timedelta(hours=rng.uniform(5.5, 10.0))
            t_start = base_dt.timestamp()
            proj = projects[(day_off + s_idx) % len(projects)]
            agent = rng.choices(["claude", "codex", "gemini_cli", "openclaw", "ccswitch"], weights=[38, 28, 14, 11, 9])[0]

            if agent == "claude":
                model = "claude-opus-4-6" if (s_idx == 0 and day_off <= 60) else "claude-sonnet-4-5"
            elif agent == "codex":
                model = "gpt-5.3-codex"
            elif agent == "gemini_cli":
                model = "gemini-2.5-pro" if s_idx % 2 == 0 else "gemini-2.5-flash"
            elif agent == "openclaw":
                model = "deepseek-chat"
            else:
                model = "claude-sonnet-4-5"
                proj = "proxy:claude-desktop / OpenRouter"

            wave = 0.8 + 0.35 * math.sin(day_off / 11.0)
            turns = max(1, int(round((3 if day_off > 14 else 4) * wave)))
            sid = f"{agent[:2]}-d{day_off}-{s_idx}"
            if day_off < 4 and f"{agent}:{sid}" not in titles:
                titles[f"{agent}:{sid}"] = f"Demo Sprint #{day_off + 1}-{s_idx + 1}"

            for t in range(turns):
                ts = t_start + t * 45
                in_unc = rng.randint(8000, 28_000)
                c_read = rng.randint(120_000, 320_000)
                out_t = rng.randint(1200, 4800) if t % 2 == 0 else rng.randint(140, 380)
                events.append((ts, agent, model, sid, proj, in_unc, c_read, out_t, False))

    # Add a realistic high-bloat Claude session + active 5h burst turns
    for t in range(34):
        ts = now_ts - 7 * 3600 + t * 140
        if t >= 26:
            ts = now_ts - 1.5 * 3600 + (t - 26) * 140
        events.append((ts, "claude", "claude-opus-4-6", "cl-refactor-mcp", "~/code/agent-usage", 4500 + t * 80, 128_000, 320 if t % 2 == 0 else 1350, False))

    events.sort(key=lambda e: e[0])
    demo_cfg = {
        "monthly_budget_usd": 500.0,
        "merge_worktrees": True,
        "display_name": "Huizhi AI Demo",
        "subscriptions": {"claude": 100.0, "codex": 20.0},
        "model_rates": {},
    }
    return events, titles, demo_cfg
