#!/usr/bin/env bash
# Erzeugt aus fertigen .deb-Paketen eine signierte apt-Paketquelle samt Produktseite.
#
#   scripts/build-site.sh <release-ordner> <ziel-ordner> <basis-url> <gpg-fingerprint> <repo-url>
#
# Der Release-Ordner enthält die Dateien des GitHub-Releases (Namen ohne Version):
#   hearthbook_all.deb, Hearthbook.zip, Hearthbook-Handbuch.html/.pdf, Hearthbook-Manual.html/.pdf
#
# Ergebnis (wird auf GitHub Pages veröffentlicht):
#   pool/main/*.deb
#   dists/stable/main/binary-<arch>/Packages(.gz)   für amd64, arm64, armhf, i386
#   dists/stable/Release, InRelease (signiert), Release.gpg
#   hearthbook.asc     öffentlicher Schlüssel
#   setup.sh              Einrichtung pro Rechner (URL + Fingerprint eingesetzt)
#   index.html, img/      Produktseite Deutsch (scripts/site-template.html, handbuch_bilder/)
#   en/index.html, img/en Produktseite Englisch (scripts/site-template.en.html, handbuch_bilder/en/)
#   handbuch.html/.pdf    deutsches Handbuch
#   manual.html/.pdf      englisches Handbuch
#
# Benötigt: dpkg-scanpackages (dpkg-dev), gzip, gpg mit dem geheimen Schlüssel,
# python3 mit Pillow (Bilder als WebP).
set -euo pipefail

if [ "$#" -ne 5 ]; then
  echo "Aufruf: $0 <release-ordner> <ziel-ordner> <basis-url> <gpg-fingerprint> <repo-url>" >&2
  exit 2
fi

RELEASE_DIR="$1"
OUT="$2"
BASE_URL="${3%/}"
FPR="$4"
REPO_URL="${5%/}"
SUITE="stable"
COMPONENT="main"
# Das Paket ist architekturunabhängig (Architecture: all) und läuft überall, wo Python läuft.
ARCHES=(amd64 arm64 armhf i386)
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"

case "$BASE_URL" in https://*) ;; *) echo "Basis-URL muss mit https:// beginnen: $BASE_URL" >&2; exit 2 ;; esac
if ! [[ "$FPR" =~ ^[0-9A-F]{40}$ ]]; then
  echo "Fingerprint muss aus 40 Hex-Zeichen (Großbuchstaben) bestehen: $FPR" >&2
  exit 2
fi

