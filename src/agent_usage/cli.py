from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from . import __version__
from .advisor import ask_usage_assistant, build_audit_markdown, evaluate_budget_check, simulate_model_savings
from .aggregator import aggregate_events, compute_detected_agents
from .config import (
    AGENT_LABELS,
    AGENT_ORDER,
    CACHE_DIR,
    CONFIG_FILE,
    DEVIN_DB,
    INDEX_DB,
    LOG_FILE,
    PID_FILE,
    PRICING_CACHE_FILE,
    fmt_kmb,
    load_config,
    update_pricing_from_litellm,
)
from .demo import generate_demo_dataset
from .mcp import build_mcp_client_configs, serve_mcp_stdio
from .parsers import load_all_events_cached
from .server import launch_web_dashboard
from .setup import setup_claude_integration, setup_mcp_clients


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_pid_info() -> tuple[int, int] | None:
    if not PID_FILE.exists():
        return None
    try:
        data = json.loads(PID_FILE.read_text(encoding="utf-8"))
        pid = int(data.get("pid") or 0)
        port = int(data.get("port") or 8765)
    except Exception:
        return None
    if pid > 0 and _is_pid_alive(pid):
        return pid, port
    try:
        PID_FILE.unlink()
    except OSError:
        pass
    return None


def build_summary_payload(
    devin_db: Path,
    preset: str = "month",
    start_str: str | None = None,
    end_str: str | None = None,
    agent_filter: str | None = None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
) -> dict:
    if preloaded is not None:
        evs, titles, cfg = preloaded
    else:
        evs, titles, _, _ = load_all_events_cached(devin_db, force_refresh=False)
        cfg = load_config()
    ts_idx = [e[0] for e in evs]
    detected = compute_detected_agents(evs)
    return aggregate_events(evs, ts_idx, titles, preset, start_str, end_str, None, agent_filter, None, cfg, None, detected)


def _print_summary(d: dict, as_json: bool = False):
    if as_json:
        compact = {k: v for k, v in d.items() if k not in ("calendar", "chart_model", "chart_agent")}
        print(json.dumps(compact, ensure_ascii=False, indent=2))
        return

    hit_pct = (d["cache_read_tokens"] / d["in_tokens"] * 100) if d["in_tokens"] else 0.0
    print(f"⚡ Agent Usage Summary [{d['label']}] ({d['compute_ms']:.1f} ms)")
    print(
        f"  Total: {fmt_kmb(d['total_tokens'])} "
        f"(Uncached {fmt_kmb(d['in_uncached_tokens'])} · Cache {fmt_kmb(d['cache_read_tokens'])} [{hit_pct:.1f}%] · Out {fmt_kmb(d['out_tokens'])})"
    )
    print(
        f"  Sessions {d['sessions']} · Turns {d['turns']} · Est ${d['est_cost']:.2f} "
        f"(Measured ${d['cost_exact']:.2f} + Est ${d['cost_est']:.2f} · Cache saved ~${d['cache_saved_cost']:.2f})"
    )
    r5 = d.get("rolling_5h") or {}
    if r5.get("turns_5h"):
        rst = f" · reset in {r5['reset_in_min']}m" if r5.get("reset_in_min") is not None else ""
        p90_txt = f" ({r5['p90_pct']:.0f}% of P90)" if r5.get("p90_pct") is not None else ""
        print(f"  5h Window: {fmt_kmb(r5['tokens_5h'])} · {r5['turns_5h']} turns · ~${r5['cost_5h']:.2f}{p90_txt}{rst}")
    br = d.get("burn_rate")
    if br:
        bud_txt = ""
        if br["budget_usd"] > 0:
            bud_txt = f" | Budget ${br['budget_usd']:.0f}: {br['budget_used_pct']:.1f}% used (proj {br['budget_proj_pct']:.0f}%)"
        print(
            f"  Pace: ${br['daily_avg_cost']:.2f}/day · Projected ${br['projected_cost']:.2f} "
            f"({fmt_kmb(br['projected_tokens'])}){bud_txt}"
        )
    if d.get("subscription_roi"):
        roi_str = " · ".join(f"{r['label']} {r['roi_x']}x (${r['api_equiv_usd']:.0f}/${r['sub_usd']:.0f})" for r in d["subscription_roi"])
        print(f"  Subscription ROI: {roi_str}")
    if d["agents"]:
        print("  By Agent:")
        for row in d["agents"]:
            lbl = AGENT_LABELS.get(row[0], row[0])
            print(f"    - {lbl:<20} {fmt_kmb(row[5]):>8} | {row[1]:>5} turns | ~${row[8]:.2f}")
    if d["projects"]:
        print("  Top Workspaces:")
        for row in d["projects"][:3]:
            print(f"    - {row[0]:<48} {fmt_kmb(row[6]):>8} | ~${row[7]:.2f}")


