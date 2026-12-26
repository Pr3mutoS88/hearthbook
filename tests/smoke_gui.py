"""Oberflächen-Schnelltest: startet die App unsichtbar, öffnet alle Bereiche und Dialoge
in beiden Sprachen und beiden Designs und beendet sie.

    xvfb-run -a python3 tests/smoke_gui.py

Arbeitet in einem temporären Home-Ordner; echte Daten werden nicht berührt.
"""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

os.environ["HOME"] = tempfile.mkdtemp(prefix="hearthbook-smoke-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

errors = []
messagebox.showerror = lambda title, message, **_kw: errors.append(f"{title}: {message}")

from hearthbook_app.app import HouseholdBook  # noqa: E402
from hearthbook_app.config import ERROR_LOG, PAGES  # noqa: E402
from hearthbook_app.i18n import language  # noqa: E402

root = tk.Tk(className="Hearthbook")
root.report_callback_exception = lambda exc, value, tb: errors.append(f"Callback: {exc.__name__}: {value}")
app = HouseholdBook(root)
root.update()

# Some data, so tables, charts and forecasts have something to draw.
month = date.today().strftime("%Y-%m")
app.conn.execute("INSERT INTO fixed_cost_items(name,amount,frequency,due_day,due_month,group_name,profile_id) "
                 "VALUES('Miete',800,'Monatlich','01.',0,'Wohnen',1),"
                 "('Versicherung',240,'Jährlich','15.',?,'Versicherungen',1)", (date.today().month,))
app.conn.execute("INSERT INTO monthly_summary(month,income,expenses,fixed_costs,variable_costs,note,profile_id) "
                 "VALUES(?,3000,1500,820,680,'',1)", (month,))
app.conn.execute("INSERT INTO variable_cost_breakdown(month,category,amount,profile_id) "
                 "VALUES(?,'Lebensmittel',400,1)", (month,))
app.conn.execute("INSERT INTO goals(name,target,saved,monthly_rate,due_date,profile_id) "
                 "VALUES('Urlaub',2000,500,150,'2027-08-31',1)")
app.conn.commit()
app.refresh_all()

checked = []
for code in ("de", "en"):
    app.switch_language(code)
    root.update()
    assert language() == code
    for _round in range(2):  # hell, dann dunkel (bzw. umgekehrt)
        for attribute, _label in PAGES:
            app.show_page(attribute)
            root.update()
        for dialog in (app.backup_dialog, app.edit_variable_breakdown):
            window = dialog()
            root.update()
            window.destroy()
        app.toggle_theme()
        root.update()
    checked.append(code)
app.close()

log = ERROR_LOG
if log.exists() and "Traceback" in log.read_text(encoding="utf-8"):
    errors.append(log.read_text(encoding="utf-8"))
if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"Oberflächentest bestanden: {len(PAGES)} Bereiche, Sprachen {', '.join(checked)}, "
      "helles und dunkles Design")
