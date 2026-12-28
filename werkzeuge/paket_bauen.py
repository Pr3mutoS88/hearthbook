#!/usr/bin/env python3
"""Baut die Installationsdateien für Hearthbook.

    python3 werkzeuge/paket_bauen.py [Zielordner]

Erzeugt im Zielordner (Standard: ./dist):
  hearthbook_<Version>.0_all.deb   Debian/Ubuntu/Linux-Mint-Paket (benötigt dpkg-deb)
  Hearthbook-<Version>/            Programmordner mit installieren.sh und Windows-Startdatei
  Hearthbook-<Version>.zip         derselbe Ordner als ZIP

  Hearthbook-Handbuch-<Version>.pdf  Handbuch zum Ausdrucken (benötigt Playwright)
  Hearthbook-Manual-<Version>.pdf    englisches Handbuch zum Ausdrucken

Optional für schönere Ergebnisse: Pillow (Symbolgrößen), markdown (Handbuch als HTML)
und Playwright mit Chromium (Handbuch als PDF). Fehlen sie, wird der jeweilige Schritt
vereinfacht bzw. übersprungen.
"""
import base64
import gzip
import html
import io
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from hearthbook_app.config import APP_VERSION  # noqa: E402

PACKAGE = "hearthbook"
DEB_VERSION = APP_VERSION if "." in APP_VERSION else f"{APP_VERSION}.0"
MAINTAINER = "Maximilian Baumbach <https://github.com/Pr3mutoS88/hearthbook>"
# Abbildungen stecken als Daten-URIs in den HTML-Handbüchern; handbuch_bilder/ wird nicht mitgeliefert.
PROGRAM_FILES = ("hearthbook.py", "hearthbook_app", "hearthbook_icon.png", "tests")
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256, 512)

DESKTOP_ENTRY = """[Desktop Entry]
Version=1.0
Type=Application
Name=Hearthbook
GenericName=Household budget
GenericName[de]=Haushaltsbuch
Comment=Local financial overview, fixed costs, savings plan and savings goals
Comment[de]=Lokale Finanzübersicht, Fixkosten, Sparplan und Sparziele
Exec=hearthbook
Icon=hearthbook
Terminal=false
Categories=Office;Finance;
Keywords=Finance;Budget;Household;Savings;Fixed costs;
Keywords[de]=Finanzen;Budget;Haushalt;Sparen;Fixkosten;
StartupWMClass=Hearthbook
StartupNotify=true
Actions=handbuch;manual;

[Desktop Action handbuch]
Name=Handbuch öffnen (Deutsch)
Exec=xdg-open /opt/hearthbook/HANDBUCH.html

[Desktop Action manual]
Name=Open manual (English)
Exec=xdg-open /opt/hearthbook/MANUAL.html
"""

LAUNCHER = """#!/bin/sh
# Startbefehl für Hearthbook (Paketinstallation)
exec /usr/bin/python3 /opt/hearthbook/hearthbook.py "$@"
"""

POSTINST = """#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
    # Bytecode vorab erzeugen: schnellerer Start, da /opt für Benutzer schreibgeschützt ist.
    /usr/bin/python3 -m compileall -q /opt/hearthbook/hearthbook_app /opt/hearthbook/hearthbook.py >/dev/null 2>&1 || true
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
    command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
exit 0
"""

PRERM = """#!/bin/sh
set -e
case "$1" in
    remove|upgrade|deconfigure)
        find /opt/hearthbook -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
        ;;
esac
exit 0
"""

POSTRM = """#!/bin/sh
set -e
case "$1" in
    remove|purge)
        command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
        command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
        rmdir /opt/hearthbook 2>/dev/null || true
        ;;
esac
exit 0
"""

COPYRIGHT = f"""Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Hearthbook

Files: *
Copyright: 2026 Maximilian Baumbach
License: proprietary
 © 2026 Maximilian Baumbach · Alle Rechte vorbehalten.
 .
 Eigentümer und Ersteller von Programm, Skripten, Handbuch, Produktseite und
 Grafiken ist Maximilian Baumbach. Das veröffentlichte Programm darf zum
 privaten Gebrauch genutzt werden. Der Quellcode ist zur Ansicht veröffentlicht;
 eine weitergehende Lizenz wird nicht erteilt. Vervielfältigung, Weitergabe oder
 Veränderung – auch auszugsweise – nur mit schriftlicher Zustimmung des
 Eigentümers.
"""

