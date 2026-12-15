from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import re
import urllib.request
from importlib import resources
from pathlib import Path

HOME = Path.home()
LITELLM_PRICING_URL = "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"


def _appdata_dir() -> Path:
    env = os.environ.get("APPDATA")
    return Path(env) if env else (HOME / "AppData/Roaming")


def _localappdata_dir() -> Path:
    env = os.environ.get("LOCALAPPDATA")
    return Path(env) if env else (HOME / "AppData/Local")


def _xdg_config_home() -> Path:
    env = os.environ.get("XDG_CONFIG_HOME")
    return Path(env) if env else (HOME / ".config")


def _xdg_data_home() -> Path:
    env = os.environ.get("XDG_DATA_HOME")
    return Path(env) if env else (HOME / ".local/share")


def _xdg_cache_home() -> Path:
    env = os.environ.get("XDG_CACHE_HOME")
    return Path(env) if env else (HOME / ".cache")


DEVIN_DB = _xdg_data_home() / "devin/cli/sessions.db"
CACHE_DIR = _xdg_cache_home() / "agent-usage"
INDEX_DB = CACHE_DIR / "index.sqlite"
CACHE_FILE = CACHE_DIR / "events_v5.pkl"
PRICING_CACHE_FILE = CACHE_DIR / "pricing_cache.json"
PID_FILE = CACHE_DIR / "server.pid"
LOG_FILE = CACHE_DIR / "server.log"
CONFIG_DIR = _xdg_config_home() / "agent-usage"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict = {
    "monthly_budget_usd": 0.0,
    "merge_worktrees": True,
    "display_name": "",
    "subscriptions": {},
    "model_rates": {},
}

CURSOR_PROJECT_ROOTS: list[Path] = [
    HOME / ".grok/agent-host-daemon/projects",
    HOME / ".cursor/projects",
    HOME / ".grokbot/sessions",
    _xdg_data_home() / "cursor-agent",
]

CURSOR_STATE_DBS: list[Path] = [
    HOME / "Library/Application Support/Cursor/User/globalStorage/state.vscdb",
    HOME / "Library/Application Support/Grok Bot/User/globalStorage/state.vscdb",
    _xdg_config_home() / "Cursor/User/globalStorage/state.vscdb",
    _xdg_config_home() / "Grok Bot/User/globalStorage/state.vscdb",
    _appdata_dir() / "Cursor/User/globalStorage/state.vscdb",
    _appdata_dir() / "Grok Bot/User/globalStorage/state.vscdb",
]

ANTIGRAVITY_BRAIN_DIR = HOME / ".gemini/antigravity/brain"
ANTIGRAVITY_SUMMARIES_DB = HOME / ".gemini/antigravity/conversation_summaries.db"
CLAUDE_PROJECTS_DIR = HOME / ".claude/projects"
CODEX_SESSIONS_DIR = HOME / ".codex/sessions"
CODEX_STATE_DB = HOME / ".codex/state_5.sqlite"
CC_SWITCH_DB = HOME / ".cc-switch/cc-switch.db"


def get_gemini_cli_tmp_dirs() -> list[Path]:
    dirs = []
    env_h = os.environ.get("GEMINI_CLI_HOME")
    if env_h:
        dirs.append(Path(env_h) / "tmp")
    dirs.append(HOME / ".gemini/tmp")
    return dirs


def get_openclaw_session_dirs() -> list[Path]:
    dirs = []
    env_s = os.environ.get("SESSIONS_DIR")
    if env_s:
        dirs.append(Path(env_s))
    agents_dir = HOME / ".openclaw/agents"
    if agents_dir.exists():
        try:
            for sub in agents_dir.iterdir():
                sdir = sub / "sessions"
                if sdir.is_dir():
                    dirs.append(sdir)
        except OSError:
            pass
    return dirs


def get_hermes_state_dbs() -> list[Path]:
    dbs = [HOME / ".hermes/state.db", _localappdata_dir() / "hermes/state.db"]
    prof_dir = HOME / ".hermes/profiles"
    if prof_dir.exists():
        try:
            for sub in prof_dir.iterdir():
                dbp = sub / "state.db"
                if dbp.is_file():
                    dbs.append(dbp)
        except OSError:
            pass
    return dbs


PRESETS = [
    ("1", "today", "Today"),
    ("2", "week", "This Week"),
    ("3", "month", "This Month"),
    ("4", "7d", "Last 7 Days"),
    ("5", "30d", "Last 30 Days"),
    ("6", "all", "All Time"),
]

