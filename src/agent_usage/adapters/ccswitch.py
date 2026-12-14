from __future__ import annotations

import sqlite3
from pathlib import Path

from ..config import parse_any_ts


def parse_ccswitch_sqlite(db_path: Path, covered_sids: set[str]) -> tuple[list[tuple], dict[str, str]]:
    """Capture CC-Switch local proxy API requests (deduped against mirrored session logs)."""
    events: list[tuple] = []
    titles: dict[str, str] = {}
    conn = None
    try:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
            prov_rows = conn.execute("SELECT id, name FROM providers").fetchall()
        except sqlite3.OperationalError:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            conn = sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)
            prov_rows = conn.execute("SELECT id, name FROM providers").fetchall()

        prov_map = {str(pid): str(pname) for pid, pname in prov_rows if pid}
        rows = conn.execute(
            """
            SELECT request_id, provider_id, app_type, model, request_model,
                   input_tokens, output_tokens, cache_read_tokens, cache_creation_tokens,
                   input_token_semantics, session_id, created_at
            FROM proxy_request_logs
            WHERE data_source = 'proxy'
              AND (input_tokens + output_tokens + cache_read_tokens + cache_creation_tokens) > 0
            """
        ).fetchall()
        for req_id, prov_id, app_type, model, req_model, in_tok, out_t, c_read, c_write, sem, sid_raw, ts_raw in rows:
            ts = parse_any_ts(ts_raw)
            if ts is None:
                continue
            raw_sid = str(sid_raw or "").strip()
            norm_sid = raw_sid[6:] if raw_sid.startswith("codex_") else raw_sid
            if (raw_sid and raw_sid in covered_sids) or (norm_sid and norm_sid in covered_sids):
                continue
            sid = raw_sid or str(req_id)

            in_v = max(0, int(in_tok or 0))
            cr_v = max(0, int(c_read or 0))
            cw_v = max(0, int(c_write or 0))
            out_v = max(0, int(out_t or 0))
            if int(sem or 2) == 1:
                in_unc = max(0, in_v - cr_v) + cw_v
            else:
                in_unc = in_v + cw_v
            if in_unc + cr_v + out_v <= 0:
                continue

            model_name = str(model or req_model or "proxy-unknown").strip()
            app_str = str(app_type or "api").strip()
            prov_name = prov_map.get(str(prov_id or ""), "").strip()
            if prov_name and prov_name.lower() != app_str.lower():
                wdir = f"proxy:{app_str} / {prov_name}"
            else:
                wdir = f"proxy:{app_str}"

            events.append((ts, "ccswitch", model_name, sid, wdir, in_unc, cr_v, out_v, False))
            tkey = f"ccswitch:{sid}"
            if tkey not in titles:
                req_m = str(req_model or "").strip()
                m_disp = f"{req_m} -> {model_name}" if (req_m and req_m != model_name) else model_name
                titles[tkey] = f"{app_str} · {prov_name or 'proxy'} ({m_disp})"
    except Exception:
        pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return events, titles
