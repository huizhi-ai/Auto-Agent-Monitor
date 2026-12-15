"""Zero-dependency cost-savings simulator, Markdown audit builder, budget checker, and LLM advisor."""

from __future__ import annotations

import bisect
import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .aggregator import aggregate_events, compute_detected_agents
from .config import AGENT_LABELS, DEVIN_DB, fmt_kmb, load_config, lookup_model_rates, resolve_range
from .parsers import load_all_events_cached

_MODEL_ROUTING_RULES: list[tuple[str, str]] = [
    ("claude-opus-", "claude-sonnet-4-5"),
    ("claude-sonnet-", "claude-haiku-4-5"),
    ("claude-3-5-sonnet", "claude-3-5-haiku"),
    ("claude-3-opus", "claude-3-5-sonnet"),
    ("gpt-5.3", "gpt-5-mini"),
    ("gpt-5.2", "gpt-5-mini"),
    ("gpt-5.1", "gpt-5-mini"),
    ("gpt-5", "gpt-5-mini"),
    ("gpt-4.1", "gpt-4.1-mini"),
    ("gpt-4o", "gpt-4o-mini"),
    ("o3", "o4-mini"),
    ("o1", "o4-mini"),
    ("gemini-3-pro", "gemini-2.5-flash"),
    ("gemini-2.5-pro", "gemini-2.5-flash"),
]


def _pick_lighter_model(model: str) -> str | None:
    ml = model.lower().strip()
    if any(tok in ml for tok in ("mini", "nano", "haiku", "flash", "lite")):
        return None
    for prefix, alt in _MODEL_ROUTING_RULES:
        if ml == prefix or ml.startswith(prefix):
            return alt
    return None


def simulate_model_savings(
    all_events: list[tuple],
    all_ts: list[float] | None = None,
    custom_rates: dict | None = None,
    preset: str = "month",
    start_str: str | None = None,
    end_str: str | None = None,
    agent_filter: str | None = None,
    max_out_tokens: int = 450,
    max_uncached_tokens: int = 8000,
) -> dict[str, Any]:
    """Estimate potential savings if lightweight flagship turns are routed to cheaper sibling models."""
    if all_ts is None:
        all_ts = [e[0] for e in all_events]
    start_dt, end_dt, label = resolve_range(preset, start_str, end_str)
    s_ts = start_dt.timestamp() if start_dt else None
    e_ts = end_dt.timestamp() if end_dt else None
    lo = bisect.bisect_left(all_ts, s_ts) if s_ts is not None else 0
    hi = bisect.bisect_right(all_ts, e_ts) if e_ts is not None else len(all_events)

    a_kw = agent_filter.lower() if agent_filter else None
    rate_cache: dict[str, tuple[float, float, float]] = {}

    def _rates(m: str) -> tuple[float, float, float]:
        r = rate_cache.get(m)
        if r is None:
            r = lookup_model_rates(m, custom_rates)
            rate_cache[m] = r
        return r

    window_cost = 0.0
    window_turns = 0
    candidate_turns = 0
    buckets: dict[tuple[str, str, str], list] = {}

    for _ts, ag, model, _sid, _wdir, in_unc, c_read, out_t, _est in all_events[lo:hi]:
        if a_kw and ag != a_kw:
            continue
        r_in, r_cache, r_out = _rates(model)
        ev_cost = (in_unc / 1_000_000) * r_in + (c_read / 1_000_000) * r_cache + (out_t / 1_000_000) * r_out
        window_cost += ev_cost
        window_turns += 1

        if out_t > max_out_tokens or in_unc > max_uncached_tokens:
            continue
        alt = _pick_lighter_model(model)
        if not alt or alt == model:
            continue
        a_in, a_cache, a_out = _rates(alt)
        alt_cost = (in_unc / 1_000_000) * a_in + (c_read / 1_000_000) * a_cache + (out_t / 1_000_000) * a_out
        if alt_cost >= ev_cost:
            continue

        candidate_turns += 1
        b = buckets.setdefault((ag, model, alt), [0, 0.0, 0.0])
        b[0] += 1
        b[1] += ev_cost
        b[2] += alt_cost

    recs = []
    total_savings = 0.0
    for (ag, from_m, to_m), (cnt, cur_c, alt_c) in buckets.items():
        saved = cur_c - alt_c
        if saved < 0.01:
            continue
        total_savings += saved
        recs.append(
            {
                "agent": ag,
                "agent_label": AGENT_LABELS.get(ag, ag),
                "from_model": from_m,
                "to_model": to_m,
                "candidate_turns": cnt,
                "current_cost_usd": round(cur_c, 2),
                "alt_cost_usd": round(alt_c, 2),
                "est_savings_usd": round(saved, 2),
            }
        )
    recs.sort(key=lambda x: x["est_savings_usd"], reverse=True)

    return {
        "window_label": label,
        "window_cost_usd": round(window_cost, 2),
        "window_turns": window_turns,
        "total_candidate_turns": candidate_turns,
        "candidate_pct_of_turns": round((candidate_turns / window_turns * 100) if window_turns else 0.0, 1),
        "est_savings_usd": round(total_savings, 2),
        "heuristic_note": f"Turns with output <= {max_out_tokens} tokens and uncached input <= {max_uncached_tokens} tokens on flagship models.",
        "recommendations": recs[:10],
    }


