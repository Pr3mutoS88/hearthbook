#!/usr/bin/env python3
"""Screenshots für das Handbuch erzeugen – mit erfundenen Beispieldaten.

    xvfb-run -a -s "-screen 0 1400x900x24" python3 werkzeuge/handbuch_screenshots.py de handbuch_bilder
    xvfb-run -a -s "-screen 0 1400x900x24" python3 werkzeuge/handbuch_screenshots.py en handbuch_bilder/en

Läuft in einem eigenen, leeren Home-Ordner (/home/anna) und mit festem Datum
(24.10.2026), damit die Bilder unabhängig vom Rechner gleich aussehen.
Benötigt ImageMagick (import) zum Abfotografieren der Fenster.
"""
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LANG, OUT = sys.argv[1], Path(sys.argv[2]).resolve()
HOME = Path("/home/anna")
shutil.rmtree(HOME / ".hearthbook", ignore_errors=True)
(HOME / ".haushaltsbuch_lokal").unlink(missing_ok=True)  # link left by the data migration
HOME.mkdir(parents=True, exist_ok=True)
os.environ["HOME"] = str(HOME)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TODAY = _dt.date(2026, 10, 24)


class FixedDate(_dt.date):
    @classmethod
    def today(cls):
        return cls(TODAY.year, TODAY.month, TODAY.day)


import tkinter as tk  # noqa: E402
from hearthbook_app import database, app as app_module  # noqa: E402
from hearthbook_app.pages import goals, savings, yearly  # noqa: E402
from hearthbook_app.config import UI_PREFS_PATH  # noqa: E402

for module in (database, goals, savings, yearly):
    module.date = FixedDate

UI_PREFS_PATH.write_text(json.dumps({
    "language": LANG, "theme": "light",
    "backup_dir": f"/media/anna/{'USB-STICK' if LANG == 'de' else 'USB-DRIVE'}/Hearthbook",
    "backup_on_exit": True, "last_external_backup": "2026-10-24T19:12:00",
}), encoding="utf-8")

de = LANG == "de"
L = lambda german, english: german if de else english  # noqa: E731

# Fixed costs: (name, amount, frequency, day, due month, area, active)
FIXED = [
    (L("Musik", "Music"), 10.99, "Monatlich", "01.", 0, L("Abonnements", "Subscriptions"), 1),
    ("Streaming", 13.99, "Monatlich", "01.", 0, L("Abonnements", "Subscriptions"), 1),
    (L("Fitnessstudio", "Gym"), 29.90, "Monatlich", "01.", 0, L("Abonnements", "Subscriptions"), 0),
    (L("Deutschlandticket", "Monthly travel pass"), 58.00, "Monatlich", "01.", 0, L("Mobilität", "Transport"), 1),
    (L("Kfz-Steuer", "Vehicle tax"), 180.00, "Jährlich", "01.", 12, L("Mobilität", "Transport"), 1),
    (L("Kfz-Versicherung", "Car insurance"), 540.00, "Jährlich", "01.", 1, L("Mobilität", "Transport"), 1),
    (L("Sparrate Tagesgeld", "Savings account"), 150.00, "Monatlich", "01.", 0, L("Sparen", "Savings"), 1),
    ("Internet", 39.99, "Monatlich", "05.", 0, L("Telefon & Internet", "Phone & internet"), 1),
    (L("Handyvertrag", "Mobile contract"), 14.99, "Monatlich", "05.", 0, L("Telefon & Internet", "Phone & internet"), 1),
    (L("Rundfunkbeitrag", "TV licence"), 55.08, "Quartalsweise", "01.", 1, L("Versicherungen & Beiträge", "Insurance & fees"), 1),
    (L("Haftpflicht", "Liability insurance"), 6.50, "Monatlich", "01.", 0, L("Versicherungen & Beiträge", "Insurance & fees"), 1),
    (L("Rechtsschutz", "Legal insurance"), 252.00, "Jährlich", "01.", 0, L("Versicherungen & Beiträge", "Insurance & fees"), 1),
    (L("Miete", "Rent"), 950.00, "Monatlich", "01.", 0, L("Wohnen", "Home"), 1),
    (L("Nebenkosten", "Service charges"), 180.00, "Monatlich", "01.", 0, L("Wohnen", "Home"), 1),
    (L("Strom", "Electricity"), 62.01, "Monatlich", "15.", 0, L("Wohnen", "Home"), 1),
]
FIXED_TOTAL = 1585.83
# Monthly figures 2026: income, variable costs
MONTHS = {1: (3380, 690), 2: (3380, 640), 3: (3380, 810), 4: (3420, 735), 5: (3420, 905),
          6: (3420, 690), 7: (5120, 1826.67), 8: (3420, 800), 9: (3420, 819.57), 10: (3420, 745)}
BREAKDOWN = {"Lebensmittel": 385, "Freizeit & Ausgehen": 120, "Haushalt & Drogerie": 75,
             "Kleidung": 60, "Geschenke": 40, "Gesundheit": 25}
GOALS = [
    (L("Neues Fahrrad", "New bike"), 1200, 200, 0, "2027-03-31"),
    (L("Urlaub Sommer 2027", "Summer holiday 2027"), 2500, 900, 200, "2027-06-30"),
    ("Laptop", 900, 900, 0, ""),
    (L("Notgroschen", "Emergency fund"), 6000, 4200, 100, ""),
]

