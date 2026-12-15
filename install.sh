#!/usr/bin/env sh
set -eu

REPO_URL="${AGENT_USAGE_REPO:-https://github.com/jinjunlee/convergentai-agent-usage.git}"
TARBALL_BASE="${AGENT_USAGE_TARBALL_BASE:-https://github.com/jinjunlee/convergentai-agent-usage/archive/refs/heads}"
REF="${AGENT_USAGE_REF:-main}"
INSTALL_DIR="${AGENT_USAGE_HOME:-$HOME/.local/share/convergentai-agent-usage}"
BIN_DIR="${AGENT_USAGE_BIN_DIR:-$HOME/.local/bin}"
CUSTOM_BIN_DIR=0
if [ -n "${AGENT_USAGE_BIN_DIR:-}" ]; then
  CUSTOM_BIN_DIR=1
fi
UNINSTALL=0
LOCAL_ONLY=0

usage() {
  cat <<'EOF'
convergentai-agent-usage installer (Mac / Linux, requires Python >= 3.9)

Usage:
  install.sh [options]

Options:
  --install-dir DIR   Where source files are stored (default: ~/.local/share/convergentai-agent-usage)
  --bin-dir DIR       Where executable launchers are placed (default: ~/.local/bin)
  --local             Install from the current checkout without network access
  --uninstall         Remove installed binary and source directory
  -h, --help          Show this help
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --install-dir)
      [ "$#" -ge 2 ] || { echo "error: --install-dir requires a value" >&2; exit 2; }
      INSTALL_DIR="$2"
      shift 2
      ;;
    --bin-dir)
      [ "$#" -ge 2 ] || { echo "error: --bin-dir requires a value" >&2; exit 2; }
      BIN_DIR="$2"
      CUSTOM_BIN_DIR=1
      shift 2
      ;;
    --local)
      LOCAL_ONLY=1
      shift
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "$INSTALL_DIR" in
  ""|"/"|"$HOME")
    echo "error: refusing unsafe install-dir: $INSTALL_DIR" >&2
    exit 1
    ;;
esac

if [ "$UNINSTALL" -eq 1 ]; then
  for link_dir in /opt/homebrew/bin /usr/local/bin; do
    for cmd_name in agent-usage convergentai-agent-usage; do
      if [ -L "$link_dir/$cmd_name" ]; then
        target="$(readlink "$link_dir/$cmd_name" 2>/dev/null || true)"
        if [ "$target" = "$BIN_DIR/agent-usage" ]; then
          rm -f "$link_dir/$cmd_name"
        fi
      fi
    done
  done
  if [ -L "$BIN_DIR/convergentai-agent-usage" ]; then
    alias_target="$(readlink "$BIN_DIR/convergentai-agent-usage" 2>/dev/null || true)"
    if [ "$alias_target" = "$BIN_DIR/agent-usage" ] || [ "$alias_target" = "agent-usage" ]; then
      rm -f "$BIN_DIR/convergentai-agent-usage"
    fi
  fi
  rm -f "$BIN_DIR/agent-usage"
  rm -rf "$INSTALL_DIR"
  echo "Removed $BIN_DIR/agent-usage and $INSTALL_DIR"
  exit 0
fi

find_python() {
  for cand in python3 python3.13 python3.12 python3.11 python3.10 python3.9 python; do
    if command -v "$cand" >/dev/null 2>&1; then
      bin_path="$(command -v "$cand")"
      if "$bin_path" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
        printf '%s\n' "$bin_path"
        return 0
      fi
    fi
  done
  return 1
}

if ! PYTHON_BIN="$(find_python)"; then
  echo "error: Python >= 3.9 is required (no compatible python3 found in PATH)." >&2
  exit 1
fi

SCRIPT_DIR=""
if [ -n "${0:-}" ] && [ -f "$0" ]; then
  case "$0" in
    sh|*/sh|-sh|bash|*/bash|-bash|zsh|*/zsh|-zsh|dash|*/dash) ;;
    *)
      SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
      ;;
  esac
fi

LOCAL_SOURCE=""
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/src/agent_usage/__init__.py" ]; then
  LOCAL_SOURCE="$SCRIPT_DIR"
elif [ "$LOCAL_ONLY" -eq 1 ] && [ -f "$(pwd)/src/agent_usage/__init__.py" ]; then
  LOCAL_SOURCE="$(pwd)"
fi

if [ "$LOCAL_ONLY" -eq 1 ] && [ -z "$LOCAL_SOURCE" ]; then
  echo "error: --local specified, but src/agent_usage/__init__.py was not found." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/agent-usage-install.XXXXXX")"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

copy_tree() {
  src_root="$(CDPATH= cd -- "$1" && pwd)"
  mkdir -p "$(dirname "$INSTALL_DIR")"
  if [ -d "$INSTALL_DIR" ]; then
    dst_real="$(CDPATH= cd -- "$INSTALL_DIR" && pwd)"
    if [ "$src_root" = "$dst_real" ]; then
      return 0
    fi
  fi
  stage_dir="$TMP_DIR/staged"
  mkdir -p "$stage_dir"
  cp -R "$src_root/src" "$stage_dir/src"
  for extra in LICENSE README.md SKILL.md llms.txt pyproject.toml install.sh; do
    if [ -f "$src_root/$extra" ]; then
      cp "$src_root/$extra" "$stage_dir/$extra"
    fi
  done
  rm -rf "$INSTALL_DIR"
  mv "$stage_dir" "$INSTALL_DIR"
}

