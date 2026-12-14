from __future__ import annotations

import json
from pathlib import Path

from ..config import CLAUDE_PROJECTS_DIR, parse_any_ts
from .base import FileAdapter, decode_workspace_slug, extract_tokens_split


def discover_claude_files(projects_dir: Path | None = None) -> list[Path]:
    pdir = projects_dir or CLAUDE_PROJECTS_DIR
    if not pdir.exists():
        return []
    return [fp for fp in pdir.rglob("*.jsonl") if fp.is_file()]


def parse_claude_file(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        slug_ws = decode_workspace_slug(fpath.parent.name)
        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            if not isinstance(item, dict) or item.get("type") != "assistant":
                continue
            msg = item.get("message")
            if not isinstance(msg, dict):
                continue
            in_unc, c_read, out_t = extract_tokens_split(msg)
            if in_unc + c_read + out_t == 0:
                continue
            ts = parse_any_ts(item.get("timestamp")) or mtime
            model = str(msg.get("model") or "claude-sonnet-4-5")
            cwd = str(item.get("cwd") or slug_ws or "(claude)")
            sid = str(item.get("sessionId") or fpath.stem)
            events.append((ts, "claude", model, sid, cwd, in_unc, c_read, out_t, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="claude",
    discover=discover_claude_files,
    parse=parse_claude_file,
)
