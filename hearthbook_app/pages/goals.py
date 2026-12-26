"""Bereich „Sparziele“: Ziele, Prognose, Einzahlungen, Bezug zum Sparplan."""
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import date
from ..finance import goal_forecast
from ..i18n import tr


class GoalsPage:
    def build_goals(self):
        tab = self.goals_tab
        actions, _ = self.page_header(
            tab, tr("Sparziele"),
            tr("Ziele mit Zielbetrag und optionalem Zieldatum. Mit einer monatlichen Sparrate berechnet die App, wann ein Ziel erreicht ist – und mit Zieldatum, welche Rate dafür nötig wäre."))
        # Link to the savings plan: how much of the free monthly amount the goals use.
        self.goals_plan_label = ttk.Label(tab, text="—", style="Pill.TLabel")
        self.goals_plan_label.pack(anchor="w", pady=(0, 12))

        table_shell, self.goal_tree = self.table(tab, [
            ("name", tr("Ziel"), 150, "w"), ("target", tr("Zielbetrag"), 95, "e", False),
            ("saved", tr("Gespart"), 95, "e", False), ("left", tr("Fehlt"), 95, "e", False),
            ("progress", tr("Erreicht"), 70, "e", False), ("rate", tr("Rate/Monat"), 95, "e", False),
            ("due", tr("Zieldatum"), 90, "center", False), ("forecast", tr("Prognose"), 270, "w")], height=7)
        table_shell.pack(fill="both", expand=True)
        self.goal_tree.bind("<<TreeviewSelect>>", lambda e: self.load_goal())
        self.goal_tree.bind("<Delete>", lambda e: self.delete_goal())

        shell, edit = self.card(tab, padding=(20, 14, 20, 16))
        shell.pack(fill="x", pady=(16, 0))
        self.goal_edit_title = ttk.Label(edit, text=tr("Neues Ziel"), style="CardTitle.TLabel")
        self.goal_edit_title.pack(anchor="w", pady=(0, 10))
        self.goal_vars = {k: tk.StringVar() for k in ("name", "target", "saved", "rate", "due")}
        grid = ttk.Frame(edit, style="Card.TFrame")
        grid.pack(fill="x")
        fields = [("name", tr("Bezeichnung"), 3), ("target", tr("Zielbetrag (€)"), 1), ("saved", tr("Bereits gespart (€)"), 1),
                  ("rate", tr("Sparrate / Monat (€)"), 1), ("due", tr("Zieldatum (optional)"), 1)]
        for column, (key, label, weight) in enumerate(fields):
            grid.columnconfigure(column, weight=weight)
            pad = (0 if column == 0 else 12, 0)
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=0, column=column, sticky="w", padx=pad)
            entry = ttk.Entry(grid, textvariable=self.goal_vars[key], width=24 if key == "name" else 12,
                              justify="left" if key in ("name", "due") else "right")
            entry.grid(row=1, column=column, sticky="ew", padx=pad, pady=(5, 0))
            entry.bind("<Return>", lambda _e: self.save_goal())
        buttons = ttk.Frame(edit, style="Card.TFrame")
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text=tr("Speichern"), style="Accent.TButton", command=self.save_goal).pack(side="left")
        ttk.Button(buttons, text=tr("Neues Ziel"), command=self.new_goal).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Einzahlung buchen …"), command=self.add_goal_deposit).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Ziel löschen"), style="Danger.TButton", command=self.delete_goal).pack(side="right")
        self._goal_loaded_id = None
        self.new_goal()

    def selected_goal_id(self):
        sel = self.goal_tree.selection()
        try:
            return int(sel[0]) if sel else None
        except ValueError:
            return None

    def savings_free_amount(self):
        """Monthly amount the savings plan leaves for free savings (deposit − investment)."""
        try:
            deposit = self.parse_number(self.setting("savings_monthly_deposit", "0"))
            investment = self.parse_number(self.setting("savings_investment", "0"))
        except ValueError:
            return 0.0
        return max(0.0, deposit - investment)

    def refresh_goals(self):
        if not hasattr(self, "goal_tree"):
            return
        tree = self.goal_tree
        selected = tree.selection()
        self.clear_tree(tree)
        self.style_tree_tags(tree)
        tree.tag_configure("done", foreground=self.colors["green"])
        today = date.today()
        planned = 0.0
        rows = self.conn.execute(
            "SELECT * FROM goals WHERE profile_id=? ORDER BY CASE WHEN due_date='' THEN 1 ELSE 0 END, due_date, name COLLATE NOCASE",
            (self.current_profile_id,)).fetchall()
        for index, r in enumerate(rows):
            target, saved = float(r["target"] or 0), float(r["saved"] or 0)
            rate = float(r["monthly_rate"] or 0)
            due = r["due_date"] or ""
            try:
                info = goal_forecast(target, saved, rate, due, today)
            except ValueError:
                info = goal_forecast(target, saved, rate, "", today)
            tags = ["odd" if index % 2 else "even"]
            if info["done"]:
                forecast = tr("erreicht")
                tags.append("done")
            else:
                planned += rate
                parts = []
                if info["reach_month"]:
                    parts.append(tr("ca. {0}", self.display_month(info['reach_month'])))
                if due and info["late"]:
                    tags.append("neg")
                    if info["needed_rate"]:
                        parts.append(tr("nötig {0}/Mon.", self.money(info['needed_rate'])))
                    else:
                        parts.append(tr("Zieldatum überschritten"))
                elif due and not info["reach_month"] and info["needed_rate"]:
                    parts.append(tr("nötig {0}/Mon.", self.money(info['needed_rate'])))
                forecast = " · ".join(parts) or tr("Sparrate eintragen")
            progress = min(100.0, saved / target * 100) if target > 0 else 0.0
            tree.insert("", "end", iid=str(r["id"]), tags=tags, values=(
                r["name"], self.money(target), self.money(saved), self.money(info["left"]),
                self.percent_text(progress), self.money(rate) if rate else "—",
                self.display_date(due) if due else "—", forecast))
        free = self.savings_free_amount()
        over = planned - free > 0.005
        self.goals_plan_label.configure(
            text=tr("Verplant: {0} von {1} frei / Monat", self.money(planned), self.money(free))
                 + (tr(" · überplant") if over else ""),
            style="BannerNeg.TLabel" if over else "Pill.TLabel")
        still_there = [iid for iid in selected if tree.exists(iid)]
        if still_there:
            tree.selection_set(still_there)

    def load_goal(self):
        goal_id = self.selected_goal_id()
        if goal_id is None or goal_id == self._goal_loaded_id:
            return
        r = self.conn.execute("SELECT * FROM goals WHERE id=? AND profile_id=?",
                              (goal_id, self.current_profile_id)).fetchone()
        if not r:
            return
        self.goal_vars["name"].set(r["name"])
        self.goal_vars["target"].set(self.amount_text(float(r["target"] or 0)))
        self.goal_vars["saved"].set(self.amount_text(float(r["saved"] or 0)))
        rate = float(r["monthly_rate"] or 0)
        self.goal_vars["rate"].set(self.amount_text(rate) if rate else "")
        self.goal_vars["due"].set(self.display_date(r["due_date"]) if r["due_date"] else "")
        self._goal_loaded_id = goal_id
        self.goal_edit_title.configure(text=tr("Ziel bearbeiten · {0}", r['name']))

    def new_goal(self):
        for var in self.goal_vars.values():
            var.set("")
        self.goal_vars["saved"].set(self.amount_text(0))
        self._goal_loaded_id = None
        self.goal_tree.selection_remove(self.goal_tree.selection())
        self.goal_edit_title.configure(text=tr("Neues Ziel"))

    def save_goal(self):
        try:
            name = self.goal_vars["name"].get().strip()
            if not name:
                raise ValueError(tr("Bitte eine Bezeichnung eingeben."))
            target = self.parse_number(self.goal_vars["target"].get())
            if target <= 0:
                raise ValueError(tr("Der Zielbetrag muss größer als 0 sein."))
            saved = self.parse_number(self.goal_vars["saved"].get() or "0")
            rate = self.parse_number(self.goal_vars["rate"].get() or "0")
            if saved < 0 or rate < 0:
                raise ValueError(tr("Bitte keine negativen Beträge eingeben."))
            due_text = self.goal_vars["due"].get().strip()
            due = self.parse_date(due_text) if due_text else ""
            goal_id = self.selected_goal_id()
            if goal_id is not None:
                self.conn.execute("UPDATE goals SET name=?,target=?,saved=?,monthly_rate=?,due_date=? WHERE id=? AND profile_id=?",
                                  (name, target, saved, rate, due, goal_id, self.current_profile_id))
            else:
                goal_id = self.conn.execute(
                    "INSERT INTO goals(name,target,saved,monthly_rate,due_date,profile_id) VALUES(?,?,?,?,?,?)",
                    (name, target, saved, rate, due, self.current_profile_id)).lastrowid
            self.conn.commit()
            self._goal_loaded_id = goal_id
            self.refresh_goals()
            if self.goal_tree.exists(str(goal_id)):
                self.goal_tree.selection_set(str(goal_id))
                self.goal_tree.see(str(goal_id))
            self.goal_edit_title.configure(text=tr("Ziel bearbeiten · {0}", name))
        except ValueError as e:
            messagebox.showerror(tr("Sparziel prüfen"), str(e), parent=self.root)

    def add_goal_deposit(self):
        goal_id = self.selected_goal_id()
        if goal_id is None:
            messagebox.showinfo(tr("Sparziele"), tr("Bitte zuerst ein Ziel auswählen."), parent=self.root)
            return
        row = self.conn.execute("SELECT name, saved FROM goals WHERE id=? AND profile_id=?",
                                (goal_id, self.current_profile_id)).fetchone()
        if not row:
            return
        win = tk.Toplevel(self.root)
        win.title(tr("Einzahlung buchen"))
        win.transient(self.root)
        win.configure(bg=self.colors["bg"])
        win.resizable(False, False)
        frame = ttk.Frame(win, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr("Einzahlung für „{0}“", row['name']), font=(self.font_family, 13, "bold")).pack(anchor="w")
        ttk.Label(frame, text=tr("Bisher gespart: {0}", self.money(float(row['saved'] or 0))),
                  style="PageSub.TLabel").pack(anchor="w", pady=(2, 12))
        amount_var = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=amount_var, width=18, justify="right")
        entry.pack(fill="x")
        entry.focus_set()

        def book():
            try:
                amount = self.parse_number(amount_var.get())
                if amount == 0:
                    raise ValueError(tr("Bitte einen Betrag eingeben."))
                new_total = float(row["saved"] or 0) + amount
                if new_total < 0:
                    raise ValueError(tr("Der gesparte Betrag darf nicht negativ werden."))
            except ValueError as e:
                messagebox.showerror(tr("Einzahlung prüfen"), str(e), parent=win)
                return
            self.conn.execute("UPDATE goals SET saved=? WHERE id=? AND profile_id=?",
                              (new_total, goal_id, self.current_profile_id))
            self.conn.commit()
            win.destroy()
            self._goal_loaded_id = None
            self.refresh_goals()
            self.load_goal()

        ttk.Label(frame, text=tr("Negative Beträge buchen eine Entnahme."), style="Footer.TLabel").pack(anchor="w", pady=(6, 0))
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text=tr("Buchen"), style="Accent.TButton", command=book).pack(side="right")
        ttk.Button(buttons, text=tr("Abbrechen"), command=win.destroy).pack(side="right", padx=(0, 8))
        win.bind("<Return>", lambda _e: book())
        win.bind("<Escape>", lambda _e: win.destroy())
        win.grab_set()
        return win

    def delete_goal(self):
        goal_id = self.selected_goal_id()
        if goal_id is None:
            messagebox.showinfo(tr("Sparziele"), tr("Bitte zuerst ein Ziel auswählen."), parent=self.root)
            return
        row = self.conn.execute("SELECT name FROM goals WHERE id=? AND profile_id=?",
                                (goal_id, self.current_profile_id)).fetchone()
        if not row or not messagebox.askyesno(tr("Sparziel löschen"), tr("Das Ziel „{0}“ löschen?", row['name']),
                                              parent=self.root):
            return
        self.conn.execute("DELETE FROM goals WHERE id=? AND profile_id=?", (goal_id, self.current_profile_id))
        self.conn.commit()
        self.new_goal()
        self.refresh_goals()
