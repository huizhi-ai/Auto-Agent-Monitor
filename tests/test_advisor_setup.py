from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_usage.adapters.aider import parse_aider_file
from agent_usage.adapters.cline import parse_cline_file
from agent_usage.advisor import (
    ask_usage_assistant,
    build_audit_markdown,
    evaluate_budget_check,
    simulate_model_savings,
)
from agent_usage.demo import generate_demo_dataset
from agent_usage.server import create_server
from agent_usage.setup import setup_claude_integration, setup_mcp_clients


def _sample_events():
    now = time.time()
    events = sorted(
        [
            (now - 7200, "claude", "claude-opus-4-6", "s1", "/tmp/proj", 2000, 12000, 180, False),
            (now - 3600, "claude", "claude-opus-4-6", "s1", "/tmp/proj", 1800, 10000, 160, False),
            (now - 1800, "codex", "gpt-5.3-codex", "s2", "/tmp/proj", 3000, 15000, 200, False),
            (now - 900, "claude", "claude-opus-4-6", "s3", "/tmp/proj", 15000, 50000, 2400, False),
        ],
        key=lambda e: e[0],
    )
    titles = {"claude:s1": "Short Helpers", "codex:s2": "Quick Lint", "claude:s3": "Deep Refactor"}
    return events, titles


