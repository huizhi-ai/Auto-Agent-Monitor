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
from .mcp import build_mcp_client_configs, serve_mcp_stdio
from .parsers import load_all_events_cached
from .server import launch_web_dashboard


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
) -> dict:
    evs, titles, _, _ = load_all_events_cached(devin_db, force_refresh=False)
    ts_idx = [e[0] for e in evs]
    cfg = load_config()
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


def _print_statusline(devin_db: Path, preset: str, agent_filter: str | None):
    d = build_summary_payload(devin_db, preset, None, None, agent_filter)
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
    parser.add_argument("--json", action="store_true", help="Output summary/diagnostics/mcp-config as JSON")
    parser.add_argument("--statusline", action="store_true", help="Print compact 1-line summary for shell/agent statuslines")
    parser.add_argument("--mcp", action="store_true", help="Run zero-dependency MCP server over stdio")
    parser.add_argument("--mcp-config", action="store_true", help="Print ready-to-use MCP configuration for AI coding agents")
    parser.add_argument("--diag", action="store_true", help="Show detected agents, turn counts, and load timing")
    parser.add_argument("--rebuild", action="store_true", help="Ignore SQLite index cache and rebuild all local logs")
    parser.add_argument("--update-pricing", action="store_true", help="Fetch latest LiteLLM public pricing table into local cache")
    parser.add_argument("--daemon", action="store_true", help="Start Web Dashboard in background (POSIX)")
    parser.add_argument("--status", action="store_true", help="Check background daemon status")
    parser.add_argument("--stop", action="store_true", help="Stop background daemon")
    parser.add_argument("--port", type=int, default=8765, help="Web port (default: 8765)")
    parser.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    parser.add_argument("--db", type=Path, default=DEVIN_DB, help="Custom Devin sessions.db path")
    args = parser.parse_args(argv)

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

    if args.mcp_config:
        cfg_out = build_mcp_client_configs()
        if args.json:
            print(json.dumps(cfg_out, ensure_ascii=False, indent=2))
            return
        print("Claude Code:")
        print(f"  {cfg_out['claude_code_cli']}")
        print("\nCodex CLI:")
        print(f"  {cfg_out['codex_cli']}")
        print("\nCursor / Antigravity / Claude Desktop (mcpServers JSON):")
        print(json.dumps(cfg_out["mcp_servers_json"], ensure_ascii=False, indent=2))
        return

    if args.diag:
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
        _print_statusline(args.db, args.range, args.agent)
        return

    if args.summary or args.json:
        d = build_summary_payload(args.db, args.range, args.start_date, args.end_date, args.agent)
        _print_summary(d, as_json=args.json)
        return

    launch_web_dashboard(args.db, port=args.port, open_browser=not args.no_open, background=False)
