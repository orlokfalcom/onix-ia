#!/usr/bin/env bash
set -euo pipefail

DEST="$HOME/.local/share/onix"
BIN="$HOME/.local/bin"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$DEST" "$BIN"
cp -f "$SCRIPT_DIR/payload/onix.pyz" "$DEST/onix.pyz"

cat > "$BIN/onix" <<'EOF'
#!/usr/bin/env bash
exec python3 "$HOME/.local/share/onix/onix.pyz" "$@"
EOF
chmod +x "$BIN/onix"

echo "[OK] ONIX instalada em $DEST"
echo "Execute com: onix --web   (ou onix --desktop / onix --jarvis)"
echo "Sincronizacao de habilidades ativa em: http://127.0.0.1:8765/api/skills/manifest"