def _print_statusline(
    devin_db: Path,
    preset: str,
    agent_filter: str | None,
    preloaded: tuple[list[tuple], dict[str, str], dict] | None = None,
):
    d = build_summary_payload(devin_db, preset, None, None, agent_filter, preloaded=preloaded)
    print(f"⚡ {fmt_kmb(d['total_tokens'])} · ~${d['est_cost']:.2f} ({d['label']})")


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        prog="agent-usage",
        description="Local-first unified token usage & cost dashboard across AI coding agents",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-r", "--range", default="month", choices=["today", "week", "month", "7d", "30d", "all", "custom"])
    parser.add_argument("--from", dest="start_date", help="Custom start date (YYYY-MM-DD)")
    parser.add_argument("--to", dest="end_date", help="Custom end date (YYYY-MM-DD)")
    parser.add_argument("-a", "--agent", choices=AGENT_ORDER, help="Filter by agent")
    parser.add_argument("-w", "--web", action="store_true", help="Launch Web Dashboard (default action)")
    parser.add_argument("--summary", action="store_true", help="Print usage summary in terminal")
    parser.add_argument("--json", action="store_true", help="Output summary/diagnostics/mcp-config/check as JSON")
    parser.add_argument("--format", choices=["text", "json", "md"], help="Output format for --summary or --savings")
    parser.add_argument("--statusline", action="store_true", help="Print compact 1-line summary for shell/agent statuslines")
    parser.add_argument("--savings", action="store_true", help="Simulate lightweight-turn model routing savings")
    parser.add_argument("--check", action="store_true", help="Exit 2 when budget, 5h P90, or cost thresholds are exceeded")
    parser.add_argument("--budget-pct", type=float, default=None, help="Monthly budget percentage alert threshold for --check")
    parser.add_argument("--p90-pct", type=float, default=None, help="5-hour P90 percentage alert threshold for --check")
    parser.add_argument("--cost-usd", type=float, default=None, help="Spend USD alert threshold for --check")
    parser.add_argument("--quiet", action="store_true", help="Only print warnings when --check detects an alert")
    parser.add_argument("--ask", metavar="QUESTION", help="Ask the built-in AI/offline cost assistant about your usage")
    parser.add_argument("--mcp", action="store_true", help="Run zero-dependency MCP server over stdio")
    parser.add_argument("--mcp-config", action="store_true", help="Print ready-to-use MCP configuration for AI coding agents")
    parser.add_argument("--setup", choices=["mcp", "statusline", "hook"], help="Safely wire agent-usage into local coding agent configs")
    parser.add_argument("--target", default="auto", choices=["auto", "claude", "codex", "cursor", "antigravity", "all"], help="Target client for --setup mcp")
    parser.add_argument("--dry-run", action="store_true", help="Preview --setup changes without writing files")
    parser.add_argument("--uninstall", action="store_true", help="Remove integration configured by --setup")
    parser.add_argument("--diag", action="store_true", help="Show detected agents, turn counts, and load timing")
    parser.add_argument("--rebuild", action="store_true", help="Ignore SQLite index cache and rebuild all local logs")
    parser.add_argument("--update-pricing", action="store_true", help="Fetch latest LiteLLM public pricing table into local cache")
    parser.add_argument("--daemon", action="store_true", help="Start Web Dashboard in background (POSIX)")
    parser.add_argument("--status", action="store_true", help="Check background daemon status")
    parser.add_argument("--stop", action="store_true", help="Stop background daemon")
    parser.add_argument("--port", type=int, default=8765, help="Web port (default: 8765)")
    parser.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    parser.add_argument("--demo", action="store_true", help="Run with built-in sanitized synthetic demo dataset (no local logs needed)")
    parser.add_argument("--db", type=Path, default=DEVIN_DB, help="Custom Devin sessions.db path")
    args = parser.parse_args(argv)
    demo_preloaded = generate_demo_dataset() if args.demo else None

    if args.update_pricing:
        try:
            count = update_pricing_from_litellm()
            print(f"✓ Updated local pricing cache ({count} models from LiteLLM)")
        except Exception as exc:
            print(f"✗ Failed to update pricing cache: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    if args.status:
        info = _read_pid_info()
        if info:
            print(f"● agent-usage running in background: http://127.0.0.1:{info[1]} (PID {info[0]})")
        else:
            print("○ agent-usage background server is not running")
        return

    if args.stop:
        info = _read_pid_info()
        if not info:
            print("○ No running background server")
            return
        pid, port = info
        if os.name == "nt":
            print(f"✗ Automatic --stop via SIGTERM is POSIX-only; terminate PID {pid} manually.")
            return
        try:
            os.kill(pid, signal.SIGTERM)
            for _ in range(20):
                time.sleep(0.1)
                if not _is_pid_alive(pid):
                    break
            print(f"✓ Stopped background server (PID {pid}, port {port})")
        except OSError as exc:
            print(f"Failed to stop daemon: {exc}")
        finally:
            try:
                PID_FILE.unlink()
            except OSError:
                pass
        return

    if args.daemon:
        if os.name == "nt":
            print("✗ --daemon mode is supported on macOS/Linux; run `agent-usage` directly on Windows.")
            return
        info = _read_pid_info()
        if info:
            print(f"● agent-usage already running: http://127.0.0.1:{info[1]} (PID {info[0]})")
            if not args.no_open:
                webbrowser.open(f"http://127.0.0.1:{info[1]}")
            return
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        src_root = str(Path(__file__).resolve().parents[1])
        env = dict(os.environ)
        env["PYTHONPATH"] = src_root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        cmd = [sys.executable, "-m", "agent_usage", "--port", str(args.port), "--no-open", "--db", str(args.db)]
        with open(LOG_FILE, "ab") as log_f:
            proc = subprocess.Popen(cmd, stdout=log_f, stderr=log_f, stdin=subprocess.DEVNULL, start_new_session=True, env=env)
        time.sleep(0.4)
        if proc.poll() is not None:
            print(f"✗ Failed to start background server (port {args.port} may be in use); see {LOG_FILE}")
            return
        PID_FILE.write_text(json.dumps({"pid": proc.pid, "port": args.port}), encoding="utf-8")
        print(f"⚡ Agent Usage background server started: http://127.0.0.1:{args.port} (PID {proc.pid})")
        if not args.no_open:
            webbrowser.open(f"http://127.0.0.1:{args.port}")
        return

    if args.mcp:
        serve_mcp_stdio(args.db)
        return

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    if args.setup:
        results = (
            setup_mcp_clients(target=args.target, uninstall=args.uninstall, dry_run=args.dry_run)
            if args.setup == "mcp"
            else [setup_claude_integration(args.setup, uninstall=args.uninstall, dry_run=args.dry_run)]
        )
        if args.json or args.format == "json":
            print(json.dumps({"setup": args.setup, "dry_run": args.dry_run, "results": results}, ensure_ascii=False, indent=2))
        else:
            prefix = "[dry-run] " if args.dry_run else ""
            for r in results:
                extra = f" ({r['detail']})" if r.get("detail") else ""
                print(f"{prefix}{r['target']:<14} -> {r['status']:<16} {r['path']}{extra}")
        return

    if args.mcp_config:
        cfg_out = build_mcp_client_configs()
        cfg_out["streamable_http_url"] = f"http://127.0.0.1:{args.port}/mcp"
        if args.json or args.format == "json":
            print(json.dumps(cfg_out, ensure_ascii=False, indent=2))
            return
        print("Claude Code:")
        print(f"  {cfg_out['claude_code_cli']}")
        print("\nCodex CLI:")
        print(f"  {cfg_out['codex_cli']}")
        print("\nCursor / Antigravity / Claude Desktop (mcpServers JSON):")
        print(json.dumps(cfg_out["mcp_servers_json"], ensure_ascii=False, indent=2))
        print(f"\nStreamable HTTP MCP (when Web Dashboard runs): {cfg_out['streamable_http_url']}")
        return

    if args.check:
        res = evaluate_budget_check(
            args.db,
            budget_pct_thresh=args.budget_pct,
            p90_pct_thresh=args.p90_pct,
            cost_usd_thresh=args.cost_usd,
            preset=args.range,
            agent_filter=args.agent,
            preloaded=demo_preloaded,
        )
        if args.json or args.format == "json":
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["alerts"]:
            for alert in res["alerts"]:
                print(f"⚠ agent-usage: {alert}", file=sys.stderr if args.quiet else sys.stdout)
        elif not args.quiet:
            print(f"✓ OK [{res['window_label']}]: ${res['est_cost_usd']:.2f} ({fmt_kmb(res['total_tokens'])})")
        if not res["ok"]:
            sys.exit(2)
        return

    if args.savings:
        if demo_preloaded is not None:
            evs, _, cfg = demo_preloaded
        else:
            evs, _, _, _ = load_all_events_cached(args.db, force_refresh=args.rebuild)
            cfg = load_config()
        ts_idx = [e[0] for e in evs]
        sav = simulate_model_savings(evs, ts_idx, cfg.get("model_rates") or {}, args.range, args.start_date, args.end_date, args.agent)
        if args.json or args.format == "json":
            print(json.dumps(sav, ensure_ascii=False, indent=2))
        elif args.format == "md":
            print(f"## Model Routing Savings [{sav['window_label']}]\n")
            print(f"- **Est. Savings**: `${sav['est_savings_usd']:.2f}` ({sav['total_candidate_turns']}/{sav['window_turns']} turns, {sav['candidate_pct_of_turns']}%)")
            for rec in sav["recommendations"]:
                print(f"- `{rec['from_model']}` -> `{rec['to_model']}` ({rec['candidate_turns']} turns): save `${rec['est_savings_usd']:.2f}`")
        else:
            print(f"⚡ Routing Savings [{sav['window_label']}]: ~${sav['est_savings_usd']:.2f} ({sav['total_candidate_turns']}/{sav['window_turns']} lightweight turns)")
            for rec in sav["recommendations"]:
                print(f"  - {rec['agent_label']}: {rec['from_model']} -> {rec['to_model']} ({rec['candidate_turns']} turns) · save ~${rec['est_savings_usd']:.2f}")
            if not sav["recommendations"]:
                print("  (no significant routing savings candidates in this window)")
        return

    if args.ask:
        res = ask_usage_assistant(args.ask, args.db, args.range, args.agent, preloaded=demo_preloaded)
        if args.json or args.format == "json":
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"[{res['provider']} · {res['model']}]\n{res['answer']}")
        return

    if args.diag:
        if demo_preloaded is not None:
            evs, titles, _ = demo_preloaded
            ms = 0.0
        else:
            evs, titles, ms, _ = load_all_events_cached(args.db, force_refresh=args.rebuild)
        if args.json:
            agents_diag = []
            for ag_key in AGENT_ORDER:
                sub = [e for e in evs if e[1] == ag_key]
                if not sub:
                    continue
                unc = sum(e[5] for e in sub)
                crd = sum(e[6] for e in sub)
                out = sum(e[7] for e in sub)
                agents_diag.append(
                    {
                        "agent": ag_key,
                        "label": AGENT_LABELS[ag_key],
                        "turns": len(sub),
                        "in_uncached_tokens": unc,
                        "cache_read_tokens": crd,
                        "out_tokens": out,
                        "total_tokens": unc + crd + out,
                    }
                )
            print(
                json.dumps(
                    {
                        "version": __version__,
                        "load_ms": round(ms, 2),
                        "sessions": len(titles),
                        "events": len(evs),
                        "detected_agents": agents_diag,
                        "config_file": str(CONFIG_FILE),
                        "index_db": str(INDEX_DB),
                        "pricing_cache": str(PRICING_CACHE_FILE),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        print(f"⚡ Load time: {ms:.1f} ms (Session titles: {len(titles)}, Events: {len(evs)})")
        found_any = False
        for ag_key in AGENT_ORDER:
            sub = [e for e in evs if e[1] == ag_key]
            if not sub:
                continue
            found_any = True
            label = AGENT_LABELS[ag_key]
            unc = sum(e[5] for e in sub)
            crd = sum(e[6] for e in sub)
            out = sum(e[7] for e in sub)
            print(f"  {label:<22} Turns: {len(sub):>6} | Total: {fmt_kmb(unc + crd + out):>7} (Uncached {fmt_kmb(unc)}, Cache {fmt_kmb(crd)}, Out {fmt_kmb(out)})")
        if not found_any:
            print("  (no local agent logs detected)")
        return

    if args.statusline:
        _print_statusline(args.db, args.range, args.agent, preloaded=demo_preloaded)
        return

    if args.summary or args.json or args.format in ("json", "md"):
        if args.format == "md":
            print(build_audit_markdown(args.db, args.range, args.start_date, args.end_date, args.agent, preloaded=demo_preloaded), end="")
            return
        d = build_summary_payload(args.db, args.range, args.start_date, args.end_date, args.agent, preloaded=demo_preloaded)
        _print_summary(d, as_json=(args.json or args.format == "json"))
        return

    if demo_preloaded is not None:
        launch_web_dashboard(
            args.db,
            port=args.port,
            open_browser=not args.no_open,
            background=False,
            preloaded_events=demo_preloaded[0],
            preloaded_titles=demo_preloaded[1],
            preloaded_config=demo_preloaded[2],
        )
        return

    launch_web_dashboard(args.db, port=args.port, open_browser=not args.no_open, background=False)
