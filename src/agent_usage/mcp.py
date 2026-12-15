"""Zero-dependency stdio MCP (Model Context Protocol) server for agent-usage."""

from __future__ import annotations

import datetime as dt
import json
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any, BinaryIO

from . import __version__
from .advisor import build_audit_markdown, simulate_model_savings
from .aggregator import aggregate_events, compute_detected_agents, iter_matched_events
from .card import render_share_svg
from .config import (
    AGENT_LABELS,
    AGENT_ORDER,
    CACHE_DIR,
    CONFIG_FILE,
    DEVIN_DB,
    HOME,
    PRICING_CACHE_FILE,
    fmt_kmb,
    load_config,
    lookup_model_rates,
    save_config,
    update_pricing_from_litellm,
)
from .parsers import canonical_project, load_all_events_cached

SUPPORTED_PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
VALID_RANGES = ("today", "week", "month", "7d", "30d", "all", "custom")

SERVER_INSTRUCTIONS = (
    "agent-usage tracks local AI coding agent token consumption and estimated USD costs "
    "(Claude Code, Codex CLI, Cursor/Grok, Antigravity, Gemini CLI, Devin, OpenClaw, Hermes Agent, CC-Switch). "
    "Use get_usage_summary for totals, 5-hour rolling P90 quota pace, monthly burn projection, and subscription ROI; "
    "use diagnose_costs to pinpoint context bloat sessions and uncached token waste; "
    "use query_usage_turns to inspect individual recent turns; "
    "use manage_usage_config to inspect/update budgets or subscription fees; "
    "use simulate_model_savings to estimate lightweight-turn downgrade savings; "
    "use render_usage_card_svg for a shareable SVG summary card."
)

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_usage_summary",
        "title": "Get AI Agent Usage Summary",
        "description": (
            "Summarize token consumption, cache hit rate, estimated USD cost, 5-hour rolling P90 window pace, "
            "monthly burn projection, subscription ROI, and agent/model/project breakdowns from local logs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "range": {
                    "type": "string",
                    "enum": list(VALID_RANGES),
                    "default": "month",
                    "description": "Time window preset.",
                },
                "start_date": {"type": "string", "description": "YYYY-MM-DD start date when range='custom'."},
                "end_date": {"type": "string", "description": "YYYY-MM-DD end date when range='custom'."},
                "agent": {
                    "type": "string",
                    "enum": list(AGENT_ORDER),
                    "description": "Optional single agent key filter.",
                },
                "project": {"type": "string", "description": "Optional project path or keyword filter."},
                "rebuild": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, bypass SQLite cache and rescan local log files.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "diagnose_costs",
        "title": "Diagnose Cost Waste & Context Bloat",
        "description": (
            "Inspect highest-cost sessions, context bloat risk (>=80k/120k avg input per turn), "
            "low cache-efficiency models, 5-hour P90 burn rate warnings, and actionable savings hints."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "range": {
                    "type": "string",
                    "enum": list(VALID_RANGES),
                    "default": "month",
                    "description": "Time window preset.",
                },
                "agent": {"type": "string", "enum": list(AGENT_ORDER), "description": "Optional single agent filter."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 25,
                    "default": 8,
                    "description": "Max top sessions/models to return.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "query_usage_turns",
        "title": "Query Recent Agent Turns",
        "description": "Search raw recent turns with per-turn tokens and estimated cost filtered by date, agent, project, or session.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "range": {"type": "string", "enum": list(VALID_RANGES), "default": "month"},
                "date": {"type": "string", "description": "Optional single day YYYY-MM-DD override."},
                "agent": {"type": "string", "enum": list(AGENT_ORDER)},
                "project": {"type": "string", "description": "Optional workspace keyword or canonical path."},
                "session": {"type": "string", "description": "Optional full session ID (e.g. 'claude:abc') or raw session ID."},
                "query": {"type": "string", "description": "Optional substring filter matching model, project, date, or agent."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "manage_usage_config",
        "title": "Read or Update Local Usage Config",
        "description": (
            "Read ~/.config/agent-usage/config.json, update monthly_budget_usd / subscriptions / display_name / "
            "merge_worktrees, or refresh LiteLLM pricing table on demand."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["get", "update", "refresh_pricing"],
                    "default": "get",
                },
                "monthly_budget_usd": {"type": "number", "minimum": 0},
                "subscriptions": {
                    "type": "object",
                    "description": "Map of agent key (e.g. claude, cursor, codex) to monthly USD fee; <=0 removes entry.",
                    "additionalProperties": {"type": "number"},
                },
                "display_name": {"type": "string"},
                "merge_worktrees": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
    },
    {
        "name": "render_usage_card_svg",
        "title": "Render Shareable SVG Usage Card",
        "description": "Generate an 840x400 SVG usage summary card (with 28-week mini heatmap) for README or sharing.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "range": {"type": "string", "enum": list(VALID_RANGES), "default": "all"},
                "theme": {"type": "string", "enum": ["light", "dark"], "default": "light"},
                "lang": {"type": "string", "enum": ["en", "zh"], "default": "en"},
                "agent": {"type": "string", "enum": list(AGENT_ORDER)},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "simulate_model_savings",
        "title": "Simulate Model Routing Cost Savings",
        "description": (
            "Estimate how much USD could be saved if short, low-output turns on flagship models "
            "(e.g. Opus, GPT-5, Gemini Pro) are routed to faster sibling models (e.g. Sonnet/Haiku, GPT-5-mini, Flash)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "range": {"type": "string", "enum": list(VALID_RANGES), "default": "month"},
                "agent": {"type": "string", "enum": list(AGENT_ORDER)},
                "max_out_tokens": {"type": "integer", "minimum": 50, "maximum": 4000, "default": 450},
                "max_uncached_tokens": {"type": "integer", "minimum": 500, "maximum": 100000, "default": 8000},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
]

PROMPTS: list[dict[str, Any]] = [
    {
        "name": "weekly-cost-review",
        "title": "Weekly AI Usage & Cost Review",
        "description": "Summarize the last 7 days of agent spend, cache efficiency, top workspaces, and concrete savings actions.",
        "arguments": [
            {"name": "agent", "description": "Optional single agent key filter (e.g. claude, codex).", "required": False},
        ],
    },
    {
        "name": "bloat-audit",
        "title": "Context Bloat & Uncached Spend Audit",
        "description": "Audit high-context sessions and low-cache models to pinpoint compaction and fresh-session opportunities.",
        "arguments": [
            {"name": "range", "description": "Window preset (today, week, month, 7d, 30d, all).", "required": False},
        ],
    },
    {
        "name": "plan-roi-audit",
        "title": "Subscription Plan ROI & Model Routing Check",
        "description": "Evaluate whether active monthly subscriptions pay off and simulate lightweight-turn model routing savings.",
        "arguments": [
            {"name": "range", "description": "Window preset (default: month).", "required": False},
        ],
    },
]

RESOURCES: list[dict[str, str]] = [
    {
        "uri": "usage://summary/month",
        "name": "Current Month Usage Summary",
        "description": "Structured monthly token, cost, 5-hour P90 pace, and subscription ROI summary.",
        "mimeType": "application/json",
    },
    {
        "uri": "usage://diagnostics",
        "name": "Cost & Context Diagnostics",
        "description": "Detected local agents, bloated sessions, low-cache models, and cost-saving recommendations.",
        "mimeType": "application/json",
    },
    {
        "uri": "usage://config",
        "name": "Local Configuration",
        "description": "Current agent-usage configuration (~/.config/agent-usage/config.json).",
        "mimeType": "application/json",
    },
]


def _clamp_limit(val: Any, default: int, lo: int, hi: int) -> int:
    try:
        n = int(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def _validate_range(val: Any, default: str = "month") -> str:
    if isinstance(val, str) and val in VALID_RANGES:
        return val
    return default


def _validate_agent(val: Any) -> str | None:
    if not val:
        return None
    if not isinstance(val, str) or val not in AGENT_LABELS:
        raise ValueError(f"Unknown agent '{val}'. Expected one of: {', '.join(AGENT_ORDER)}")
    return val


def _format_agents(rows: list[list]) -> list[dict[str, Any]]:
    return [
        {
            "agent": r[0],
            "label": AGENT_LABELS.get(r[0], r[0]),
            "turns": r[1],
            "in_uncached_tokens": r[2],
            "cache_read_tokens": r[3],
            "out_tokens": r[4],
            "total_tokens": r[5],
            "exact_turns": r[6],
            "est_turns": r[7],
            "est_cost_usd": r[8],
        }
        for r in rows
    ]


def _format_models(rows: list[list], limit: int = 12) -> list[dict[str, Any]]:
    out = []
    for r in rows[:limit]:
        in_tot = r[2] + r[3]
        out.append(
            {
                "model": r[0],
                "turns": r[1],
                "in_uncached_tokens": r[2],
                "cache_read_tokens": r[3],
                "cache_hit_pct": round(r[3] / in_tot * 100, 1) if in_tot else 0.0,
                "out_tokens": r[4],
                "total_tokens": r[5],
                "est_cost_usd": r[6],
            }
        )
    return out


def _format_projects(rows: list[list], limit: int = 12) -> list[dict[str, Any]]:
    return [
        {
            "project": r[0],
            "sessions": r[1],
            "turns": r[2],
            "in_uncached_tokens": r[3],
            "cache_read_tokens": r[4],
            "out_tokens": r[5],
            "total_tokens": r[6],
            "est_cost_usd": r[7],
        }
        for r in rows[:limit]
    ]


def _format_sessions(rows: list[list], limit: int = 10) -> list[dict[str, Any]]:
    return [
        {
            "session_key": r[0],
            "agent": r[1],
            "title": r[2],
            "project": r[3],
            "turns": r[4],
            "in_uncached_tokens": r[5],
            "cache_read_tokens": r[6],
            "out_tokens": r[7],
            "total_tokens": r[8],
            "est_cost_usd": r[9],
            "last_active": r[10],
            "all_estimated": bool(r[11]),
            "avg_ctx_per_turn": r[12],
            "bloat_level": r[13] or None,
        }
        for r in rows[:limit]
    ]


def _load_aggregated(
    devin_db: Path,
    preset: str = "month",
    start_date: str | None = None,
    end_date: str | None = None,
    agent_filter: str | None = None,
    project_filter: str | None = None,
    rebuild: bool = False,
) -> tuple[dict, list[tuple], list[float], dict]:
    evs, titles, load_ms, _ = load_all_events_cached(devin_db, force_refresh=rebuild)
    ts_idx = [e[0] for e in evs]
    cfg = load_config()
    detected = compute_detected_agents(evs)
    agg = aggregate_events(
        evs,
        ts_idx,
        titles,
        preset,
        start_date,
        end_date,
        project_filter,
        agent_filter,
        None,
        cfg,
        None,
        detected,
    )
    agg["load_ms"] = round(load_ms, 2)
    return agg, evs, ts_idx, cfg


def _tool_get_usage_summary(args: dict[str, Any], devin_db: Path) -> dict[str, Any]:
    preset = _validate_range(args.get("range"), "month")
    agent = _validate_agent(args.get("agent"))
    project = str(args.get("project")).strip() if args.get("project") else None
    start_date = str(args.get("start_date")).strip() if args.get("start_date") else None
    end_date = str(args.get("end_date")).strip() if args.get("end_date") else None
    rebuild = bool(args.get("rebuild", False))

    d, _, _, _ = _load_aggregated(devin_db, preset, start_date, end_date, agent, project, rebuild)
    in_tot = int(d["in_tokens"] or 0)
    cache_hit_pct = round(d["cache_read_tokens"] / in_tot * 100, 1) if in_tot else 0.0

    headline = (
        f"[{d['label']}] {fmt_kmb(d['total_tokens'])} tokens ({cache_hit_pct:.1f}% cache hit) · "
        f"${d['est_cost']:.2f} est cost across {d['sessions']} sessions / {d['turns']} turns."
    )
    return {
        "headline": headline,
        "window_label": d["label"],
        "sessions": d["sessions"],
        "turns": d["turns"],
        "exact_turns": d["exact_turns"],
        "est_turns": d["est_turns"],
        "in_uncached_tokens": d["in_uncached_tokens"],
        "cache_read_tokens": d["cache_read_tokens"],
        "in_tokens": d["in_tokens"],
        "out_tokens": d["out_tokens"],
        "total_tokens": d["total_tokens"],
        "cache_hit_pct": cache_hit_pct,
        "est_cost_usd": d["est_cost"],
        "cost_exact_usd": d["cost_exact"],
        "cost_est_usd": d["cost_est"],
        "cache_saved_cost_usd": d["cache_saved_cost"],
        "delta_tokens_pct": d["delta_tokens_pct"],
        "delta_cost_pct": d["delta_cost_pct"],
        "rolling_5h": d["rolling_5h"],
        "burn_rate": d["burn_rate"],
        "subscription_roi": d["subscription_roi"],
        "detected_agents": d["detected_agents"],
        "by_agent": _format_agents(d["agents"]),
        "top_models": _format_models(d["models"], limit=10),
        "top_projects": _format_projects(d["projects"], limit=10),
        "compute_ms": d["compute_ms"],
        "load_ms": d["load_ms"],
    }


def _tool_diagnose_costs(args: dict[str, Any], devin_db: Path) -> dict[str, Any]:
    preset = _validate_range(args.get("range"), "month")
    agent = _validate_agent(args.get("agent"))
    limit = _clamp_limit(args.get("limit"), 8, 1, 25)

    d, _, _, _ = _load_aggregated(devin_db, preset, None, None, agent, None, False)
    sessions = _format_sessions(d["sessions_top"], limit=25)
    bloated = [s for s in sessions if s["bloat_level"]]
    models = _format_models(d["models"], limit=25)
    low_cache_models = [
        m for m in models
        if (m["in_uncached_tokens"] + m["cache_read_tokens"]) >= 50_000 and m["cache_hit_pct"] < 50.0 and m["est_cost_usd"] >= 0.5
    ]

    hints: list[str] = []
    if bloated:
        top_b = bloated[0]
        hints.append(
            f"{len(bloated)} session(s) show context bloat; worst is '{top_b['title']}' "
            f"({top_b['agent']}, {top_b['turns']} turns, ~{fmt_kmb(top_b['avg_ctx_per_turn'])} avg input/turn, "
            f"${top_b['est_cost_usd']:.2f}). Compacting or starting a fresh session cuts repeat input spend."
        )
    r5 = d.get("rolling_5h") or {}
    if r5.get("p90_pct") is not None and r5["p90_pct"] >= 80:
        hints.append(
            f"5-hour burn is at {r5['p90_pct']:.0f}% of your personal P90 burst ceiling "
            f"({fmt_kmb(r5['tokens_5h'])} tokens / ${r5['cost_5h']:.2f})."
        )
    br = d.get("burn_rate") or {}
    if br.get("budget_proj_pct") is not None and br["budget_proj_pct"] >= 100:
        hints.append(
            f"Projected month-end spend (${br['projected_cost']:.2f}) exceeds configured budget "
            f"(${br['budget_usd']:.2f}, {br['budget_proj_pct']:.0f}%)."
        )
    if low_cache_models:
        m0 = low_cache_models[0]
        hints.append(
            f"Model '{m0['model']}' has only {m0['cache_hit_pct']:.1f}% cache hit rate "
            f"while costing ${m0['est_cost_usd']:.2f}."
        )
    if not hints:
        hints.append("No context bloat or budget overrun signals detected in this window.")

    return {
        "window_label": d["label"],
        "est_cost_usd": d["est_cost"],
        "detected_agents": d["detected_agents"],
        "rolling_5h": d["rolling_5h"],
        "burn_rate": d["burn_rate"],
        "subscription_roi": d["subscription_roi"],
        "bloated_sessions": bloated[:limit],
        "top_expensive_sessions": sessions[:limit],
        "low_cache_models": low_cache_models[:limit],
        "hints": hints,
    }


def _tool_query_usage_turns(args: dict[str, Any], devin_db: Path) -> dict[str, Any]:
    preset = _validate_range(args.get("range"), "month")
    date_str = str(args.get("date")).strip() if args.get("date") else None
    agent = _validate_agent(args.get("agent"))
    project = str(args.get("project")).strip() if args.get("project") else None
    session = str(args.get("session")).strip() if args.get("session") else None
    query_str = str(args.get("query")).strip() if args.get("query") else None
    limit = _clamp_limit(args.get("limit"), 25, 1, 100)

    evs, titles, _, _ = load_all_events_cached(devin_db, force_refresh=False)
    ts_idx = [e[0] for e in evs]
    cfg = load_config()
    merge_wt = bool(cfg.get("merge_worktrees", True))
    custom_rates = cfg.get("model_rates") or {}
    home_str = str(HOME)

    matched = iter_matched_events(evs, ts_idx, preset, None, None, project, agent, date_str, query_str, session, merge_wt)
    rate_cache: dict[str, tuple[float, float, float]] = {}
    turns: list[dict[str, Any]] = []
    for ts, ag, model, sid, wdir, in_unc, c_read, out_t, is_est in matched[:limit]:
        rates = rate_cache.get(model)
        if rates is None:
            rates = lookup_model_rates(model, custom_rates)
            rate_cache[model] = rates
        r_in, r_cache, r_out = rates
        cost = (in_unc / 1_000_000) * r_in + (c_read / 1_000_000) * r_cache + (out_t / 1_000_000) * r_out
        full_sid = f"{ag}:{sid}"
        turns.append(
            {
                "timestamp": dt.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds"),
                "agent": ag,
                "agent_label": AGENT_LABELS.get(ag, ag),
                "model": model,
                "session_key": full_sid,
                "session_title": titles.get(full_sid) or sid[:12],
                "project": canonical_project(wdir, merge_wt, home_str),
                "in_uncached_tokens": in_unc,
                "cache_read_tokens": c_read,
                "out_tokens": out_t,
                "total_tokens": in_unc + c_read + out_t,
                "est_cost_usd": round(cost, 4),
                "is_estimated": bool(is_est),
            }
        )
    return {"total_matched": len(matched), "returned": len(turns), "turns": turns}


def _tool_manage_usage_config(args: dict[str, Any], _devin_db: Path) -> dict[str, Any]:
    action = str(args.get("action") or "get")
    if action == "get":
        cfg = load_config()
        return {"config_file": str(CONFIG_FILE), "config": cfg}
    if action == "update":
        patch: dict[str, Any] = {}
        for key in ("monthly_budget_usd", "subscriptions", "display_name", "merge_worktrees"):
            if key in args and args[key] is not None:
                patch[key] = args[key]
        cfg = save_config(patch) if patch else load_config()
        return {"updated": bool(patch), "config_file": str(CONFIG_FILE), "config": cfg}
    if action == "refresh_pricing":
        count = update_pricing_from_litellm()
        return {"updated_models": count, "pricing_cache_file": str(PRICING_CACHE_FILE)}
    raise ValueError(f"Unsupported action '{action}'")


def _tool_render_usage_card_svg(args: dict[str, Any], devin_db: Path) -> dict[str, Any]:
    preset = _validate_range(args.get("range"), "all")
    theme = "dark" if args.get("theme") == "dark" else "light"
    lang = "zh" if args.get("lang") == "zh" else "en"
    agent = _validate_agent(args.get("agent"))

    d, _, _, _ = _load_aggregated(devin_db, preset, None, None, agent, None, False)
    svg = render_share_svg(d, theme=theme, lang=lang, agent_filter=agent)
    return {"window_label": d["label"], "theme": theme, "lang": lang, "svg": svg}


def _tool_simulate_model_savings(args: dict[str, Any], devin_db: Path) -> dict[str, Any]:
    preset = _validate_range(args.get("range"), "month")
    agent = _validate_agent(args.get("agent"))
    max_out = _clamp_limit(args.get("max_out_tokens"), 450, 50, 4000)
    max_unc = _clamp_limit(args.get("max_uncached_tokens"), 8000, 500, 100000)
    evs, _, _, _ = load_all_events_cached(devin_db, force_refresh=False)
    ts_idx = [e[0] for e in evs]
    cfg = load_config()
    return simulate_model_savings(
        evs,
        ts_idx,
        cfg.get("model_rates") or {},
        preset,
        None,
        None,
        agent,
        max_out_tokens=max_out,
        max_uncached_tokens=max_unc,
    )


_TOOL_DISPATCH = {
    "get_usage_summary": _tool_get_usage_summary,
    "diagnose_costs": _tool_diagnose_costs,
    "query_usage_turns": _tool_query_usage_turns,
    "manage_usage_config": _tool_manage_usage_config,
    "render_usage_card_svg": _tool_render_usage_card_svg,
    "simulate_model_savings": _tool_simulate_model_savings,
}


def call_mcp_tool(name: str, arguments: dict[str, Any] | None, devin_db: Path = DEVIN_DB) -> dict[str, Any]:
    """Execute one MCP tool call and return a spec-compliant CallToolResult dict."""
    fn = _TOOL_DISPATCH.get(name)
    if fn is None:
        return {
            "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
            "isError": True,
        }
    try:
        payload = fn(arguments or {}, devin_db)
        text = payload["svg"] if name == "render_usage_card_svg" else json.dumps(payload, ensure_ascii=False, indent=2)
        return {
            "content": [{"type": "text", "text": text}],
            "structuredContent": payload,
            "isError": False,
        }
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Tool error ({name}): {exc}"}],
            "isError": True,
        }


def read_mcp_resource(uri: str, devin_db: Path = DEVIN_DB) -> dict[str, Any]:
    """Read one MCP resource URI into ReadResourceResult contents."""
    if uri == "usage://summary/month":
        data = _tool_get_usage_summary({"range": "month"}, devin_db)
    elif uri == "usage://diagnostics":
        data = _tool_diagnose_costs({"range": "month"}, devin_db)
    elif uri == "usage://config":
        data = _tool_manage_usage_config({"action": "get"}, devin_db)
    else:
        raise KeyError(f"Unknown resource URI: {uri}")
    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": "application/json",
                "text": json.dumps(data, ensure_ascii=False, indent=2),
            }
        ]
    }


