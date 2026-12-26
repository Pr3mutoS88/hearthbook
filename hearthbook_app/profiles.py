"""Profilauswahl und Profilverwaltung."""
import sqlite3
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import date
from .i18n import tr


class ProfilesMixin:
    def refresh_profile_selector(self):
        rows = self.conn.execute("SELECT id,name FROM profiles ORDER BY id").fetchall()
        self.profile_map = {r["name"]: int(r["id"]) for r in rows}
        names = list(self.profile_map.keys())
        self.profile_combo["values"] = names
        self.profile_var.set(self.current_profile_name)

    def switch_profile(self, event=None):
        name = self.profile_var.get()
        pid = self.profile_map.get(name)
        if pid is None or pid == self.current_profile_id:
            return
        self.current_profile_id = pid
        self.current_profile_name = name
        self._tab_cache.clear()
        self.refresh_profile_inputs()
        self.refresh_all()
        self.review_legacy_excel_seed()

    def refresh_profile_inputs(self):
        """Replace visible form values with data belonging to the active profile."""
        if hasattr(self, "monthly_vars"):
            self.load_monthly_values()
        if hasattr(self, "fixed_vars"):
            self.new_fixed_cost()
        if hasattr(self, "savings_vars"):
            for key, setting_key, default in (
                    ("deposit", "savings_monthly_deposit", "300"),
                    ("investment", "savings_investment", "150"),
                    ("rate", "savings_annual_rate", "2.25"),
                    ("balance", "savings_start_balance", "0"),
                    ("months", "savings_months", "12")):
                self.savings_vars[key].set(self.setting(setting_key, default))
            self.savings_vars["provider"].set(self.setting("savings_provider", ""))
            self.refresh_savings_plan(persist=False, show_error=False)
        if hasattr(self, "goal_vars"):
            self.new_goal()

    def manage_profiles(self):
        win = tk.Toplevel(self.root)
        win.title(tr("Profile verwalten"))
        win.transient(self.root)
        win.grab_set()
        win.minsize(560, 0)  # height follows the content, so nothing is cut off
        frame = ttk.Frame(win, padding=18); frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr("Profile verwalten"), font=(self.font_family, 16, "bold")).pack(anchor="w")
        ttk.Label(frame, text=tr("Profile haben getrennte Daten. Beim Anlegen kannst du ein bestehendes Profil als Vorlage übernehmen."),
                  wraplength=580).pack(anchor="w", pady=(6,10))
        tree = ttk.Treeview(frame, columns=("name",), show="headings", height=4)
        tree.heading("name", text=tr("Profilname")); tree.column("name", width=520, anchor="w")
        tree.pack(fill="both", expand=True)
        def reload_tree():
            self.clear_tree(tree)
            for row in self.conn.execute("SELECT id,name FROM profiles ORDER BY id").fetchall():
                tree.insert("", "end", iid=str(row["id"]), values=(row["name"],))
        reload_tree()
        name_var = tk.StringVar()
        source_var = tk.StringVar(value=self.current_profile_name)
        copy_var = tk.BooleanVar(value=True)
        def profile_selected(event=None):
            sel = tree.selection()
            if sel:
                row = self.conn.execute("SELECT name FROM profiles WHERE id=?", (int(sel[0]),)).fetchone()
                if row: name_var.set(row["name"])
        tree.bind("<<TreeviewSelect>>", profile_selected)
        ttk.Label(frame, text=tr("Profilname für neues Profil oder Umbenennung")).pack(anchor="w", pady=(10,3))
        ttk.Entry(frame, textvariable=name_var).pack(fill="x")
        source_frame = ttk.Frame(frame); source_frame.pack(fill="x", pady=(10,0))
        ttk.Label(source_frame, text=tr("Daten übernehmen von:")).pack(side="left")
        source_combo = ttk.Combobox(source_frame, textvariable=source_var, state="readonly", width=24,
                                    values=[r["name"] for r in self.conn.execute("SELECT name FROM profiles ORDER BY id")])
        source_combo.pack(side="left", padx=(8,12))
        ttk.Checkbutton(frame, text=tr("Alle Daten des Vorlageprofils kopieren"),
                        variable=copy_var).pack(anchor="w", pady=(8,2))
        ttk.Label(frame, text=tr("Kopiert werden Monatswerte, Kategorien, Fixkosten, Sparplan, Sparziele und Einstellungen. Die Kopie ist unabhängig: Änderungen im neuen Profil verändern das Ursprungsprofil nicht."),
                  style="PageSub.TLabel",
                  wraplength=580).pack(anchor="w")

        def copy_profile_data(source_id, target_id):
            # Copy settings and month summaries directly; IDs are profile-independent composite keys.
            for table, cols in {
                "app_settings": ("key,value",),
                "monthly_summary": ("month,income,expenses,fixed_costs,variable_costs,note",),
                "fixed_cost_items": ("name,amount,frequency,due_day,due_month,group_name,active,note",),
                "budgets": ("month,category,limit_amount",),
                "goals": ("name,target,saved,due_date,monthly_rate",),
                "variable_cost_breakdown": ("month,category,amount",),
            }.items():
                fields = cols[0]
                extra_filter = " AND key!='legacy_excel_seed_reviewed'" if table == "app_settings" else ""
                rows = self.conn.execute(f"SELECT {fields} FROM {table} WHERE profile_id=?{extra_filter}", (source_id,)).fetchall()
                if rows:
                    names = fields.split(",")
                    placeholders = ",".join("?" for _ in names) + ",?"
                    self.conn.executemany(f"INSERT OR REPLACE INTO {table}({fields},profile_id) VALUES({placeholders})",
                        [tuple(r[n] for n in names) + (target_id,) for r in rows])
            # Accounts must be recreated first and their IDs remapped for transactions/recurring entries.
            account_map = {}
            for r in self.conn.execute("SELECT id,name,kind,opening FROM accounts WHERE profile_id=?", (source_id,)).fetchall():
                cur = self.conn.execute("INSERT OR REPLACE INTO accounts(name,kind,opening,profile_id) VALUES(?,?,?,?)",
                                        (r["name"],r["kind"],r["opening"],target_id))
                account_map[r["id"]] = cur.lastrowid
            recurring_map = {}
            recurring_rows = self.conn.execute("SELECT id,day,type,amount,category,account_id,description,active,last_month FROM recurring WHERE profile_id=?", (source_id,)).fetchall()
            for r in recurring_rows:
                cur = self.conn.execute("INSERT OR REPLACE INTO recurring(day,type,amount,category,account_id,description,active,last_month,profile_id) VALUES(?,?,?,?,?,?,?,?,?)",
                    (r["day"],r["type"],r["amount"],r["category"],account_map.get(r["account_id"]),r["description"],r["active"],r["last_month"],target_id))
                recurring_map[r["id"]] = cur.lastrowid
            for r in self.conn.execute("SELECT date,type,amount,category,account_id,description,recurring_id FROM transactions WHERE profile_id=?", (source_id,)).fetchall():
                self.conn.execute("INSERT OR REPLACE INTO transactions(date,type,amount,category,account_id,description,recurring_id,profile_id) VALUES(?,?,?,?,?,?,?,?)",
                    (r["date"],r["type"],r["amount"],r["category"],account_map.get(r["account_id"]),r["description"],recurring_map.get(r["recurring_id"]),target_id))

        def add_profile():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror(tr("Profil"), tr("Bitte einen Profilnamen eingeben."), parent=win); return
            if self.conn.execute("SELECT 1 FROM profiles WHERE name=? COLLATE NOCASE", (name,)).fetchone():
                messagebox.showerror(tr("Profil"), tr("Das Profil „{0}“ existiert bereits. Bitte wähle einen anderen Namen.", name), parent=win); return
            source_name = source_var.get()
            source = self.conn.execute("SELECT id FROM profiles WHERE name=?", (source_name,)).fetchone()
            if not source:
                messagebox.showerror(tr("Profil"), tr("Bitte ein gültiges Vorlagenprofil auswählen."), parent=win); return
            try:
                with self.conn:
                    cur = self.conn.execute("INSERT INTO profiles(name) VALUES(?)", (name,))
                    pid = cur.lastrowid
                    if copy_var.get(): copy_profile_data(int(source["id"]), pid)
                reload_tree(); tree.selection_set(str(pid)); tree.focus(str(pid)); profile_selected()
                self.refresh_profile_selector()
                source_combo.configure(values=[r["name"] for r in self.conn.execute("SELECT name FROM profiles ORDER BY id")])
                name_var.set("")
                messagebox.showinfo(tr("Profil erstellt"), tr("Profil „{0}“ wurde angelegt", name) + (tr(" und mit den Daten von „")+source_name+tr("“ befüllt.") if copy_var.get() else tr(" (ohne kopierte Daten).")), parent=win)
            except sqlite3.IntegrityError:
                messagebox.showerror(tr("Profil"), tr("Der Profilname ist bereits vergeben. Bitte verwende einen anderen Namen."), parent=win)
            except Exception as e:
                messagebox.showerror(tr("Profil"), tr("Das Profil konnte nicht angelegt werden. Die Änderung wurde zurückgerollt.\n\nTechnischer Fehler: {0}: {1}", type(e).__name__, e), parent=win)
        def clear_profile_form():
            tree.selection_remove(tree.selection()); name_var.set("")
        def rename_profile():
            sel = tree.selection()
            if not sel: messagebox.showinfo(tr("Profil"), tr("Bitte zuerst ein Profil auswählen."), parent=win); return
            pid = int(sel[0]); name = name_var.get().strip()
            if pid == 1:
                messagebox.showwarning(tr("Profil"), tr("Das Standardprofil kann nicht umbenannt werden."), parent=win); return
            if not name: messagebox.showerror(tr("Profil"), tr("Bitte einen neuen Namen eingeben."), parent=win); return
            if self.conn.execute("SELECT 1 FROM profiles WHERE name=? COLLATE NOCASE AND id<>?", (name, pid)).fetchone():
                messagebox.showerror(tr("Profil"), tr("Dieser Profilname existiert bereits."), parent=win); return
            try:
                self.conn.execute("UPDATE profiles SET name=? WHERE id=?", (name,pid)); self.conn.commit()
                if pid == self.current_profile_id: self.current_profile_name = name
                reload_tree(); self.refresh_profile_selector()
                source_combo.configure(values=[r["name"] for r in self.conn.execute("SELECT name FROM profiles ORDER BY id")])
            except sqlite3.IntegrityError:
                messagebox.showerror(tr("Profil"), tr("Dieser Profilname existiert bereits."), parent=win)
        def delete_profile():
            sel = tree.selection()
            if not sel: messagebox.showinfo(tr("Profil"), tr("Bitte zuerst ein Profil auswählen."), parent=win); return
            pid = int(sel[0])
            if pid == 1:
                messagebox.showwarning(tr("Profil"), tr("Das Standardprofil kann nicht gelöscht werden."), parent=win); return
            row = self.conn.execute("SELECT name FROM profiles WHERE id=?", (pid,)).fetchone()
            if not messagebox.askyesno(tr("Profil löschen"), tr("Profil „{0}“ und seine zugeordneten Daten löschen?", row['name']), parent=win): return
            with self.conn:
                for table in ("transactions","accounts","budgets","goals","recurring","app_settings","monthly_summary","fixed_cost_items","variable_cost_breakdown"):
                    self.conn.execute(f"DELETE FROM {table} WHERE profile_id=?", (pid,))
                self.conn.execute("DELETE FROM profiles WHERE id=?", (pid,))
            if self.current_profile_id == pid:
                self.current_profile_id = 1; self.current_profile_name = "Standard"
                self._tab_cache.clear()
                self.refresh_profile_inputs()
                self.refresh_all()
            reload_tree(); self.refresh_profile_selector()
            source_combo.configure(values=[r["name"] for r in self.conn.execute("SELECT name FROM profiles ORDER BY id")])
        # Two rows prevent button labels from being clipped on narrow Linux desktop themes.
        buttons = ttk.Frame(frame); buttons.pack(fill="x", pady=(12,0))
        for i in range(3): buttons.columnconfigure(i, weight=1)
        ttk.Button(buttons, text=tr("Profil anlegen"), style="Accent.TButton", command=add_profile).grid(row=0,column=0,sticky="ew",padx=(0,5),pady=3)
        ttk.Button(buttons, text=tr("Eingabe leeren"), command=clear_profile_form).grid(row=0,column=1,sticky="ew",padx=5,pady=3)
        ttk.Button(buttons, text=tr("Auswahl umbenennen"), command=rename_profile).grid(row=0,column=2,sticky="ew",padx=(5,0),pady=3)
        ttk.Button(buttons, text=tr("Auswahl löschen"), style="Danger.TButton", command=delete_profile).grid(row=1,column=0,sticky="ew",padx=(0,5),pady=3)
        ttk.Button(buttons, text=tr("Schließen"), command=win.destroy).grid(row=1,column=2,sticky="ew",padx=(5,0),pady=3)