def evaluate_budget_check(
    devin_db: Path = DEVIN_DB,
    budget_pct_thresh: float | None = None,
    p90_pct_thresh: float | None = None,
    cost_usd_thresh: float | None = None,
    preset: str = "month",
    agent_filter: str | None = None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
) -> dict[str, Any]:
    """Evaluate usage against budget/P90/cost thresholds for automated hooks & cron alerts."""
    if preloaded is not None:
        evs, titles, cfg = preloaded
    else:
        evs, titles, _, _ = load_all_events_cached(devin_db, force_refresh=False)
        cfg = load_config()
    ts_idx = [e[0] for e in evs]
    detected = compute_detected_agents(evs)
    d = aggregate_events(evs, ts_idx, titles, preset, None, None, None, agent_filter, None, cfg, None, detected)

    budget_usd = float(cfg.get("monthly_budget_usd") or 0.0)
    br = d.get("burn_rate") or {}
    budget_used_pct = br.get("budget_used_pct")
    if budget_used_pct is None and budget_usd > 0:
        budget_used_pct = round(d["est_cost"] / budget_usd * 100, 1)

    r5 = d.get("rolling_5h") or {}
    p90_pct = r5.get("p90_pct")

    alerts: list[str] = []
    if budget_pct_thresh is not None and budget_used_pct is not None and budget_used_pct >= budget_pct_thresh:
        alerts.append(f"Monthly budget usage {budget_used_pct:.1f}% >= {budget_pct_thresh:.1f}% (${d['est_cost']:.2f}/${budget_usd:.0f})")
    if p90_pct_thresh is not None and p90_pct is not None and p90_pct >= p90_pct_thresh:
        alerts.append(f"5-hour burn {p90_pct:.0f}% of P90 >= {p90_pct_thresh:.0f}% ({fmt_kmb(r5.get('tokens_5h', 0))}, ~${r5.get('cost_5h', 0.0):.2f})")
    if cost_usd_thresh is not None and d["est_cost"] >= cost_usd_thresh:
        alerts.append(f"Estimated spend ${d['est_cost']:.2f} >= ${cost_usd_thresh:.2f} in [{d['label']}]")

    return {
        "ok": len(alerts) == 0,
        "window_label": d["label"],
        "est_cost_usd": d["est_cost"],
        "total_tokens": d["total_tokens"],
        "budget_usd": budget_usd,
        "budget_used_pct": budget_used_pct,
        "p90_pct": p90_pct,
        "alerts": alerts,
    }


def _build_audit_bundle(
    devin_db: Path = DEVIN_DB,
    preset: str = "month",
    start_str: str | None = None,
    end_str: str | None = None,
    agent_filter: str | None = None,
    cfg: dict | None = None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
) -> tuple[dict, dict]:
    if preloaded is not None:
        evs, titles, p_cfg = preloaded
        eff_cfg = cfg if cfg is not None else p_cfg
    else:
        evs, titles, _, _ = load_all_events_cached(devin_db, force_refresh=False)
        eff_cfg = cfg if cfg is not None else load_config()
    ts_idx = [e[0] for e in evs]
    detected = compute_detected_agents(evs)
    d = aggregate_events(evs, ts_idx, titles, preset, start_str, end_str, None, agent_filter, None, eff_cfg, None, detected)
    sav = simulate_model_savings(evs, ts_idx, eff_cfg.get("model_rates") or {}, preset, start_str, end_str, agent_filter)
    return d, sav


