from __future__ import annotations

import csv
import datetime as dt
import gzip
import http.server
import io
import json
import re
import threading
import webbrowser
from importlib import resources
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .advisor import ask_usage_assistant, build_audit_markdown, detect_llm_backend, simulate_model_savings
from .aggregator import aggregate_events, compute_detected_agents, query_events
from .card import render_share_svg
from .config import load_config, safe_int, save_config
from .mcp import PROMPTS, RESOURCES, TOOL_DEFINITIONS, handle_jsonrpc_message
from .store import read_cached_index, sync_all_events


def _load_static_asset(filename: str) -> bytes | None:
    try:
        return resources.files("agent_usage").joinpath(f"static/{filename}").read_bytes()
    except Exception:
        fallback = Path(__file__).with_name("static") / filename
        if fallback.exists():
            return fallback.read_bytes()
    return None


def _is_loopback_hostname(raw_host: str | None) -> bool:
    if not raw_host:
        return True
    h = raw_host.strip().lower()
    if h.startswith("["):
        end = h.find("]")
        h = h[1:end] if end != -1 else h
    elif ":" in h and h.count(":") == 1:
        h = h.split(":", 1)[0]
    return h in ("127.0.0.1", "localhost", "::1")


def _is_loopback_origin(origin: str | None) -> bool:
    if not origin:
        return True
    try:
        parsed = urlparse(origin.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    return parsed.hostname.lower() in ("127.0.0.1", "localhost", "::1")


def create_server(
    devin_db: Path,
    port: int = 8765,
    host: str = "127.0.0.1",
    enable_sync: bool = True,
    preloaded_events: list[tuple] | None = None,
    preloaded_titles: dict[str, str] | None = None,
    config_file: Path | None = None,
    index_db: Path | None = None,
    preloaded_config: dict | None = None,
):
    """Build configured FastServer instance and stop_evt (useful for runtime and tests)."""
    rev_cond = threading.Condition()
    in_memory_only = preloaded_config is not None
    state = {
        "events": list(preloaded_events or []),
        "ts_index": [e[0] for e in (preloaded_events or [])],
        "titles": dict(preloaded_titles or {}),
        "detected": compute_detected_agents(preloaded_events or []) if preloaded_events is not None else [],
        "config": dict(preloaded_config) if preloaded_config is not None else load_config(config_file),
        "resp_cache": {},
        "events_cache": {},
        "revision": 1,
        "lock": threading.Lock(),
        "sync_lock": threading.Lock(),
    }

    if enable_sync and preloaded_events is None:
        cached_evs, cached_titles = read_cached_index(index_db)
        if cached_evs:
            state["events"] = cached_evs
            state["ts_index"] = [e[0] for e in cached_evs]
            state["titles"] = cached_titles
            state["detected"] = compute_detected_agents(cached_evs)

    def _bump_revision():
        with rev_cond:
            state["revision"] += 1
            rev_cond.notify_all()

    def bg_sync():
        if not enable_sync:
            return
        with state["sync_lock"]:
            fresh_evs, fresh_titles, _, changed = sync_all_events(devin_db, force_refresh=False, index_db=index_db)
            if changed or not state["events"]:
                ts_idx = [e[0] for e in fresh_evs]
                detected = compute_detected_agents(fresh_evs)
                with state["lock"]:
                    state["events"] = fresh_evs
                    state["ts_index"] = ts_idx
                    state["titles"] = fresh_titles
                    state["detected"] = detected
                    state["resp_cache"].clear()
                    state["events_cache"].clear()
                _bump_revision()

    if enable_sync:
        if not state["events"]:
            bg_sync()
        else:
            threading.Thread(target=bg_sync, daemon=True).start()

    stop_evt = threading.Event()
    if enable_sync:
        def _periodic_watcher():
            while not stop_evt.wait(6.0):
                try:
                    bg_sync()
                except Exception:
                    pass

        threading.Thread(target=_periodic_watcher, daemon=True).start()

    html_bytes = _load_static_asset("index.html") or b"<h1>Missing agent_usage/static/index.html</h1>"
    css_bytes = _load_static_asset("styles.css") or b""
    js_bytes = _load_static_asset("app.js") or b""

    class Handler(http.server.BaseHTTPRequestHandler):
        def _reject_unless_local(self, check_origin: bool = False) -> bool:
            if not _is_loopback_hostname(self.headers.get("Host")):
                self._send_json({"error": "Forbidden Host header"}, status=403)
                return True
            if check_origin and not _is_loopback_origin(self.headers.get("Origin")):
                self._send_json({"error": "Forbidden Origin header"}, status=403)
                return True
            return False
        def _send_bytes(self, body: bytes, content_type: str, extra_headers: dict[str, str] | None = None, status: int = 200):
            ae = (self.headers.get("Accept-Encoding") or "").lower()
            use_gzip = "gzip" in ae and len(body) >= 512
            out = gzip.compress(body, compresslevel=5) if use_gzip else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            if use_gzip:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            if extra_headers:
                for hk, hv in extra_headers.items():
                    self.send_header(hk, hv)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def _send_json(self, obj: dict | list | bytes, status: int = 200):
            body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._send_bytes(body, "application/json; charset=utf-8", status=status)

        def _get_payload_bytes(self, qs: dict, force_refresh: bool = False) -> tuple[bytes, dict | None]:
            agent = qs.get("agent", [""])[0] or None
            rng = qs.get("range", ["month"])[0] or "month"
            d_from = qs.get("from", [""])[0] or None
            d_to = qs.get("to", [""])[0] or None
            project = qs.get("project", [""])[0] or None
            session = qs.get("session", [""])[0] or None
            mwt_raw = qs.get("merge_wt", [""])[0]
            today_key = dt.date.today().isoformat()

            if force_refresh:
                bg_sync()

            with state["lock"]:
                cfg = state["config"]
                merge_wt = cfg["merge_worktrees"] if mwt_raw == "" else (mwt_raw == "1")
                ckey = (today_key, agent, rng, d_from, d_to, project, session, merge_wt)
                cached_body = state["resp_cache"].get(ckey)
                evs_ref = state["events"]
                ts_ref = state["ts_index"]
                titles_ref = state["titles"]
                detected_ref = state["detected"]

            if cached_body is None:
                payload = aggregate_events(
                    evs_ref, ts_ref, titles_ref, rng, d_from, d_to,
                    project, agent, session, cfg, merge_wt, detected_ref,
                )
                cached_body = json.dumps(payload).encode("utf-8")
                with state["lock"]:
                    state["resp_cache"][ckey] = cached_body
                return cached_body, payload
            return cached_body, None

        def _get_matched_events(self, qs: dict) -> list[tuple]:
            agent = qs.get("agent", [""])[0] or None
            rng = qs.get("range", ["month"])[0] or "month"
            d_from = qs.get("from", [""])[0] or None
            d_to = qs.get("to", [""])[0] or None
            project = qs.get("project", [""])[0] or None
            session = qs.get("session", [""])[0] or None
            date_str = qs.get("date", [""])[0] or None
            q_str = qs.get("q", [""])[0] or None
            mwt_raw = qs.get("merge_wt", [""])[0]
            today_key = dt.date.today().isoformat()

            with state["lock"]:
                cfg = state["config"]
                merge_wt = cfg["merge_worktrees"] if mwt_raw == "" else (mwt_raw == "1")
                ekey = (today_key, agent, rng, d_from, d_to, project, session, date_str, q_str, merge_wt)
                cached = state["events_cache"].get(ekey)
                if cached is not None:
                    return cached
                evs_ref = state["events"]
                ts_ref = state["ts_index"]

            matched = query_events(evs_ref, ts_ref, rng, d_from, d_to, project, agent, date_str, q_str, session, merge_wt)
            with state["lock"]:
                if len(state["events_cache"]) >= 32:
                    state["events_cache"].clear()
                state["events_cache"][ekey] = matched
            return matched

        def _build_in_memory_bundle(self, qs: dict) -> tuple[dict, dict, dict]:
            agent = qs.get("agent", [""])[0] or None
            rng = qs.get("range", ["month"])[0] or "month"
            d_from = qs.get("from", [""])[0] or None
            d_to = qs.get("to", [""])[0] or None
            mwt_raw = qs.get("merge_wt", [""])[0]
            with state["lock"]:
                cfg = state["config"]
                merge_wt = cfg["merge_worktrees"] if mwt_raw == "" else (mwt_raw == "1")
                evs_ref = state["events"]
                ts_ref = state["ts_index"]
                titles_ref = state["titles"]
                detected_ref = state["detected"]
            d = aggregate_events(
                evs_ref, ts_ref, titles_ref, rng, d_from, d_to,
                None, agent, None, cfg, merge_wt, detected_ref,
            )
            sav = simulate_model_savings(evs_ref, ts_ref, cfg.get("model_rates") or {}, rng, d_from, d_to, agent)
            return d, sav, cfg

        def do_POST(self):
            if self._reject_unless_local(check_origin=True):
                return
            parsed = urlparse(self.path)
            if parsed.path == "/mcp":
                try:
                    clen = safe_int(self.headers.get("Content-Length"), 0, 0, 1_048_576)
                    raw = self.rfile.read(clen) if clen > 0 else b""
                    msg = json.loads(raw.decode("utf-8"))
                except Exception as exc:
                    self._send_json({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}, status=400)
                    return
                if isinstance(msg, list):
                    replies = [r for item in msg if (r := handle_jsonrpc_message(item, devin_db)) is not None]
                    if not replies:
                        self.send_response(202)
                        self.end_headers()
                        return
                    self._send_json(replies)
                    return
                resp = handle_jsonrpc_message(msg, devin_db)
                if resp is None:
                    self.send_response(202)
                    self.end_headers()
                    return
                self._send_json(resp)
                return

            if parsed.path == "/api/ask":
                try:
                    clen = safe_int(self.headers.get("Content-Length"), 0, 0, 32768)
                    raw = self.rfile.read(clen) if clen > 0 else b"{}"
                    body = json.loads(raw.decode("utf-8"))
                    if not isinstance(body, dict):
                        body = {}
                except Exception:
                    self.send_error(400)
                    return
                question = str(body.get("question") or "").strip() or "Summarize my AI usage and cost optimization opportunities."
                rng = str(body.get("range") or "month")
                agent = body.get("agent") or None
                d, sav, cfg = self._build_in_memory_bundle({"range": [rng], "agent": [agent or ""]})
                res = ask_usage_assistant(question, devin_db, rng, agent, cfg=cfg, bundle=(d, sav))
                self._send_json(res)
                return

            if parsed.path != "/api/config":
                self.send_error(404)
                return
            try:
                clen = safe_int(self.headers.get("Content-Length"), 0, 0, 16384)
                raw = self.rfile.read(clen) if clen > 0 else b"{}"
                patch = json.loads(raw.decode("utf-8"))
                if not isinstance(patch, dict):
                    patch = {}
            except Exception:
                self.send_error(400)
                return
            if in_memory_only:
                cur = dict(state["config"])
                if "monthly_budget_usd" in patch:
                    try:
                        cur["monthly_budget_usd"] = max(0.0, round(float(patch["monthly_budget_usd"]), 2))
                    except (TypeError, ValueError):
                        pass
                if "merge_worktrees" in patch:
                    cur["merge_worktrees"] = bool(patch["merge_worktrees"])
                if isinstance(patch.get("display_name"), str):
                    cur["display_name"] = patch["display_name"].strip()[:64]
                if isinstance(patch.get("subscriptions"), dict):
                    subs = dict(cur.get("subscriptions") or {})
                    for k, v in patch["subscriptions"].items():
                        try:
                            fv = round(float(v), 2)
                            if fv > 0:
                                subs[str(k).strip().lower()] = fv
                            else:
                                subs.pop(str(k).strip().lower(), None)
                        except (TypeError, ValueError):
                            pass
                    cur["subscriptions"] = subs
                new_cfg = cur
            else:
                new_cfg = save_config(patch, config_file)
            with state["lock"]:
                state["config"] = new_cfg
                state["resp_cache"].clear()
                state["events_cache"].clear()
            _bump_revision()
            self._send_json(new_cfg)

        def do_GET(self):
            if self._reject_unless_local(check_origin=False):
                return
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)

            if parsed.path == "/static/styles.css":
                self._send_bytes(css_bytes, "text/css; charset=utf-8", {"Cache-Control": "no-store"})
            elif parsed.path == "/static/app.js":
                self._send_bytes(js_bytes, "application/javascript; charset=utf-8", {"Cache-Control": "no-store"})
            elif parsed.path == "/api/config":
                with state["lock"]:
                    cfg = state["config"]
                self._send_json(cfg)

            elif parsed.path == "/api/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                last_rev = state["revision"]
                try:
                    self.wfile.write(f"data: {json.dumps({'rev': last_rev})}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    while not stop_evt.is_set():
                        with rev_cond:
                            rev_cond.wait(timeout=15.0)
                            cur_rev = state["revision"]
                        if stop_evt.is_set():
                            break
                        if cur_rev != last_rev:
                            last_rev = cur_rev
                            self.wfile.write(f"data: {json.dumps({'rev': cur_rev})}\n\n".encode("utf-8"))
                        else:
                            self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

            elif parsed.path == "/api/data":
                body_bytes, _ = self._get_payload_bytes(qs, force_refresh=(qs.get("refresh", ["0"])[0] == "1"))
                self._send_json(body_bytes)

            elif parsed.path == "/api/audit":
                d, sav, cfg = self._build_in_memory_bundle(qs)
                rng = qs.get("range", ["month"])[0] or "month"
                agent = qs.get("agent", [""])[0] or None
                md = build_audit_markdown(devin_db, rng, None, None, agent, bundle=(d, sav))
                if qs.get("format", ["json"])[0] == "md":
                    self._send_bytes(md.encode("utf-8"), "text/markdown; charset=utf-8", {"Cache-Control": "no-store"})
                    return
                backend = detect_llm_backend(cfg)
                self._send_json({
                    "window_label": d["label"],
                    "est_cost_usd": d["est_cost"],
                    "savings": sav,
                    "llm_backend": {"provider": backend["provider"], "model": backend["model"]} if backend else None,
                    "audit_markdown": md,
                })

            elif parsed.path == "/mcp":
                self._send_json({
                    "name": "agent-usage",
                    "transport": "streamable-http",
                    "endpoint": "/mcp",
                    "tools": [t["name"] for t in TOOL_DEFINITIONS],
                    "prompts": [p["name"] for p in PROMPTS],
                    "resources": [r["uri"] for r in RESOURCES],
                })

            elif parsed.path == "/api/share.svg":
                body_bytes, payload_obj = self._get_payload_bytes(qs, force_refresh=False)
                d = payload_obj if payload_obj is not None else json.loads(body_bytes.decode("utf-8"))
                theme = qs.get("theme", ["light"])[0]
                lang = qs.get("lang", ["en"])[0]
                agent = qs.get("agent", [""])[0] or None
                svg = render_share_svg(d, theme=theme, lang=lang, agent_filter=agent).encode("utf-8")
                headers = {"Cache-Control": "no-store"}
                if qs.get("dl", ["0"])[0] == "1":
                    headers["Content-Disposition"] = 'attachment; filename="agent-usage-card.svg"'
                self._send_bytes(svg, "image/svg+xml; charset=utf-8", headers)

            elif parsed.path == "/api/events":
                offset = safe_int(qs.get("offset", ["0"])[0], 0, 0, 10_000_000)
                limit = safe_int(qs.get("limit", ["80"])[0], 80, 1, 500)
                matched = self._get_matched_events(qs)
                page_rows = [
                    [
                        dt.datetime.fromtimestamp(e[0]).astimezone().strftime("%Y-%m-%d %H:%M"),
                        e[1], e[2], e[3], e[4], e[5], e[6], e[7], e[8],
                    ]
                    for e in matched[offset : offset + limit]
                ]
                self._send_json({"total": len(matched), "offset": offset, "limit": limit, "events": page_rows})

            elif parsed.path == "/api/export.csv":
                rng = qs.get("range", ["month"])[0] or "month"
                date_str = qs.get("date", [""])[0] or None
                matched = self._get_matched_events(qs)
                buf = io.StringIO()
                buf.write("\ufeff")
                writer = csv.writer(buf)
                writer.writerow(["Time", "Agent", "Model", "Workspace", "Uncached Input", "Cache Read", "Output", "Total", "Source"])
                for e in matched:
                    writer.writerow([
                        dt.datetime.fromtimestamp(e[0]).astimezone().strftime("%Y-%m-%d %H:%M"),
                        e[1], e[2], e[3], e[4], e[5], e[6], e[7],
                        "Estimated" if e[8] else "Measured",
                    ])
                body = buf.getvalue().encode("utf-8")
                safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", str(date_str or rng))
                self._send_bytes(
                    body,
                    "text/csv; charset=utf-8",
                    {"Content-Disposition": f'attachment; filename="agent-usage-{safe_name}.csv"'},
                )

            else:
                self._send_bytes(html_bytes, "text/html; charset=utf-8", {"Cache-Control": "no-store"})

        def log_message(self, format, *args):
            pass

    class FastServer(http.server.ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True

    server = FastServer((host, port), Handler)
    server._au_rev_cond = rev_cond  # expose condition so shutdown wakes SSE sleepers promptly
    return server, stop_evt


def launch_web_dashboard(
    devin_db: Path,
    port: int = 8765,
    open_browser: bool = True,
    background: bool = False,
    preloaded_events: list[tuple] | None = None,
    preloaded_titles: dict[str, str] | None = None,
    preloaded_config: dict | None = None,
):
    try:
        server, stop_evt = create_server(
            devin_db,
            port=port,
            enable_sync=(preloaded_events is None),
            preloaded_events=preloaded_events,
            preloaded_titles=preloaded_titles,
            preloaded_config=preloaded_config,
        )
    except OSError:
        if open_browser:
            webbrowser.open(f"http://127.0.0.1:{port}")
        return

    url = f"http://127.0.0.1:{port}"
    if background:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        if open_browser:
            webbrowser.open(url)
    else:
        print(f"⚡ Agent Usage Web Dashboard running at {url} (Ctrl+C to stop)")
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            stop_evt.set()
            cond = getattr(server, "_au_rev_cond", None)
            if cond is not None:
                with cond:
                    cond.notify_all()
            server.shutdown()
        finally:
            stop_evt.set()
            cond = getattr(server, "_au_rev_cond", None)
            if cond is not None:
                with cond:
                    cond.notify_all()