class TestAdvisorSetupAndHttpMcp(unittest.TestCase):
    def test_simulate_model_savings_filters_lightweight_turns(self):
        evs, _ = _sample_events()
        res = simulate_model_savings(evs, preset="month")
        self.assertEqual(res["window_turns"], 4)
        # Only the 3 short turns (out<=450 and unc<=8000) are candidates, excluding deep refactor (out=2400)
        self.assertEqual(res["total_candidate_turns"], 3)
        self.assertGreater(res["est_savings_usd"], 0.0)
        models = {(r["from_model"], r["to_model"]) for r in res["recommendations"]}
        self.assertIn(("claude-opus-4-6", "claude-sonnet-4-5"), models)

    def test_budget_check_audit_markdown_and_offline_ask(self):
        evs, titles = _sample_events()
        cfg = {
            "monthly_budget_usd": 1.0,
            "merge_worktrees": True,
            "display_name": "Tester",
            "subscriptions": {"claude": 100.0},
            "model_rates": {},
        }
        with patch("agent_usage.advisor.load_all_events_cached", return_value=(evs, titles, 2.0, None)), \
             patch("agent_usage.advisor.load_config", return_value=cfg), \
             patch("agent_usage.advisor.detect_llm_backend", return_value=None):
            chk_fail = evaluate_budget_check(budget_pct_thresh=10.0)
            self.assertFalse(chk_fail["ok"])
            self.assertTrue(chk_fail["alerts"])

            chk_ok = evaluate_budget_check(budget_pct_thresh=99999.0)
            self.assertTrue(chk_ok["ok"])

            md = build_audit_markdown()
            self.assertIn("# AI Coding Agent Usage Audit", md)
            self.assertIn("Lightweight-Turn Model Routing Potential", md)

            ask_res = ask_usage_assistant("Where can I save?")
            self.assertTrue(ask_res["offline_fallback"])
            self.assertIn("Offline Cost Briefing", ask_res["answer"])

            ask_zh = ask_usage_assistant("怎么省钱？")
            self.assertTrue(ask_zh["offline_fallback"])
            self.assertIn("离线诊断简报", ask_zh["answer"])

    def test_ask_usage_assistant_live_openai_compatible_mock(self):
        evs, titles = _sample_events()
        cfg = {
            "monthly_budget_usd": 100.0,
            "merge_worktrees": True,
            "subscriptions": {},
            "model_rates": {},
            "llm": {"provider": "openai", "base_url": "https://example.invalid/v1", "api_key": "sk-test", "model": "gpt-4o-mini"},
        }
        with patch("agent_usage.advisor.load_all_events_cached", return_value=(evs, titles, 1.0, None)), \
             patch("agent_usage.advisor.load_config", return_value=cfg), \
             patch("agent_usage.advisor._http_json", return_value={"choices": [{"message": {"content": "Switch short Opus turns to Sonnet."}}]}):
            res = ask_usage_assistant("How to reduce cost?", cfg=cfg)
            self.assertFalse(res["offline_fallback"])
            self.assertEqual(res["provider"], "openai")
            self.assertIn("Opus", res["answer"])

    def test_setup_mcp_clients_json_toml_backup_idempotent_uninstall(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".claude").mkdir()
            (home / ".claude.json").write_text('{"other": 1}\n', encoding="utf-8")
            (home / ".codex").mkdir()
            (home / ".codex" / "config.toml").write_text('model = "gpt-5.3"\n\n[projects."/tmp/demo"]\ntrust_level = "trusted"\n', encoding="utf-8")
            (home / ".cursor").mkdir()
            (home / ".gemini" / "antigravity").mkdir(parents=True)

            with patch("agent_usage.setup.resolve_mcp_command", return_value=("/usr/local/bin/agent-usage", ["--mcp"])):
                dry = setup_mcp_clients(target="all", dry_run=True, home_dir=home)
                self.assertTrue(all(r["status"].startswith("would_") for r in dry))
                self.assertEqual(json.loads((home / ".claude.json").read_text(encoding="utf-8")), {"other": 1})

                applied = setup_mcp_clients(target="all", dry_run=False, home_dir=home)
                self.assertTrue(all(r["status"] == "configured" for r in applied))
                self.assertTrue((home / ".claude.json.bak").exists())
                self.assertTrue((home / ".codex" / "config.toml.bak").exists())

                claude_data = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
                self.assertEqual(claude_data["other"], 1)
                self.assertEqual(claude_data["mcpServers"]["agent-usage"]["args"], ["--mcp"])

                codex_txt = (home / ".codex" / "config.toml").read_text(encoding="utf-8")
                self.assertIn("[mcp_servers.agent-usage]", codex_txt)
                self.assertIn('[projects."/tmp/demo"]', codex_txt)

                # Idempotent re-run leaves files unchanged
                second = setup_mcp_clients(target="all", dry_run=False, home_dir=home)
                self.assertTrue(all(r["status"] == "unchanged" for r in second))

                # Hooks and statusline
                st = setup_claude_integration("statusline", home_dir=home)
                self.assertEqual(st["status"], "configured")
                hk = setup_claude_integration("hook", home_dir=home)
                self.assertEqual(hk["status"], "configured")
                settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
                self.assertIn("statusLine", settings)
                self.assertEqual(len(settings["hooks"]["Stop"]), 1)

                # Uninstall cleanly removes only agent-usage entries
                setup_claude_integration("statusline", uninstall=True, home_dir=home)
                setup_claude_integration("hook", uninstall=True, home_dir=home)
                settings_after = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
                self.assertNotIn("statusLine", settings_after)
                self.assertFalse(settings_after.get("hooks", {}).get("Stop"))

                removed = setup_mcp_clients(target="all", uninstall=True, home_dir=home)
                self.assertTrue(all(r["status"] == "removed" for r in removed))
                self.assertNotIn("agent-usage", json.loads((home / ".claude.json").read_text(encoding="utf-8"))["mcpServers"])
                self.assertNotIn("[mcp_servers.agent-usage]", (home / ".codex" / "config.toml").read_text(encoding="utf-8"))

    def test_http_server_mcp_audit_and_ask_endpoints(self):
        evs, titles = _sample_events()
        with tempfile.TemporaryDirectory() as td:
            cfg_file = Path(td) / "config.json"
            idx_db = Path(td) / "index.sqlite"
            srv, stop_evt = create_server(
                Path(td) / "missing.db",
                port=0,
                enable_sync=False,
                preloaded_events=evs,
                preloaded_titles=titles,
                config_file=cfg_file,
                index_db=idx_db,
            )
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/mcp") as resp:
                    info = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(info["transport"], "streamable-http")
                self.assertIn("simulate_model_savings", info["tools"])

                req_mcp = urllib.request.Request(
                    f"http://127.0.0.1:{port}/mcp",
                    data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "prompts/list"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req_mcp) as resp:
                    rpc = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(len(rpc["result"]["prompts"]), 3)

                # Notification returns 202 empty body
                req_notif = urllib.request.Request(
                    f"http://127.0.0.1:{port}/mcp",
                    data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req_notif) as resp:
                    self.assertEqual(resp.status, 202)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/audit?range=month") as resp:
                    audit = json.loads(resp.read().decode("utf-8"))
                self.assertIn("audit_markdown", audit)
                self.assertIn("savings", audit)

                with patch("agent_usage.advisor.detect_llm_backend", return_value=None):
                    req_ask = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/ask",
                        data=json.dumps({"question": "Where can I save?", "range": "month"}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req_ask) as resp:
                        ask = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ask["offline_fallback"])
                self.assertIn("Offline Cost Briefing", ask["answer"])

                # Split static assets served cleanly
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/styles.css") as resp:
                    self.assertIn("--surface", resp.read().decode("utf-8"))
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/app.js") as resp:
                    self.assertIn("openAiAuditModal", resp.read().decode("utf-8"))

                # DNS rebinding & CSRF guards reject external Host / Origin
                bad_host = urllib.request.Request(f"http://127.0.0.1:{port}/api/data", headers={"Host": "evil.example:8765"})
                with self.assertRaises(urllib.error.HTTPError) as ctx_h:
                    urllib.request.urlopen(bad_host)
                self.assertEqual(ctx_h.exception.code, 403)

                bad_origin = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/config",
                    data=b"{}",
                    headers={"Content-Type": "application/json", "Origin": "https://evil.example"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx_o:
                    urllib.request.urlopen(bad_origin)
                self.assertEqual(ctx_o.exception.code, 403)
            finally:
                stop_evt.set()
                srv.shutdown()
                srv.server_close()

    def test_cli_check_savings_and_markdown_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ)
            env["HOME"] = td
            env["USERPROFILE"] = td
            env["PYTHONIOENCODING"] = "utf-8"
            env["XDG_CACHE_HOME"] = f"{td}/.cache"
            env["XDG_CONFIG_HOME"] = f"{td}/.config"
            env["XDG_DATA_HOME"] = f"{td}/.local/share"
            env["PYTHONPATH"] = str(ROOT / "src")

            # Seed one Claude JSONL session so --check threshold triggers deterministically
            cl = Path(td) / ".claude" / "projects" / "-tmp-p" / "s1.jsonl"
            cl.parent.mkdir(parents=True)
            cl.write_text(
                json.dumps({
                    "type": "assistant",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "sessionId": "s1",
                    "cwd": "/tmp/p",
                    "message": {
                        "model": "claude-opus-4-6",
                        "usage": {"input_tokens": 5000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 20000, "output_tokens": 200},
                    },
                }) + "\n",
                encoding="utf-8",
            )

            md_proc = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--summary", "--format", "md"],
                text=True, capture_output=True, env=env, check=True,
            )
            self.assertIn("# AI Coding Agent Usage Audit", md_proc.stdout)

            sav_proc = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--savings", "--json"],
                text=True, capture_output=True, env=env, check=True,
            )
            self.assertGreater(json.loads(sav_proc.stdout)["est_savings_usd"], 0)

            chk_ok = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--check", "--cost-usd", "9999"],
                text=True, capture_output=True, env=env, check=True,
            )
            self.assertIn("OK", chk_ok.stdout)

            chk_fail = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--check", "--cost-usd", "0.01"],
                text=True, capture_output=True, env=env,
            )
            self.assertEqual(chk_fail.returncode, 2)

            demo_proc = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--demo", "--summary", "--json"],
                text=True, capture_output=True, env=env, check=True,
            )
            demo_data = json.loads(demo_proc.stdout)
            self.assertGreater(demo_data["est_cost"], 10.0)
            self.assertGreaterEqual(len(demo_data["detected_agents"]), 4)

    def test_cline_aider_adapters_and_demo_generator(self):
        evs, titles, cfg = generate_demo_dataset()
        self.assertGreater(len(evs), 100)
        self.assertEqual(cfg["display_name"], "Huizhi AI Demo")
        self.assertIn("claude:cl-refactor-mcp", titles)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tdir = root / "task-1"
            tdir.mkdir()
            (tdir / "task_metadata.json").write_text(
                json.dumps({"workspace": "/tmp/cline-proj", "model_usage": [{"model_id": "claude-sonnet-4-5"}]}),
                encoding="utf-8",
            )
            ui_f = tdir / "ui_messages.json"
            ui_f.write_text(
                json.dumps([
                    {
                        "ts": 1797200000000,
                        "say": "api_req_started",
                        "text": json.dumps({"tokensIn": 1200, "cacheWrites": 300, "cacheReads": 5000, "tokensOut": 250}),
                    }
                ]),
                encoding="utf-8",
            )
            cevs = parse_cline_file(ui_f)
            self.assertEqual(len(cevs), 1)
            self.assertEqual(cevs[0][1:8], ("cline", "claude-sonnet-4-5", "task-1", "/tmp/cline-proj", 1500, 5000, 250))

            aider_f = root / ".aider.chat.history.md"
            aider_f.write_text(
                "# aider chat started at 2026-12-10 14:00:00\n"
                "Tokens: 3.6k sent, 217 received. Cost: $0.01 message, $0.01 session.\n",
                encoding="utf-8",
            )
            aevs = parse_aider_file(aider_f)
            self.assertEqual(len(aevs), 1)
            self.assertEqual(aevs[0][1:3], ("aider", "aider-chat"))
            self.assertEqual(aevs[0][5:8], (3600, 0, 217))


if __name__ == "__main__":
    unittest.main()
