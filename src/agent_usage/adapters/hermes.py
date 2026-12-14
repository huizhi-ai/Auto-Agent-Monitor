from __future__ import annotations

import sqlite3
from pathlib import Path

from ..config import get_hermes_state_dbs, parse_any_ts


def discover_hermes_dbs(dbs: list[Path] | None = None) -> list[Path]:
    return [p for p in (dbs if dbs is not None else get_hermes_state_dbs()) if p.is_file()]


def parse_hermes_sqlite(db_path: Path) -> tuple[list[tuple], dict[str, str]]:
    """Parse Hermes Agent state.db sessions table defensively across schema variants."""
    events: list[tuple] = []
    titles: dict[str, str] = {}
    conn = None
    try:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
            cols_info = conn.execute("PRAGMA table_info(sessions)").fetchall()
        except sqlite3.OperationalError:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            conn = sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)
            cols_info = conn.execute("PRAGMA table_info(sessions)").fetchall()

        cols = {str(r[1]).lower(): str(r[1]) for r in cols_info}
        if not cols:
            return events, titles

        id_col = cols.get("id") or cols.get("session_id")
        in_col = cols.get("input_tokens") or cols.get("prompt_tokens")
        out_col = cols.get("output_tokens") or cols.get("completion_tokens")
        if not id_col or not in_col or not out_col:
            return events, titles

        cr_col = cols.get("cache_read_tokens") or cols.get("cached_tokens")
        rs_col = cols.get("reasoning_tokens")
        model_col = cols.get("model")
        ts_col = cols.get("updated_at") or cols.get("started_at") or cols.get("created_at")
        cwd_col = cols.get("cwd") or cols.get("workspace") or cols.get("working_directory")
        title_col = cols.get("title") or cols.get("summary")

        sel_cols = [
            f'"{id_col}"',
            f'"{model_col}"' if model_col else "'hermes'",
            f'"{ts_col}"' if ts_col else "NULL",
            f'"{cwd_col}"' if cwd_col else "'(hermes)'",
            f'"{in_col}"',
            f'"{cr_col}"' if cr_col else "0",
            f'"{out_col}"',
            f'"{rs_col}"' if rs_col else "0",
            f'"{title_col}"' if title_col else "NULL",
        ]
        sql = f'SELECT {", ".join(sel_cols)} FROM sessions'
        for sid_raw, model, ts_raw, cwd, in_t, cr_t, out_t, rs_t, title in conn.execute(sql).fetchall():
            in_v = max(0, int(in_t or 0))
            cr_v = max(0, int(cr_t or 0))
            out_v = max(0, int(out_t or 0)) + max(0, int(rs_t or 0))
            if in_v + cr_v + out_v <= 0:
                continue
            ts = parse_any_ts(ts_raw) or db_path.stat().st_mtime
            sid = str(sid_raw)
            events.append((ts, "hermes", str(model or "hermes"), sid, str(cwd or "(hermes)"), in_v, cr_v, out_v, False))
            if title:
                titles[f"hermes:{sid}"] = str(title).strip()
    except Exception:
        pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return events, titles
