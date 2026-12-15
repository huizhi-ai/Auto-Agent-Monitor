from __future__ import annotations

import json
import os
from pathlib import Path

from ..config import HOME, _appdata_dir, _xdg_config_home, parse_any_ts
from .base import FileAdapter

_EXT_IDS = ("saoudrizwan.claude-dev", "rooveterinaryinc.roo-cline")


def get_cline_task_dirs() -> list[Path]:
    env_dir = os.environ.get("CLINE_TASKS_DIR")
    if env_dir:
        return [Path(env_dir).expanduser()]

    roots = [
        HOME / "Library/Application Support/Code/User/globalStorage",
        HOME / "Library/Application Support/Cursor/User/globalStorage",
        HOME / "Library/Application Support/Windsurf/User/globalStorage",
        _xdg_config_home() / "Code/User/globalStorage",
        _xdg_config_home() / "Cursor/User/globalStorage",
        _appdata_dir() / "Code/User/globalStorage",
        _appdata_dir() / "Cursor/User/globalStorage",
    ]
    out: list[Path] = []
    for root in roots:
        for ext_id in _EXT_IDS:
            tdir = root / ext_id / "tasks"
            if tdir.is_dir():
                out.append(tdir)
    return out


def discover_cline_files(task_dirs: list[Path] | None = None) -> list[Path]:
    files: list[Path] = []
    for tdir in (task_dirs if task_dirs is not None else get_cline_task_dirs()):
        if not tdir.exists():
            continue
        try:
            for sub in tdir.iterdir():
                ui_f = sub / "ui_messages.json"
                if ui_f.is_file():
                    files.append(ui_f)
        except OSError:
            pass
    return files


def _read_task_meta(task_dir: Path) -> tuple[str, str]:
    workspace = "(cline)"
    model = "claude-sonnet-4-5"
    meta_f = task_dir / "task_metadata.json"
    if meta_f.is_file():
        try:
            meta = json.loads(meta_f.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(meta, dict):
                if meta.get("workspace") or meta.get("cwd"):
                    workspace = str(meta.get("workspace") or meta.get("cwd"))
                if isinstance(meta.get("model_usage"), list) and meta["model_usage"]:
                    first = meta["model_usage"][0]
                    if isinstance(first, dict) and first.get("model_id"):
                        model = str(first["model_id"])
                elif meta.get("model"):
                    model = str(meta["model"])
        except Exception:
            pass
    return workspace, model


def parse_cline_file(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        task_id = fpath.parent.name
        workspace, default_model = _read_task_meta(fpath.parent)
        raw = json.loads(fpath.read_text(encoding="utf-8", errors="ignore"))
        if not isinstance(raw, list):
            return events

        for item in raw:
            if not isinstance(item, dict) or item.get("say") != "api_req_started":
                continue
            text = item.get("text")
            if not isinstance(text, str) or not text.strip():
                continue
            try:
                info = json.loads(text)
            except Exception:
                continue
            if not isinstance(info, dict):
                continue

            in_tok = int(info.get("tokensIn") or 0)
            c_write = int(info.get("cacheWrites") or 0)
            c_read = int(info.get("cacheReads") or 0)
            out_t = int(info.get("tokensOut") or 0)
            in_unc = in_tok + c_write
            if in_unc + c_read + out_t <= 0:
                continue

            ts = parse_any_ts(item.get("ts")) or mtime
            model = str(info.get("model") or info.get("modelId") or default_model)
            events.append((ts, "cline", model, task_id, workspace, in_unc, c_read, out_t, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="cline",
    discover=discover_cline_files,
    parse=parse_cline_file,
)
