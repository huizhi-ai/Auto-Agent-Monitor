from __future__ import annotations

import gzip
import json
import sys
import tempfile
import time
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_usage.aggregator import aggregate_events, compute_detected_agents, query_events
from agent_usage.config import lookup_model_rates
from agent_usage.server import create_server


class TestAggregatorAndServer(unittest.TestCase):
    def setUp(self):
        now = time.time()
        self.events = sorted(
            [
                (now - 7200, "claude", "claude-sonnet-4-5", "s-cl-1", "/tmp/.gemini/antigravity/worktrees/demo-repo/b1", 1000, 2000, 300, False),
                (now - 3600, "codex", "gpt-5.3", "s-cx-1", "/tmp/.gemini/antigravity/worktrees/demo-repo/b2", 500, 1500, 200, False),
                (now - 1800, "claude", "claude-sonnet-4-5", "s-cl-1", "/tmp/other-proj", 400, 0, 100, False),
            ],
            key=lambda e: e[0],
        )
        self.ts_idx = [e[0] for e in self.events]
        self.titles = {"claude:s-cl-1": "Refactor CLI", "codex:s-cx-1": "Fix Tests"}

    def test_detected_agents_only_returns_present_sources(self):
        det = compute_detected_agents(self.events)
        keys = [d["key"] for d in det]
        self.assertEqual(keys, ["claude", "codex"])
        self.assertNotIn("devin", keys)
        self.assertNotIn("ccswitch", keys)

    def test_agent_filter_preserves_overview_cards(self):
        res = aggregate_events(
            self.events,
            self.ts_idx,
            self.titles,
            "month",
            None,
            None,
            None,
            "claude",
            cfg={"monthly_budget_usd": 0.0, "merge_worktrees": True, "display_name": "Tester", "model_rates": {}},
        )
        self.assertEqual(res["user_label"], "Tester")
        # Filtered stats cover claude only (1400 uncached + 2000 cache + 400 out = 3800)
        self.assertEqual(res["total_tokens"], 3800)
        # Overview cards retain both claude and codex plus combined total (6000)
        self.assertEqual(len(res["agents_overview"]), 2)
        self.assertEqual(res["all_summary"]["total_tokens"], 6000)
        self.assertIsNotNone(res["burn_rate"])
        self.assertIsNone(res["burn_rate"]["budget_used_pct"])

    def test_worktree_merge_and_query_events(self):
        res_merged = aggregate_events(
            self.events, self.ts_idx, self.titles, "all", None, None, None, None,
            cfg={"monthly_budget_usd": 100.0, "merge_worktrees": True, "model_rates": {}},
        )
        proj_names_merged = [p[0] for p in res_merged["projects"]]
        self.assertIn("worktree:demo-repo", proj_names_merged)

        matched = query_events(self.events, self.ts_idx, "all", None, None, "worktree:demo-repo", None, merge_wt=True)
        self.assertEqual(len(matched), 2)

    def test_pricing_longest_prefix_and_override(self):
        lite_rate = lookup_model_rates("gemini-2.5-flash-lite-001")
        self.assertEqual(lite_rate, (0.10, 0.025, 0.40))
        custom = lookup_model_rates("my-local-model", {"my-local-model": [0.5, 0.05, 1.0]})
        self.assertEqual(custom, (0.5, 0.05, 1.0))

    def test_http_server_endpoints_and_config_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / "config.json"
            srv, stop_evt = create_server(
                Path(td) / "missing.db",
                port=0,
                enable_sync=False,
                preloaded_events=self.events,
                preloaded_titles=self.titles,
                config_file=cfg_path,
            )
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                base = f"http://127.0.0.1:{port}"
                req = urllib.request.Request(f"{base}/api/data?range=month", headers={"Accept-Encoding": "gzip"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    raw = resp.read()
                    if resp.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                    data = json.loads(raw.decode("utf-8"))
                    self.assertEqual([d["key"] for d in data["detected_agents"]], ["claude", "codex"])
                    self.assertEqual(data["all_summary"]["total_tokens"], 6000)

                post_req = urllib.request.Request(
                    f"{base}/api/config",
                    data=json.dumps({"monthly_budget_usd": 250, "merge_worktrees": False}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(post_req, timeout=5) as resp:
                    saved = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(saved["monthly_budget_usd"], 250.0)
                    self.assertFalse(saved["merge_worktrees"])
            finally:
                stop_evt.set()
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