AGENT_ORDER = [
    "cursor",
    "devin",
    "antigravity",
    "claude",
    "codex",
    "gemini_cli",
    "openclaw",
    "hermes",
    "cline",
    "aider",
    "ccswitch",
]
AGENTS = [None] + AGENT_ORDER
AGENT_LABELS = {
    "devin": "Devin",
    "cursor": "Cursor / Grok Build",
    "antigravity": "Antigravity",
    "claude": "Claude Code",
    "codex": "Codex CLI",
    "gemini_cli": "Gemini CLI",
    "openclaw": "OpenClaw",
    "hermes": "Hermes Agent",
    "cline": "Cline / Roo Code",
    "aider": "Aider",
    "ccswitch": "CC-Switch API",
}

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def load_bundled_pricing(pricing_cache_file: Path | None = None) -> tuple[dict[str, tuple[float, float, float]], tuple[float, float, float]]:
    """Load bundled reference pricing overlaid with cached LiteLLM rates (sorted longest-key-first)."""
    raw_models: dict = {}
    default_rate: tuple[float, float, float] = (1.50, 0.15, 7.50)
    try:
        text = resources.files("agent_usage").joinpath("pricing.json").read_text(encoding="utf-8")
        data = json.loads(text)
        if isinstance(data, dict):
            raw_models = dict(data.get("models") or {})
            d_raw = data.get("default")
            if isinstance(d_raw, list) and len(d_raw) == 3:
                default_rate = (float(d_raw[0]), float(d_raw[1]), float(d_raw[2]))
    except Exception:
        fallback = Path(__file__).with_name("pricing.json")
        if fallback.exists():
            data = json.loads(fallback.read_text(encoding="utf-8"))
            raw_models = dict(data.get("models") or {})

    pcache = pricing_cache_file or PRICING_CACHE_FILE
    if pcache.exists():
        try:
            cached = json.loads(pcache.read_text(encoding="utf-8"))
            c_models = cached.get("models") if isinstance(cached, dict) else None
            if isinstance(c_models, dict):
                merged = dict(c_models)
                merged.update(raw_models)
                raw_models = merged
        except Exception:
            pass

    parsed: dict[str, tuple[float, float, float]] = {}
    for k, v in sorted(raw_models.items(), key=lambda kv: len(kv[0]), reverse=True):
        if isinstance(v, list) and len(v) == 3:
            parsed[str(k).strip().lower()] = (float(v[0]), float(v[1]), float(v[2]))
    return parsed, default_rate


MODEL_RATES, DEFAULT_MODEL_RATE = load_bundled_pricing()