if [ -n "$LOCAL_SOURCE" ]; then
  echo "Installing agent-usage from local source: $LOCAL_SOURCE"
  copy_tree "$LOCAL_SOURCE"
else
  FETCHED=""
  if command -v git >/dev/null 2>&1; then
    echo "Downloading agent-usage via git ($REF)..."
    if git clone --depth 1 --branch "$REF" "$REPO_URL" "$TMP_DIR/repo" >/dev/null 2>&1; then
      if [ -f "$TMP_DIR/repo/src/agent_usage/__init__.py" ]; then
        copy_tree "$TMP_DIR/repo"
        FETCHED=1
      fi
    fi
  fi

  if [ -z "$FETCHED" ]; then
    if command -v curl >/dev/null 2>&1 && command -v tar >/dev/null 2>&1; then
      echo "Downloading agent-usage archive ($REF)..."
      mkdir -p "$TMP_DIR/tar"
      curl -fsSL "$TARBALL_BASE/$REF.tar.gz" | tar -xz -C "$TMP_DIR/tar"
      extracted="$(find "$TMP_DIR/tar" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
      if [ -n "$extracted" ] && [ -f "$extracted/src/agent_usage/__init__.py" ]; then
        copy_tree "$extracted"
        FETCHED=1
      fi
    fi
  fi

  if [ -z "$FETCHED" ]; then
    echo "error: failed to fetch agent-usage from GitHub (need working git or curl+tar)." >&2
    exit 1
  fi
fi

mkdir -p "$BIN_DIR"
LAUNCHER="$BIN_DIR/agent-usage"

"$PYTHON_BIN" - "$LAUNCHER" "$INSTALL_DIR/src" "$PYTHON_BIN" <<'PY'
import os
import sys
from pathlib import Path

launcher = Path(sys.argv[1])
src_dir = sys.argv[2]
py_bin = sys.argv[3]

content = (
    f"#!{py_bin}\n"
    "import sys\n"
    "from pathlib import Path\n\n"
    f"SRC = Path({src_dir!r})\n"
    "if SRC.is_dir() and str(SRC) not in sys.path:\n"
    "    sys.path.insert(0, str(SRC))\n\n"
    "from agent_usage.cli import main\n\n"
    'if __name__ == "__main__":\n'
    "    main()\n"
)
launcher.write_text(content, encoding="utf-8")
os.chmod(launcher, 0o755)
PY

ALIAS_LAUNCHER="$BIN_DIR/convergentai-agent-usage"
if [ ! -e "$ALIAS_LAUNCHER" ] || [ -L "$ALIAS_LAUNCHER" ]; then
  ln -sf "$LAUNCHER" "$ALIAS_LAUNCHER"
fi

VERSION="$("$LAUNCHER" --version 2>/dev/null || echo "agent-usage")"
echo "Installed $VERSION -> $LAUNCHER"

LINKED_BIN=""
case ":$PATH:" in
  *":$BIN_DIR:"*)
    echo "Run: agent-usage"
    ;;
  *)
    if [ "$CUSTOM_BIN_DIR" -eq 0 ]; then
      for cand in /opt/homebrew/bin /usr/local/bin; do
        case ":$PATH:" in
          *":$cand:"*)
            if [ -d "$cand" ] && [ -w "$cand" ]; then
              existing_target=""
              if [ -L "$cand/agent-usage" ]; then
                existing_target="$(readlink "$cand/agent-usage" 2>/dev/null || true)"
              fi
              if { [ ! -e "$cand/agent-usage" ] && [ ! -L "$cand/agent-usage" ]; } || [ "$existing_target" = "$LAUNCHER" ]; then
                ln -sf "$LAUNCHER" "$cand/agent-usage"
                if { [ ! -e "$cand/convergentai-agent-usage" ] && [ ! -L "$cand/convergentai-agent-usage" ]; } || [ "$(readlink "$cand/convergentai-agent-usage" 2>/dev/null || true)" = "$LAUNCHER" ]; then
                  ln -sf "$LAUNCHER" "$cand/convergentai-agent-usage"
                fi
                LINKED_BIN="$cand/agent-usage"
                echo "Linked $LINKED_BIN -> $LAUNCHER"
                echo "Run: agent-usage"
                break
              fi
            fi
            ;;
        esac
      done
    fi
    if [ -z "$LINKED_BIN" ]; then
      echo ""
      echo "Note: $BIN_DIR is not in your PATH yet."
      echo "Run directly now:"
      echo "  \"$LAUNCHER\""
      echo "Or add to ~/.zshrc (~/.bashrc):"
      echo "  export PATH=\"$BIN_DIR:\$PATH\""
    fi
    ;;
esac
