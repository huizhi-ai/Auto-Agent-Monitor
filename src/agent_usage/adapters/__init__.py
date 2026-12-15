from __future__ import annotations

from .aider import ADAPTER as AIDER_ADAPTER
from .antigravity import ADAPTER as ANTIGRAVITY_ADAPTER
from .base import (
    FileAdapter,
    canonical_project,
    decode_workspace_slug,
    extract_tokens_split,
    file_sig,
    matches_project,
)
from .ccswitch import parse_ccswitch_sqlite
from .claude import ADAPTER as CLAUDE_ADAPTER
from .cline import ADAPTER as CLINE_ADAPTER
from .codex import ADAPTER as CODEX_ADAPTER, parse_codex_sqlite
from .cursor import ADAPTER as CURSOR_ADAPTER, load_cursor_composer_meta
from .devin import parse_devin_incremental
from .gemini_cli import ADAPTER as GEMINI_CLI_ADAPTER
from .hermes import discover_hermes_dbs, parse_hermes_sqlite
from .openclaw import ADAPTER as OPENCLAW_ADAPTER

FILE_ADAPTERS: list[FileAdapter] = [
    CURSOR_ADAPTER,
    ANTIGRAVITY_ADAPTER,
    CLAUDE_ADAPTER,
    CODEX_ADAPTER,
    GEMINI_CLI_ADAPTER,
    OPENCLAW_ADAPTER,
    CLINE_ADAPTER,
    AIDER_ADAPTER,
]

__all__ = [
    "FILE_ADAPTERS",
    "FileAdapter",
    "canonical_project",
    "decode_workspace_slug",
    "discover_hermes_dbs",
    "extract_tokens_split",
    "file_sig",
    "load_cursor_composer_meta",
    "matches_project",
    "parse_ccswitch_sqlite",
    "parse_codex_sqlite",
    "parse_devin_incremental",
    "parse_hermes_sqlite",
]
