"""Bereich „Fixkosten“: gruppierte Liste, Bearbeitung, Fälligkeiten, Abgleich mit dem Planungsmonat."""
import re
import sqlite3
import time
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from ..i18n import tr, month_names, month_short, FREQUENCIES, frequency_label, frequency_code
from ..config import PLACEHOLDER_NOTE
from ..finance import due_months, due_day_number


class FixedCostsPage:
    def build_fixed_costs(self):
        tab = self.fixed_tab
        actions, _ = self.page_header(
            tab, tr("Fixkosten"),
            tr("Position anklicken, um sie unten zu bearbeiten. Zahlbetrag ist der tatsächlich fällige Betrag; Quartals- und Jahreskosten werden anteilig auf 3 bzw. 12 Monate verteilt. Mit dem Fälligkeitsmonat zeigt die Übersicht, wann sie abgebucht werden."))
        self.fixed_total_label = ttk.Label(actions, text="—", style="Pill.TLabel")
        self.fixed_total_label.pack(side="right")

        # Grouped by area: column #0 holds the area name and the open/close indicator.
        table_shell, self.fixed_tree = self.table(tab, [
            ("name", tr("Position"), 190, "w"),
            ("amount", tr("Zahlbetrag"), 100, "e"),
            ("frequency", tr("Intervall"), 100, "w"),
            ("monthly", tr("Monatsanteil"), 110, "e"),
            ("due", tr("Fällig"), 165, "w"),
            ("active", tr("Status"), 90, "center"),
        ], height=9, tree_column=(tr("Bereich"), 170))
        self._fixed_closed_groups = set()
        self._fixed_loaded_id = None
        self.fixed_tree.bind("<<TreeviewOpen>>", lambda e: self._remember_fixed_group(False), add="+")
        self.fixed_tree.bind("<<TreeviewClose>>", lambda e: self._remember_fixed_group(True), add="+")
        self.fixed_tree.bind("<Delete>", lambda e: self.delete_fixed_cost())
        table_shell.pack(fill="both", expand=True)

        shell, edit = self.card(tab, padding=(20, 14, 20, 16))
        shell.pack(fill="x", pady=(16, 0))
        self.fixed_edit_title = ttk.Label(edit, text=tr("Neue Position"), style="CardTitle.TLabel")
        self.fixed_edit_title.pack(anchor="w", pady=(0, 10))
        self.fixed_vars = {k: tk.StringVar() for k in ("name", "amount", "frequency", "due", "due_month", "group")}
        grid = ttk.Frame(edit, style="Card.TFrame")
        grid.pack(fill="x")
        fields = [("name", tr("Bezeichnung"), 3), ("amount", tr("Zahlbetrag (€)"), 1),
                  ("frequency", tr("Zahlungsintervall"), 1), ("due", tr("Tag"), 1),
                  ("due_month", tr("Fällig im Monat"), 1), ("group", tr("Bereich"), 2)]
        for column, (key, label, weight) in enumerate(fields):
            grid.columnconfigure(column, weight=weight)
            pad = (0 if column == 0 else 12, 0)
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=0, column=column, sticky="w", padx=pad)
            if key == "frequency":
                widget = ttk.Combobox(grid, textvariable=self.fixed_vars[key], state="readonly", width=14,
                                      values=tuple(frequency_label(code) for code in FREQUENCIES))
            elif key == "due_month":
                # Only meaningful for quarterly/yearly costs (quarterly: first payment month).
                widget = self.fixed_due_month_combo = ttk.Combobox(
                    grid, textvariable=self.fixed_vars[key], state="readonly", width=11,
                    values=("—",) + month_names())
            elif key == "group":
                # Existing areas are suggested, new ones can still be typed.
                widget = self.fixed_group_combo = ttk.Combobox(grid, textvariable=self.fixed_vars[key], width=18)
            else:
                widget = ttk.Entry(grid, textvariable=self.fixed_vars[key],
                                   width={"name": 22, "amount": 10, "due": 5}[key],
                                   justify="right" if key == "amount" else "left")
                widget.bind("<Return>", lambda _e: self.save_fixed_cost())
            widget.grid(row=1, column=column, sticky="ew", padx=pad, pady=(5, 0))

        buttons = ttk.Frame(edit, style="Card.TFrame")
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text=tr("Speichern"), style="Accent.TButton", command=self.save_fixed_cost).pack(side="left")
        ttk.Button(buttons, text=tr("Neue Position"), command=self.new_fixed_cost).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Aktiv / pausiert"), command=self.toggle_fixed_cost).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=tr("Position löschen"), style="Danger.TButton",
                   command=self.delete_fixed_cost).pack(side="right")
        self.fixed_tree.bind("<<TreeviewSelect>>", lambda e: self.load_fixed_cost())
        self.fixed_vars["frequency"].trace_add("write", lambda *_a: self.update_due_month_state())
        self.new_fixed_cost()
        self.refresh_fixed_costs()

    def refresh_fixed_costs(self):
        if not hasattr(self, "fixed_tree"): return
        tree = self.fixed_tree
        selected = tree.selection()
        self.clear_tree(tree)
        self.style_tree_tags(tree)
        tree.tag_configure("group", background=self.colors["nav_hover"],
                           font=(self.font_family, 10, "bold"))
        rows = self.conn.execute(
            "SELECT * FROM fixed_cost_items WHERE profile_id=? ORDER BY group_name COLLATE NOCASE, active DESC, name COLLATE NOCASE",
            (self.current_profile_id,)).fetchall()
        groups = {}
        for r in rows:
            groups.setdefault(r["group_name"], []).append(r)
        total = 0.0
        for group, items in groups.items():
            group_iid = self.fixed_group_iid(group)
            subtotal = sum(float(r["amount"] or 0) * self.FREQUENCY_FACTORS.get(r["frequency"], 1)
                           for r in items if r["active"])
            total += subtotal
            active_count = sum(1 for r in items if r["active"])
            count_text = tr("1 Position") if len(items) == 1 else tr("{0} Positionen", len(items))
            status_text = tr("alle aktiv") if active_count == len(items) else tr("{0} von {1} aktiv", active_count, len(items))
            tree.insert("", "end", iid=group_iid, text=group, tags=("group",),
                        open=group_iid not in self._fixed_closed_groups,
                        values=(count_text, "", "", self.money(subtotal), "", status_text))
            for index, r in enumerate(items):
                monthly_amount = float(r["amount"] or 0) * self.FREQUENCY_FACTORS.get(r["frequency"], 1)
                tags = ["odd" if index % 2 else "even"]
                if not r["active"]:
                    tags.append("muted")
                tree.insert(group_iid, "end", iid=str(r["id"]), text="", tags=tags,
                    values=(r["name"], self.money(r["amount"]), frequency_label(r["frequency"]),
                            self.money(monthly_amount), self.due_text(r), tr("Aktiv") if r["active"] else tr("Pausiert")))
        if not groups:
            tree.insert("", "end", iid="empty", text=tr("Noch keine Fixkosten"), tags=("muted",),
                        values=(tr("Unten Bezeichnung und Betrag eintragen, dann „Speichern“."), "", "", "", "", ""))
        self.fixed_total_label.configure(text=tr("Aktiv: {0} / Monat", self.money(total)))
        if hasattr(self, "fixed_group_combo"):
            self.fixed_group_combo.configure(values=sorted(groups, key=str.casefold))
        still_there = [iid for iid in selected if tree.exists(iid)]
        if still_there:
            tree.selection_set(still_there)
            tree.see(still_there[0])
        self.update_monthly_form_fixed(total)

    @staticmethod
    def due_text(row):
        day = tr("{0:02d}.", due_day_number(row["due_day"]))
        if row["frequency"] == "Monatlich":
            return tr("{0} monatlich", day)
        months = due_months(row["frequency"], int(row["due_month"] or 0))
        if not months:
            return tr("{0} · Monat fehlt", day)
        return f"{day} " + "/".join(month_short()[m - 1] for m in months)

    def update_due_month_state(self):
        combo = getattr(self, "fixed_due_month_combo", None)
        if combo is None:
            return
        monthly = frequency_code(self.fixed_vars["frequency"].get()) in ("", "Monatlich")
        combo.configure(state="disabled" if monthly else "readonly")
        if monthly:
            self.fixed_vars["due_month"].set("—")

    @staticmethod
    def fixed_group_iid(group):
        return f"grp:{group}"

    def selected_fixed_id(self):
        """Database id of the selected fixed-cost row, or None for no/group selection."""
        sel = self.fixed_tree.selection()
        if not sel or sel[0].startswith("grp:") or sel[0] == "empty":
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    def _remember_fixed_group(self, closed):
        item = self.fixed_tree.focus()
        if item.startswith("grp:"):
            (self._fixed_closed_groups.add if closed else self._fixed_closed_groups.discard)(item)

    def update_monthly_form_fixed(self, total=None):
        """Show the live fixed-cost total in the month form only for months not saved yet.

        Saved months keep their historical fixed-cost share (V22 rule); earlier
        versions overwrote the field for every month, which showed wrong values.
        """
        if not hasattr(self, "monthly_vars"):
            return
        try:
            mo = self.parse_month(self.monthly_vars["month"].get())
        except ValueError:
            return
        if self.conn.execute("SELECT 1 FROM monthly_summary WHERE month=? AND profile_id=?",
                             (mo, self.current_profile_id)).fetchone():
            return
        if any(self.totals(mo)):
            return  # legacy transaction months carry no fixed-cost split
        total = self.active_fixed_cost_total() if total is None else total
        try:
            variable = self.parse_number(self.monthly_vars["variable"].get() or "0")
        except ValueError:
            variable = 0.0
        self.monthly_vars["fixed"].set(self.amount_text(total))
        self.monthly_vars["expenses"].set(self.amount_text(total + variable))

    def load_fixed_cost(self):
        sel = self.fixed_tree.selection()
        if not sel: return
        if sel[0] == self._fixed_loaded_id:
            return  # same area re-selected by a refresh: keep unsaved typing
        if sel[0].startswith("grp:"):
            # Selecting an area prepares a new position inside that area.
            group = self.fixed_tree.item(sel[0], "text")
            self.new_fixed_cost(group=group, keep_selection=True)
            return
        item_id = self.selected_fixed_id()
        if item_id is None or item_id == self._fixed_loaded_id:
            return  # unchanged selection (e.g. after a refresh): keep unsaved typing
        r = self.conn.execute("SELECT * FROM fixed_cost_items WHERE id=? AND profile_id=?", (item_id, self.current_profile_id)).fetchone()
        if not r: return
        for key, col in [("name","name"),("frequency","frequency"),("due","due_day"),("group","group_name")]:
            self.fixed_vars[key].set(frequency_label(r[col]) if key == "frequency" else str(r[col]))
        self.fixed_vars["amount"].set(self.amount_text(float(r["amount"] or 0)))
        month = int(r["due_month"] or 0)
        self.fixed_vars["due_month"].set(month_names()[month - 1] if 1 <= month <= 12 else "—")
        self._fixed_loaded_id = item_id
        self.fixed_edit_title.configure(text=tr("Position bearbeiten · {0}", r['name']))

    def new_fixed_cost(self, group=None, keep_selection=False):
        for v in self.fixed_vars.values(): v.set("")
        self.fixed_vars["due"].set(tr("01."))
        self.fixed_vars["frequency"].set(frequency_label("Monatlich"))
        self.fixed_vars["due_month"].set("—")
        self.fixed_vars["group"].set(group or tr("Weitere Fixkosten"))
        self._fixed_loaded_id = self.fixed_group_iid(group) if (group and keep_selection) else None
        if not keep_selection:
            self.fixed_tree.selection_remove(self.fixed_tree.selection())
        if hasattr(self, "fixed_edit_title"):
            self.fixed_edit_title.configure(text=tr("Neue Position in „{0}“", group) if group else tr("Neue Position"))

    def save_fixed_cost(self):
        try:
            name = self.fixed_vars["name"].get().strip()
            if not name: raise ValueError(tr("Bitte eine Bezeichnung eingeben."))
            amount = self.parse_number(self.fixed_vars["amount"].get() or "0")
            if amount < 0: raise ValueError(tr("Bitte einen positiven Betrag eingeben."))
            frequency = frequency_code(self.fixed_vars["frequency"].get().strip()) or "Monatlich"
            if frequency not in self.FREQUENCY_FACTORS:
                raise ValueError(tr("Bitte ein gültiges Zahlungsintervall auswählen."))
            due = self.fixed_vars["due"].get().strip() or "01."
            group = self.fixed_vars["group"].get().strip() or tr("Weitere Fixkosten")
            month_name = self.fixed_vars["due_month"].get()
            due_month = 0 if frequency == "Monatlich" or month_name not in month_names() else month_names().index(month_name) + 1
            item_id = self.selected_fixed_id()
            if item_id is not None:
                self.conn.execute("UPDATE fixed_cost_items SET name=?,amount=?,frequency=?,due_day=?,due_month=?,group_name=? WHERE id=? AND profile_id=?",
                                  (name, amount, frequency, due, due_month, group, item_id, self.current_profile_id))
                target = str(item_id)
            else:
                cur = self.conn.execute("INSERT INTO fixed_cost_items(name,amount,frequency,due_day,due_month,group_name,profile_id) VALUES(?,?,?,?,?,?,?)",
                                        (name, amount, frequency, due, due_month, group, self.current_profile_id))
                target = str(cur.lastrowid)
            self.conn.commit()
            # Make sure the (possibly new or moved) area is open and the row stays selected,
            # so a second click on "Speichern" edits instead of duplicating.
            self._fixed_closed_groups.discard(self.fixed_group_iid(group))
            self._fixed_loaded_id = int(target)
            self.refresh_fixed_costs()
            if self.fixed_tree.exists(target):
                self.fixed_tree.selection_set(target)
                self.fixed_tree.see(target)
            self.fixed_edit_title.configure(text=tr("Position bearbeiten · {0}", name))
            self.sync_selected_month_fixed_costs()
            self.refresh_dashboard_data()
        except sqlite3.IntegrityError:
            messagebox.showerror(tr("Fixkosten"), tr("Diese Bezeichnung existiert bereits. Bitte eine eindeutige Bezeichnung verwenden."), parent=self.root)
        except Exception as e:
            messagebox.showerror(tr("Fixkosten prüfen"), str(e), parent=self.root)

    def toggle_fixed_cost(self):
        item_id = self.selected_fixed_id()
        if item_id is None:
            messagebox.showinfo(tr("Fixkosten"), tr("Bitte zuerst eine Position (keinen Bereich) auswählen."), parent=self.root)
            return
        r = self.conn.execute("SELECT active FROM fixed_cost_items WHERE id=? AND profile_id=?", (item_id, self.current_profile_id)).fetchone()
        if not r: return
        self.conn.execute("UPDATE fixed_cost_items SET active=? WHERE id=? AND profile_id=?", (0 if r["active"] else 1, item_id, self.current_profile_id))
        self.conn.commit()
        self.refresh_fixed_costs()
        self.sync_selected_month_fixed_costs()
        self.refresh_dashboard_data()

    def delete_fixed_cost(self):
        item_id = self.selected_fixed_id()
        if item_id is None:
            messagebox.showinfo(tr("Fixkosten"), tr("Bitte zuerst eine Position (keinen Bereich) auswählen."), parent=self.root)
            return
        row = self.conn.execute("SELECT name FROM fixed_cost_items WHERE id=? AND profile_id=?", (item_id, self.current_profile_id)).fetchone()
        if not row:
            return
        if not messagebox.askyesno(tr("Fixkosten löschen"),
                                  tr("Die Fixkostenposition „{0}“ dauerhaft löschen?", row['name']),
                                  parent=self.root):
            return
        self.conn.execute("DELETE FROM fixed_cost_items WHERE id=? AND profile_id=?", (item_id, self.current_profile_id))
        self.conn.commit()
        self.new_fixed_cost()
        self.refresh_fixed_costs()
        self.sync_selected_month_fixed_costs()
        self.refresh_dashboard_data()

    def sync_selected_month_fixed_costs(self):
        # Fixed costs are a shared planning list and flow into the planning month shown in
        # the overview. Past months keep their saved fixed-cost share: since V36 the overview
        # can step back in time, and editing the list must not rewrite history.
        if not hasattr(self, "month_var"):
            return
        try:
            mo = self.parse_month(self.month_var.get() or self.display_month(self.month()))
        except ValueError:
            mo = self.month()
        mo = max(mo, self.month())
        total = self.active_fixed_cost_total()
        row = self.conn.execute("SELECT * FROM monthly_summary WHERE month=? AND profile_id=?", (mo, self.current_profile_id)).fetchone()
        if row:
            variable = float(row["variable_costs"] or 0)
            expense = total + variable
            self.conn.execute("UPDATE monthly_summary SET fixed_costs=?, expenses=? WHERE month=? AND profile_id=?",
                              (total, expense, mo, self.current_profile_id))
        else:
            # Keep current month's existing income if available through the previous legacy data source.
            inc, old_exp = self.totals(mo)
            self.conn.execute("""INSERT OR IGNORE INTO monthly_summary
                (month,income,expenses,fixed_costs,variable_costs,note,profile_id) VALUES(?,?,?,?,?,?,?)""",
                (mo, inc, total, total, 0, PLACEHOLDER_NOTE, self.current_profile_id))
        self.conn.commit()
        if hasattr(self, "monthly_vars"):
            try:
                selected_month = self.parse_month(self.monthly_vars["month"].get())
            except ValueError:
                selected_month = ""
        else:
            selected_month = ""
        if selected_month == mo:
            self.monthly_vars["fixed"].set(self.amount_text(total))
            row = self.conn.execute("SELECT variable_costs FROM monthly_summary WHERE month=? AND profile_id=?", (mo, self.current_profile_id)).fetchone()
            self.monthly_vars["expenses"].set(self.amount_text(total + float(row['variable_costs'] or 0)))
        self.refresh_monthly_values()
