from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ..config import CODEX_SESSIONS_DIR, parse_any_ts
from .base import FileAdapter


def discover_codex_files(sessions_dir: Path | None = None) -> list[Path]:
    sdir = sessions_dir or CODEX_SESSIONS_DIR
    if not sdir.exists():
        return []
    return [fp for fp in sdir.rglob("*.jsonl") if fp.is_file()]


def parse_codex_jsonl(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        sid = fpath.stem
        cwd = "(codex)"
        model = "codex-cli"
        prev_tot = 0
        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            if not isinstance(item, dict):
                continue
            ev_type = item.get("type")
            pl = item.get("payload")
            if not isinstance(pl, dict):
                continue
            if ev_type == "session_meta":
                sid = str(pl.get("session_id") or pl.get("id") or sid)
                if pl.get("cwd"):
                    cwd = str(pl["cwd"])
            elif ev_type == "turn_context":
                if pl.get("model"):
                    model = str(pl["model"])
                if pl.get("cwd"):
                    cwd = str(pl["cwd"])
            elif ev_type == "event_msg" and pl.get("type") == "token_count":
                info = pl.get("info") or {}
                if not isinstance(info, dict):
                    continue
                ltu = info.get("last_token_usage") or {}
                ttu = info.get("total_token_usage") or {}
                ts = parse_any_ts(item.get("timestamp")) or mtime
                in_u = int(ltu.get("input_tokens") or 0) + int(ltu.get("cache_write_input_tokens") or 0)
                c_r = int(ltu.get("cached_input_tokens") or 0)
                out_t = int(ltu.get("output_tokens") or 0)
                cur_tot = int(ttu.get("total_tokens") or ltu.get("total_tokens") or 0)
                if in_u + c_r + out_t > 0:
                    events.append((ts, "codex", model, sid, cwd, in_u, c_r, out_t, False))
                    prev_tot = max(prev_tot, cur_tot)
                elif cur_tot > prev_tot:
                    delta = cur_tot - prev_tot
                    prev_tot = cur_tot
                    events.append((ts, "codex", model, sid, cwd, delta, 0, 0, False))
    except Exception:
        pass
    return events


def parse_codex_sqlite(db_path: Path, covered_sids: set[str]) -> list[tuple]:
    """Capture archived Codex threads whose rollout JSONL is no longer unpacked."""
    events: list[tuple] = []
    try:
        conn = sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)
        rows = conn.execute(
            "SELECT id, created_at, cwd, model, tokens_used FROM threads WHERE tokens_used > 0"
        ).fetchall()
        conn.close()
        for tid, ts_raw, cwd, model, tok in rows:
            sid = str(tid)
            if sid in covered_sids:
                continue
            ts = parse_any_ts(ts_raw)
            if ts is not None:
                events.append((ts, "codex", str(model or "codex-auto-review"), sid, str(cwd or "(codex)"), int(tok), 0, 0, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="codex",
    discover=discover_codex_files,
    parse=parse_codex_jsonl,
)
