from __future__ import annotations

import sqlite3
from pathlib import Path

from ..config import parse_any_ts


def parse_devin_incremental(db_path: Path, prev_state: dict | None = None) -> tuple[dict, list[tuple]]:
    """Incrementally query Devin message_nodes by row_id while deduplicating (session_id, message_id)."""
    by_msg: dict[tuple[str, str], tuple] = {}
    last_row_id = 0
    if prev_state and isinstance(prev_state.get("by_msg"), dict):
        by_msg = dict(prev_state["by_msg"])
        last_row_id = int(prev_state.get("last_row_id") or 0)

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        db_max_row = conn.execute("SELECT COALESCE(MAX(row_id), 0) FROM message_nodes").fetchone()[0]
        if db_max_row < last_row_id:
            by_msg.clear()
            last_row_id = 0

        if db_max_row > last_row_id or not by_msg:
            rows = conn.execute(
                """
                SELECT
                    m.session_id,
                    COALESCE(json_extract(m.chat_message, '$.message_id'), CAST(m.row_id AS TEXT)) AS mid,
                    MAX(m.created_at) AS c1,
                    MAX(json_extract(m.chat_message, '$.metadata.created_at')) AS c2,
                    COALESCE(MAX(json_extract(m.chat_message, '$.metadata.generation_model')), 'swe-2-1-max') AS model,
                    COALESCE(MAX(s.working_directory), '(devin)') AS wdir,
                    MAX(COALESCE(
                        CAST(json_extract(m.chat_message, '$.metadata.metrics.input_tokens') AS INTEGER),
                        CAST(json_extract(m.metadata, '$.num_tokens_preceding') AS INTEGER),
                        0
                    )) AS raw_in,
                    MAX(COALESCE(CAST(json_extract(m.chat_message, '$.metadata.metrics.cache_creation_tokens') AS INTEGER), 0)) AS cache_w,
                    MAX(COALESCE(CAST(json_extract(m.chat_message, '$.metadata.metrics.cache_read_tokens') AS INTEGER), 0)) AS cache_r,
                    MAX(COALESCE(
                        CAST(json_extract(m.chat_message, '$.metadata.metrics.output_tokens') AS INTEGER),
                        CAST(json_extract(m.chat_message, '$.metadata.num_tokens') AS INTEGER),
                        0
                    )) AS out_t
                FROM message_nodes m
                LEFT JOIN sessions s ON m.session_id = s.id
                WHERE m.row_id > ? AND json_extract(m.chat_message, '$.role') = 'assistant'
                GROUP BY m.session_id, mid
                """,
                (last_row_id,),
            ).fetchall()
            for sid, mid, c1, c2, model, wdir, raw_in, cache_w, cache_r, out_t in rows:
                ts = parse_any_ts(c1) or parse_any_ts(c2)
                if ts is None:
                    continue
                in_unc = int(raw_in or 0) + int(cache_w or 0)
                c_read = int(cache_r or 0)
                o_tok = int(out_t or 0)
                key = (str(sid), str(mid))
                prev = by_msg.get(key)
                if prev is not None:
                    in_unc = max(prev[5], in_unc)
                    c_read = max(prev[6], c_read)
                    o_tok = max(prev[7], o_tok)
                    ts = max(prev[0], ts)
                by_msg[key] = (ts, "devin", str(model), str(sid), str(wdir), in_unc, c_read, o_tok, False)
            last_row_id = int(db_max_row)
        conn.close()
    except Exception:
        pass

    new_state = {"last_row_id": last_row_id, "by_msg": by_msg}
    return new_state, list(by_msg.values())
