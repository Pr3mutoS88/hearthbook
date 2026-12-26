#!/usr/bin/env bash
# Richtet die Paketquelle für Hearthbook ein und installiert die App.
# Sets up the Hearthbook package source and installs the app.
#
# Einmalig pro Rechner (Linux Mint / Ubuntu / Debian):
#   sudo bash setup.sh
#
# Danach kommen Updates automatisch über die Aktualisierungsverwaltung
# bzw. "sudo apt upgrade".
set -euo pipefail

REPO_URL="@REPO_URL@"
FINGERPRINT="@FINGERPRINT@"
KEYRING="/etc/apt/keyrings/hearthbook.asc"
SOURCES="/etc/apt/sources.list.d/hearthbook.sources"

# Meldungen auf Deutsch bei deutscher Systemsprache, sonst Englisch.
case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in de*) DE=1 ;; *) DE=0 ;; esac
say() { if [ "$DE" = 1 ]; then echo "$1"; else echo "$2"; fi; }

if [ "$(id -u)" -ne 0 ]; then
  say "Bitte mit Administratorrechten ausführen: sudo bash $0" "Please run with administrator rights: sudo bash $0"
  exit 1
fi

if ! command -v gpg >/dev/null 2>&1; then
  apt-get update
  apt-get install -y gnupg
fi

download() { # <url> <ziel>
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --proto '=https' --tlsv1.2 "$1" -o "$2"
  else
    wget -q --https-only --secure-protocol=TLSv1_2 -O "$2" "$1"
  fi
}

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

say "==> Lade den Signierschlüssel …" "==> Downloading the signing key …"
download "$REPO_URL/hearthbook.asc" "$tmp/key.asc"

# Nur den erwarteten Schlüssel akzeptieren
actual="$(gpg --batch --show-keys --with-colons "$tmp/key.asc" 2>/dev/null | awk -F: '/^fpr:/ {print $10; exit}')"
if [ "$actual" != "$FINGERPRINT" ]; then
  say "!! Der Schlüssel passt nicht zum erwarteten Fingerprint – Abbruch." "!! The key does not match the expected fingerprint – aborting."
  say "   erwartet: $FINGERPRINT" "   expected: $FINGERPRINT"
  say "   erhalten: ${actual:-(keiner)}" "   received: ${actual:-(none)}"
  exit 1
fi
say "    Fingerprint geprüft: $FINGERPRINT" "    Fingerprint verified: $FINGERPRINT"

install -d -m 0755 /etc/apt/keyrings
install -m 0644 "$tmp/key.asc" "$KEYRING"

say "==> Richte die Paketquelle ein …" "==> Adding the package source …"
cat > "$SOURCES" <<SRC
Types: deb
URIs: $REPO_URL
Suites: stable
Components: main
Signed-By: $KEYRING
SRC
chmod 0644 "$SOURCES"

say "==> Aktualisiere die Paketlisten …" "==> Updating package lists …"
apt-get update

# apt meldet eine nicht erreichbare Paketquelle nur als Warnung – deshalb
# ausdrücklich prüfen, ob die Quelle angekommen ist und das Paket anbietet.
policy="$(apt-cache policy hearthbook 2>/dev/null || true)"
if ! grep -qF "$REPO_URL" <<<"$policy"; then
  echo
  say "!! Die Paketquelle konnte nicht geladen werden ($REPO_URL)." "!! The package source could not be loaded ($REPO_URL)."
  say "   Bitte Internetverbindung prüfen und das Skript erneut starten." "   Please check your internet connection and run the script again."
  echo "   Details: sudo apt-get update"
  exit 1
fi

say "==> Installiere bzw. aktualisiere Hearthbook …" "==> Installing or updating Hearthbook …"
apt-get install -y hearthbook
say "    Installiert: Version $(dpkg-query -W -f='${Version}' hearthbook)" "    Installed: version $(dpkg-query -W -f='${Version}' hearthbook)"

# Ein früher selbst angelegter Menüeintrag hätte Vorrang vor dem des Pakets.
if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != "root" ]; then
  home="$(getent passwd "$SUDO_USER" | cut -d: -f6)"
  # haushaltsbuch.desktop stammt von Versionen vor der Umbenennung in Hearthbook.
  for name in hearthbook haushaltsbuch; do
    old="$home/.local/share/applications/$name.desktop"
    if [ -n "$home" ] && [ -f "$old" ] && ! grep -q '^Exec=hearthbook$' "$old"; then
      mv "$old" "$old.alt"
      say "    Älteren eigenen Menüeintrag beiseitegelegt: $old.alt" "    Moved an older custom menu entry aside: $old.alt"
    fi
  done
fi

echo
say "Fertig. Hearthbook findest du im Anwendungsmenü unter „Büro“." "Done. You will find Hearthbook in the application menu under “Office”."
say "Updates kommen ab jetzt über die Aktualisierungsverwaltung." "Updates now arrive through the Update Manager."
say "Ganz automatisch (Linux Mint):  sudo mintupdate-automation upgrade enable" "Fully automatic (Linux Mint):   sudo mintupdate-automation upgrade enable"
say "Entfernen der Paketquelle:      sudo rm $SOURCES $KEYRING" "Remove the package source:      sudo rm $SOURCES $KEYRING"