def build_audit_markdown(
    devin_db: Path = DEVIN_DB,
    preset: str = "month",
    start_str: str | None = None,
    end_str: str | None = None,
    agent_filter: str | None = None,
    bundle: tuple[dict, dict] | None = None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
) -> str:
    """Build a compact, paste-ready Markdown report for reports or external AI analysis."""
    d, sav = bundle if bundle is not None else _build_audit_bundle(devin_db, preset, start_str, end_str, agent_filter, preloaded=preloaded)
    in_tot = int(d["in_tokens"] or 0)
    hit_pct = (d["cache_read_tokens"] / in_tot * 100) if in_tot else 0.0

    lines = [
        f"# AI Coding Agent Usage Audit ({d['label']})",
        "",
        "## Overview",
        f"- **Total Tokens**: `{fmt_kmb(d['total_tokens'])}` (Uncached `{fmt_kmb(d['in_uncached_tokens'])}` · Cache `{fmt_kmb(d['cache_read_tokens'])}` [{hit_pct:.1f}% hit] · Out `{fmt_kmb(d['out_tokens'])}`)",
        f"- **Estimated API Cost**: `${d['est_cost']:.2f}` across `{d['sessions']}` sessions / `{d['turns']}` turns (Cache saved `~${d['cache_saved_cost']:.2f}`)",
    ]

    r5 = d.get("rolling_5h") or {}
    if r5.get("turns_5h"):
        p90_s = f" · `{r5['p90_pct']:.0f}%` of P90 ceiling" if r5.get("p90_pct") is not None else ""
        rst_s = f" · resets in `{r5['reset_in_min']}m`" if r5.get("reset_in_min") is not None else ""
        lines.append(f"- **5-Hour Rolling Window**: `{fmt_kmb(r5['tokens_5h'])}` (`{r5['turns_5h']}` turns, `~${r5['cost_5h']:.2f}`){p90_s}{rst_s}")

    br = d.get("burn_rate")
    if br:
        bud = f" vs `${br['budget_usd']:.0f}` budget (`{br['budget_used_pct']:.1f}%` used)" if br.get("budget_usd", 0) > 0 else ""
        lines.append(f"- **Monthly Pace**: `${br['daily_avg_cost']:.2f}/day` · Projected `${br['projected_cost']:.2f}` (`{fmt_kmb(br['projected_tokens'])}`){bud}")

    if d.get("subscription_roi"):
        roi_str = ", ".join(f"{r['label']} `{r['roi_x']}x` (`${r['api_equiv_usd']:.0f}/${r['sub_usd']:.0f}`)" for r in d["subscription_roi"])
        lines.append(f"- **Subscription ROI**: {roi_str}")

    if d["agents"]:
        lines.extend(["", "## By Agent", "| Agent | Tokens | Turns | Cache Hit | Est. Cost |", "|---|---:|---:|---:|---:|"])
        for r in d["agents"]:
            ain = r[2] + r[3]
            ahit = (r[3] / ain * 100) if ain else 0.0
            lines.append(f"| {AGENT_LABELS.get(r[0], r[0])} | {fmt_kmb(r[5])} | {r[1]} | {ahit:.1f}% | ${r[8]:.2f} |")

    if d["models"]:
        lines.extend(["", "## Top Models", "| Model | Tokens | Turns | Cache Hit | Est. Cost |", "|---|---:|---:|---:|---:|"])
        for r in d["models"][:8]:
            min_t = r[2] + r[3]
            mhit = (r[3] / min_t * 100) if min_t else 0.0
            lines.append(f"| {r[0]} | {fmt_kmb(r[5])} | {r[1]} | {mhit:.1f}% | ${r[6]:.2f} |")

    if d["projects"]:
        lines.extend(["", "## Top Workspaces"])
        for r in d["projects"][:6]:
            lines.append(f"- `{r[0]}` — `{fmt_kmb(r[6])}` ({r[1]} sessions, `~${r[7]:.2f}`)")

    bloated = [s for s in d.get("sessions_top", []) if s[13]]
    if bloated:
        lines.extend(["", "## Context Bloat Warnings"])
        for s in bloated[:5]:
            lines.append(f"- **[{s[13].upper()}]** `{s[2]}` ({s[1]}, `{s[3]}`): `{s[4]}` turns, avg `{fmt_kmb(s[12])}` input/turn, `~${s[9]:.2f}`")

    if sav["recommendations"]:
        lines.extend(["", f"## Lightweight-Turn Model Routing Potential (`~${sav['est_savings_usd']:.2f}`)"])
        for rec in sav["recommendations"][:4]:
            lines.append(
                f"- Route `{rec['candidate_turns']}` short `{rec['from_model']}` turns -> `{rec['to_model']}`: "
                f"save **`${rec['est_savings_usd']:.2f}`** (`${rec['current_cost_usd']:.2f}` -> `${rec['alt_cost_usd']:.2f}`)"
            )

    return "\n".join(lines) + "\n"


