"""Safe, idempotent setup/uninstall helpers for wiring agent-usage MCP, statusline, and hooks."""

from __future__ import annotations

import json
import re
import shlex
import shutil
from pathlib import Path
from typing import Any

from .mcp import resolve_mcp_command

SUPPORTED_MCP_TARGETS = ("claude", "codex", "cursor", "antigravity")


def _backup_and_write(path: Path, new_text: str, dry_run: bool) -> bool:
    old_text = path.read_text(encoding="utf-8") if path.exists() else None
    if old_text == new_text:
        return False
    if dry_run:
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    if old_text is not None:
        bak = path.with_name(path.name + ".bak")
        if not bak.exists():
            bak.write_text(old_text, encoding="utf-8")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(new_text, encoding="utf-8")
    tmp.replace(path)
    return True


def _upsert_json_mcp(path: Path, cmd: str, args: list[str], remove: bool, dry_run: bool) -> dict[str, Any]:
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{path} must contain a JSON object")
    else:
        if remove:
            return {"path": str(path), "status": "unchanged", "detail": "not present"}
        data = {}

    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"{path} field 'mcpServers' is not an object")

    if remove:
        if "agent-usage" not in servers:
            return {"path": str(path), "status": "unchanged", "detail": "agent-usage not configured"}
        del servers["agent-usage"]
    else:
        servers["agent-usage"] = {"command": cmd, "args": args}

    changed = _backup_and_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n", dry_run)
    action = "would_" if dry_run else ""
    if not changed:
        return {"path": str(path), "status": "unchanged", "detail": "already up to date"}
    return {"path": str(path), "status": f"{action}{'removed' if remove else 'configured'}"}


def _upsert_codex_toml(path: Path, cmd: str, args: list[str], remove: bool, dry_run: bool) -> dict[str, Any]:
    if path.exists():
        raw = path.read_text(encoding="utf-8")
    else:
        if remove:
            return {"path": str(path), "status": "unchanged", "detail": "not present"}
        raw = ""

    header_re = re.compile(r'^\s*\[mcp_servers\.(?:"agent-usage"|agent-usage)\]\s*$')
    any_header_re = re.compile(r"^\s*\[.+\]\s*$")
    lines = raw.splitlines(keepends=True)

    kept: list[str] = []
    skipping = False
    found_existing = False
    for line in lines:
        if skipping:
            if any_header_re.match(line):
                skipping = False
                kept.append(line)
            continue
        if header_re.match(line):
            skipping = True
            found_existing = True
            continue
        kept.append(line)

    if remove:
        if not found_existing:
            return {"path": str(path), "status": "unchanged", "detail": "agent-usage not configured"}
        new_text = "".join(kept).rstrip() + ("\n" if kept else "")
    else:
        args_toml = ", ".join(json.dumps(a) for a in args)
        block = f"\n[mcp_servers.agent-usage]\ncommand = {json.dumps(cmd)}\nargs = [{args_toml}]\n"
        body = "".join(kept).rstrip()
        new_text = (body + "\n" + block) if body else block.lstrip("\n")

    changed = _backup_and_write(path, new_text, dry_run)
    action = "would_" if dry_run else ""
    if not changed:
        return {"path": str(path), "status": "unchanged", "detail": "already up to date"}
    return {"path": str(path), "status": f"{action}{'removed' if remove else 'configured'}"}