HTML_TEMPLATE = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ --bg:#F4F6FA; --surface:#FFFFFF; --fg:#111827; --muted:#6B7280; --line:#E3E7EE; --accent:#4F46E5; --soft:#EEF0FF; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#0F1218; --surface:#171B23; --fg:#E8EBF1; --muted:#9AA3B2; --line:#2A303C; --accent:#818CF8; --soft:#252A4D; }}
}}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.6 Inter, Ubuntu, "Segoe UI", "Noto Sans", sans-serif; }}
main {{ max-width: 860px; margin: 0 auto; padding: 40px 24px 80px; }}
h1 {{ font-size: 2rem; margin: 0 0 .25rem; }}
h2 {{ margin-top: 2.6rem; padding-top: 1rem; border-top: 1px solid var(--line); }}
h3 {{ margin-top: 1.8rem; }}
a {{ color: var(--accent); }}
code {{ background: var(--soft); padding: .1em .35em; border-radius: 5px; font-size: .92em; }}
pre {{ background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; overflow-x: auto; }}
pre code {{ background: none; padding: 0; }}
blockquote {{ margin: 1rem 0; padding: .6rem 1rem; background: var(--soft); border-left: 3px solid var(--accent); border-radius: 0 8px 8px 0; }}
blockquote p {{ margin: .2rem 0; }}
table {{ border-collapse: collapse; width: 100%; background: var(--surface); border: 1px solid var(--line); border-radius: 10px; overflow: hidden; display: block; overflow-x: auto; }}
th, td {{ text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }}
th {{ color: var(--muted); font-size: .85rem; text-transform: uppercase; letter-spacing: .03em; }}
hr {{ border: 0; }}
li {{ margin: .2rem 0; }}
p > img {{ display: block; max-width: 100%; height: auto; margin: 1.2rem auto; border: 1px solid var(--line);
          border-radius: 10px; box-shadow: 0 6px 24px rgba(16, 24, 40, .10); }}
