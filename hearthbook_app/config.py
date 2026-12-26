"""Konstanten: Version, Speicherorte, Kategorien, Farbpalette, Bereiche."""
import os
from pathlib import Path

APP_NAME = "Hearthbook"

APP_VERSION = "40.2"

APP_DIR = Path(__file__).resolve().parent.parent  # Programmordner
ICON_PATH = APP_DIR / "hearthbook_icon.png"
# Handbuch je Sprache; fehlt die englische Fassung, öffnet sich die deutsche.
MANUAL_PATHS = {
    "de": (APP_DIR / "HANDBUCH.html", APP_DIR / "HANDBUCH.md"),
    "en": (APP_DIR / "MANUAL.html", APP_DIR / "MANUAL.md", APP_DIR / "HANDBUCH.html", APP_DIR / "HANDBUCH.md"),
}
DATA_DIR = Path.home() / ".hearthbook"
LEGACY_DATA_DIR = Path.home() / ".haushaltsbuch_lokal"  # bis Version 40.1 („Haushaltsbuch Lokal“)

# Alte Dateinamen im Datenordner → neue Namen (Umbenennung in Hearthbook, Version 40.2).
LEGACY_NAMES = (
    ("haushaltsbuch.sqlite3", "hearthbook.sqlite3"),   # samt -wal, -shm, .pre-v18.bak
    ("sicherungen", "backups"),
    ("oberflaeche.json", "settings.json"),
    ("haushaltsbuch_fehler.log", "error.log"),
    ("haushaltsbuch_fehler.log.alt", "error.log.old"),
)


def migrate_legacy_data(new=DATA_DIR, old=LEGACY_DATA_DIR):
    """Übernimmt den Datenordner früherer Versionen einmalig, ohne etwas zu kopieren.

    Der alte Ordner wird umbenannt (gleiches Dateisystem, also atomar) und als
    Verknüpfung auf den neuen Ordner zurückgelassen, damit eigene Skripte oder
    Sicherungsprogramme mit dem alten Pfad weiter funktionieren.
    """
    if new.exists() or not old.is_dir() or old.is_symlink():
        return False
    os.replace(old, new)
    for entry in sorted(new.iterdir()):
        for old_name, new_name in LEGACY_NAMES:
            if entry.name == old_name or (old_name.endswith(".sqlite3") and entry.name.startswith(old_name)):
                target = new / (new_name + entry.name[len(old_name):])
                if not target.exists():
                    os.replace(entry, target)
                break
    try:
        old.symlink_to(new, target_is_directory=True)
    except OSError:
        pass  # e.g. Windows without symlink permission – the data has moved either way
    return True


try:
    migrate_legacy_data()
except OSError:
    pass  # never block the start; the old folder stays untouched in that case

DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "hearthbook.sqlite3"

BACKUP_DIR = DATA_DIR / "backups"

ERROR_LOG = DATA_DIR / "error.log"

UI_PREFS_PATH = DATA_DIR / "settings.json"


PREFERRED_FONTS = ("Inter", "Ubuntu", "Cantarell", "Noto Sans", "Segoe UI",
                   "Helvetica Neue", "DejaVu Sans")

PALETTES = {
    "light": dict(
        bg="#F4F6FA", surface="#FFFFFF", surface_alt="#F8F9FC", sidebar="#FFFFFF",
        line="#E3E7EE", line_strong="#D3D9E3", track="#EEF1F6", field="#FFFFFF", nav_hover="#F1F3F8",
        fg="#111827", muted="#6B7280",
        accent="#4F46E5", accent_hover="#4338CA", accent_soft="#EEF0FF", accent_text="#3730A3",
        on_accent="#FFFFFF",
        green="#059669", green_soft="#E7F7F1", red="#DC2626", red_soft="#FDECEC",
        amber="#D97706", amber_soft="#FEF5E7"),
    "dark": dict(
        bg="#0F1218", surface="#171B23", surface_alt="#1B2029", sidebar="#12161D",
        line="#2A303C", line_strong="#363D4B", track="#232935", field="#11151C", nav_hover="#1C212B",
        fg="#E8EBF1", muted="#9AA3B2",
        accent="#818CF8", accent_hover="#A5B4FC", accent_soft="#252A4D", accent_text="#C7CDFF",
        on_accent="#0B0E14",
        green="#34D399", green_soft="#13302A", red="#F87171", red_soft="#3A1C1F",
        amber="#FBBF24", amber_soft="#352A12"),
}

PAGES = (
    ("dashboard_tab", "Übersicht"),
    ("monthly_tab", "Monatswerte"),
    ("yearly_tab", "Jahresverlauf"),
    ("fixed_tab", "Fixkosten"),
    ("savings_tab", "Sparplan & Zinsen"),
    ("goals_tab", "Sparziele"),
)

VARIABLE_CATEGORIES = ("Lebensmittel", "Haushalt & Drogerie", "Mobilität", "Freizeit & Ausgehen",
                       "Gesundheit", "Kleidung", "Geschenke", "Sonstiges")

# Bereichs- und Kategorienamen sind deutsche Schlüssel; angezeigt werden sie über i18n.tr().
# Monatsnamen kommen sprachabhängig aus i18n.month_names() / i18n.month_short().

PLACEHOLDER_NOTE = "Fixkosten automatisch aus Fixkostenliste übernommen."

EXTERNAL_BACKUPS_KEPT = 10
