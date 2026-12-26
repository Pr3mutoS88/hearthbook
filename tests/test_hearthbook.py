"""Automatische Tests für Hearthbook.

Start im Programmordner:   python3 -m unittest discover -s tests -v

Die Tests öffnen kein Fenster und arbeiten in einem temporären Ordner –
die echte Datenbank unter ~/.hearthbook wird nicht berührt.
"""
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

# Isolate all app data before the package computes its data directory.
_TEMP_HOME = tempfile.mkdtemp(prefix="hearthbook-test-")
os.environ["HOME"] = _TEMP_HOME
os.environ["USERPROFILE"] = _TEMP_HOME
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hearthbook_app.config import DATA_DIR, PLACEHOLDER_NOTE  # noqa: E402
from hearthbook_app.database import DatabaseMixin  # noqa: E402
from hearthbook_app.finance import due_day_number, due_months, goal_forecast  # noqa: E402
from hearthbook_app.formatting import FormatMixin  # noqa: E402
from hearthbook_app import i18n  # noqa: E402


class Store(DatabaseMixin, FormatMixin):
    """Database logic without any window."""

    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._summary_cache = {}
        self._month_tracking_cache = {}
        self.setup_db()


class IsolationTest(unittest.TestCase):
    def test_data_dir_is_temporary(self):
        self.assertTrue(str(DATA_DIR).startswith(_TEMP_HOME))


