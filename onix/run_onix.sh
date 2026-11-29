#!/bin/sh
# ==============================================================================
# ONIX — Launcher Universal POSIX (Linux, macOS, FreeBSD, OpenBSD, Alpine, Termux, WSL)
# Não exige Bash — funciona em qualquer /bin/sh padrão.
# ==============================================================================
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

if command -v python3 >/dev/null 2>&1; then
  PY_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PY_BIN="python"
else
  printf '[ONIX ERRO] Python 3.10+ não encontrado no PATH.\n' >&2
  exit 1
fi

export PYTHONUTF8=1
export OLLAMA_MODELS="${OLLAMA_MODELS:-$SCRIPT_DIR/models}"
exec "$PY_BIN" "$SCRIPT_DIR/onix_autonomous.py" "$@"
