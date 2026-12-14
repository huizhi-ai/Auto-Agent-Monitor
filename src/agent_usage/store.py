from __future__ import annotations

import concurrent.futures
import os
import sqlite3
import time
from pathlib import Path

from .adapters import (
    FILE_ADAPTERS,
    discover_hermes_dbs,
    file_sig,
    load_cursor_composer_meta,
    parse_ccswitch_sqlite,
    parse_codex_sqlite,
    parse_devin_incremental,
    parse_hermes_sqlite,
)
from .config import (
    ANTIGRAVITY_SUMMARIES_DB,
    CC_SWITCH_DB,
    CODEX_STATE_DB,
    DEVIN_DB,
    INDEX_DB,
)

SCHEMA_VERSION = "2"


def load_session_titles(
    devin_db: Path,
    cursor_meta: dict[str, dict] | None = None,
    antigravity_db: Path | None = None,
    codex_db: Path | None = None,
) -> dict[str, str]:
    """Collect human-readable session titles across agent stores."""
    titles: dict[str, str] = {}
    if cursor_meta:
        for cid, m in cursor_meta.items():
            if m.get("name"):
                titles[f"cursor:{cid}"] = m["name"]

    if devin_db.exists():
        try:
            conn = sqlite3.connect(f"file:{devin_db}?mode=ro", uri=True)
            for sid, title in conn.execute("SELECT id, title FROM sessions WHERE title IS NOT NULL AND title != ''"):
                titles[f"devin:{sid}"] = str(title).strip()
            conn.close()
        except Exception:
            pass

    ag_db = antigravity_db or ANTIGRAVITY_SUMMARIES_DB
    if ag_db.exists():
        try:
            conn = sqlite3.connect(f"file:{ag_db}?mode=ro", uri=True)
            for cid, title in conn.execute("SELECT conversation_id, title FROM conversation_summaries WHERE title != ''"):
                titles[f"antigravity:{cid}"] = str(title).strip()
            conn.close()
        except Exception:
            pass

    cx_db = codex_db or CODEX_STATE_DB
    if cx_db.exists():
        try:
            conn = sqlite3.connect(f"file:{cx_db}?immutable=1", uri=True)
            for tid, title, first_msg in conn.execute("SELECT id, title, first_user_message FROM threads"):
                raw = str(title or "").strip() or (str(first_msg or "").strip().splitlines()[0][:60] if first_msg else "")
                if raw:
                    titles[f"codex:{tid}"] = raw
            conn.close()
        except Exception:
            pass

    return titles


def _init_index_db(conn: sqlite3.Connection, reset: bool = False):
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    ver_row = None
    if not reset:
        try:
            ver_row = conn.execute("SELECT val FROM schema_info WHERE key = 'schema_version'").fetchone()
        except sqlite3.Error:
            ver_row = None
    if reset or not ver_row or ver_row[0] != SCHEMA_VERSION:
        conn.executescript(
            """
            DROP TABLE IF EXISTS events;
            DROP TABLE IF EXISTS source_files;
            DROP TABLE IF EXISTS devin_rows;
            DROP TABLE IF EXISTS session_titles;
            DROP TABLE IF EXISTS schema_info;

            CREATE TABLE schema_info (key TEXT PRIMARY KEY, val TEXT);
            CREATE TABLE source_files (path TEXT PRIMARY KEY, sig_mtime INTEGER, sig_size INTEGER, agent TEXT);
            CREATE TABLE events (
                source_path TEXT NOT NULL,
                ts REAL NOT NULL,
                agent TEXT NOT NULL,
                model TEXT NOT NULL,
                sid TEXT NOT NULL,
                wdir TEXT NOT NULL,
                in_unc INTEGER NOT NULL,
                c_read INTEGER NOT NULL,
                out_t INTEGER NOT NULL,
                is_est INTEGER NOT NULL
            );
            CREATE INDEX idx_events_ts ON events(ts);
            CREATE INDEX idx_events_src ON events(source_path);
            CREATE INDEX idx_events_ag ON events(agent);
            CREATE TABLE devin_rows (
                sid TEXT NOT NULL,
                mid TEXT NOT NULL,
                ts REAL NOT NULL,
                model TEXT NOT NULL,
                wdir TEXT NOT NULL,
                in_unc INTEGER NOT NULL,
                c_read INTEGER NOT NULL,
                out_t INTEGER NOT NULL,
                PRIMARY KEY (sid, mid)
            );
            CREATE TABLE session_titles (full_sid TEXT PRIMARY KEY, title TEXT NOT NULL);
            """
        )
        conn.execute("INSERT OR REPLACE INTO schema_info VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
        conn.commit()


def read_cached_index(index_db: Path | None = None) -> tuple[list[tuple], dict[str, str]]:
    """Fast startup read directly from SQLite index without re-parsing sources."""
    dbp = index_db or INDEX_DB
    if not dbp.exists():
        return [], {}
    try:
        conn = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True, timeout=2.0)
        ver = conn.execute("SELECT val FROM schema_info WHERE key = 'schema_version'").fetchone()
        if not ver or ver[0] != SCHEMA_VERSION:
            conn.close()
            return [], {}
        evs = [
            (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], bool(r[8]))
            for r in conn.execute(
                "SELECT ts, agent, model, sid, wdir, in_unc, c_read, out_t, is_est FROM events ORDER BY ts"
            )
        ]
        titles = {r[0]: r[1] for r in conn.execute("SELECT full_sid, title FROM session_titles")}
        conn.close()
        return evs, titles
    except Exception:
        return [], {}