class FormattingTest(unittest.TestCase):
    def test_parse_number_german_and_dot_formats(self):
        cases = {"1.234,56": 1234.56, "1234,56": 1234.56, "1234.56": 1234.56, "1.234": 1234.0,
                 "12,5 €": 12.5, "-3,10": -3.10, "0": 0.0, "1,234,567": 1234567.0}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertAlmostEqual(FormatMixin.parse_number(text), expected)

    def test_parse_number_rejects_invalid(self):
        for text in ("", "abc", "1,2,3", "nan", "inf"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                FormatMixin.parse_number(text)

    def test_amount_text(self):
        self.assertEqual(FormatMixin.amount_text(1234567.891), "1.234.567,89")
        self.assertEqual(FormatMixin.amount_text(-5), "-5,00")

    def test_months(self):
        self.assertEqual(FormatMixin.parse_month("10.2026"), "2026-10")
        self.assertEqual(FormatMixin.parse_month("2026-10"), "2026-10")
        self.assertEqual(FormatMixin.display_month("2026-01"), "01.2026")
        with self.assertRaises(ValueError):
            FormatMixin.parse_month("13.2026")
        store = FormatMixin()
        self.assertEqual(store.shift_month("2026-01", -1), "2025-12")
        self.assertEqual(store.shift_month("2026-12", 1), "2027-01")

    def test_dates(self):
        self.assertEqual(FormatMixin.parse_date("31.12.2026"), "2026-12-31")
        self.assertEqual(FormatMixin.display_date("2026-12-31"), "31.12.2026")
        with self.assertRaises(ValueError):
            FormatMixin.parse_date("31.02.2027")

    def test_percent_text_has_no_negative_zero(self):
        self.assertEqual(FormatMixin.percent_text(-0.01, signed=True), "0,0 %")
        self.assertEqual(FormatMixin.percent_text(12.34, signed=True), "+12,3 %")


class FinanceTest(unittest.TestCase):
    TODAY = date(2026, 10, 20)

    def test_due_months(self):
        self.assertEqual(due_months("Jährlich", 3), [3])
        self.assertEqual(due_months("Quartalsweise", 11), [2, 5, 8, 11])
        self.assertEqual(due_months("Jährlich", 0), [])

    def test_due_day_number(self):
        self.assertEqual(due_day_number("15."), 15)
        self.assertEqual(due_day_number("99"), 31)
        self.assertEqual(due_day_number("Monatsende"), 1)

    def test_goal_reached_on_time(self):
        info = goal_forecast(1000, 0, 100, "2027-12-31", self.TODAY)
        self.assertEqual(info["months_needed"], 10)
        self.assertEqual(info["reach_month"], "2027-08")
        self.assertFalse(info["late"])

    def test_goal_late_shows_needed_rate(self):
        info = goal_forecast(1200, 200, 50, "2027-01-31", self.TODAY)
        self.assertTrue(info["late"])
        self.assertAlmostEqual(info["needed_rate"], 1000 / 3)

    def test_goal_done(self):
        self.assertTrue(goal_forecast(500, 500, 0, "", self.TODAY)["done"])


class DatabaseTest(unittest.TestCase):
    def test_new_database_has_no_personal_example_data(self):
        store = Store()
        self.assertEqual(store.conn.execute("SELECT COUNT(*) FROM fixed_cost_items").fetchone()[0], 0)
        self.assertEqual(store.conn.execute("SELECT COUNT(*) FROM monthly_summary").fetchone()[0], 0)

    def test_setup_is_idempotent(self):
        path = Path(tempfile.mkdtemp()) / "db.sqlite3"
        store = Store(path)
        store.conn.executemany("INSERT INTO fixed_cost_items(name,amount,profile_id) VALUES(?,?,1)",
                               [("Miete", 900), ("Strom", 80)])
        store.conn.execute("DELETE FROM fixed_cost_items WHERE name='Strom'")
        store.conn.commit()
        store.conn.close()
        again = Store(path)  # a second start must neither lose nor resurrect items
        names = [r[0] for r in again.conn.execute("SELECT name FROM fixed_cost_items")]
        self.assertEqual(names, ["Miete"])
        self.assertEqual(again.conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_recorded_months_ignore_placeholders_and_invalid_rows(self):
        store = Store()
        store.current_profile_id = 1
        store.conn.executemany("INSERT INTO monthly_summary VALUES(?,?,?,?,?,?,1)", [
            ("2026-08", 3000, 2500, 1800, 700, ""), ("2026-09", 0, 1800, 1800, 0, PLACEHOLDER_NOTE),
            ("kaputt", 1, 1, 0, 1, "")])
        self.assertEqual(store.recorded_months(), {"2026-08"})

    def test_migration_from_v38_schema_keeps_data(self):
        path = Path(tempfile.mkdtemp()) / "old.sqlite3"
        old = sqlite3.connect(path)
        old.executescript("""
            CREATE TABLE profiles(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO profiles(id,name) VALUES(1,'Standard');
            CREATE TABLE fixed_cost_items(id INTEGER PRIMARY KEY, name TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
              frequency TEXT NOT NULL DEFAULT 'Monatlich', due_day TEXT NOT NULL DEFAULT '01.',
              group_name TEXT NOT NULL DEFAULT 'Fixkosten', active INTEGER NOT NULL DEFAULT 1,
              note TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1, UNIQUE(name, profile_id));
            INSERT INTO fixed_cost_items(name,amount,frequency) VALUES('Kfz-Steuer',238,'Jährlich');
            CREATE TABLE goals(id INTEGER PRIMARY KEY, name TEXT NOT NULL, target REAL NOT NULL,
              saved REAL NOT NULL DEFAULT 0, due_date TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1);
            INSERT INTO goals(name,target,saved) VALUES('Urlaub',2000,500);
            CREATE TABLE monthly_summary(month TEXT NOT NULL, income REAL NOT NULL DEFAULT 0, expenses REAL NOT NULL DEFAULT 0,
              fixed_costs REAL NOT NULL DEFAULT 0, variable_costs REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '',
              profile_id INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(month, profile_id));
            INSERT INTO monthly_summary VALUES('2026-09',3000,2500,1800,700,'',1);
        """)
        old.commit()
        old.close()
        store = Store(path)
        item = store.conn.execute("SELECT * FROM fixed_cost_items WHERE name='Kfz-Steuer'").fetchone()
        self.assertEqual((item["amount"], item["due_month"]), (238, 0))
        goal = store.conn.execute("SELECT * FROM goals WHERE name='Urlaub'").fetchone()
        self.assertEqual((goal["saved"], goal["monthly_rate"]), (500, 0))
        self.assertEqual(store.month_summary("2026-09"), (3000, 2500, 1800, 700))
        self.assertIn("variable_cost_breakdown",
                      {r[0] for r in store.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")})

    def test_placeholder_month_counts_as_empty(self):
        store = Store()
        store.current_profile_id = 1
        store.conn.execute("INSERT INTO monthly_summary VALUES('2026-10',0,1800,1800,0,?,1)", (PLACEHOLDER_NOTE,))
        store.conn.execute("INSERT INTO monthly_summary VALUES('2026-09',3000,2500,1800,700,'',1)")
        self.assertFalse(store.month_has_values("2026-10"))
        self.assertTrue(store.month_has_values("2026-09"))

    def test_upcoming_payments_and_reserve(self):
        store = Store()
        store.conn.execute("DELETE FROM fixed_cost_items")
        store.conn.executemany(
            "INSERT INTO fixed_cost_items(name,amount,frequency,due_day,due_month,profile_id) VALUES(?,?,?,?,?,1)",
            [("Kfz-Steuer", 240, "Jährlich", "15.", 11), ("GEZ", 55.08, "Quartalsweise", "01.", 1),
             ("Rechtsschutz", 360, "Jährlich", "01.", 0), ("Miete", 900, "Monatlich", "01.", 0)])
        upcoming, reserve, missing = store.upcoming_payments(today=date(2026, 10, 20))
        self.assertEqual([(d.isoformat(), n) for d, n, _a in upcoming],
                         [("2026-11-15", "Kfz-Steuer"), ("2027-01-01", "GEZ")])
        self.assertAlmostEqual(reserve, 240 / 12 + 55.08 / 3 + 360 / 12)
        self.assertEqual(missing, 1)


class LanguageTest(unittest.TestCase):
    """English interface: formats, input parsing and complete translations."""

    def setUp(self):
        i18n.set_language("en")
        self.fmt = FormatMixin()

    def tearDown(self):
        i18n.set_language("de")

    def test_english_formats(self):
        self.assertEqual(self.fmt.money(1234.5), "€1,234.50")
        self.assertEqual(self.fmt.money(-12), "-€12.00")
        self.assertEqual(self.fmt.signed_money(3), "+€3.00")
        self.assertEqual(FormatMixin.percent_text(12.34, signed=True), "+12.3%")
        self.assertEqual(FormatMixin.display_month("2026-10"), "10/2026")
        self.assertEqual(FormatMixin.display_date("2026-12-31"), "31/12/2026")

    def test_english_input(self):
        for text, expected in (("1,234.56", 1234.56), ("1234.56", 1234.56), ("1,234", 1234.0),
                               ("1.234", 1.234), ("12,5", 12.5), ("1.234,56", 1234.56)):
            with self.subTest(text=text):
                self.assertAlmostEqual(FormatMixin.parse_number(text), expected)
        self.assertEqual(FormatMixin.parse_month("10/2026"), "2026-10")
        self.assertEqual(FormatMixin.parse_month("10.2026"), "2026-10")
        self.assertEqual(FormatMixin.parse_date("31/12/2026"), "2026-12-31")

    def test_german_reading_of_ambiguous_input_is_unchanged(self):
        i18n.set_language("de")
        self.assertAlmostEqual(FormatMixin.parse_number("1.234"), 1234.0)
        self.assertAlmostEqual(FormatMixin.parse_number("1,234"), 1.234)

    def test_stored_keys_stay_german(self):
        self.assertEqual(i18n.frequency_label("Jährlich"), "Yearly")
        self.assertEqual(i18n.frequency_code("Yearly"), "Jährlich")
        self.assertEqual(i18n.frequency_code("Quartalsweise"), "Quartalsweise")
        self.assertEqual(i18n.month_names()[2], "March")

    def test_every_text_has_a_translation(self):
        import ast
        import re
        from hearthbook_app.config import PAGES, VARIABLE_CATEGORIES
        from hearthbook_app.i18n_en import EN
        root = Path(__file__).resolve().parent.parent / "hearthbook_app"
        keys = {label for _a, label in PAGES} | set(VARIABLE_CATEGORIES) | set(i18n.FREQUENCIES)
        for path in root.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr"
                        and node.args and isinstance(node.args[0], ast.Constant)):
                    keys.add(node.args[0].value)
        missing = sorted(key for key in keys if key not in EN)
        self.assertEqual(missing, [], "Fehlende englische Übersetzungen")
        placeholders = lambda text: sorted(re.findall(r"\{\d*\}", text))
        for key in keys - {"{0:02d}."}:
            with self.subTest(key=key):
                self.assertEqual(placeholders(key), placeholders(EN[key]))


class LegacyDataTest(unittest.TestCase):
    """Data of „Haushaltsbuch Lokal“ (up to 40.1) moves to ~/.hearthbook once."""

    def test_migrates_folder_and_file_names(self):
        from hearthbook_app.config import migrate_legacy_data
        base = Path(tempfile.mkdtemp(prefix="hearthbook-migrate-"))
        old, new = base / ".haushaltsbuch_lokal", base / ".hearthbook"
        (old / "sicherungen").mkdir(parents=True)
        (old / "haushaltsbuch.sqlite3").write_bytes(b"db")
        (old / "haushaltsbuch.sqlite3.pre-v18.bak").write_bytes(b"bak")
        (old / "oberflaeche.json").write_text("{}", encoding="utf-8")
        (old / "sicherungen" / "automatisch-1.sqlite3").write_bytes(b"x")
        self.assertTrue(migrate_legacy_data(new, old))
        self.assertEqual((new / "hearthbook.sqlite3").read_bytes(), b"db")
        self.assertTrue((new / "hearthbook.sqlite3.pre-v18.bak").exists())
        self.assertTrue((new / "settings.json").exists())
        self.assertTrue((new / "backups" / "automatisch-1.sqlite3").exists())
        self.assertTrue(old.is_symlink())
        # A second start changes nothing.
        self.assertFalse(migrate_legacy_data(new, old))

    def test_existing_new_folder_wins(self):
        from hearthbook_app.config import migrate_legacy_data
        base = Path(tempfile.mkdtemp(prefix="hearthbook-migrate-"))
        old, new = base / ".haushaltsbuch_lokal", base / ".hearthbook"
        old.mkdir()
        new.mkdir()
        self.assertFalse(migrate_legacy_data(new, old))
        self.assertTrue(old.is_dir() and not old.is_symlink())


if __name__ == "__main__":
    unittest.main()
