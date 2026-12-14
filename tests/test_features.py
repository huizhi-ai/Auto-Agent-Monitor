from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_usage.adapters.gemini_cli import parse_gemini_cli_file
from agent_usage.adapters.hermes import parse_hermes_sqlite
from agent_usage.adapters.openclaw import parse_openclaw_file
from agent_usage.aggregator import aggregate_events
from agent_usage.card import render_share_svg
from agent_usage.config import load_bundled_pricing, lookup_model_rates, save_config
from agent_usage.server import create_server
from agent_usage.store import read_cached_index, sync_all_events


class TestNewAdaptersAndFeatures(unittest.TestCase):
    def test_gemini_cli_openclaw_hermes_adapters(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ts_iso = "2026-12-12T09:30:00Z"

            gem_json = root / "session-1.json"
            gem_json.write_text(
                json.dumps({
                    "sessionId": "gem-s1",
                    "cwd": "/tmp/gem-proj",
                    "model": "gemini-2.5-pro",
                    "messages": [
                        {
                            "timestamp": ts_iso,
                            "usageMetadata": {
                                "promptTokenCount": 500,
                                "cachedContentTokenCount": 1200,
                                "candidatesTokenCount": 80,
                                "thoughtsTokenCount": 20,
                            },
                        }
                    ],
                }),
                encoding="utf-8",
            )
            gevs = parse_gemini_cli_file(gem_json)
            self.assertEqual(len(gevs), 1)
            self.assertEqual(gevs[0][1:8], ("gemini_cli", "gemini-2.5-pro", "gem-s1", "/tmp/gem-proj", 500, 1200, 100))

            oc_file = root / "oc-1.jsonl"
            oc_file.write_text(
                "\n".join([
                    json.dumps({"cwd": "/tmp/oc-proj", "sessionId": "oc-1", "model": "deepseek-chat"}),
                    json.dumps({"timestamp": ts_iso, "usage": {"prompt_tokens": 300, "completion_tokens": 60}}),
                    json.dumps({"timestamp": ts_iso, "usage": {}}),
                ]) + "\n",
                encoding="utf-8",
            )
            oevs = parse_openclaw_file(oc_file)
            self.assertEqual(len(oevs), 1)
            self.assertEqual(oevs[0][1:8], ("openclaw", "deepseek-chat", "oc-1", "/tmp/oc-proj", 300, 0, 60))

            hdb = root / "hermes.db"
            conn = sqlite3.connect(hdb)
            conn.execute(
                "CREATE TABLE sessions (id TEXT, model TEXT, title TEXT, started_at INTEGER, input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER, reasoning_tokens INTEGER)"
            )
            conn.execute("INSERT INTO sessions VALUES ('h1', 'gpt-4o', 'Agent task', ?, 900, 100, 400, 25)", (int(time.time()),))
            conn.commit()
            conn.close()
            hevs, htitles = parse_hermes_sqlite(hdb)
            self.assertEqual(len(hevs), 1)
            self.assertEqual(hevs[0][1:8], ("hermes", "gpt-4o", "h1", "(hermes)", 900, 400, 125))
            self.assertEqual(htitles["hermes:h1"], "Agent task")

    def test_subscription_roi_rolling_5h_and_bloat_hints(self):
        now = time.time()
        evs = []
        # Create 4 historical 5h blocks for P90 calculation + active 5h block + 35-turn heavy context session
        for b in range(1, 5):
            evs.append((now - b * 7 * 3600, "claude", "claude-sonnet-4-5", f"hist-{b}", "/tmp/p", 10_000, 10_000, 500, False))
        for t in range(35):
            evs.append((now - 600 + t * 5, "claude", "claude-sonnet-4-5", "heavy-sess", "/tmp/p", 80_000, 60_000, 1000, False))
        evs.sort(key=lambda e: e[0])
        ts_idx = [e[0] for e in evs]

        res = aggregate_events(
            evs,
            ts_idx,
            {"claude:heavy-sess": "Long debugging session"},
            "month",
            None,
            None,
            None,
            None,
            cfg={
                "monthly_budget_usd": 50.0,
                "merge_worktrees": True,
                "subscriptions": {"claude": 5.0},
                "model_rates": {},
            },
        )
        self.assertGreater(res["rolling_5h"]["turns_5h"], 0)
        self.assertIsNotNone(res["rolling_5h"]["p90_5h_tokens"])
        self.assertIsNotNone(res["rolling_5h"]["reset_in_min"])
        self.assertEqual(len(res["subscription_roi"]), 1)
        roi = res["subscription_roi"][0]
        self.assertEqual(roi["agent"], "claude")
        self.assertGreater(roi["roi_x"], 1.0)
        # heavy-sess has avg_ctx = 140K and 35 turns -> bloat_level == "high"
        top0 = res["sessions_top"][0]
        self.assertEqual(top0[12], 140000)
        self.assertEqual(top0[13], "high")

    def test_sqlite_index_store_and_share_svg_and_pricing_cache(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Pricing cache overlay
            pc = root / "pricing_cache.json"
            pc.write_text(json.dumps({"models": {"brand-new-model": [9.0, 0.9, 27.0]}}), encoding="utf-8")
            merged, _ = load_bundled_pricing(pc)
            self.assertEqual(merged["brand-new-model"], (9.0, 0.9, 27.0))
            self.assertEqual(lookup_model_rates("claude-sonnet-4-5"), (3.0, 0.3, 15.0))

            # SQLite store sync + fast read
            dev_db = root / "devin.db"
            conn = sqlite3.connect(dev_db)
            conn.execute("CREATE TABLE sessions (id TEXT, title TEXT, working_directory TEXT)")
            conn.execute("CREATE TABLE message_nodes (row_id INTEGER, session_id TEXT, created_at TEXT, chat_message TEXT, metadata TEXT)")
            conn.execute("INSERT INTO sessions VALUES ('ds1', 'Build feature', '/tmp/work')")
            msg = json.dumps({"message_id": "m1", "role": "assistant", "metadata": {"generation_model": "swe-2-1-max", "metrics": {"input_tokens": 500, "cache_read_tokens": 1000, "output_tokens": 100}}})
            conn.execute("INSERT INTO message_nodes VALUES (1, 'ds1', ?, ?, '{}')", ("2026-12-13T10:00:00Z", msg))
            conn.commit()
            conn.close()

            idx_db = root / "index.sqlite"
            evs, titles, _, changed = sync_all_events(dev_db, force_refresh=False, index_db=idx_db)
            self.assertTrue(changed)
            self.assertTrue(any(e[1] == "devin" and e[3] == "ds1" for e in evs))
            self.assertEqual(titles.get("devin:ds1"), "Build feature")

            cached_evs, cached_titles = read_cached_index(idx_db)
            self.assertEqual(len(cached_evs), len(evs))
            self.assertEqual(cached_titles.get("devin:ds1"), "Build feature")

            # SVG share card & SSE stream smoke check via create_server
            sample_evs = [(time.time() - 60, "claude", "claude-sonnet-4-5", "s1", "/tmp/work", 1000, 2000, 300, False)]
            srv, stop_evt = create_server(
                root / "missing.db",
                port=0,
                enable_sync=False,
                preloaded_events=sample_evs,
                preloaded_titles={"claude:s1": "Test"},
                config_file=root / "cfg.json",
                index_db=idx_db,
            )
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/share.svg?theme=dark&lang=en", timeout=5) as resp:
                    svg_txt = resp.read().decode("utf-8")
                    self.assertIn("<svg", svg_txt)
                    self.assertIn("AI Agent Usage Summary", svg_txt)
                    self.assertIn("Claude Code", svg_txt)

                # SSE stream first event
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/stream", timeout=5) as resp:
                    first_line = resp.readline().decode("utf-8")
                    self.assertIn("data:", first_line)
                    self.assertIn("rev", first_line)
            finally:
                stop_evt.set()
                cond = getattr(srv, "_au_rev_cond", None)
                if cond is not None:
                    with cond:
                        cond.notify_all()
                srv.shutdown()
                srv.server_close()

            # Direct render_share_svg XML validation across themes & languages
            import xml.etree.ElementTree as ET
            d_zh = aggregate_events(sample_evs, [sample_evs[0][0]], {}, "month", None, None, None, None)
            for thm in ("light", "dark"):
                for lng in ("zh", "en"):
                    svg_out = render_share_svg(d_zh, theme=thm, lang=lng)
                    ET.fromstring(svg_out)
            self.assertIn("AI Agent 用量战报", render_share_svg(d_zh, theme="light", lang="zh"))
            self.assertIn("Sessions &amp; Turns", render_share_svg(d_zh, theme="dark", lang="en"))


if __name__ == "__main__":
    unittest.main()
