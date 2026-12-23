#!/usr/bin/env bash
set -e
cd "$(dirname "$(readlink -f "$0")")"
DIR="$(pwd)"
if command -v apt >/dev/null; then
  sudo apt install -y python3 python3-venv python3-tk xclip
elif command -v dnf >/dev/null; then
  sudo dnf install -y python3 python3-tkinter xclip
elif command -v pacman >/dev/null; then
  sudo pacman -S --needed --noconfirm python tk xclip
fi
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/pyprintscreen.desktop << EOT
[Desktop Entry]
Name=PyPrintScreen
Exec=$DIR/.venv/bin/python $DIR/pyprintscreen.py
Type=Application
Categories=Utility;
EOT
echo "LISTO. Busca PyPrintScreen en el menu de aplicaciones."
