"""Sprachumschaltung Deutsch/Englisch.

Deutsch ist die Quellsprache: Texte stehen im Code auf Deutsch und werden mit
tr() übersetzt. Platzhalter folgen str.format ({0}, {1} …). Fehlt eine
Übersetzung, erscheint der deutsche Text – die App bleibt also immer bedienbar.
In der Datenbank gespeicherte Schlüssel (Zahlungsintervall, Kategorien) bleiben
unabhängig von der Sprache deutsch; nur die Anzeige wird übersetzt.
"""
import locale
import os

from .i18n_en import EN

LANGUAGES = {"de": "Deutsch", "en": "English"}

_current = "de"

MONTH_NAMES_DE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
                  "September", "Oktober", "November", "Dezember")
MONTH_NAMES_EN = ("January", "February", "March", "April", "May", "June", "July", "August",
                  "September", "October", "November", "December")
MONTH_SHORT_DE = ("Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez")
MONTH_SHORT_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Gespeicherte Werte des Zahlungsintervalls (unverändert seit V19).
FREQUENCIES = ("Monatlich", "Quartalsweise", "Jährlich")


def system_language():
    """Sprache des Systems: Deutsch für de_*, sonst Englisch."""
    for name in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(name, "")
        if value and value not in ("C", "POSIX", "C.UTF-8"):
            return "de" if value.lower().startswith("de") else "en"
    try:
        code = locale.getlocale()[0] or ""
    except (ValueError, TypeError):
        code = ""
    return "de" if code.lower().startswith("de") else "en"


def set_language(code):
    global _current
    _current = code if code in LANGUAGES else "de"
    return _current


def language():
    return _current


def tr(text, *args):
    """Text in der aktiven Sprache; args füllen die Platzhalter {0}, {1} …"""
    if _current == "en":
        text = EN.get(text, text)
    return text.format(*args) if args else text


def month_names():
    return MONTH_NAMES_EN if _current == "en" else MONTH_NAMES_DE


def month_short():
    return MONTH_SHORT_EN if _current == "en" else MONTH_SHORT_DE


def frequency_label(code):
    return tr(code)


def frequency_code(label):
    """Angezeigtes Intervall (beliebige Sprache) → gespeicherter Wert."""
    for code in FREQUENCIES:
        if label in (code, EN.get(code)):
            return code
    return label
