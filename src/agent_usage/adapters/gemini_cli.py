from __future__ import annotations

import json
from pathlib import Path

from ..config import get_gemini_cli_tmp_dirs, parse_any_ts
from .base import FileAdapter, extract_tokens_split


def discover_gemini_cli_files(tmp_dirs: list[Path] | None = None) -> list[Path]:
    files: list[Path] = []
    for root in (tmp_dirs if tmp_dirs is not None else get_gemini_cli_tmp_dirs()):
        if not root.exists():
            continue
        for pat in ("*/chats/*.json", "*/chats/*.jsonl"):
            files.extend([fp for fp in root.glob(pat) if fp.is_file()])
    return files


def parse_gemini_cli_file(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        raw = fpath.read_text(encoding="utf-8", errors="ignore").strip()
        if not raw:
            return events

        items: list[dict] = []
        default_sid = fpath.stem
        default_cwd = "(gemini-cli)"
        default_model = "gemini-2.5-flash"

        if fpath.suffix == ".jsonl":
            for line in raw.splitlines():
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        items.append(obj)
                except Exception:
                    continue
        else:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                default_sid = str(obj.get("sessionId") or obj.get("id") or default_sid)
                default_cwd = str(obj.get("cwd") or obj.get("projectPath") or obj.get("project") or default_cwd)
                if obj.get("model"):
                    default_model = str(obj["model"])
                msgs = obj.get("messages") or obj.get("history") or obj.get("turns")
                if isinstance(msgs, list):
                    items = [m for m in msgs if isinstance(m, dict)]
                else:
                    items = [obj]
            elif isinstance(obj, list):
                items = [m for m in obj if isinstance(m, dict)]

        for m in items:
            in_unc, c_read, out_t = extract_tokens_split(m)
            if in_unc + c_read + out_t <= 0:
                continue
            ts = parse_any_ts(m.get("timestamp") or m.get("created_at") or m.get("createdAt")) or mtime
            model = str(m.get("model") or m.get("modelVersion") or default_model)
            sid = str(m.get("sessionId") or default_sid)
            cwd = str(m.get("cwd") or default_cwd)
            events.append((ts, "gemini_cli", model, sid, cwd, in_unc, c_read, out_t, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="gemini_cli",
    discover=discover_gemini_cli_files,
    parse=parse_gemini_cli_file,
)