def get_mcp_prompt(name: str, arguments: dict[str, Any] | None, devin_db: Path = DEVIN_DB) -> dict[str, Any]:
    """Render one built-in MCP prompt template grounded in local telemetry."""
    args = arguments or {}
    if name == "weekly-cost-review":
        agent = _validate_agent(args.get("agent"))
        audit = build_audit_markdown(devin_db, preset="7d", agent_filter=agent)
        prompt_text = (
            "Review my past 7 days of AI coding agent telemetry below. Highlight key spend drivers, "
            "cache hit efficiency, and top 3 actionable workflow adjustments:\n\n" + audit
        )
    elif name == "bloat-audit":
        preset = _validate_range(args.get("range"), "month")
        diag = json.dumps(_tool_diagnose_costs({"range": preset, "limit": 8}, devin_db), ensure_ascii=False, indent=2)
        prompt_text = (
            "Audit my context bloat warnings and low-cache models below. Tell me which sessions should be "
            "compacted or split into fresh sessions first:\n\n" + diag
        )
    elif name == "plan-roi-audit":
        preset = _validate_range(args.get("range"), "month")
        summary = _tool_get_usage_summary({"range": preset}, devin_db)
        savings = _tool_simulate_model_savings({"range": preset}, devin_db)
        prompt_text = (
            "Evaluate my monthly subscription ROI and lightweight-turn model routing savings below:\n\n"
            f"Summary:\n{json.dumps({'subscription_roi': summary['subscription_roi'], 'burn_rate': summary['burn_rate'], 'est_cost_usd': summary['est_cost_usd']}, ensure_ascii=False, indent=2)}\n\n"
            f"Routing simulation:\n{json.dumps(savings, ensure_ascii=False, indent=2)}"
        )
    else:
        raise KeyError(f"Unknown prompt: {name}")
    meta = next(p for p in PROMPTS if p["name"] == name)
    return {
        "description": meta["description"],
        "messages": [{"role": "user", "content": {"type": "text", "text": prompt_text}}],
    }