@media print {{
  :root {{ --bg:#FFFFFF; --surface:#FFFFFF; --fg:#111827; --muted:#4B5563; --line:#D9DEE7; --accent:#3730A3; --soft:#EEF0FF; }}
  body {{ font-size: 11pt; }}
  main {{ max-width: none; padding: 0; }}
  h2 {{ break-before: page; border-top: 0; padding-top: 0; margin-top: 0; }}
  h2:first-of-type {{ break-before: auto; }}
  h3, p > img, table, pre, blockquote, ol {{ break-inside: avoid; }}
  h2, h3 {{ break-after: avoid; }}
  p > img {{ box-shadow: none; max-height: 105mm; width: auto; }}
  hr {{ display: none; }}
  a {{ color: inherit; text-decoration: none; }}
}}
</style></head>
<body><main>
{body}
</main></body></html>
"""


def run(cmd):
    print("  $", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


# Manuals per language: (Markdown source, HTML name, PDF name, page title, PDF footer label)
MANUALS = {
    "de": ("HANDBUCH.md", "HANDBUCH.html", "Hearthbook-Handbuch", "Hearthbook – Handbuch", "Handbuch"),
    "en": ("MANUAL.md", "MANUAL.html", "Hearthbook-Manual", "Hearthbook – Manual", "Manual"),
}


def manual_html(lang="de"):
    source, _html, _pdf, title, _label = MANUALS[lang]
    text = (ROOT / source).read_text(encoding="utf-8")
    try:
        import markdown
        body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"])
    except ImportError:
        body = "<pre>" + html.escape(text) + "</pre>"

    def embed(match):
        # Images become data URIs, so HANDBUCH.html works as a single file anywhere.
        path = ROOT / html.unescape(match.group(1))
        if not path.is_file():
            return match.group(0)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'src="data:image/png;base64,{data}"'
    body = re.sub(r'src="(handbuch_bilder/[^"]+\.png)"', embed, body)
    return HTML_TEMPLATE.format(body=body, lang=lang, title=html.escape(title))


def build_pdf(dist, html_file, lang="de"):
    """Print the HTML manual to PDF with headless Chromium (optional)."""
    _source, _html, pdf_name, _title, label = MANUALS[lang]
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright nicht installiert – PDF-Handbuch wird übersprungen.")
        return None
    output = dist / f"{pdf_name}-{APP_VERSION}.pdf"
    footer = ('<div style="width:100%;font-size:8px;color:#6B7280;padding:0 15mm;display:flex;'
              'justify-content:space-between;font-family:sans-serif">'
              f'<span>Hearthbook · {label} · Version {APP_VERSION}</span>'
              '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.emulate_media(media="print", color_scheme="light")
            page.goto(html_file.resolve().as_uri())
            page.pdf(path=str(output), format="A4", print_background=True, display_header_footer=True,
                     header_template="<div></div>", footer_template=footer,
                     margin={"top": "18mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
            browser.close()
    except Exception as error:  # a missing browser must not break the package build
        print(f"PDF-Handbuch übersprungen: {error}")
        return None
    return output


def copy_program(target):
    target.mkdir(parents=True, exist_ok=True)
    for name in PROGRAM_FILES:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, target / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(source, target / name)
    for lang, (source, html_name, *_rest) in MANUALS.items():
        shutil.copy2(ROOT / source, target / source)
        (target / html_name).write_text(manual_html(lang), encoding="utf-8")


def icon_pngs():
    """Return {size: png bytes}; falls back to the original 512 px icon."""
    source = ROOT / "hearthbook_icon.png"
    try:
        from PIL import Image
    except ImportError:
        return {512: source.read_bytes()}
    result = {}
    with Image.open(source) as image:
        image = image.convert("RGBA")
        for size in ICON_SIZES:
            buffer = io.BytesIO()
            image.resize((size, size), Image.LANCZOS).save(buffer, "PNG", optimize=True)
            result[size] = buffer.getvalue()
    return result


def normalise_permissions(root):
    for path in root.rglob("*"):
        if path.is_dir():
            path.chmod(0o755)
        else:
            path.chmod(0o644)


def build_deb(dist):
    if not shutil.which("dpkg-deb"):
        print("dpkg-deb nicht gefunden – .deb wird übersprungen (nur unter Debian/Ubuntu/Mint möglich).")
        return None
    stage = dist / f"{PACKAGE}_{DEB_VERSION}_all"
    if stage.exists():
        shutil.rmtree(stage)
    copy_program(stage / "opt" / PACKAGE)
    (stage / "usr" / "bin").mkdir(parents=True)
    (stage / "usr" / "bin" / PACKAGE).write_text(LAUNCHER, encoding="utf-8")
    (stage / "usr" / "share" / "applications").mkdir(parents=True)
    (stage / "usr" / "share" / "applications" / f"{PACKAGE}.desktop").write_text(DESKTOP_ENTRY, encoding="utf-8")
    for size, data in icon_pngs().items():
        folder = stage / "usr" / "share" / "icons" / "hicolor" / f"{size}x{size}" / "apps"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{PACKAGE}.png").write_bytes(data)
    doc = stage / "usr" / "share" / "doc" / PACKAGE
    doc.mkdir(parents=True)
    (doc / "copyright").write_text(COPYRIGHT, encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    changelog = (f"{PACKAGE} ({DEB_VERSION}) stable; urgency=low\n\n"
                 f"  * Version {APP_VERSION}, siehe /opt/hearthbook/HANDBUCH.html\n\n"
                 f" -- {MAINTAINER}  {stamp}\n")
    with gzip.open(doc / "changelog.gz", "wb", compresslevel=9) as handle:
        handle.write(changelog.encode("utf-8"))
    normalise_permissions(stage)
    (stage / "usr" / "bin" / PACKAGE).chmod(0o755)

    debian = stage / "DEBIAN"
    debian.mkdir()
    installed_kb = sum(p.stat().st_size for p in stage.rglob("*") if p.is_file()) // 1024 + 1
    (debian / "control").write_text(f"""Package: {PACKAGE}
Version: {DEB_VERSION}
Section: misc
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-tk
Conflicts: haushaltsbuch
Replaces: haushaltsbuch
Provides: haushaltsbuch
Installed-Size: {installed_kb}
Maintainer: {MAINTAINER}
Homepage: https://pr3mutos88.github.io/hearthbook/
Description: lean local household budget (Haushaltsbuch)
 Hearthbook records monthly totals instead of individual transactions and
 adds fixed costs automatically. Overview with key figures, year view,
 due dates of quarterly and yearly costs, savings forecast and savings
 goals. Interface in English and German. All data stays local in
 ~/.hearthbook (SQLite). Replaces the earlier package "haushaltsbuch".
""", encoding="utf-8")
    for name, content in (("postinst", POSTINST), ("prerm", PRERM), ("postrm", POSTRM)):
        (debian / name).write_text(content, encoding="utf-8")
        (debian / name).chmod(0o755)
    output = dist / f"{PACKAGE}_{DEB_VERSION}_all.deb"
    run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(stage), str(output)])
    shutil.rmtree(stage)
    return output


def build_folder_and_zip(dist):
    folder = dist / f"Hearthbook-{APP_VERSION}"
    if folder.exists():
        shutil.rmtree(folder)
    copy_program(folder)
    shutil.copy2(TOOLS / "installieren.sh", folder / "installieren.sh")
    shutil.copy2(TOOLS / "Hearthbook_starten.bat", folder / "Hearthbook_starten.bat")
    normalise_permissions(folder)
    (folder / "installieren.sh").chmod(0o755)
    archive = dist / f"Hearthbook-{APP_VERSION}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(folder.rglob("*")):
            info = zipfile.ZipInfo.from_file(path, path.relative_to(dist).as_posix())
            if path.is_file():
                with path.open("rb") as handle:
                    zf.writestr(info, handle.read(), zipfile.ZIP_DEFLATED)
            else:
                zf.writestr(info, b"")
    return folder, archive


def main():
    dist = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    print(f"Hearthbook {APP_VERSION} → {dist}")
    deb = build_deb(dist)
    folder, archive = build_folder_and_zip(dist)
    pdfs = [build_pdf(dist, folder / MANUALS[lang][1], lang) for lang in MANUALS]
    print("Fertig:")
    for path in (deb, folder, archive, *pdfs):
        if path:
            print("  ", path)


if __name__ == "__main__":
    main()
