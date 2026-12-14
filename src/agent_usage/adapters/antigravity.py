from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ..config import estimate_tokens_from_text, parse_any_ts
from .base import FileAdapter, extract_tokens_split
from ..config import ANTIGRAVITY_BRAIN_DIR, ANTIGRAVITY_SUMMARIES_DB


def load_antigravity_workspaces(antigravity_db: Path | None = None) -> dict[str, str]:
    ws_map: dict[str, str] = {}
    ag_db = antigravity_db or ANTIGRAVITY_SUMMARIES_DB
    if not ag_db.exists():
        return ws_map
    try:
        conn = sqlite3.connect(f"file:{ag_db}?mode=ro", uri=True)
        rows = conn.execute("SELECT conversation_id, workspace_uris FROM conversation_summaries").fetchall()
        conn.close()
        for cid, ws_json in rows:
            if not ws_json:
                continue
            try:
                arr = json.loads(ws_json)
                if isinstance(arr, list) and arr:
                    u = str(arr[0])
                    ws_map[str(cid)] = u[7:] if u.startswith("file://") else u
            except Exception:
                pass
    except Exception:
        pass
    return ws_map


def discover_antigravity_files(brain_dir: Path | None = None) -> list[Path]:
    bdir = brain_dir or ANTIGRAVITY_BRAIN_DIR
    if not bdir.exists():
        return []
    files: list[Path] = []
    for conv_dir in bdir.iterdir():
        if not conv_dir.is_dir():
            continue
        logs_dir = conv_dir / ".system_generated" / "logs"
        compact = logs_dir / "transcript.jsonl"
        full = logs_dir / "transcript_full.jsonl"
        if compact.exists():
            files.append(compact)
        elif full.exists():
            files.append(full)
    return files


def _extract_agy_fallback_text(item: dict) -> str:
    parts: list[str] = []
    for k in ("thinking", "content", "text", "tool_calls"):
        v = item.get(k)
        if v:
            parts.append(str(v))
    return "\n".join(parts)


def parse_antigravity_file(fpath: Path, ag_ws_map: dict[str, str] | None = None) -> list[tuple]:
    events: list[tuple] = []
    ag_ws_map = ag_ws_map or {}
    try:
        mtime = fpath.stat().st_mtime
        conv_id = fpath.parents[2].name if len(fpath.parents) >= 3 else fpath.stem
        default_cwd = ag_ws_map.get(conv_id, "(antigravity)")
        raw_lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
        last_model = "gemini-4-hydrogen"
        ctx_acc = 15_000
        compact_hi = 180_000
        compact_lo = 65_000

        for line in raw_lines:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            if not isinstance(item, dict):
                continue

            ev_type = str(item.get("type") or "")
            if item.get("model") or item.get("modelVersion"):
                last_model = str(item.get("model") or item.get("modelVersion"))

            ts = parse_any_ts(item.get("created_at") or item.get("timestamp") or item.get("createTime") or item.get("createdAt")) or mtime
            in_unc, c_read, out_t = extract_tokens_split(item)

            if in_unc + c_read + out_t > 0:
                cwd = str(item.get("cwd") or item.get("workspace") or default_cwd)
                events.append((ts, "antigravity", last_model, conv_id, cwd, in_unc, c_read, out_t, False))
                ctx_acc = min(compact_hi, max(15_000, in_unc + c_read + out_t))
            elif ev_type == "PLANNER_RESPONSE":
                text = _extract_agy_fallback_text(item)
                out_t = estimate_tokens_from_text(text)
                if out_t > 0:
                    in_unc = ctx_acc
                    ctx_acc += out_t
                    if ctx_acc > compact_hi:
                        ctx_acc = compact_lo
                    cwd = str(item.get("cwd") or item.get("workspace") or default_cwd)
                    events.append((ts, "antigravity", last_model, conv_id, cwd, in_unc, 0, out_t, True))
            elif ev_type == "USER_INPUT":
                ctx_acc += estimate_tokens_from_text(str(item.get("content") or item.get("text") or ""))
                if ctx_acc > compact_hi:
                    ctx_acc = compact_lo
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="antigravity",
    discover=discover_antigravity_files,
    parse=parse_antigravity_file,
    load_context=load_antigravity_workspaces,
)
