#!/usr/bin/env bash
# Hearthbook – Installation ohne Administratorrechte (Linux)
#
#   bash installieren.sh                  installieren oder aktualisieren
#   bash installieren.sh --deinstallieren Programm entfernen (Daten bleiben erhalten)
#
# Das Programm wird nach ~/.local/share/hearthbook kopiert und im
# Anwendungsmenü eingetragen. Die Daten in ~/.hearthbook werden
# weder gelesen noch verändert.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/hearthbook"
BIN="$HOME/.local/bin/hearthbook"
DESKTOP="$DATA_HOME/applications/hearthbook.desktop"
ICON="$DATA_HOME/icons/hicolor/256x256/apps/hearthbook.png"

info()  { printf '  %s\n' "$*"; }
fehler() { printf '\nFEHLER: %s\n' "$*" >&2; exit 1; }

menue_aktualisieren() {
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$DATA_HOME/applications" 2>/dev/null || true
  command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f "$DATA_HOME/icons/hicolor" 2>/dev/null || true
}

deinstallieren() {
  echo "Hearthbook wird entfernt …"
  rm -rf "$APP_DIR" "$APP_DIR.vorher"
  rm -f "$BIN" "$DESKTOP" "$ICON"
  menue_aktualisieren
  info "Programm und Menüeintrag entfernt."
  info "Deine Daten in ~/.hearthbook bleiben erhalten."
}

case "${1:-}" in
  --deinstallieren|--uninstall) deinstallieren; exit 0 ;;
  -h|--hilfe|--help) sed -n '2,9p' "$0"; exit 0 ;;
  "") ;;
  *) fehler "Unbekannte Option: $1 (siehe --hilfe)" ;;
esac

echo "Hearthbook – Installation"
echo

# 1. Voraussetzungen
command -v python3 >/dev/null 2>&1 || fehler "Python 3 fehlt. Installieren mit: sudo apt install python3 python3-tk"
python3 - 2>/dev/null <<'PY' || fehler "Tkinter fehlt. Installieren mit: sudo apt install python3-tk"
import sys
if sys.version_info < (3, 8):
    raise SystemExit("Python 3.8 oder neuer wird benötigt.")
import sqlite3, tkinter  # noqa: F401
PY
[ -f "$SRC/hearthbook.py" ] && [ -d "$SRC/hearthbook_app" ] \
  || fehler "Programmdateien nicht gefunden. Bitte das Skript im entpackten Ordner Hearthbook-… ausführen."
[ "$SRC" != "$APP_DIR" ] || fehler "Bitte das Skript aus dem entpackten Ordner ausführen, nicht aus dem Installationsordner."
info "Python und Tkinter vorhanden."

# 2. Programm in einen temporären Ordner kopieren und dann austauschen,
#    damit eine abgebrochene Installation nie eine halbe Version hinterlässt.
mkdir -p "$DATA_HOME"
TMP="$(mktemp -d "$DATA_HOME/hearthbook.neu.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
cp -r "$SRC/hearthbook.py" "$SRC/hearthbook_app" "$SRC/hearthbook_icon.png" "$TMP/"
for extra in HANDBUCH.md HANDBUCH.html MANUAL.md MANUAL.html tests; do
  [ -e "$SRC/$extra" ] && cp -r "$SRC/$extra" "$TMP/"
done
find "$TMP" -name __pycache__ -type d -prune -exec rm -rf {} +
chmod -R u+rwX,go+rX "$TMP"
if [ -d "$APP_DIR" ]; then
  rm -rf "$APP_DIR.vorher"
  mv "$APP_DIR" "$APP_DIR.vorher"
  info "Vorherige Programmversion gesichert: $APP_DIR.vorher"
fi
mv "$TMP" "$APP_DIR"
trap - EXIT
info "Programm installiert: $APP_DIR"

# 3. Startbefehl, Symbol und Menüeintrag
mkdir -p "$(dirname "$BIN")" "$(dirname "$DESKTOP")" "$(dirname "$ICON")"
cat > "$BIN" <<EOF
#!/bin/sh
exec python3 "$APP_DIR/hearthbook.py" "\$@"
EOF
chmod 755 "$BIN"
install -m 644 "$APP_DIR/hearthbook_icon.png" "$ICON"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Hearthbook
GenericName=Household budget
GenericName[de]=Haushaltsbuch
Comment=Local financial overview, fixed costs, savings plan and savings goals
Comment[de]=Lokale Finanzübersicht, Fixkosten, Sparplan und Sparziele
Exec=python3 "$APP_DIR/hearthbook.py"
Path=$APP_DIR
Icon=$ICON
Terminal=false
Categories=Office;Finance;
Keywords=Finance;Budget;Household;Savings;Fixed costs;
Keywords[de]=Finanzen;Budget;Haushalt;Sparen;Fixkosten;
StartupWMClass=Hearthbook
StartupNotify=true
Actions=handbuch;manual;

[Desktop Action handbuch]
Name=Handbuch öffnen (Deutsch)
Exec=xdg-open "$APP_DIR/HANDBUCH.html"

[Desktop Action manual]
Name=Open manual (English)
Exec=xdg-open "$APP_DIR/MANUAL.html"
EOF
chmod 644 "$DESKTOP"
# Installation von „Haushaltsbuch Lokal“ (vor der Umbenennung in Hearthbook) entfernen.
OLD_APP="$DATA_HOME/haushaltsbuch"
if [ -d "$OLD_APP" ] || [ -f "$DATA_HOME/applications/haushaltsbuch.desktop" ]; then
  rm -rf "$OLD_APP" "$OLD_APP.vorher"
  rm -f "$HOME/.local/bin/haushaltsbuch" "$DATA_HOME/applications/haushaltsbuch.desktop" \
        "$DATA_HOME/icons/hicolor/256x256/apps/haushaltsbuch.png"
  info "Frühere Installation „Haushaltsbuch Lokal“ entfernt (Daten bleiben erhalten)."
fi
menue_aktualisieren
info "Menüeintrag angelegt."

VERSION="$(python3 "$APP_DIR/hearthbook.py" --version 2>/dev/null || echo "Hearthbook")"
echo
echo "Fertig: $VERSION ist installiert."
info "Start über das Anwendungsmenü (Büro → Hearthbook) oder im Terminal: hearthbook"
info "Deine Daten bleiben in ~/.hearthbook."
info "Dieser entpackte Ordner kann jetzt gelöscht werden."