def setup_mcp_clients(
    target: str = "auto",
    uninstall: bool = False,
    dry_run: bool = False,
    home_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Register or remove agent-usage stdio MCP server across supported coding agent configs."""
    home = home_dir or Path.home()
    cmd, args = resolve_mcp_command()
    if cmd == "agent-usage" or cmd.endswith("/agent-usage"):
        pass
    elif shutil.which("agent-usage"):
        cmd = shutil.which("agent-usage") or cmd

    targets_map: dict[str, tuple[str, Path]] = {
        "claude": ("json", home / ".claude.json"),
        "codex": ("toml", home / ".codex" / "config.toml"),
        "cursor": ("json", home / ".cursor" / "mcp.json"),
        "antigravity": ("json", home / ".gemini" / "antigravity" / "mcp_config.json"),
    }

    if target == "all":
        selected = list(SUPPORTED_MCP_TARGETS)
    elif target == "auto":
        selected = [
            name for name, (_, p) in targets_map.items()
            if p.exists() or p.parent.exists() and name != "claude" or (name == "claude" and (home / ".claude").exists())
        ]
        if not selected:
            selected = ["claude"]
    elif target in targets_map:
        selected = [target]
    else:
        raise ValueError(f"Unsupported setup target '{target}'")

    results: list[dict[str, Any]] = []
    for name in selected:
        kind, cfg_path = targets_map[name]
        try:
            res = _upsert_codex_toml(cfg_path, cmd, args, uninstall, dry_run) if kind == "toml" else _upsert_json_mcp(cfg_path, cmd, args, uninstall, dry_run)
            results.append({"target": name, **res})
        except Exception as exc:
            results.append({"target": name, "path": str(cfg_path), "status": "error", "detail": str(exc)})
    return results


def setup_claude_integration(
    mode: str,
    uninstall: bool = False,
    dry_run: bool = False,
    home_dir: Path | None = None,
) -> dict[str, Any]:
    """Configure Claude Code ~/.claude/settings.json statusLine or non-blocking Stop check hook."""
    home = home_dir or Path.home()
    settings_path = home / ".claude" / "settings.json"
    cmd, _ = resolve_mcp_command()
    base_cmd = shlex.quote(cmd) if cmd != "agent-usage" else "agent-usage"

    if settings_path.exists():
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{settings_path} must contain a JSON object")
    else:
        if uninstall:
            return {"target": f"claude:{mode}", "path": str(settings_path), "status": "unchanged", "detail": "not present"}
        data = {}

    if mode == "statusline":
        desired_cmd = f"{base_cmd} --statusline"
        if uninstall:
            cur = data.get("statusLine")
            if isinstance(cur, dict) and "agent-usage" in str(cur.get("command") or ""):
                del data["statusLine"]
            else:
                return {"target": "claude:statusline", "path": str(settings_path), "status": "unchanged", "detail": "not ours"}
        else:
            data["statusLine"] = {"type": "command", "command": desired_cmd}
    elif mode == "hook":
        desired_cmd = f"{base_cmd} --check --p90-pct 90 --quiet || true"
        hooks = data.setdefault("hooks", {})
        if not isinstance(hooks, dict):
            raise ValueError(f"{settings_path} field 'hooks' is not an object")
        stop_list = hooks.setdefault("Stop", [])
        if not isinstance(stop_list, list):
            raise ValueError(f"{settings_path} field 'hooks.Stop' is not an array")
        filtered = [
            item for item in stop_list
            if not (isinstance(item, dict) and any("agent-usage" in str(h.get("command", "")) for h in item.get("hooks", []) if isinstance(h, dict)))
        ]
        if uninstall:
            if len(filtered) == len(stop_list):
                return {"target": "claude:hook", "path": str(settings_path), "status": "unchanged", "detail": "not present"}
            if filtered:
                hooks["Stop"] = filtered
            else:
                hooks.pop("Stop", None)
        else:
            filtered.append({"hooks": [{"type": "command", "command": desired_cmd}]})
            hooks["Stop"] = filtered
    else:
        raise ValueError(f"Unsupported integration mode '{mode}'")

    changed = _backup_and_write(settings_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n", dry_run)
    action = "would_" if dry_run else ""
    if not changed:
        return {"target": f"claude:{mode}", "path": str(settings_path), "status": "unchanged", "detail": "already up to date"}
    return {"target": f"claude:{mode}", "path": str(settings_path), "status": f"{action}{'removed' if uninstall else 'configured'}"}
