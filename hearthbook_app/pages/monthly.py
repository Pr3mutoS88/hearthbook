"""Bereich „Monatswerte“: Erfassung, Vormonat übernehmen, Kategorien, CSV-Export."""
import csv
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from ..config import VARIABLE_CATEGORIES, PLACEHOLDER_NOTE
from ..i18n import tr


class MonthlyPage:
    def build_monthly_values(self):
        tab = self.monthly_tab
        actions, _ = self.page_header(
            tab, tr("Monatswerte"),
            tr("Erfasse je Monat Einnahmen und variable Kosten – Einzelbuchungen sind nicht nötig. Fixkosten kommen automatisch aus dem Bereich „Fixkosten“; Ausgaben gesamt = Fixkosten + variable Kosten."))
        ttk.Button(actions, text=tr("CSV exportieren"), command=self.export_monthly_summary).pack(side="right")

        shell, form = self.card(tab, padding=(20, 16, 20, 16))
        shell.pack(fill="x", pady=(0, 16))
        self.monthly_vars = {
            "month": tk.StringVar(value=self.display_month(self.month())),
            "income": tk.StringVar(value=""),
            "expenses": tk.StringVar(value=""),
            "fixed": tk.StringVar(value=""),
            "variable": tk.StringVar(value=""),
            "note": tk.StringVar(value="")
        }
        grid = ttk.Frame(form, style="Card.TFrame")
        grid.pack(fill="x")
        fields = [
            (tr("Monat (MM.JJJJ)"), "month", False),
            (tr("Einnahmen gesamt (€)"), "income", False),
            (tr("Variable Kosten (€)"), "variable", False),
            (tr("Fixkosten (auto)"), "fixed", True),
            (tr("Ausgaben gesamt (auto)"), "expenses", True),
        ]
        for column, (label, key, readonly) in enumerate(fields):
            grid.columnconfigure(column, weight=1, uniform="monthly")
            pad = (0 if column == 0 else 12, 0)
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=0, column=column, sticky="w", padx=pad)
            entry = ttk.Entry(grid, textvariable=self.monthly_vars[key],
                              state="readonly" if readonly else "normal",
                              justify="left" if key == "month" else "right",
                              takefocus=not readonly)
            entry.grid(row=1, column=column, sticky="ew", padx=pad, pady=(5, 0))
            if key == "month":
                entry.bind("<Return>", lambda _e: self.load_monthly_values())
            elif not readonly:
                entry.bind("<Return>", lambda _e: self.save_monthly_values())
        ttk.Label(grid, text=tr("Notiz (optional)"), style="CardMuted.TLabel").grid(
            row=2, column=0, columnspan=len(fields), sticky="w", pady=(12, 0))
        note = ttk.Entry(grid, textvariable=self.monthly_vars["note"])
        note.grid(row=3, column=0, columnspan=len(fields), sticky="ew", pady=(5, 0))
        note.bind("<Return>", lambda _e: self.save_monthly_values())

        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text=tr("Monatswerte speichern"), style="Accent.TButton",
                   command=self.save_monthly_values).pack(side="left")
        ttk.Button(buttons, text=tr("Monat laden"), command=self.load_monthly_values).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Vormonat übernehmen"), command=self.copy_previous_month).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Variable Kosten aufschlüsseln …"),
                   command=self.edit_variable_breakdown).pack(side="left", padx=(8, 0))
        self._pending_breakdown = {}

        ttk.Button(buttons, text=tr("Monat löschen"), style="Danger.TButton",
                   command=self.delete_monthly_values).pack(side="right")
        self.monthly_status = ttk.Label(form, text="", style="Status.TLabel")
        self.monthly_status.pack(anchor="w", pady=(10, 0))

        table_shell, self.monthly_tree = self.table(tab, [
            ("month", tr("Monat"), 100, "w"), ("income", tr("Einnahmen"), 125, "e"),
            ("expenses", tr("Ausgaben"), 125, "e"), ("balance", tr("Überschuss / Defizit"), 160, "e"),
            ("fixed", tr("Fixkosten"), 125, "e"), ("variable", tr("Variable Kosten"), 135, "e")])
        table_shell.pack(fill="both", expand=True)
        self.monthly_tree.bind("<Double-1>", lambda e: self.load_selected_month())
        self.monthly_tree.bind("<Return>", lambda e: self.load_selected_month())
        ttk.Label(tab, text=tr("Doppelklick auf einen Monat lädt ihn zum Bearbeiten. Fixkosten und variable Kosten sind Teile der Gesamtausgaben und werden nicht zusätzlich addiert."),
                  style="Footer.TLabel").pack(anchor="w", pady=(10, 0))

    def save_monthly_values(self):
        try:
            mo = self.parse_month(self.monthly_vars["month"].get())
            self.monthly_vars["month"].set(self.display_month(mo))
            income = self.parse_number(self.monthly_vars["income"].get() or "0")
            previous = self.conn.execute("SELECT fixed_costs FROM monthly_summary WHERE month=? AND profile_id=?",
                                         (mo, self.current_profile_id)).fetchone()
            if previous:
                fixed = float(previous["fixed_costs"] or 0)
            else:
                old_income, old_expenses = self.totals(mo)
                fixed = 0.0 if old_income or old_expenses else self.active_fixed_cost_total()
            variable = self.parse_number(self.monthly_vars["variable"].get() or "0")
            breakdown = {k: v for k, v in self._pending_breakdown.items() if abs(v) > 0.004}
            split_total = sum(breakdown.values())
            if breakdown and abs(split_total - variable) > 0.005:
                if messagebox.askyesno(
                        tr("Kategorien prüfen"),
                        tr("Die Kategorien ergeben {0}, eingetragen sind {1} variable Kosten.\n\nVariable Kosten auf {2} setzen?\n\n(Nein: Die Differenz bleibt als „nicht zugeordnet“ stehen.)", self.money(split_total), self.money(variable), self.money(split_total)), parent=self.root):
                    variable = split_total
                    self.monthly_vars["variable"].set(self.amount_text(variable))
            expenses = fixed + variable
            if min(income, fixed, variable) < 0:
                raise ValueError(tr("Bitte keine negativen Summen eingeben."))
            self.monthly_vars["fixed"].set(self.amount_text(fixed))
            self.monthly_vars["expenses"].set(self.amount_text(expenses))
            self.conn.execute("""INSERT INTO monthly_summary(month,income,expenses,fixed_costs,variable_costs,note,profile_id)
                VALUES(?,?,?,?,?,?,?) ON CONFLICT(month,profile_id) DO UPDATE SET
                income=excluded.income, expenses=excluded.expenses, fixed_costs=excluded.fixed_costs,
                variable_costs=excluded.variable_costs, note=excluded.note""",
                (mo, income, expenses, fixed, variable, self.stored_note(self.monthly_vars["note"].get().strip()), self.current_profile_id))
            self.conn.execute("DELETE FROM variable_cost_breakdown WHERE month=? AND profile_id=?",
                              (mo, self.current_profile_id))
            self.conn.executemany(
                "INSERT INTO variable_cost_breakdown(month,category,amount,profile_id) VALUES(?,?,?,?)",
                [(mo, category, amount, self.current_profile_id) for category, amount in breakdown.items()])
            self.conn.commit()
            split_note = tr(" · {0} Kategorien", len(breakdown)) if breakdown else ""
            self.monthly_status.configure(text=tr("{0} gespeichert", self.display_month(mo)) + split_note, style="StatusOk.TLabel")
            self.refresh_monthly_values()
            if hasattr(self, "analysis_rows"): self.refresh_dashboard_data()
        except Exception as e:
            messagebox.showerror(tr("Monatswerte prüfen"), str(e), parent=self.root)

    @staticmethod
    def stored_note(note):
        """Keep the automatic placeholder note in its stored (German) form."""
        return PLACEHOLDER_NOTE if note == tr(PLACEHOLDER_NOTE) else note

    def load_monthly_values(self):
        try:
            mo = self.parse_month(self.monthly_vars["month"].get())
            self.monthly_vars["month"].set(self.display_month(mo))
        except ValueError as e:
            messagebox.showerror(tr("Monat prüfen"), str(e), parent=self.root)
            return
        row = self.conn.execute("SELECT * FROM monthly_summary WHERE month=? AND profile_id=?", (mo, self.current_profile_id)).fetchone()
        self._pending_breakdown = self.month_breakdown(mo)
        if not row:
            income, old_expenses = self.totals(mo)
            if income or old_expenses:
                fixed, variable = 0.0, old_expenses
                self.monthly_vars["income"].set(self.amount_text(income))
                self.monthly_vars["variable"].set(self.amount_text(variable))
            else:
                fixed, variable = self.active_fixed_cost_total(), 0.0
                self.monthly_vars["income"].set("")
                self.monthly_vars["variable"].set(self.amount_text(0))
            self.monthly_vars["fixed"].set(self.amount_text(fixed))
            self.monthly_vars["expenses"].set(self.amount_text(fixed + variable))
            self.monthly_vars["note"].set("")
            self.monthly_status.configure(text=tr("Für {0} sind noch keine Werte gespeichert.", self.display_month(mo)), style="Status.TLabel")
            return
        fixed = float(row["fixed_costs"] or 0)
        variable = float(row["variable_costs"] or 0)
        self.monthly_vars["income"].set(self.amount_text(row["income"]))
        self.monthly_vars["fixed"].set(self.amount_text(fixed))
        expenses = float(row["expenses"] if row["expenses"] is not None else fixed + variable)
        self.monthly_vars["expenses"].set(self.amount_text(expenses))
        self.monthly_vars["variable"].set(self.amount_text(variable))
        note = row["note"] or ""
        # The automatic placeholder note is stored in German and shown in the active language.
        self.monthly_vars["note"].set(tr(note) if note == PLACEHOLDER_NOTE else note)
        split_note = tr(" · aufgeschlüsselt in {0} Kategorien", len(self._pending_breakdown)) if self._pending_breakdown else ""
        self.monthly_status.configure(text=tr("{0} geladen", self.display_month(mo)) + split_note, style="Status.TLabel")

    def copy_previous_month(self):
        """Prefill income, variable costs and their split from the month before (not saved yet)."""
        try:
            mo = self.parse_month(self.monthly_vars["month"].get())
        except ValueError as e:
            messagebox.showerror(tr("Monat prüfen"), str(e), parent=self.root)
            return
        previous = self.shift_month(mo, -1)
        row = self.conn.execute("SELECT * FROM monthly_summary WHERE month=? AND profile_id=?",
                                (previous, self.current_profile_id)).fetchone()
        if not row or not self.month_has_values(previous):
            self.monthly_status.configure(
                text=tr("Für {0} sind keine Werte gespeichert.", self.display_month(previous)), style="Status.TLabel")
            return
        variable = float(row["variable_costs"] or 0)
        self.monthly_vars["income"].set(self.amount_text(float(row["income"] or 0)))
        self.monthly_vars["variable"].set(self.amount_text(variable))
        self._pending_breakdown = self.month_breakdown(previous)
        self.update_monthly_form_fixed()
        current = self.conn.execute("SELECT fixed_costs FROM monthly_summary WHERE month=? AND profile_id=?",
                                    (mo, self.current_profile_id)).fetchone()
        fixed = float(current["fixed_costs"]) if current else self.parse_number(self.monthly_vars["fixed"].get() or "0")
        self.monthly_vars["expenses"].set(self.amount_text(fixed + variable))
        self.monthly_status.configure(
            text=tr("Werte aus {0} übernommen – bitte prüfen und speichern.", self.display_month(previous)),
            style="Status.TLabel")

    def edit_variable_breakdown(self):
        """Dialog: split the month's variable costs into a few categories (optional)."""
        win = tk.Toplevel(self.root)
        win.title(tr("Variable Kosten aufschlüsseln"))
        win.transient(self.root)
        win.configure(bg=self.colors["bg"])
        win.resizable(False, False)
        win.minsize(500, 0)
        frame = ttk.Frame(win, padding=22)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text=tr("Variable Kosten aufschlüsseln"), font=(self.font_family, 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(frame, text=tr("Monat {0} · nur grobe Summen, keine Einzelbuchungen.", self.monthly_vars['month'].get()),
                  style="PageSub.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 14))
        values = {}
        for index, category in enumerate(VARIABLE_CATEGORIES):
            ttk.Label(frame, text=tr(category)).grid(row=2 + index, column=0, sticky="w", pady=3, padx=(0, 18))
            amount = self._pending_breakdown.get(category)
            var = tk.StringVar(value=self.amount_text(amount) if amount else "")
            entry = ttk.Entry(frame, textvariable=var, width=14, justify="right")
            entry.grid(row=2 + index, column=1, sticky="e", pady=3)
            if index == 0:
                entry.focus_set()
            values[category] = var
        total_label = ttk.Label(frame, text="", font=(self.font_family, 10, "bold"))
        total_label.grid(row=3 + len(VARIABLE_CATEGORIES), column=0, columnspan=2, sticky="e", pady=(12, 0))

        def parsed():
            result = {}
            for category, var in values.items():
                text = var.get().strip()
                if text:
                    amount = self.parse_number(text)
                    if amount < 0:
                        raise ValueError(tr("{0}: bitte keinen negativen Betrag eingeben.", tr(category)))
                    if amount:
                        result[category] = amount
            return result

        def update_total(*_args):
            try:
                total_label.configure(text=tr("Summe: {0}", self.money(sum(parsed().values()))))
            except ValueError:
                total_label.configure(text=tr("Summe: Eingabe prüfen"))
        for var in values.values():
            var.trace_add("write", update_total)
        update_total()

        def apply():
            try:
                result = parsed()
            except ValueError as e:
                messagebox.showerror(tr("Kategorien prüfen"), str(e), parent=win)
                return
            self._pending_breakdown = result
            if result:
                self.monthly_vars["variable"].set(self.amount_text(sum(result.values())))
                self.update_monthly_form_fixed()
                try:
                    fixed = self.parse_number(self.monthly_vars["fixed"].get() or "0")
                    self.monthly_vars["expenses"].set(self.amount_text(fixed + sum(result.values())))
                except ValueError:
                    pass
            self.monthly_status.configure(
                text=(tr("Aufschlüsselung übernommen – mit „Monatswerte speichern“ sichern.") if result
                      else tr("Aufschlüsselung entfernt – mit „Monatswerte speichern“ sichern.")),
                style="Status.TLabel")
            win.destroy()

        def clear():
            for var in values.values():
                var.set("")

        buttons = ttk.Frame(frame)
        buttons.grid(row=4 + len(VARIABLE_CATEGORIES), column=0, columnspan=2, sticky="ew", pady=(18, 0))
        ttk.Button(buttons, text=tr("Übernehmen"), style="Accent.TButton", command=apply).pack(side="right")
        ttk.Button(buttons, text=tr("Abbrechen"), command=win.destroy).pack(side="right", padx=(0, 8))
        ttk.Button(buttons, text=tr("Alle leeren"), command=clear).pack(side="left")
        win.bind("<Return>", lambda _e: apply())
        win.bind("<Escape>", lambda _e: win.destroy())
        win.grab_set()
        return win

    def load_selected_month(self):
        sel = self.monthly_tree.selection()
        if not sel: return
        values = self.monthly_tree.item(sel[0], "values")
        self.monthly_vars["month"].set(self.display_month(values[0]) if "-" in values[0] else values[0])
        self.load_monthly_values()

    def delete_monthly_values(self):
        try:
            mo = self.parse_month(self.monthly_vars["month"].get())
        except ValueError as e:
            messagebox.showerror(tr("Monat prüfen"), str(e), parent=self.root)
            return
        if not messagebox.askyesno(tr("Monat löschen"), tr("Gespeicherte Monatswerte für {0} löschen?", self.display_month(mo)), parent=self.root): return
        self.conn.execute("DELETE FROM monthly_summary WHERE month=? AND profile_id=?", (mo, self.current_profile_id))
        self.conn.execute("DELETE FROM variable_cost_breakdown WHERE month=? AND profile_id=?", (mo, self.current_profile_id))
        self.conn.commit()
        self._pending_breakdown = {}
        self.refresh_monthly_values()
        self.refresh_dashboard_data()
        self.monthly_status.configure(text=tr("{0} gelöscht", self.display_month(mo)), style="Status.TLabel")

    def refresh_monthly_values(self):
        if not hasattr(self, "monthly_tree"): return
        self.clear_tree(self.monthly_tree)
        self.style_tree_tags(self.monthly_tree)
        rows = self.conn.execute("SELECT * FROM monthly_summary WHERE profile_id=? ORDER BY month DESC", (self.current_profile_id,)).fetchall()
        for index, r in enumerate(rows):
            fixed = float(r["fixed_costs"] or 0)
            expenses = float(r["expenses"] if r["expenses"] is not None else fixed + float(r["variable_costs"] or 0))
            variable = float(r["variable_costs"] or 0)
            balance = float(r["income"] or 0) - expenses
            tags = ["odd" if index % 2 else "even"]
            if balance < 0:
                tags.append("neg")
            self.monthly_tree.insert("", "end", iid=r["month"], tags=tags, values=(
                self.display_month(r["month"]), self.money(r["income"]), self.money(expenses),
                self.signed_money(balance), self.money(fixed), self.money(variable)))

    def export_monthly_summary(self):
        rows = self.conn.execute(
            "SELECT month,income,expenses,fixed_costs,variable_costs,note FROM monthly_summary "
            "WHERE profile_id=? ORDER BY month",
            (self.current_profile_id,)).fetchall()
        if not rows:
            messagebox.showinfo(tr("Monatsübersicht exportieren"), tr("Für dieses Profil sind noch keine Monatswerte vorhanden."), parent=self.root)
            return
        path = filedialog.asksaveasfilename(
            title=tr("Monatsübersicht als CSV exportieren"), defaultextension=".csv",
            filetypes=[(tr("CSV-Datei"), "*.csv")], initialfile=tr("monatsuebersicht.csv"))
        if not path:
            return
        try:
            target = self.csv_export_target(path)
            with target.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow([tr("Monat"), tr("Einnahmen (€)"), tr("Ausgaben (€)"), tr("Überschuss / Defizit (€)"),
                                 tr("Fixkosten (€)"), tr("Variable Kosten (€)"), tr("Notiz")])
                for row in rows:
                    income = float(row["income"] or 0)
                    fixed = float(row["fixed_costs"] or 0)
                    variable = float(row["variable_costs"] or 0)
                    expenses = float(row["expenses"] if row["expenses"] is not None else fixed + variable)
                    writer.writerow([
                        self.display_month(row["month"]), self.amount_text(income), self.amount_text(expenses),
                        self.amount_text(income - expenses), self.amount_text(fixed), self.amount_text(variable),
                        row["note"] or ""])
            messagebox.showinfo(tr("Export abgeschlossen"), tr("{0} Monatswerte wurden exportiert.", len(rows)), parent=self.root)
        except Exception as e:
            messagebox.showerror(tr("Export fehlgeschlagen"), str(e), parent=self.root)
