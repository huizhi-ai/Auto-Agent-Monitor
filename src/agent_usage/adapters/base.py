from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

_UNIX_SLUG_ROOTS = ("Users-", "home-", "root-", "tmp-", "var-", "opt-", "mnt-", "srv-")


def extract_tokens_split(obj: dict) -> tuple[int, int, int]:
    """Return (uncached_input_tokens, cache_read_tokens, output_tokens)."""
    if not isinstance(obj, dict):
        return 0, 0, 0
    in_uncached = 0
    cache_read = 0
    out_tok = 0
    for k in (
        "inputTokens", "input_tokens", "promptTokens", "prompt_tokens",
        "promptTokenCount", "contextTokens", "num_tokens_preceding",
        "cacheCreationInputTokens", "cache_creation_input_tokens",
        "cache_creation_tokens", "cacheCreationTokens", "cache_write_input_tokens",
    ):
        v = obj.get(k)
        if isinstance(v, (int, float)):
            in_uncached += int(v)
    for k in (
        "cacheReadInputTokens", "cache_read_input_tokens", "cache_read_tokens",
        "cacheReadTokens", "cachedContentTokenCount", "cached_tokens", "cached_input_tokens",
    ):
        v = obj.get(k)
        if isinstance(v, (int, float)):
            cache_read += int(v)
    for k in (
        "outputTokens", "output_tokens", "completionTokens",
        "completion_tokens", "candidatesTokenCount", "thoughtsTokenCount",
        "reasoningTokens", "num_tokens",
    ):
        v = obj.get(k)
        if isinstance(v, (int, float)):
            out_tok += int(v)

    if in_uncached == 0 and cache_read == 0 and out_tok == 0:
        for sub_k in ("tokenCount", "usage", "usageMetadata", "token_usage", "metadata", "metrics"):
            sub = obj.get(sub_k)
            if isinstance(sub, dict):
                su, sc, so = extract_tokens_split(sub)
                in_uncached += su
                cache_read += sc
                out_tok += so
    return in_uncached, cache_read, out_tok


def decode_workspace_slug(slug: str) -> str:
    """Resolve Claude/Cursor project folder slugs back to real filesystem paths."""
    clean = slug[1:] if slug.startswith("-") else slug
    if not clean.startswith(_UNIX_SLUG_ROOTS):
        return slug
    parts = clean.split("-")
    cur = Path("/")
    segs: list[str] = []
    i = 0
    while i < len(parts):
        matched = False
        for j in range(len(parts), i, -1):
            cand = "-".join(parts[i:j])
            for variant in (cand, "." + cand, cand.replace("-", "_")):
                nxt = cur / variant
                if nxt.exists():
                    cur = nxt
                    segs.append(variant)
                    i = j
                    matched = True
                    break
            if matched:
                break
        if not matched:
            cur = cur / parts[i]
            segs.append(parts[i])
            i += 1
    return "/" + "/".join(segs)


def canonical_project(wdir: str, merge_worktrees: bool, home_str: str) -> str:
    if not merge_worktrees:
        return wdir.replace(home_str, "~")
    norm = wdir.replace("\\", "/").replace("/gemini/antigravity/worktrees/", "/.gemini/antigravity/worktrees/")
    for marker in ("/.gemini/antigravity/worktrees/", "/.cursor/worktrees/"):
        if marker in norm:
            tail = norm.split(marker, 1)[1]
            group = tail.split("/", 1)[0]
            if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", group):
                return f"worktree:swarm-{group[:8]}"
            if group:
                return f"worktree:{group}"
    return wdir.replace(home_str, "~")


def matches_project(wdir: str, p_kw: str | None, p_exact: bool, merge_wt: bool, home_str: str) -> bool:
    if not p_kw:
        return True
    if p_kw.startswith("worktree:"):
        return canonical_project(wdir, True, home_str).lower() == p_kw
    wl = wdir.lower()
    if p_exact:
        return wl == p_kw
    return p_kw in wl


def file_sig(fp: Path) -> tuple[int, int] | None:
    try:
        st = fp.stat()
    except OSError:
        return None
    wal = Path(str(fp) + "-wal")
    wal_sig = 0
    if wal.exists():
        try:
            wst = wal.stat()
            wal_sig = wst.st_mtime_ns ^ wst.st_size
        except OSError:
            pass
    return (st.st_mtime_ns ^ wal_sig, st.st_size)


@dataclass
class FileAdapter:
    """Declarative plugin descriptor for log-file-based coding agent adapters."""

    key: str
    discover: Callable[[], list[Path]]
    parse: Callable[[Path, dict], list[tuple]]
    load_context: Callable[[], dict] = field(default_factory=lambda: (lambda: {}))
