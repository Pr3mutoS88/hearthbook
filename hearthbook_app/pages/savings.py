"""Bereich „Sparplan & Zinsen“."""
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import date
from ..i18n import tr


class SavingsPage:
    def build_savings_plan(self):
        tab = self.savings_tab
        actions, self.savings_subtitle = self.page_header(tab, tr("Sparplan & Zinsen"))
        shell, form = self.card(tab, padding=(20, 16, 20, 16))
        shell.pack(fill="x", pady=(0, 16))
        self.savings_vars = {
            "deposit": tk.StringVar(value=self.setting("savings_monthly_deposit", "300")),
            "investment": tk.StringVar(value=self.setting("savings_investment", "150")),
            "rate": tk.StringVar(value=self.setting("savings_annual_rate", "2.25")),
            "balance": tk.StringVar(value=self.setting("savings_start_balance", "0")),
            "months": tk.StringVar(value=self.setting("savings_months", "12")),
            # Free text: bank, broker or account name. Empty keeps all texts neutral.
            "provider": tk.StringVar(value=self.setting("savings_provider", "")),
        }
        self.savings_vars["provider"].trace_add("write", lambda *_a: self.update_savings_subtitle())
        fields = [(tr("Monatliche Einzahlung (€)"), "deposit"), (tr("davon Investition (€)"), "investment"),
                  (tr("Jährlicher Zinssatz (%)"), "rate"), (tr("Startguthaben frei (€)"), "balance"),
                  (tr("Prognose (Monate)"), "months")]
        grid = ttk.Frame(form, style="Card.TFrame")
        grid.pack(fill="x")
        for column, (label, key) in enumerate(fields):
            grid.columnconfigure(column, weight=1, uniform="savings")
            pad = (0 if column == 0 else 12, 0)
            ttk.Label(grid, text=label, style="CardMuted.TLabel").grid(row=0, column=column, sticky="w", padx=pad)
            entry = ttk.Entry(grid, textvariable=self.savings_vars[key], justify="right")
            entry.grid(row=1, column=column, sticky="ew", padx=pad, pady=(5, 0))
            entry.bind("<Return>", lambda _e: self.refresh_savings_plan())
        ttk.Label(grid, text=tr("Anbieter / Konto (optional, z. B. Bank oder Broker)"),
                  style="CardMuted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 0))
        provider_entry = ttk.Entry(grid, textvariable=self.savings_vars["provider"])
        provider_entry.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        provider_entry.bind("<Return>", lambda _e: self.refresh_savings_plan())
        self.update_savings_subtitle()
        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text=tr("Prognose berechnen"), style="Accent.TButton",
                   command=self.refresh_savings_plan).pack(side="left")
        ttk.Label(buttons, text=tr("Werte werden beim Berechnen für dieses Profil gespeichert."),
                  style="CardSmall.TLabel").pack(side="left", padx=14)

        kpis = ttk.Frame(tab)
        kpis.pack(fill="x", pady=(0, 16))
        self.savings_kpi = {}
        tiles = (("balance", tr("ENDBESTAND FREI")), ("interest", tr("ZINSEN GESAMT")),
                 ("free", tr("EINGEZAHLT FREI")), ("invested", tr("INVESTIERT")))
        for column, (key, title) in enumerate(tiles):
            kpis.columnconfigure(column, weight=1, uniform="skpi")
            tile_shell, body = self.card(kpis, padding=(18, 12, 18, 12))
            tile_shell.grid(row=0, column=column, sticky="nsew",
                            padx=(0, 0 if column == len(tiles) - 1 else 12))
            ttk.Label(body, text=title, style="Eyebrow.TLabel").pack(anchor="w")
            value = ttk.Label(body, text="—", style="KpiValue.TLabel")
            value.pack(anchor="w", pady=(4, 0))
            self.savings_kpi[key] = value

        table_shell, self.savings_tree = self.table(tab, [
            ("month", tr("Monat"), 100, "w"), ("deposit", tr("Einzahlung"), 120, "e"),
            ("investment", tr("Investition"), 120, "e"), ("free_added", tr("Zugang frei"), 125, "e"),
            ("interest", tr("Zinsen im Monat"), 130, "e"), ("balance", tr("Endbestand frei"), 145, "e")])
        table_shell.pack(fill="both", expand=True)
        ttk.Label(tab, text=tr("Annahme: Die Einzahlung wird zu Monatsbeginn berücksichtigt, danach wird der freie Bestand mit dem Monatszins verzinst. Gebühren, Steuern, Zinsänderungen und Produktbedingungen sind nicht berücksichtigt."),
                  style="Footer.TLabel", wraplength=900, justify="left").pack(anchor="w", pady=(10, 0))
        # Building a hidden tab should render defaults without writing them again.
        self.refresh_savings_plan(persist=False)

    def update_savings_subtitle(self):
        provider = self.savings_vars["provider"].get().strip() if hasattr(self, "savings_vars") else ""
        prefix = f"{provider} · " if provider else ""
        self.savings_subtitle.configure(
            text=tr("{0}Prognose für das frei verfügbare Guthaben. Der Jahreszins gilt als Nominalzins und wird für die Monatsrechnung durch 12 geteilt – eine Modellrechnung, keine Zinszusage.", prefix))

    def refresh_savings_plan(self, persist=True, show_error=True):
        try:
            deposit = self.parse_number(self.savings_vars["deposit"].get())
            investment = self.parse_number(self.savings_vars["investment"].get())
            rate = self.parse_number(self.savings_vars["rate"].get())
            balance = self.parse_number(self.savings_vars["balance"].get())
            try:
                months = int(str(self.savings_vars["months"].get()).strip())
            except ValueError:
                raise ValueError(tr("Bitte die Prognosedauer als ganze Zahl von 1 bis 120 Monaten eingeben.")) from None
            if deposit < 0 or investment < 0 or rate < 0 or balance < 0 or investment > deposit or not 1 <= months <= 120:
                raise ValueError(tr("Bitte nichtnegative Werte, Investition höchstens Einzahlung und 1–120 Monate eingeben."))
            if persist:
                for key, value in [("savings_monthly_deposit",deposit),("savings_investment",investment),("savings_annual_rate",rate),("savings_start_balance",balance),("savings_months",months),
                                   ("savings_provider",self.savings_vars["provider"].get().strip()[:60])]: self.set_setting(key, value)
                self.conn.commit()
            for key, value in [("deposit", deposit), ("investment", investment), ("rate", rate), ("balance", balance)]:
                self.savings_vars[key].set(self.amount_text(value))
            self.savings_vars["months"].set(str(months))
            self.clear_tree(self.savings_tree)
            self.style_tree_tags(self.savings_tree)
            monthly_rate = rate / 100 / 12
            total_interest = 0.0
            today = date.today()
            for i in range(months):
                y = today.year + (today.month - 1 + i) // 12
                m = (today.month - 1 + i) % 12 + 1
                balance += deposit - investment
                interest = balance * monthly_rate
                balance += interest
                total_interest += interest
                self.savings_tree.insert("", "end", tags=("odd" if i % 2 else "even",), values=(
                    self.display_month(f"{y:04d}-{m:02d}"), self.money(deposit), self.money(investment),
                    self.money(deposit-investment), self.money(interest), self.money(balance)))
            self.savings_kpi["balance"].configure(text=self.money(balance))
            self.savings_kpi["interest"].configure(text=self.money(total_interest))
            self.savings_kpi["free"].configure(text=self.money((deposit - investment) * months))
            self.savings_kpi["invested"].configure(text=self.money(investment * months))
        except Exception as e:
            if show_error:
                messagebox.showerror(tr("Sparplan prüfen"), str(e) or tr("Bitte Eingaben prüfen."), parent=self.root)