shopt -s nullglob
debs=("$RELEASE_DIR"/*.deb)
if [ "${#debs[@]}" -eq 0 ]; then
  echo "Keine .deb-Dateien in $RELEASE_DIR" >&2
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT/pool/$COMPONENT"
# Im Pool tragen die Pakete den üblichen Namen <paket>_<version>_<arch>.deb.
for d in "${debs[@]}"; do
  name="$(dpkg-deb -f "$d" Package)_$(dpkg-deb -f "$d" Version)_$(dpkg-deb -f "$d" Architecture).deb"
  cp -- "$d" "$OUT/pool/$COMPONENT/$name"
done

# Paketlisten (Pfade relativ zur Wurzel der Paketquelle)
index_files=()
for arch in "${ARCHES[@]}"; do
  dir="dists/$SUITE/$COMPONENT/binary-$arch"
  mkdir -p "$OUT/$dir"
  ( cd "$OUT" && dpkg-scanpackages --multiversion "pool" /dev/null > "$dir/Packages" 2>/dev/null )
  gzip -9nk "$OUT/$dir/Packages"
  index_files+=("$COMPONENT/binary-$arch/Packages" "$COMPONENT/binary-$arch/Packages.gz")
done

# Release-Datei mit Prüfsummen, signiert
(
  cd "$OUT/dists/$SUITE"
  {
    echo "Origin: Hearthbook"
    echo "Label: Hearthbook"
    echo "Suite: $SUITE"
    echo "Codename: $SUITE"
    echo "Date: $(LC_ALL=C date -Ru)"
    echo "Architectures: ${ARCHES[*]}"
    echo "Components: $COMPONENT"
    echo "Description: Paketquelle für Hearthbook"
    echo "MD5Sum:"
    for f in "${index_files[@]}"; do printf ' %s %s %s\n' "$(md5sum "$f" | cut -d' ' -f1)" "$(stat -c%s "$f")" "$f"; done
    echo "SHA256:"
    for f in "${index_files[@]}"; do printf ' %s %s %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c%s "$f")" "$f"; done
  } > Release
  gpg --batch --yes --local-user "$FPR" --digest-algo SHA512 --clearsign -o InRelease Release
  gpg --batch --yes --local-user "$FPR" --digest-algo SHA512 -abs -o Release.gpg Release
)

# Öffentlicher Schlüssel
gpg --batch --armor --export "$FPR" > "$OUT/hearthbook.asc"
exported="$(gpg --batch --show-keys --with-colons "$OUT/hearthbook.asc" | awk -F: '/^fpr:/ {print $10; exit}')"
if [ "$exported" != "$FPR" ]; then
  echo "Exportierter Schlüssel passt nicht zum Fingerprint ($exported ≠ $FPR)" >&2
  exit 1
fi

# Einrichtungsskript mit eingesetzter URL und Fingerprint
sed -e "s#@REPO_URL@#${BASE_URL}#g" -e "s#@FINGERPRINT@#${FPR}#g" \
  "$HERE/setup-apt-template.sh" > "$OUT/setup.sh"
chmod 0644 "$OUT/setup.sh"

# Produktseite, Bilder und Handbuch
newest="$(for d in "${debs[@]}"; do dpkg-deb -f "$d" Version; done | sort -V | tail -n1)"
# Dateigrößen der Downloads, z. B. "5,3 MB" (Deutsch) bzw. "5.3 MB" (Englisch)
size_of() { # <datei> <de|en>
  if [ ! -f "$RELEASE_DIR/$1" ]; then echo "–"; return; fi
  python3 -c 'import sys; n=int(sys.argv[1]); t=f"{n/1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n/1024))} KB"; print(t.replace(".", ",") if sys.argv[2] == "de" else t)' \
    "$(stat -c%s "$RELEASE_DIR/$1")" "$2"
}
mkdir -p "$OUT/en"
for page in "site-template.html:index.html:de" "site-template.en.html:en/index.html:en"; do
  IFS=: read -r template target lang <<< "$page"
  sed -e "s#@VERSION@#${newest}#g" -e "s#@BASE_URL@#${BASE_URL}#g" \
      -e "s#@REPO_URL@#${REPO_URL}#g" -e "s#@FINGERPRINT@#${FPR}#g" \
      -e "s#@SIZE_DEB@#$(size_of hearthbook_all.deb "$lang")#g" \
      -e "s#@SIZE_ZIP@#$(size_of Hearthbook.zip "$lang")#g" \
      -e "s#@SIZE_PDF_DE@#$(size_of Hearthbook-Handbuch.pdf "$lang")#g" \
      -e "s#@SIZE_PDF_EN@#$(size_of Hearthbook-Manual.pdf "$lang")#g" \
    "$HERE/$template" > "$OUT/$target"
done
if grep -q '@[A-Z_]*@' "$OUT/index.html" "$OUT/en/index.html" "$OUT/setup.sh"; then
  echo "Produktseite oder setup.sh enthält noch Platzhalter" >&2
  exit 1
fi
# Bilder: Bildschirmfotos als WebP, Symbole und Vorschaubild (og:image) als PNG
mkdir -p "$OUT/img/en"
cp -- "$HERE"/assets/*.png "$ROOT/handbuch_bilder/uebersicht.png" "$OUT/img/"
cp -- "$ROOT/handbuch_bilder/en/uebersicht.png" "$OUT/img/en/"
python3 - "$ROOT/handbuch_bilder" "$OUT/img" <<'PY'
import sys
from pathlib import Path
from PIL import Image
source, target = Path(sys.argv[1]), Path(sys.argv[2])
for sub in ("", "en"):
    for png in sorted((source / sub).glob("*.png")):
        with Image.open(png) as image:
            image.convert("RGB").save(target / sub / f"{png.stem}.webp", "WEBP", quality=90, method=6)
PY
for spec in "Handbuch:handbuch" "Manual:manual"; do
  for ext in html pdf; do
    src="$RELEASE_DIR/Hearthbook-${spec%%:*}.$ext"
    if [ -f "$src" ]; then cp -- "$src" "$OUT/${spec#*:}.$ext"; fi
  done
done
for required in handbuch.html handbuch.pdf manual.html manual.pdf; do
  [ -f "$OUT/$required" ] || echo "::warning::$required fehlt auf der Produktseite"
done
touch "$OUT/.nojekyll"

echo "Paketquelle und Produktseite erstellt: $OUT (Version $newest, Schlüssel $FPR)"
