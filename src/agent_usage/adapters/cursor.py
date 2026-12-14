from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ..config import CURSOR_PROJECT_ROOTS, CURSOR_STATE_DBS, estimate_tokens_from_text, parse_any_ts
from .base import FileAdapter, decode_workspace_slug, extract_tokens_split


def _cursor_project_workspace(fpath: Path) -> str:
    parts = fpath.parts
    if "projects" in parts:
        idx = parts.index("projects")
        if idx + 1 < len(parts):
            return decode_workspace_slug(parts[idx + 1])
    return "(cursor-cli)"


def load_cursor_composer_meta(state_dbs: list[Path] | None = None) -> dict[str, dict]:
    """Read composerData metadata via primary-key range scan."""
    meta: dict[str, dict] = {}
    for dbp in (state_dbs if state_dbs is not None else CURSOR_STATE_DBS):
        if not dbp.exists():
            continue
        try:
            conn = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
            rows = conn.execute(
                "SELECT key, value FROM cursorDiskKV WHERE key >= 'composerData:' AND key < 'composerData;'"
            ).fetchall()
            conn.close()
            for k, v in rows:
                cid = str(k).split(":", 1)[-1]
                if not cid or cid == "empty-state-draft" or not v:
                    continue
                try:
                    o = json.loads(v)
                except Exception:
                    continue
                raw_m = str((o.get("modelConfig") or {}).get("modelName") or "").strip()
                model = "cursor-auto" if raw_m in ("", "default") else raw_m
                ws_uri = ((o.get("workspaceIdentifier") or {}).get("uri") or {})
                ws = ws_uri.get("fsPath") or ws_uri.get("path") or ""
                if isinstance(ws, str) and ws.startswith("file://"):
                    ws = ws[7:]
                max_tok = int((o.get("promptTokenBreakdown") or {}).get("maxTokens") or 200_000)
                name = str(o.get("name") or "").strip()
                meta[cid] = {
                    "model": model,
                    "created_ts": parse_any_ts(o.get("createdAt")),
                    "updated_ts": parse_any_ts(o.get("lastUpdatedAt")),
                    "max_tok": max(32_000, max_tok),
                    "ws": str(ws) if ws else "",
                    "name": name,
                }
        except Exception:
            pass
    return meta


def discover_cursor_files(roots: list[Path] | None = None) -> list[Path]:
    by_stem: dict[str, Path] = {}
    for root in (roots if roots is not None else CURSOR_PROJECT_ROOTS):
        if not root.exists():
            continue
        for fp in root.rglob("*.jsonl"):
            if "agent-transcripts" not in fp.parts:
                continue
            try:
                st = fp.stat()
            except OSError:
                continue
            stem = fp.stem
            prev = by_stem.get(stem)
            if prev is None:
                by_stem[stem] = fp
            else:
                try:
                    pst = prev.stat()
                    if (st.st_size, st.st_mtime) > (pst.st_size, pst.st_mtime):
                        by_stem[stem] = fp
                except OSError:
                    by_stem[stem] = fp
    return list(by_stem.values())


def _extract_cursor_content_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for blk in content:
            if isinstance(blk, dict):
                if blk.get("text"):
                    parts.append(str(blk["text"]))
                elif blk.get("thinking"):
                    parts.append(str(blk["thinking"]))
                elif "input" in blk:
                    try:
                        parts.append(json.dumps(blk["input"], ensure_ascii=False))
                    except Exception:
                        parts.append(str(blk["input"]))
            elif isinstance(blk, str):
                parts.append(blk)
        return "\n".join(parts)
    return str(content or "")


def parse_cursor_file(fpath: Path, composer_meta: dict[str, dict] | None = None) -> list[tuple]:
    events: list[tuple] = []
    composer_meta = composer_meta or {}
    try:
        mtime = fpath.stat().st_mtime
        is_sub = "subagents" in fpath.parts
        stem_id = fpath.stem
        parent_id = fpath.parents[1].name if is_sub and len(fpath.parents) >= 2 else stem_id
        meta = composer_meta.get(stem_id) or composer_meta.get(parent_id) or {}

        default_model = meta.get("model") or "grok-4.7"
        max_tok = int(meta.get("max_tok") or 200_000)
        compact_hi = int(max_tok * 0.90)
        compact_lo = int(max_tok * 0.35)
        proj_guess = meta.get("ws") or _cursor_project_workspace(fpath)

        raw_lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
        parsed_items: list[dict] = []
        for line in raw_lines:
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            items = obj if isinstance(obj, list) else (obj.get("messages") or obj.get("turns") or [obj])
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        parsed_items.append(item)

        if not parsed_items:
            return events

        if not is_sub and meta.get("created_ts"):
            t_end = meta.get("updated_ts") or mtime
            t_start = min(meta["created_ts"], t_end)
        else:
            t_start = mtime
            t_end = mtime

        n_items = len(parsed_items)
        ctx_acc = 8_000 if is_sub else 20_000

        for idx, item in enumerate(parsed_items):
            msg = item.get("message") if isinstance(item.get("message"), dict) else item
            role = str(msg.get("role") or item.get("role") or item.get("type") or "").lower()
            text = _extract_cursor_content_text(
                msg.get("text") if msg.get("text") is not None else (
                    msg.get("content") if msg.get("content") is not None else item.get("text")
                )
            )
            explicit_ts = parse_any_ts(item.get("timestamp") or item.get("createdAt") or msg.get("createdAt"))
            if explicit_ts is not None:
                ts = explicit_ts
            elif n_items > 1 and t_end > t_start:
                ts = t_start + (t_end - t_start) * (idx / (n_items - 1))
            else:
                ts = t_end

            in_unc, c_read, out_t = extract_tokens_split(item)
            if in_unc == 0 and c_read == 0 and out_t == 0:
                in_unc, c_read, out_t = extract_tokens_split(msg)

            has_exact = (in_unc + c_read + out_t) > 0
            if role == "assistant" or has_exact:
                is_est = not has_exact
                if not has_exact:
                    out_t = estimate_tokens_from_text(text)
                    in_unc = ctx_acc
                ctx_acc += out_t
                if ctx_acc > compact_hi:
                    ctx_acc = compact_lo
                model = str(msg.get("model") or item.get("model") or default_model)
                cwd = str(item.get("cwd") or item.get("workingDirectory") or proj_guess)
                sid = str(item.get("sessionId") or parent_id)
                events.append((ts, "cursor", model, sid, cwd, in_unc, c_read, out_t, is_est))
            elif text:
                ctx_acc += estimate_tokens_from_text(text)
                if ctx_acc > compact_hi:
                    ctx_acc = compact_lo
    except Exception:
        pass
    return events


ADAPTER = FileAdapter(
    key="cursor",
    discover=discover_cursor_files,
    parse=parse_cursor_file,
    load_context=load_cursor_composer_meta,
)
