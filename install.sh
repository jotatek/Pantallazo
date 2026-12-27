#!/usr/bin/env bash
# Pantallazo - instalador para Linux
# Si GitHub no conservó el bit ejecutable, ejecuta: bash install.sh
set -e
cd "$(dirname "$(readlink -f "$0")")"
DIR="$(pwd)"

DE="${XDG_CURRENT_DESKTOP:-$DESKTOP_SESSION}"
case "$DE" in
  *KDE*|*Plasma*) TOOL="spectacle" ;;
  *GNOME*)         TOOL="gnome-screenshot" ;;
  *)               TOOL="scrot" ;;
esac

echo "Instalando dependencias ($TOOL para capturas)..."
if command -v apt >/dev/null; then
  sudo apt install -y python3 python3-venv python3-tk xclip "$TOOL"
elif command -v dnf >/dev/null; then
  sudo dnf install -y python3 python3-tkinter xclip "$TOOL"
elif command -v pacman >/dev/null; then
  sudo pacman -S --needed --noconfirm python tk xclip "$TOOL"
else
  echo "Gestor de paquetes no reconocido; instala manualmente python3, tkinter, xclip y $TOOL"
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt

mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/pantallazo.desktop << EOT
[Desktop Entry]
Name=Pantallazo
Comment=Capturas de pantalla con marca de agua
Exec=$DIR/.venv/bin/python $DIR/pantallazo.py
Icon=$DIR/icon.png
Type=Application
Terminal=false
Categories=Utility;Graphics;
EOT
chmod +x pantallazo.py 2>/dev/null || true

echo
echo "LISTO. Busca Pantallazo en el menú de aplicaciones."
echo "En Wayland los atajos globales los asigna el escritorio, p. ej.:"
echo "  $DIR/.venv/bin/python $DIR/pantallazo.py --region"
echo "Si usas un script de tiling (Krohnkite/Polonium), excluye la clase \"Pantallazo\""
echo "del modo mosaico para que el overlay de selección ocupe toda la pantalla."