def _http_json(url: str, body: dict | None = None, headers: dict[str, str] | None = None, timeout: float = 20.0) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = {"User-Agent": "agent-usage/0.6"}
    if body is not None:
        req_headers["Content-Type"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def detect_llm_backend(cfg: dict | None = None) -> dict[str, str] | None:
    """Detect configured BYOK endpoint, env API key, or local Ollama without touching paid APIs unexpectedly."""
    eff_cfg = cfg if cfg is not None else load_config()
    llm_cfg = eff_cfg.get("llm") if isinstance(eff_cfg.get("llm"), dict) else {}

    if llm_cfg.get("provider") and (llm_cfg.get("api_key") or llm_cfg.get("provider") == "ollama"):
        return {
            "provider": str(llm_cfg["provider"]).lower(),
            "base_url": str(llm_cfg.get("base_url") or ""),
            "api_key": str(llm_cfg.get("api_key") or ""),
            "model": str(llm_cfg.get("model") or ""),
        }

    oai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if oai_key:
        return {
            "provider": "openai",
            "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            "api_key": oai_key,
            "model": os.environ.get("AGENT_USAGE_LLM_MODEL", "gpt-4o-mini"),
        }

    ant_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if ant_key:
        return {
            "provider": "anthropic",
            "base_url": os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/"),
            "api_key": ant_key,
            "model": os.environ.get("AGENT_USAGE_LLM_MODEL", "claude-haiku-4-5-20251001"),
        }

    ollama_host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    try:
        tags = _http_json(f"{ollama_host}/api/tags", body=None, timeout=0.5)
        models = [m.get("name") for m in tags.get("models", []) if isinstance(m, dict) and m.get("name")]
        if models:
            return {
                "provider": "ollama",
                "base_url": ollama_host,
                "api_key": "",
                "model": os.environ.get("AGENT_USAGE_LLM_MODEL") or models[0],
            }
    except Exception:
        pass
    return None


def _offline_answer(question: str, d: dict, sav: dict) -> str:
    zh = any("\u4e00" <= ch <= "\u9fff" for ch in question)
    bloated = [s for s in d.get("sessions_top", []) if s[13]]
    if zh:
        parts = [f"离线诊断简报 [{d['label']}]：共消耗 {fmt_kmb(d['total_tokens'])} tokens（{d['sessions']} 个会话），估算花费 ~${d['est_cost']:.2f}。"]
        if bloated:
            b0 = bloated[0]
            parts.append(f"- 上下文膨胀：'{b0[2]}'（{b0[1]}，{b0[4]} 轮，均入 ~{fmt_kmb(b0[12])}/轮，~${b0[9]:.2f}），建议及时压缩或新开会话。")
        if sav["recommendations"]:
            r0 = sav["recommendations"][0]
            parts.append(f"- 模型路由省钱：将 {sav['total_candidate_turns']} 个轻量短回复轮次（如 {r0['candidate_turns']} 轮 {r0['from_model']} -> {r0['to_model']}）降级后可省 ~${sav['est_savings_usd']:.2f}。")
        if d.get("subscription_roi"):
            roi_line = "、".join(f"{r['label']} {r['roi_x']}x (${r['api_equiv_usd']:.0f}/${r['sub_usd']:.0f})" for r in d["subscription_roi"])
            parts.append(f"- 订阅 ROI：{roi_line}。")
        parts.append("- 提示：配置 OPENAI_API_KEY / ANTHROPIC_API_KEY 或启动本地 Ollama 即可开启大模型自由问答；也可点击右上角「复制 AI 诊断 Prompt」粘贴到任意聊天中分析。")
        return "\n".join(parts)

    parts = [
        f"Offline Cost Briefing [{d['label']}]: {fmt_kmb(d['total_tokens'])} tokens, ~${d['est_cost']:.2f} est cost across {d['sessions']} sessions.",
    ]
    if bloated:
        top_b = bloated[0]
        parts.append(
            f"- Context Bloat: '{top_b[2]}' ({top_b[1]}, {top_b[4]} turns, ~{fmt_kmb(top_b[12])}/turn, ~${top_b[9]:.2f}). "
            "Compact or start fresh sessions to avoid re-paying stale context."
        )
    if sav["recommendations"]:
        r0 = sav["recommendations"][0]
        parts.append(
            f"- Routing Savings: Shifting {sav['total_candidate_turns']} short turns (notably {r0['candidate_turns']}x {r0['from_model']} -> {r0['to_model']}) "
            f"could save ~${sav['est_savings_usd']:.2f}."
        )
    if d.get("subscription_roi"):
        roi_line = ", ".join(f"{r['label']} {r['roi_x']}x (${r['api_equiv_usd']:.0f}/${r['sub_usd']:.0f})" for r in d["subscription_roi"])
        parts.append(f"- Plan ROI: {roi_line}.")
    parts.append(
        "- Tip: Set OPENAI_API_KEY, ANTHROPIC_API_KEY, or run local Ollama for conversational Q&A, or copy the Audit Prompt above into any AI chat."
    )
    return "\n".join(parts)


def ask_usage_assistant(
    question: str,
    devin_db: Path = DEVIN_DB,
    preset: str = "month",
    agent_filter: str | None = None,
    cfg: dict | None = None,
    bundle: tuple[dict, dict] | None = None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
) -> dict[str, Any]:
    """Answer a natural-language question using an available LLM or deterministic offline fallback."""
    eff_cfg = cfg if cfg is not None else (preloaded[2] if preloaded is not None else load_config())
    eff_bundle = bundle if bundle is not None else _build_audit_bundle(devin_db, preset, None, None, agent_filter, eff_cfg, preloaded=preloaded)
    d, sav = eff_bundle
    audit_md = build_audit_markdown(devin_db, preset, None, None, agent_filter, bundle=eff_bundle)
    backend = detect_llm_backend(eff_cfg)

    if backend is None:
        return {
            "answer": _offline_answer(question, d, sav),
            "provider": "offline",
            "model": "deterministic-advisor",
            "offline_fallback": True,
            "audit_markdown": audit_md,
        }

    sys_prompt = (
        "You are an expert AI coding cost & productivity advisor inside `agent-usage`. "
        "Answer concisely using ONLY the telemetry facts provided below. Cite concrete numbers, models, sessions, and actionable savings steps. "
        "Reply in the same language as the user's question."
    )
    user_msg = f"Telemetry context:\n\n{audit_md}\n\nUser question: {question}"
    prov = backend["provider"]
    model = backend["model"]

    try:
        if prov == "anthropic":
            base = (backend["base_url"] or "https://api.anthropic.com").rstrip("/")
            resp = _http_json(
                f"{base}/v1/messages",
                body={
                    "model": model or "claude-haiku-4-5-20251001",
                    "max_tokens": 700,
                    "system": sys_prompt,
                    "messages": [{"role": "user", "content": user_msg}],
                },
                headers={
                    "x-api-key": backend["api_key"],
                    "anthropic-version": "2023-06-01",
                },
            )
            text = "".join(b.get("text", "") for b in resp.get("content", []) if isinstance(b, dict)).strip()
        elif prov == "ollama":
            base = (backend["base_url"] or "http://127.0.0.1:11434").rstrip("/")
            resp = _http_json(
                f"{base}/api/chat",
                body={
                    "model": model,
                    "stream": False,
                    "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_msg}],
                },
                timeout=30.0,
            )
            text = str((resp.get("message") or {}).get("content") or "").strip()
        else:
            base = (backend["base_url"] or "https://api.openai.com/v1").rstrip("/")
            resp = _http_json(
                f"{base}/chat/completions",
                body={
                    "model": model or "gpt-4o-mini",
                    "temperature": 0.2,
                    "max_tokens": 700,
                    "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_msg}],
                },
                headers={"Authorization": f"Bearer {backend['api_key']}"},
            )
            choices = resp.get("choices") or []
            text = str(((choices[0] if choices else {}).get("message") or {}).get("content") or "").strip()

        if not text:
            raise ValueError("Empty LLM response")
        return {
            "answer": text,
            "provider": prov,
            "model": model,
            "offline_fallback": False,
            "audit_markdown": audit_md,
        }
    except Exception as exc:
        return {
            "answer": _offline_answer(question, d, sav) + f"\n\n(LLM request failed: {exc})",
            "provider": prov,
            "model": model,
            "offline_fallback": True,
            "error": str(exc),
            "audit_markdown": audit_md,
        }