def handle_jsonrpc_message(msg: dict[str, Any], devin_db: Path = DEVIN_DB) -> dict[str, Any] | None:
    """Handle one parsed JSON-RPC 2.0 request or notification."""
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}

    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    # JSON-RPC notifications have no id and must not receive a response.
    if "id" not in msg or req_id is None and method and method.startswith("notifications/"):
        return None
    if not isinstance(method, str):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "Missing method"}}

    if method == "initialize":
        req_ver = params.get("protocolVersion")
        ver = req_ver if req_ver in SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": ver,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": "agent-usage", "version": __version__},
                "instructions": SERVER_INSTRUCTIONS,
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOL_DEFINITIONS}}
    if method == "tools/call":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Missing tool name"}}
        arguments = params.get("arguments")
        if arguments is not None and not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Tool arguments must be an object"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": call_mcp_tool(name, arguments, devin_db)}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str) or not uri:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Missing resource uri"}}
        try:
            return {"jsonrpc": "2.0", "id": req_id, "result": read_mcp_resource(uri, devin_db)}
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": str(exc)}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPTS}}
    if method == "prompts/get":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Missing prompt name"}}
        arguments = params.get("arguments")
        if arguments is not None and not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Prompt arguments must be an object"}}
        try:
            return {"jsonrpc": "2.0", "id": req_id, "result": get_mcp_prompt(name, arguments, devin_db)}
        except (KeyError, ValueError) as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def _read_exact(stream: BinaryIO, n: int) -> bytes:
    chunks: list[bytes] = []
    remaining = n
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_next_frame(stdin_buf: BinaryIO) -> tuple[str, Any] | None:
    """Read either newline-delimited JSON or Content-Length framed JSON-RPC."""
    while True:
        raw_line = stdin_buf.readline()
        if not raw_line:
            return None
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            try:
                content_length = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                return "lsp", None
            while True:
                hdr = stdin_buf.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = _read_exact(stdin_buf, max(0, content_length))
            if not body:
                return None
            return "lsp", json.loads(body.decode("utf-8"))
        return "line", json.loads(stripped.decode("utf-8"))


