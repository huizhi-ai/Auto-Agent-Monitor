from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path

from ..config import HOME
from .base import FileAdapter

_STARTED_RE = re.compile(r"^#\s*aider chat started at\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s*$")
_TOKENS_RE = re.compile(
    r"Tokens:\s*([0-9]+(?:\.[0-9]+)?[kKmM]?)\s*sent,\s*([0-9]+(?:\.[0-9]+)?[kKmM]?)\s*received"
)


def _parse_human_count(raw: str) -> int:
    s = raw.strip().lower()
    mult = 1
    if s.endswith("k"):
        mult = 1000
        s = s[:-1]
    elif s.endswith("m"):
        mult = 1_000_000
        s = s[:-1]
    try:
        return max(0, int(round(float(s) * mult)))
    except ValueError:
        return 0


def discover_aider_files(search_roots: list[Path] | None = None) -> list[Path]:
    env_file = os.environ.get("AIDER_CHAT_HISTORY_FILE")
    if env_file:
        fp = Path(env_file).expanduser()
        return [fp] if fp.is_file() else []

    roots = search_roots if search_roots is not None else [
        HOME,
        HOME / "code",
        HOME / "projects",
        HOME / "src",
        HOME / "workspace",
        HOME / "Desktop",
    ]
    found: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        direct = root / ".aider.chat.history.md"
        if direct.is_file() and direct.resolve() not in seen:
            seen.add(direct.resolve())
            found.append(direct)
        if root == HOME:
            continue
        try:
            for sub in root.iterdir():
                if not sub.is_dir() or sub.name.startswith("."):
                    continue
                cand = sub / ".aider.chat.history.md"
                if cand.is_file() and cand.resolve() not in seen:
                    seen.add(cand.resolve())
                    found.append(cand)
        except OSError:
            pass
    return found


def parse_aider_file(fpath: Path, _ctx: dict | None = None) -> list[tuple]:
    events: list[tuple] = []
    try:
        mtime = fpath.stat().st_mtime
        wdir = str(fpath.parent)
        cur_ts = mtime
        sess_idx = 0
        cur_sid = f"{fpath.parent.name}-0"

        for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
            m_start = _STARTED_RE.match(line.strip())
            if m_start:
                sess_idx += 1
                try:
                    cur_ts = dt.datetime.strptime(m_start.group(1), "%Y-%m-%d %H:%M:%S").timestamp()
                except ValueError:
                    pass
                cur_sid = f"{fpath.parent.name}-{sess_idx}"
                continue

            m_tok = _TOKENS_RE.search(line)
            if not m_tok:
                continue
            in_tok = _parse_human_count(m_tok.group(1))
            out_tok = _parse_human_count(m_tok.group(2))
            if in_tok + out_tok <= 0:
                continue
            cur_ts += 1.0
            events.append((cur_ts, "aider", "aider-chat", cur_sid, wdir, in_tok, 0, out_tok, False))
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="aider",
    discover=discover_aider_files,
    parse=parse_aider_file,
)
