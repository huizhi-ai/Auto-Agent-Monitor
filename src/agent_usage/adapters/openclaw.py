from __future__ import annotations

import json
from pathlib import Path

from ..config import get_openclaw_session_dirs, parse_any_ts
from .base import FileAdapter, extract_tokens_split


def discover_openclaw_files(session_dirs: list[Path] | None = None) -> list[Path]:
    files: list[Path] = []
    for sdir in (session_dirs if session_dirs is not None else get_openclaw_session_dirs()):
        if sdir.exists():
            files.extend([fp for fp in sdir.glob("*.jsonl") if fp.is_file()])
    return files


def parse_openclaw_file(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        sid = fpath.stem
        cwd = "(openclaw)"
        default_model = "openclaw"
        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            if not isinstance(item, dict):
                continue
            if item.get("cwd"):
                cwd = str(item["cwd"])
            if item.get("sessionId"):
                sid = str(item["sessionId"])
            if item.get("model"):
                default_model = str(item["model"])

            msg = item.get("message") if isinstance(item.get("message"), dict) else item
            in_unc, c_read, out_t = extract_tokens_split(item)
            if in_unc + c_read + out_t == 0 and isinstance(msg, dict):
                in_unc, c_read, out_t = extract_tokens_split(msg)
            if in_unc + c_read + out_t <= 0:
                continue
            ts = parse_any_ts(item.get("timestamp") or item.get("createdAt") or item.get("ts")) or mtime
            model = str((msg.get("model") if isinstance(msg, dict) else None) or item.get("model") or default_model)
            events.append((ts, "openclaw", model, sid, cwd, in_unc, c_read, out_t, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="openclaw",
    discover=discover_openclaw_files,
    parse=parse_openclaw_file,
)