root = tk.Tk(className="Hearthbook")
root.geometry("1280x820+0+0")
book = app_module.HouseholdBook(root)
root.geometry("1280x820+0+0")  # the app sizes itself to the screen; the manual uses a fixed size
c = book.conn
c.execute("DELETE FROM fixed_cost_items")
c.executemany("INSERT INTO fixed_cost_items(name,amount,frequency,due_day,due_month,group_name,active,profile_id) "
              "VALUES(?,?,?,?,?,?,?,1)", FIXED)
for month, (income, variable) in MONTHS.items():
    c.execute("INSERT OR REPLACE INTO monthly_summary(month,income,expenses,fixed_costs,variable_costs,note,profile_id) "
              "VALUES(?,?,?,?,?,'',1)", (f"2026-{month:02d}", income, FIXED_TOTAL + variable, FIXED_TOTAL, variable))
c.executemany("INSERT INTO variable_cost_breakdown(month,category,amount,profile_id) VALUES('2026-10',?,?,1)",
              BREAKDOWN.items())
c.executemany("INSERT INTO goals(name,target,saved,monthly_rate,due_date,profile_id) VALUES(?,?,?,?,?,1)", GOALS)
for key, value in (("savings_monthly_deposit", "350"), ("savings_investment", "0"), ("savings_annual_rate", "2.25"),
                   ("savings_start_balance", "1500"), ("savings_months", "24"),
                   ("savings_provider", L("Tagesgeldkonto", "Instant-access savings"))):
    book.set_setting(key, value)
c.execute("INSERT INTO profiles(name) VALUES(?)", (L("Gemeinsames Konto", "Joint account"),))
c.commit()
book._tab_cache.clear()
book.refresh_profile_selector()
book.refresh_profile_inputs()
book.month_var.set(book.display_month("2026-10"))
book.refresh_all()
OUT.mkdir(parents=True, exist_ok=True)


def settle(ms=400):
    root.update()
    root.after(ms, root.quit)
    root.mainloop()
    root.update()


def shoot(widget, name):
    settle()
    subprocess.run(["import", "-window", str(widget.winfo_id()), "-strip", str(OUT / f"{name}.png")], check=True)
    print("✓", OUT / f"{name}.png")


def page(attribute, name):
    book.show_page(attribute)
    settle()
    shoot(root, name)


page("dashboard_tab", "uebersicht")


def find_button(parent, text):
    for child in parent.winfo_children():
        if child.winfo_class() == "TButton" and str(child.cget("text")) == text:
            return child
        found = find_button(child, text)
        if found is not None:
            return found
    return None


def corner(widget, dx=-12, dy=-12):
    return widget.winfo_rootx() - root.winfo_rootx() + dx, widget.winfo_rooty() - root.winfo_rooty() + dy


# Numbered markers for the overview of the interface (section 2 of the manual).
markers = [
    corner(book.nav_items["dashboard_tab"][1], 100, -22),
    corner(find_button(book.dashboard_tab, "‹"), -18, 18),
    corner(book.kpi["income"][0].master.master),
    corner(book.month_chart.master.master),
    corner(book.trend_banner.master.master),
    corner(book.upcoming_slots[0][0].master, -10, -16),
    corner(book.profile_combo, 100, -22),
    corner(book.theme_btn, 100, -54),
]
shoot(root, "oberflaeche")
draw = []
for number, (x, y) in enumerate(markers, start=1):
    draw += ["-fill", "#E5484D", "-stroke", "white", "-strokewidth", "2",
             "-draw", f"circle {x},{y} {x + 11},{y}", "-stroke", "none", "-fill", "white",
             "-font", "DejaVu-Sans-Bold", "-pointsize", "13", "-gravity", "NorthWest",
             "-annotate", f"+{x - 4}+{y - 8}", str(number)]
target_file = str(OUT / "oberflaeche.png")
subprocess.run(["convert", target_file, *draw, "-strip", target_file], check=True)
book.monthly_vars["month"].set(book.display_month("2026-10"))
book.load_monthly_values()
page("monthly_tab", "monatswerte")
page("yearly_tab", "jahresverlauf")
book.show_page("fixed_tab")
settle()
target = next(iid for group in book.fixed_tree.get_children("")
              for iid in book.fixed_tree.get_children(group)
              if book.fixed_tree.item(iid, "values")[0] == L("Kfz-Versicherung", "Car insurance"))
book.fixed_tree.selection_set(target)
book.fixed_tree.see(book.fixed_tree.get_children("")[0])
shoot(root, "fixkosten")
page("savings_tab", "sparplan")
book.show_page("goals_tab")
settle()
book.goal_tree.selection_set(book.goal_tree.get_children("")[1])
shoot(root, "sparziele")

book.show_page("monthly_tab")
dialog = book.edit_variable_breakdown()
dialog.geometry("+0+0")
shoot(dialog, "kategorien")
dialog.destroy()
dialog = book.backup_dialog()
dialog.geometry("+0+0")
shoot(dialog, "datensicherung")
dialog.destroy()
before = set(root.winfo_children())
book.manage_profiles()
dialog = next(w for w in root.winfo_children() if w not in before)
dialog.geometry("+0+0")
shoot(dialog, "profile")
dialog.destroy()

book.toggle_theme()
page("dashboard_tab", "dunkles_design")
book.toggle_theme()
book.close()
