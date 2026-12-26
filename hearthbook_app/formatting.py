"""Zahlen-, Datums- und Monatsformate für Deutsch und Englisch (Ein- und Ausgabe).

Deutsch:  1.234,56 €   ·  31.12.2026  ·  10.2026  ·  12,3 %
Englisch: €1,234.56    ·  31/12/2026  ·  10/2026  ·  12.3%
Eingaben werden in beiden Schreibweisen angenommen; gespeichert wird immer ISO.
"""
import math
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from .i18n import tr, language


class FormatMixin:
    @staticmethod
    def display_month(value):
        """Monat als MM.JJJJ (Deutsch) bzw. MM/YYYY (Englisch); intern bleibt ISO."""
        if not value:
            return ""
        try:
            parsed = datetime.strptime(str(value), "%Y-%m")
        except (TypeError, ValueError):
            return str(value)
        return parsed.strftime("%m/%Y" if language() == "en" else "%m.%Y")

    @staticmethod
    def parse_month(value):
        """Akzeptiert MM.JJJJ, MM/JJJJ und JJJJ-MM; liefert ISO JJJJ-MM."""
        value = str(value or "").strip()
        for fmt in ("%m.%Y", "%m/%Y", "%Y-%m"):
            try:
                return datetime.strptime(value, fmt).strftime("%Y-%m")
            except ValueError:
                continue
        raise ValueError(tr("Monat bitte im deutschen Format MM.JJJJ eingeben, z. B. 10.2026."))

    def money(self, value):
        if language() == "en":
            text = self.amount_text(abs(value))
            return f"-€{text}" if value < 0 and text != "0.00" else f"€{text}"
        return f"{self.amount_text(value)} €"

    @staticmethod
    def amount_text(value):
        text = f"{float(value):,.2f}"
        if language() == "en":
            return text
        return text.replace(",", "X").replace(".", ",").replace("X", ".")

    @staticmethod
    def display_date(value):
        """ISO-Datum aus der Datenbank als TT.MM.JJJJ bzw. DD/MM/YYYY anzeigen."""
        if not value:
            return "—"
        try:
            parsed = datetime.strptime(str(value), "%Y-%m-%d")
        except (TypeError, ValueError):
            return str(value)
        return parsed.strftime("%d/%m/%Y" if language() == "en" else "%d.%m.%Y")

    @staticmethod
    def short_date(value):
        """Kurzes Datum für enge Listen (date-Objekt)."""
        return value.strftime("%d/%m/%y" if language() == "en" else "%d.%m.%y")

    @staticmethod
    def parse_date(value):
        """TT.MM.JJJJ, DD/MM/YYYY oder ISO annehmen; intern immer ISO speichern."""
        value = value.strip()
        for fmt in ("%d.%m.%Y", "%d.%m.%y", "%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                pass
        raise ValueError(tr("Datum bitte als TT.MM.JJJJ eingeben, z. B. 31.12.2026."))

    def shift_month(self, iso_month, delta):
        y, m = map(int, iso_month.split("-"))
        index = y * 12 + (m - 1) + delta
        return f"{index // 12:04d}-{index % 12 + 1:02d}"

    def signed_money(self, value):
        return ("+" if value > 0.004 else "") + self.money(value)

    @staticmethod
    def parse_number(value):
        """Beträge in deutscher (1.234,56) und englischer (1,234.56) Schreibweise lesen.

        Eindeutige Fälle werden in beiden Sprachen gleich gelesen. Nur ein einzelnes
        Trennzeichen mit genau drei Ziffern danach ("1,234" / "1.234") ist mehrdeutig:
        Es gilt dann als Tausendertrennzeichen der aktiven Sprache.
        """
        raw = re.sub(r"[\s\u00a0€%]", "", str(value or ""))
        if not raw:
            raise ValueError(tr("Bitte einen Betrag eingeben."))
        english = language() == "en"
        if "," in raw and "." in raw:
            if raw.rfind(",") > raw.rfind("."):
                raw = raw.replace(".", "").replace(",", ".")
            else:
                raw = raw.replace(",", "")
        elif "," in raw:
            if re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+", raw) and (english or raw.count(",") > 1):
                raw = raw.replace(",", "")
            elif raw.count(",") > 1:
                raise ValueError(tr("Betrag bitte als 1.234,56 oder 1234,56 eingeben."))
            else:
                raw = raw.replace(",", ".")
        elif re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+", raw) and (not english or raw.count(".") > 1):
            raw = raw.replace(".", "")
        try:
            number = Decimal(raw)
        except InvalidOperation as exc:
            raise ValueError(tr("Betrag bitte als 1.234,56 oder 1234,56 eingeben.")) from exc
        if not number.is_finite():
            raise ValueError(tr("Der Betrag muss eine gültige Zahl sein."))
        result = float(number)
        if not math.isfinite(result):
            raise ValueError(tr("Der Betrag ist zu groß für eine sichere Berechnung."))
        return result

    @staticmethod
    def percent_text(value, signed=False):
        value = round(value, 1) or 0.0  # avoids "-0,0 %"
        sign = "+" if signed and value > 0 else ""
        if language() == "en":
            return f"{sign}{value:.1f}%"
        return f"{sign}{value:.1f} %".replace(".", ",")

    @staticmethod
    def share_text(value):
        """Ganzzahliger Anteil, z. B. "46 %" bzw. "46%"."""
        return f"{value:.0f}%" if language() == "en" else f"{value:.0f} %"