def sync_all_events(
    devin_db: Path = DEVIN_DB,
    force_refresh: bool = False,
    index_db: Path | None = None,
) -> tuple[list[tuple], dict[str, str], float, bool]:
    """Incremental SQLite-backed synchronization across all registered agent adapters."""
    t0 = time.perf_counter()
    dbp = index_db or INDEX_DB
    dbp.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(dbp), timeout=10.0)
    _init_index_db(conn, reset=force_refresh)

    existing_sources: dict[str, tuple[int, int, str]] = {
        r[0]: (int(r[1]), int(r[2]), str(r[3]))
        for r in conn.execute("SELECT path, sig_mtime, sig_size, agent FROM source_files")
    }
    meta = {r[0]: r[1] for r in conn.execute("SELECT key, val FROM schema_info")}

    live_paths: set[str] = set()
    to_parse: list[tuple[str, tuple[int, int], Path, object]] = []
    for adapter in FILE_ADAPTERS:
        for fp in adapter.discover():
            sig = file_sig(fp)
            if sig is None:
                continue
            key = str(fp)
            live_paths.add(key)
            prev = existing_sources.get(key)
            if prev is None or (prev[0], prev[1]) != sig:
                to_parse.append((key, sig, fp, adapter))

    # Special DB source keys
    if CODEX_STATE_DB.exists():
        live_paths.add(str(CODEX_STATE_DB))
    for hdb in discover_hermes_dbs():
        live_paths.add(str(hdb))
    if CC_SWITCH_DB.exists():
        live_paths.add(str(CC_SWITCH_DB))
    if devin_db.exists():
        live_paths.add("__devin__")

    stale_paths = [p for p in existing_sources if p not in live_paths]
    extra_titles: dict[str, str] = {}
    contexts: dict[str, dict] = {}
    parsed_batches: list[tuple[str, tuple[int, int], str, list[tuple]]] = []

    if to_parse:
        needed_keys = {ad.key for _, _, _, ad in to_parse}
        for ad in FILE_ADAPTERS:
            if ad.key in needed_keys:
                contexts[ad.key] = ad.load_context()

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(2, os.cpu_count() or 4))) as pool:
            futs = {
                pool.submit(ad.parse, fp, contexts.get(ad.key, {})): (key, sig, ad.key)
                for key, sig, fp, ad in to_parse
            }
            for fut in concurrent.futures.as_completed(futs):
                key, sig, ag_key = futs[fut]
                try:
                    evs = fut.result()
                except Exception:
                    evs = []
                parsed_batches.append((key, sig, ag_key, evs))

    # Write newly parsed file batches first so DB queries see up-to-date covered session IDs
    files_changed = bool(parsed_batches or stale_paths)
    if files_changed:
        with conn:
            for sp in stale_paths:
                conn.execute("DELETE FROM events WHERE source_path = ?", (sp,))
                conn.execute("DELETE FROM source_files WHERE path = ?", (sp,))
            for key, sig, ag_key, evs in parsed_batches:
                conn.execute("DELETE FROM events WHERE source_path = ?", (key,))
                if evs:
                    conn.executemany(
                        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [(key, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], 1 if e[8] else 0) for e in evs],
                    )
                conn.execute("INSERT OR REPLACE INTO source_files VALUES (?,?,?,?)", (key, sig[0], sig[1], ag_key))

    # Codex archived SQLite
    codex_db_changed = False
    if CODEX_STATE_DB.exists():
        csig = file_sig(CODEX_STATE_DB)
        ckey = str(CODEX_STATE_DB)
        prev_cx = existing_sources.get(ckey)
        if csig is not None and (prev_cx is None or (prev_cx[0], prev_cx[1]) != csig or files_changed):
            covered_codex = {
                r[0]
                for r in conn.execute("SELECT DISTINCT sid FROM events WHERE agent = 'codex' AND source_path != ?", (ckey,))
            }
            cevs = parse_codex_sqlite(CODEX_STATE_DB, covered_codex)
            with conn:
                conn.execute("DELETE FROM events WHERE source_path = ?", (ckey,))
                if cevs:
                    conn.executemany(
                        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [(ckey, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], 1 if e[8] else 0) for e in cevs],
                    )
                conn.execute("INSERT OR REPLACE INTO source_files VALUES (?,?,?,?)", (ckey, csig[0], csig[1], "codex"))
            codex_db_changed = True

    # Hermes SQLite stores
    hermes_changed = False
    for hdb in discover_hermes_dbs():
        hsig = file_sig(hdb)
        hkey = str(hdb)
        prev_h = existing_sources.get(hkey)
        if hsig is not None and (prev_h is None or (prev_h[0], prev_h[1]) != hsig):
            hevs, htitles = parse_hermes_sqlite(hdb)
            extra_titles.update(htitles)
            with conn:
                conn.execute("DELETE FROM events WHERE source_path = ?", (hkey,))
                if hevs:
                    conn.executemany(
                        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [(hkey, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], 1 if e[8] else 0) for e in hevs],
                    )
                conn.execute("INSERT OR REPLACE INTO source_files VALUES (?,?,?,?)", (hkey, hsig[0], hsig[1], "hermes"))
            hermes_changed = True

    # Devin incremental SQLite
    devin_changed = False
    if devin_db.exists():
        dsig = file_sig(devin_db)
        prev_dev = existing_sources.get("__devin__")
        if dsig is not None and (prev_dev is None or (prev_dev[0], prev_dev[1]) != dsig):
            by_msg = {
                (r[0], r[1]): (r[2], "devin", r[3], r[0], r[4], r[5], r[6], r[7], False)
                for r in conn.execute("SELECT sid, mid, ts, model, wdir, in_unc, c_read, out_t FROM devin_rows")
            }
            prev_row_id = int(meta.get("devin_last_row_id") or 0)
            new_state, dev_evs = parse_devin_incremental(
                devin_db, None if force_refresh else {"last_row_id": prev_row_id, "by_msg": by_msg}
            )
            with conn:
                conn.execute("DELETE FROM devin_rows")
                conn.executemany(
                    "INSERT INTO devin_rows VALUES (?,?,?,?,?,?,?,?)",
                    [(k[0], k[1], v[0], v[2], v[4], v[5], v[6], v[7]) for k, v in new_state["by_msg"].items()],
                )
                conn.execute("DELETE FROM events WHERE source_path = '__devin__'")
                if dev_evs:
                    conn.executemany(
                        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [("__devin__", e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], 0) for e in dev_evs],
                    )
                conn.execute(
                    "INSERT OR REPLACE INTO schema_info VALUES ('devin_last_row_id', ?)",
                    (str(new_state["last_row_id"]),),
                )
                conn.execute("INSERT OR REPLACE INTO source_files VALUES ('__devin__', ?, ?, 'devin')", (dsig[0], dsig[1]))
            devin_changed = True

    # CC-Switch proxy SQLite (runs after native file/DB syncs so covered_sids is current)
    ccswitch_changed = False
    if CC_SWITCH_DB.exists():
        ccsig = file_sig(CC_SWITCH_DB)
        cckey = str(CC_SWITCH_DB)
        prev_cc = existing_sources.get(cckey)
        if ccsig is not None and (prev_cc is None or (prev_cc[0], prev_cc[1]) != ccsig or files_changed or codex_db_changed):
            covered_all = {
                r[0]
                for r in conn.execute("SELECT DISTINCT sid FROM events WHERE source_path != ?", (cckey,))
            }
            ccevs, cctitles = parse_ccswitch_sqlite(CC_SWITCH_DB, covered_all)
            extra_titles.update(cctitles)
            with conn:
                conn.execute("DELETE FROM events WHERE source_path = ?", (cckey,))
                if ccevs:
                    conn.executemany(
                        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                        [(cckey, e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], 1 if e[8] else 0) for e in ccevs],
                    )
                conn.execute("INSERT OR REPLACE INTO source_files VALUES (?,?,?,?)", (cckey, ccsig[0], ccsig[1], "ccswitch"))
            ccswitch_changed = True

    changed = bool(files_changed or codex_db_changed or hermes_changed or devin_changed or ccswitch_changed)
    title_cnt = conn.execute("SELECT COUNT(*) FROM session_titles").fetchone()[0]

    if changed or title_cnt == 0:
        cursor_meta = contexts.get("cursor")
        if cursor_meta is None and (title_cnt == 0 or devin_changed or codex_db_changed):
            cursor_meta = load_cursor_composer_meta()
        fresh_titles = load_session_titles(devin_db, cursor_meta)
        fresh_titles.update(extra_titles)
        if fresh_titles:
            with conn:
                conn.executemany(
                    "INSERT OR REPLACE INTO session_titles VALUES (?,?)",
                    list(fresh_titles.items()),
                )

    all_events = [
        (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], bool(r[8]))
        for r in conn.execute(
            "SELECT ts, agent, model, sid, wdir, in_unc, c_read, out_t, is_est FROM events ORDER BY ts"
        )
    ]
    titles = {r[0]: r[1] for r in conn.execute("SELECT full_sid, title FROM session_titles")}
    conn.close()

    return all_events, titles, (time.perf_counter() - t0) * 1000, changed