def _write_frame(stdout_buf: BinaryIO, payload: dict[str, Any], framing: str) -> None:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "lsp":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stdout_buf.write(header + raw)
    else:
        stdout_buf.write(raw + b"\n")
    stdout_buf.flush()


def serve_mcp_stdio(
    devin_db: Path = DEVIN_DB,
    stdin_buf: BinaryIO | None = None,
    stdout_buf: BinaryIO | None = None,
) -> None:
    """Serve MCP over stdio until EOF, preserving client framing (line or Content-Length)."""
    in_stream = stdin_buf if stdin_buf is not None else sys.stdin.buffer
    out_stream = stdout_buf if stdout_buf is not None else sys.stdout.buffer

    while True:
        try:
            frame = _read_next_frame(in_stream)
        except json.JSONDecodeError as exc:
            _write_frame(
                out_stream,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
                "line",
            )
            continue
        if frame is None:
            break
        framing, msg = frame
        if msg is None:
            _write_frame(
                out_stream,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON-RPC frame"}},
                framing,
            )
            continue
        if isinstance(msg, list):
            # Support JSON-RPC batches when all non-notification replies can be returned.
            replies = [r for item in msg if (r := handle_jsonrpc_message(item, devin_db)) is not None]
            if replies:
                raw = json.dumps(replies, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                if framing == "lsp":
                    out_stream.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
                else:
                    out_stream.write(raw + b"\n")
                out_stream.flush()
            continue
        resp = handle_jsonrpc_message(msg, devin_db)
        if resp is not None:
            _write_frame(out_stream, resp, framing)


def resolve_mcp_command() -> tuple[str, list[str]]:
    """Return the most portable command + args pair to launch `agent-usage --mcp`."""
    which_bin = shutil.which("agent-usage")
    if which_bin:
        return which_bin, ["--mcp"]
    local_bin = HOME / ".local" / "bin" / "agent-usage"
    if local_bin.is_file():
        return str(local_bin), ["--mcp"]
    return sys.executable, ["-m", "agent_usage", "--mcp"]


def build_mcp_client_configs() -> dict[str, Any]:
    """Return copyable MCP configuration snippets for popular AI coding clients."""
    cmd, args = resolve_mcp_command()
    shell_cmd = shlex.join([cmd, *args])
    mcp_json = {"mcpServers": {"agent-usage": {"command": cmd, "args": args}}}
    return {
        "command": cmd,
        "args": args,
        "claude_code_cli": f"claude mcp add agent-usage -- {shell_cmd}",
        "codex_cli": f"codex mcp add agent-usage -- {shell_cmd}",
        "mcp_servers_json": mcp_json,
        "notes": {
            "cursor": "~/.cursor/mcp.json",
            "claude_desktop_mac": "~/Library/Application Support/Claude/claude_desktop_config.json",
            "antigravity_or_generic": "Paste `mcp_servers_json` into your MCP server settings.",
            "cache_dir": str(CACHE_DIR),
        },
    }
