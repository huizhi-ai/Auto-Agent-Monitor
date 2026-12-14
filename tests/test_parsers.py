from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_usage.parsers import (
    canonical_project,
    decode_workspace_slug,
    parse_antigravity_file,
    parse_ccswitch_sqlite,
    parse_claude_file,
    parse_codex_jsonl,
    parse_cursor_file,
    parse_devin_incremental,
)


class TestParsers(unittest.TestCase):
    def test_decode_workspace_slug_cross_platform(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            proj = base / ".hidden" / "my_project"
            proj.mkdir(parents=True)
            # Direct temp root uses -tmp- or -var- on Unix; verify known prefix decoding
            self.assertEqual(decode_workspace_slug("custom-non-path"), "custom-non-path")
            self.assertTrue(decode_workspace_slug("-home-alice-repo").startswith("/home/alice"))
            self.assertTrue(decode_workspace_slug("-Users-alice-repo").startswith("/Users/alice"))

    def test_canonical_project_worktree_merging(self):
        home = "/Users/demo"
        swarm = "/Users/demo/.gemini/antigravity/worktrees/12345678-1234-1234-1234-1234567890ab/src"
        named = "/Users/demo/.gemini/antigravity/worktrees/my-repo/feat-branch"
        cursor_wt = "/Users/demo/.cursor/worktrees/app-repo/wt1"
        normal = "/Users/demo/code/normal-repo"

        self.assertEqual(canonical_project(swarm, True, home), "worktree:swarm-12345678")
        self.assertEqual(canonical_project(named, True, home), "worktree:my-repo")
        self.assertEqual(canonical_project(cursor_wt, True, home), "worktree:app-repo")
        self.assertEqual(canonical_project(normal, True, home), "~/code/normal-repo")
        self.assertEqual(
            canonical_project(named, False, home),
            "~/.gemini/antigravity/worktrees/my-repo/feat-branch",
        )

    def test_parse_claude_and_codex_and_cursor_and_antigravity(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            now_iso = "2026-12-10T10:00:00Z"

            claude_file = root / "-home-dev-app" / "sess-1.jsonl"
            claude_file.parent.mkdir(parents=True)
            claude_file.write_text(
                json.dumps({
                    "type": "assistant",
                    "timestamp": now_iso,
                    "sessionId": "cl-1",
                    "cwd": "/home/dev/app",
                    "message": {
                        "model": "claude-sonnet-4-5",
                        "usage": {
                            "input_tokens": 120,
                            "cache_creation_input_tokens": 80,
                            "cache_read_input_tokens": 500,
                            "output_tokens": 45,
                        },
                    },
                }) + "\n",
                encoding="utf-8",
            )
            cl_evs = parse_claude_file(claude_file)
            self.assertEqual(len(cl_evs), 1)
            self.assertEqual(cl_evs[0][1:8], ("claude", "claude-sonnet-4-5", "cl-1", "/home/dev/app", 200, 500, 45))
            self.assertFalse(cl_evs[0][8])

            codex_file = root / "codex.jsonl"
            codex_file.write_text(
                "\n".join([
                    json.dumps({"type": "session_meta", "payload": {"session_id": "cx-1", "cwd": "/home/dev/app"}}),
                    json.dumps({"type": "turn_context", "payload": {"model": "gpt-5.3"}}),
                    json.dumps({
                        "type": "event_msg",
                        "timestamp": now_iso,
                        "payload": {
                            "type": "token_count",
                            "info": {
                                "last_token_usage": {
                                    "input_tokens": 300,
                                    "cached_input_tokens": 900,
                                    "output_tokens": 60,
                                },
                                "total_token_usage": {"total_tokens": 1260},
                            },
                        },
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            cx_evs = parse_codex_jsonl(codex_file)
            self.assertEqual(len(cx_evs), 1)
            self.assertEqual(cx_evs[0][1:8], ("codex", "gpt-5.3", "cx-1", "/home/dev/app", 300, 900, 60))

            cursor_file = root / "projects" / "-home-dev-app" / "agent-transcripts" / "cur-1.jsonl"
            cursor_file.parent.mkdir(parents=True)
            cursor_file.write_text(
                json.dumps({"role": "assistant", "text": "Hello world implementation"}) + "\n",
                encoding="utf-8",
            )
            cu_evs = parse_cursor_file(cursor_file, {"cur-1": {"model": "grok-4.7", "ws": "/home/dev/app"}})
            self.assertEqual(len(cu_evs), 1)
            self.assertEqual(cu_evs[0][1], "cursor")
            self.assertTrue(cu_evs[0][8])

            ag_file = root / "conv-uuid" / ".system_generated" / "logs" / "transcript.jsonl"
            ag_file.parent.mkdir(parents=True)
            ag_file.write_text(
                json.dumps({
                    "created_at": now_iso,
                    "model": "gemini-2.5-flash",
                    "usageMetadata": {
                        "promptTokenCount": 400,
                        "cachedContentTokenCount": 1000,
                        "candidatesTokenCount": 55,
                    },
                }) + "\n",
                encoding="utf-8",
            )
            ag_evs = parse_antigravity_file(ag_file, {"conv-uuid": "/home/dev/app"})
            self.assertEqual(len(ag_evs), 1)
            self.assertEqual(ag_evs[0][1:8], ("antigravity", "gemini-2.5-flash", "conv-uuid", "/home/dev/app", 400, 1000, 55))

    def test_parse_devin_incremental_dedup(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "sessions.db"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE sessions (id TEXT, title TEXT, working_directory TEXT)")
            conn.execute("CREATE TABLE message_nodes (row_id INTEGER, session_id TEXT, created_at TEXT, chat_message TEXT, metadata TEXT)")
            conn.execute("INSERT INTO sessions VALUES ('s1', 'Fix bug', '/home/dev/proj')")
            ts = "2026-12-10T11:00:00Z"
            # Two streaming nodes for same message_id m1
            m_partial = json.dumps({"message_id": "m1", "role": "assistant", "metadata": {"generation_model": "swe-2-1-max", "metrics": {"input_tokens": 100, "cache_read_tokens": 200, "output_tokens": 10}}})
            m_final = json.dumps({"message_id": "m1", "role": "assistant", "metadata": {"generation_model": "swe-2-1-max", "metrics": {"input_tokens": 100, "cache_read_tokens": 200, "output_tokens": 50}}})
            conn.execute("INSERT INTO message_nodes VALUES (1, 's1', ?, ?, '{}')", (ts, m_partial))
            conn.execute("INSERT INTO message_nodes VALUES (2, 's1', ?, ?, '{}')", (ts, m_final))
            conn.commit()
            conn.close()

            state, evs = parse_devin_incremental(db_path)
            self.assertEqual(len(evs), 1)
            self.assertEqual(evs[0][5:8], (100, 200, 50))
            # Incremental call picks up no duplicates
            _, evs2 = parse_devin_incremental(db_path, state)
            self.assertEqual(len(evs2), 1)

    def test_parse_ccswitch_proxy_dedup_and_semantics(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "cc-switch.db"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE providers (id TEXT, name TEXT)")
            conn.execute(
                """
                CREATE TABLE proxy_request_logs (
                    request_id TEXT, provider_id TEXT, app_type TEXT, model TEXT, request_model TEXT,
                    input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER,
                    cache_creation_tokens INTEGER, input_token_semantics INTEGER, session_id TEXT,
                    created_at INTEGER, data_source TEXT
                )
                """
            )
            now_ts = int(time.time())
            conn.execute("INSERT INTO providers VALUES ('p1', 'OpenRouter')")
            # 1) OpenAI semantics (1): input_tokens includes cache_read_tokens -> uncached = 1000 - 800 = 200
            conn.execute(
                "INSERT INTO proxy_request_logs VALUES ('r1','p1','claude-desktop','gpt-4o','gpt-4o',1000,50,800,0,1,'desk-1',?,'proxy')",
                (now_ts,),
            )
            # 2) Anthropic semantics (2): input_tokens is already uncached -> uncached = 300 + 100 = 400
            conn.execute(
                "INSERT INTO proxy_request_logs VALUES ('r2','p1','custom','claude-sonnet-4-5','claude-sonnet',300,40,700,100,2,'desk-2',?,'proxy')",
                (now_ts,),
            )
            # 3) Mirrored agy_session must be ignored
            conn.execute(
                "INSERT INTO proxy_request_logs VALUES ('r3','p1','agy','gemini-3-pro','gemini-3-pro',5000,100,0,0,2,'ag-1',?,'agy_session')",
                (now_ts,),
            )
            # 4) Proxy record for already-covered native codex session must be skipped
            conn.execute(
                "INSERT INTO proxy_request_logs VALUES ('r4','p1','codex','gpt-5','gpt-5',500,20,0,0,1,'codex_cx-native',?,'proxy')",
                (now_ts,),
            )
            # 5) Zero-token retry (429) must be ignored
            conn.execute(
                "INSERT INTO proxy_request_logs VALUES ('r5','p1','claude-desktop','gpt-4o','gpt-4o',0,0,0,0,2,'desk-3',?,'proxy')",
                (now_ts,),
            )
            conn.commit()
            conn.close()

            evs, titles = parse_ccswitch_sqlite(db_path, {"cx-native"})
            self.assertEqual(len(evs), 2)
            by_sid = {e[3]: e for e in evs}
            self.assertEqual(by_sid["desk-1"][5:8], (200, 800, 50))
            self.assertEqual(by_sid["desk-1"][4], "proxy:claude-desktop / OpenRouter")
            self.assertEqual(by_sid["desk-2"][5:8], (400, 700, 40))
            self.assertIn("ccswitch:desk-1", titles)


if __name__ == "__main__":
    unittest.main()
