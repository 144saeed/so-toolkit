#!/usr/bin/env bash
# Fresh Ubuntu Bootstrapper for SO Manager (Python + uv)
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZSHRC="$HOME/.zshrc"

echo "[*] Checking base system prerequisites..."
sudo apt update && sudo apt install -y curl git fzf zsh build-essential unzip xz-utils

if ! command -v uv >/dev/null 2>&1; then
    echo "[*] Installing uv..."
    curl -fsSL https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "[*] Installing so-manager CLI globally via uv tool..."
uv tool install --force --editable "$REPO_DIR"

echo "[*] Updating ~/.zshrc integration..."
touch "$ZSHRC"
START_MARK="# >>> SO PACKAGES INITIALIZATION >>>"
END_MARK="# <<< SO PACKAGES INITIALIZATION <<<"

if grep -qF "$START_MARK" "$ZSHRC"; then
    python3 -c '
import pathlib, re
p = pathlib.Path.home() / ".zshrc"
text = p.read_text()
pattern = re.compile(r"# >>> SO PACKAGES INITIALIZATION >>>.*?# <<< SO PACKAGES INITIALIZATION <<<", re.S)
p.write_text(pattern.sub("", text).strip() + "\n")
'
fi

cat << EOF >> "$ZSHRC"

$START_MARK
export SO_MANAGER_ROOT="$REPO_DIR"
export PATH="\$HOME/.local/bin:\$PATH"
[ -f "$REPO_DIR/data/aliases.zsh" ] && source "$REPO_DIR/data/aliases.zsh"
$END_MARK
EOF

if [[ "$(basename "${SHELL:-}")" != "zsh" ]]; then
    echo "[!] Note: Your current login shell is '${SHELL:-unknown}'. SO shell aliases in data/aliases.zsh require Zsh."
fi
echo "[✔] Bootstrap complete! Run 'source ~/.zshrc' and then 'so --help' or 'so install --default'."
