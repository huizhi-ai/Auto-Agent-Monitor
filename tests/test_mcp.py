from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_usage.mcp import (
    build_mcp_client_configs,
    handle_jsonrpc_message,
    serve_mcp_stdio,
)


def _sample_dataset():
    now = time.time()
    events = sorted(
        [
            # High-turn bloated Claude session (>30 turns with >=120k avg ctx in one mock batch)
            *[
                (now - 600 - i * 30, "claude", "claude-opus-4-6", "s-bloat", "/tmp/demo-app", 1500, 130_000, 300, False)
                for i in range(32)
            ],
            (now - 3600, "codex", "gpt-5.3", "s-cx-1", "/tmp/demo-app", 10_000, 50_000, 400, False),
        ],
        key=lambda e: e[0],
    )
    titles = {"claude:s-bloat": "Long Refactor", "codex:s-cx-1": "Fix Tests"}
    cfg = {
        "monthly_budget_usd": 100.0,
        "merge_worktrees": True,
        "display_name": "Tester",
        "subscriptions": {"claude": 100.0},
        "model_rates": {},
    }
    return events, titles, cfg


class TestMcpServerAndAiNativeCli(unittest.TestCase):
    def test_mcp_protocol_tools_and_resources(self):
        evs, titles, cfg = _sample_dataset()
        with patch("agent_usage.mcp.load_all_events_cached", return_value=(evs, titles, 4.2, None)), \
             patch("agent_usage.mcp.load_config", return_value=dict(cfg)), \
             patch("agent_usage.mcp.save_config", side_effect=lambda p: {**cfg, **p}), \
             patch("agent_usage.mcp.update_pricing_from_litellm", return_value=5117):

            init_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}
            )
            self.assertEqual(init_resp["result"]["protocolVersion"], "2025-03-26")
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "agent-usage")

            # Notification must produce no response.
            self.assertIsNone(handle_jsonrpc_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))

            ping_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "ping"})
            self.assertEqual(ping_resp["result"], {})

            tools_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
            tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
            self.assertEqual(
                tool_names,
                [
                    "get_usage_summary",
                    "diagnose_costs",
                    "query_usage_turns",
                    "manage_usage_config",
                    "render_usage_card_svg",
                    "simulate_model_savings",
                ],
            )
            self.assertIn("prompts", init_resp["result"]["capabilities"])

            sum_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_usage_summary", "arguments": {"range": "month"}}}
            )["result"]
            self.assertFalse(sum_resp["isError"])
            sc = sum_resp["structuredContent"]
            self.assertEqual(sc["turns"], 33)
            self.assertGreater(sc["est_cost_usd"], 0)
            self.assertEqual(len(sc["by_agent"]), 2)
            self.assertTrue(sc["subscription_roi"])

            diag_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "diagnose_costs", "arguments": {"range": "month"}}}
            )["result"]["structuredContent"]
            self.assertTrue(diag_resp["bloated_sessions"])
            self.assertEqual(diag_resp["bloated_sessions"][0]["bloat_level"], "high")
            self.assertTrue(any("context bloat" in h for h in diag_resp["hints"]))

            turns_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "query_usage_turns", "arguments": {"agent": "codex", "limit": 5}}}
            )["result"]["structuredContent"]
            self.assertEqual(turns_resp["total_matched"], 1)
            self.assertEqual(turns_resp["turns"][0]["model"], "gpt-5.3")

            cfg_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "manage_usage_config", "arguments": {"action": "update", "monthly_budget_usd": 250}}}
            )["result"]["structuredContent"]
            self.assertTrue(cfg_resp["updated"])
            self.assertEqual(cfg_resp["config"]["monthly_budget_usd"], 250)

            price_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "manage_usage_config", "arguments": {"action": "refresh_pricing"}}}
            )["result"]["structuredContent"]
            self.assertEqual(price_resp["updated_models"], 5117)

            svg_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "render_usage_card_svg", "arguments": {"theme": "dark", "lang": "zh"}}}
            )["result"]
            self.assertIn("<svg", svg_resp["content"][0]["text"])

            res_list = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 10, "method": "resources/list"})
            self.assertEqual(len(res_list["result"]["resources"]), 3)
            res_read = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "usage://summary/month"}})
            self.assertIn("window_label", json.loads(res_read["result"]["contents"][0]["text"]))

            bad_tool = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "nope"}}
            )["result"]
            self.assertTrue(bad_tool["isError"])

            bad_method = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 13, "method": "unknown/method"})
            self.assertEqual(bad_method["error"]["code"], -32601)

            sav_resp = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 14, "method": "tools/call", "params": {"name": "simulate_model_savings", "arguments": {"range": "month"}}}
            )["result"]["structuredContent"]
            self.assertGreater(sav_resp["est_savings_usd"], 0)
            self.assertTrue(sav_resp["recommendations"])

            plist = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 15, "method": "prompts/list"})
            self.assertEqual(len(plist["result"]["prompts"]), 3)
            pget = handle_jsonrpc_message(
                {"jsonrpc": "2.0", "id": 16, "method": "prompts/get", "params": {"name": "weekly-cost-review"}}
            )
            self.assertIn("AI Coding Agent Usage Audit", pget["result"]["messages"][0]["content"]["text"])

    def test_stdio_line_and_content_length_framing(self):
        evs, titles, cfg = _sample_dataset()
        with patch("agent_usage.mcp.load_all_events_cached", return_value=(evs, titles, 1.0, None)), \
             patch("agent_usage.mcp.load_config", return_value=dict(cfg)):
            # 1. Line-delimited JSON + invalid JSON line recovery
            stdin_lines = (
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) + "\n"
                + "{bad json\n"
                + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
                + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}) + "\n"
            ).encode("utf-8")
            out = io.BytesIO()
            serve_mcp_stdio(stdin_buf=io.BytesIO(stdin_lines), stdout_buf=out)
            replies = [json.loads(line) for line in out.getvalue().decode("utf-8").splitlines() if line.strip()]
            self.assertEqual(len(replies), 3)
            self.assertEqual(replies[0]["id"], 1)
            self.assertEqual(replies[1]["error"]["code"], -32700)
            self.assertEqual(replies[2], {"jsonrpc": "2.0", "id": 2, "result": {}})

            # 2. Content-Length framed JSON-RPC
            body = json.dumps({"jsonrpc": "2.0", "id": 99, "method": "ping"}).encode("utf-8")
            lsp_in = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body
            lsp_out = io.BytesIO()
            serve_mcp_stdio(stdin_buf=io.BytesIO(lsp_in), stdout_buf=lsp_out)
            raw = lsp_out.getvalue().decode("utf-8")
            self.assertTrue(raw.startswith("Content-Length: "))
            _, payload = raw.split("\r\n\r\n", 1)
            self.assertEqual(json.loads(payload), {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_subprocess_cli_mcp_and_diag_json(self):
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ)
            env["HOME"] = td
            env["USERPROFILE"] = td
            env["PYTHONIOENCODING"] = "utf-8"
            env["XDG_CACHE_HOME"] = f"{td}/.cache"
            env["XDG_CONFIG_HOME"] = f"{td}/.config"
            env["XDG_DATA_HOME"] = f"{td}/.local/share"
            env["PYTHONPATH"] = str(ROOT / "src")

            mcp_req = (
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) + "\n"
                + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}) + "\n"
            )
            proc = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--mcp", "--db", f"{td}/missing.db"],
                input=mcp_req,
                text=True,
                capture_output=True,
                env=env,
                check=True,
            )
            lines = [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "agent-usage")
            self.assertEqual(len(lines[1]["result"]["tools"]), 6)

            diag = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--diag", "--json", "--db", f"{td}/missing.db"],
                text=True,
                capture_output=True,
                env=env,
                check=True,
            )
            diag_data = json.loads(diag.stdout)
            self.assertIn("detected_agents", diag_data)
            self.assertEqual(diag_data["events"], 0)

            cfg_cli = subprocess.run(
                [sys.executable, "-m", "agent_usage", "--mcp-config", "--json"],
                text=True,
                capture_output=True,
                env=env,
                check=True,
            )
            cfg_data = json.loads(cfg_cli.stdout)
            self.assertIn("claude_code_cli", cfg_data)
            self.assertIn("mcp_servers_json", cfg_data)

    def test_build_mcp_client_configs_quotes_spaces(self):
        with patch("agent_usage.mcp.shutil.which", return_value="/Applications/My App/agent-usage"):
            cfg = build_mcp_client_configs()
            self.assertIn("'/Applications/My App/agent-usage' --mcp", cfg["claude_code_cli"])


if __name__ == "__main__":
    unittest.main()