def update_pricing_from_litellm(url: str = LITELLM_PRICING_URL, target_file: Path | None = None, timeout: float = 15.0) -> int:
    """Explicitly fetch LiteLLM model pricing JSON when invoked via --update-pricing."""
    req = urllib.request.Request(url, headers={"User-Agent": "agent-usage/0.2"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Unexpected LiteLLM pricing response format")

    models: dict[str, list[float]] = {}
    for name, info in raw.items():
        if name == "sample_spec" or not isinstance(info, dict):
            continue
        in_tok = info.get("input_cost_per_token")
        out_tok = info.get("output_cost_per_token")
        if not isinstance(in_tok, (int, float)) or not isinstance(out_tok, (int, float)):
            continue
        r_in = round(float(in_tok) * 1_000_000, 6)
        r_out = round(float(out_tok) * 1_000_000, 6)
        c_read = info.get("cache_read_input_token_cost")
        r_cache = round(float(c_read) * 1_000_000, 6) if isinstance(c_read, (int, float)) else round(r_in * 0.1, 6)
        if r_in >= 0 and r_out >= 0:
            models[str(name).strip().lower()] = [r_in, r_cache, r_out]

    if not models:
        raise ValueError("No valid model pricing entries parsed")

    out_path = target_file or PRICING_CACHE_FILE
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp")
    payload = {
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": url,
        "count": len(models),
        "models": models,
    }
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(out_path)

    global MODEL_RATES, DEFAULT_MODEL_RATE
    MODEL_RATES, DEFAULT_MODEL_RATE = load_bundled_pricing(out_path)
    return len(models)


def load_config(config_file: Path | None = None) -> dict:
    cf = config_file or CONFIG_FILE
    cfg = {
        "monthly_budget_usd": float(DEFAULT_CONFIG["monthly_budget_usd"]),
        "merge_worktrees": bool(DEFAULT_CONFIG["merge_worktrees"]),
        "display_name": str(DEFAULT_CONFIG["display_name"]),
        "subscriptions": {},
        "model_rates": {},
    }
    if cf.exists():
        try:
            raw = json.loads(cf.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                if isinstance(raw.get("monthly_budget_usd"), (int, float)):
                    cfg["monthly_budget_usd"] = max(0.0, float(raw["monthly_budget_usd"]))
                if isinstance(raw.get("merge_worktrees"), bool):
                    cfg["merge_worktrees"] = raw["merge_worktrees"]
                if isinstance(raw.get("display_name"), str):
                    cfg["display_name"] = raw["display_name"].strip()[:64]
                if isinstance(raw.get("subscriptions"), dict):
                    subs = {}
                    for k, v in raw["subscriptions"].items():
                        try:
                            fv = float(v)
                            if fv > 0:
                                subs[str(k).strip().lower()] = round(fv, 2)
                        except (TypeError, ValueError):
                            pass
                    cfg["subscriptions"] = subs
                if isinstance(raw.get("model_rates"), dict):
                    cfg["model_rates"] = raw["model_rates"]
        except Exception:
            pass
    return cfg


def save_config(patch: dict, config_file: Path | None = None) -> dict:
    cf = config_file or CONFIG_FILE
    cfg = load_config(cf)
    if "monthly_budget_usd" in patch:
        try:
            cfg["monthly_budget_usd"] = max(0.0, round(float(patch["monthly_budget_usd"]), 2))
        except (TypeError, ValueError):
            pass
    if "merge_worktrees" in patch:
        cfg["merge_worktrees"] = bool(patch["merge_worktrees"])
    if isinstance(patch.get("display_name"), str):
        cfg["display_name"] = patch["display_name"].strip()[:64]
    if isinstance(patch.get("subscriptions"), dict):
        merged_subs = dict(cfg.get("subscriptions") or {})
        for k, v in patch["subscriptions"].items():
            ak = str(k).strip().lower()
            if ak not in AGENT_LABELS:
                continue
            try:
                fv = round(float(v), 2)
            except (TypeError, ValueError):
                continue
            if fv > 0:
                merged_subs[ak] = fv
            else:
                merged_subs.pop(ak, None)
        cfg["subscriptions"] = merged_subs
    if isinstance(patch.get("model_rates"), dict):
        cfg["model_rates"] = patch["model_rates"]
    cf.parent.mkdir(parents=True, exist_ok=True)
    tmp = cf.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(cf)
    return cfg


def get_display_user(cfg: dict | None = None) -> str:
    if cfg and cfg.get("display_name"):
        return str(cfg["display_name"])
    try:
        return getpass.getuser() or ""
    except Exception:
        return os.environ.get("USER") or os.environ.get("USERNAME") or ""


def lookup_model_rates(raw_model: str, custom_rates: dict | None = None) -> tuple[float, float, float]:
    m = raw_model.strip().lower()
    if custom_rates:
        for k, v in custom_rates.items():
            if str(k).strip().lower() == m and isinstance(v, (list, tuple)) and len(v) == 3:
                return (float(v[0]), float(v[1]), float(v[2]))
    if m in MODEL_RATES:
        return MODEL_RATES[m]
    short = m.split("/", 1)[-1]
    if short in MODEL_RATES:
        return MODEL_RATES[short]
    for prefix, rates in MODEL_RATES.items():
        if short.startswith(prefix):
            return rates
    return DEFAULT_MODEL_RATE


def fmt_kmb(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def estimate_tokens_from_text(text: str) -> int:
    if not text:
        return 0
    cjk = len(_CJK_RE.findall(text))
    other = max(0, len(text) - cjk)
    return max(1, int(cjk * 1.5 + other / 3.8))


def parse_any_ts(val) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        v = float(val)
        if v <= 0:
            return None
        if v > 1e17:
            return v / 1e9
        if v > 1e14:
            return v / 1e6
        if v > 1e11:
            return v / 1e3
        return v
    s = str(val).strip()
    if not s:
        return None
    if s.isdigit():
        return parse_any_ts(int(s))
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return dt.datetime.fromisoformat(s).timestamp()
    except ValueError:
        return None


def resolve_range(preset: str, start_str: str | None = None, end_str: str | None = None):
    now = dt.datetime.now().astimezone()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if preset == "today":
        return today_start, now, "Today"
    if preset == "week":
        monday = today_start - dt.timedelta(days=today_start.weekday())
        return monday, now, "This Week"
    if preset == "month":
        first = today_start.replace(day=1)
        return first, now, now.strftime("%b 1 – %d, %Y")
    if preset == "7d":
        return today_start - dt.timedelta(days=6), now, "Last 7 Days"
    if preset == "30d":
        return today_start - dt.timedelta(days=29), now, "Last 30 Days"
    if preset == "custom" and start_str:
        try:
            d0 = dt.date.fromisoformat(start_str)
            d1 = dt.date.fromisoformat(end_str) if end_str else now.date()
            if d0 > d1:
                d0, d1 = d1, d0
            dt0 = dt.datetime.combine(d0, dt.time.min).astimezone()
            dt1 = dt.datetime.combine(d1, dt.time.max).astimezone()
            return dt0, dt1, f"{d0.isoformat()} – {d1.isoformat()}"
        except ValueError:
            pass
    return None, None, "All Time"


def safe_int(val, default: int, lo: int, hi: int) -> int:
    try:
        v = int(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))
