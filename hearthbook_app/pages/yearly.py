"""Bereich „Jahresverlauf“."""
import re
import tkinter as tk
from tkinter import ttk
from datetime import date
from ..i18n import tr, month_names, month_short


class YearlyPage:
    def build_yearly(self):
        tab = self.yearly_tab
        self.year_value = date.today().year
        actions, _ = self.page_header(
            tab, tr("Jahresverlauf"),
            tr("Einnahmen, Ausgaben und Sparquote je Monat. Summen und Durchschnitt berücksichtigen nur Monate mit erfassten Werten."))
        ttk.Button(actions, text="‹", style="Step.TButton", width=2, takefocus=False,
                   command=lambda: self.step_year(-1)).pack(side="left")
        self.year_label = ttk.Label(actions, text=str(self.year_value), style="Pill.TLabel",
                                    width=6, anchor="center")
        self.year_label.pack(side="left", padx=6)
        ttk.Button(actions, text="›", style="Step.TButton", width=2, takefocus=False,
                   command=lambda: self.step_year(1)).pack(side="left")
        ttk.Button(actions, text=tr("Aktuelles Jahr"), takefocus=False,
                   command=lambda: self.step_year(date.today().year - self.year_value)).pack(side="left", padx=(10, 0))

        kpis = ttk.Frame(tab)
        kpis.pack(fill="x", pady=(0, 16))
        self.year_kpi = {}
        tiles = (("income", tr("EINNAHMEN IM JAHR")), ("expenses", tr("AUSGABEN IM JAHR")),
                 ("balance", tr("SALDO IM JAHR")), ("rate", tr("SPARQUOTE IM JAHR")))
        for column, (key, title) in enumerate(tiles):
            kpis.columnconfigure(column, weight=1, uniform="ykpi")
            shell, body = self.card(kpis, padding=(18, 12, 18, 12))
            shell.grid(row=0, column=column, sticky="nsew", padx=(0, 0 if column == len(tiles) - 1 else 12))
            ttk.Label(body, text=title, style="Eyebrow.TLabel").pack(anchor="w")
            value = ttk.Label(body, text="—", style="KpiValue.TLabel")
            value.pack(anchor="w", pady=(4, 2))
            delta = ttk.Label(body, text=" ", style="Delta.TLabel")
            delta.pack(anchor="w")
            self.year_kpi[key] = (value, delta)

        chart_shell, chart = self.card(tab, padding=(20, 14, 20, 12))
        chart_shell.pack(fill="x", pady=(0, 16))
        self.year_chart = tk.Canvas(chart, height=190, highlightthickness=0, borderwidth=0,
                                    background=self.colors["surface"])
        self.year_chart.pack(fill="x")
        self._year_redraw_after = None
        self._year_data = []
        self.year_chart.bind("<Configure>", self.schedule_year_redraw)

        table_shell, self.year_tree = self.table(tab, [
            ("month", tr("Monat"), 90, "w"), ("income", tr("Einnahmen"), 120, "e"),
            ("expenses", tr("Ausgaben"), 120, "e"), ("balance", tr("Saldo"), 120, "e"),
            ("rate", tr("Sparquote"), 90, "e"), ("fixed", tr("Fixkosten"), 120, "e"),
            ("variable", tr("Variable Kosten"), 130, "e")], height=6)
        table_shell.pack(fill="both", expand=True)
        self.year_tree.bind("<Double-1>", lambda e: self.open_year_month())

    def step_year(self, delta):
        self.year_value += delta
        self.year_label.configure(text=str(self.year_value))
        self.refresh_yearly()

    def open_year_month(self):
        sel = self.year_tree.selection()
        if not sel or not re.fullmatch(r"\d{4}-\d{2}", sel[0]):
            return
        self.month_var.set(self.display_month(sel[0]))
        self.show_page("dashboard_tab")
        self.refresh_dashboard_data()

    def year_rows(self, year):
        """Per month: (iso_month, has_values, income, expenses, fixed, variable)."""
        rows = []
        recorded = self.recorded_months()
        self.preload_month_summaries([f"{year:04d}-{m:02d}" for m in range(1, 13)
                                      if f"{year:04d}-{m:02d}" in recorded])
        for month in range(1, 13):
            mo = f"{year:04d}-{month:02d}"
            has_values = mo in recorded
            inc, exp, fixed, variable = self.month_summary(mo) if has_values else (0.0, 0.0, 0.0, 0.0)
            rows.append((mo, has_values, inc, exp, fixed, variable))
        return rows

    def refresh_yearly(self):
        if not hasattr(self, "year_tree"):
            return
        data = self.year_rows(self.year_value)
        self._year_data = data
        tree = self.year_tree
        self.clear_tree(tree)
        self.style_tree_tags(tree)
        tree.tag_configure("group", background=self.colors["nav_hover"], font=(self.font_family, 10, "bold"))
        recorded = [row for row in data if row[1]]
        for index, (mo, has_values, inc, exp, fixed, variable) in enumerate(data):
            tags = ["odd" if index % 2 else "even"]
            if not has_values:
                tags.append("muted")
                values = (month_names()[index], "—", "—", "—", "—", "—", "—")
            else:
                balance = inc - exp
                if balance < 0:
                    tags.append("neg")
                rate = self.percent_text(balance / inc * 100) if inc > 0 else "—"
                values = (month_names()[index], self.money(inc), self.money(exp), self.signed_money(balance),
                          rate, self.money(fixed), self.money(variable))
            tree.insert("", "end", iid=mo, tags=tags, values=values)
        total_inc = sum(r[2] for r in recorded)
        total_exp = sum(r[3] for r in recorded)
        total_balance = total_inc - total_exp
        if recorded:
            n = len(recorded)
            tree.insert("", "end", iid="avg", tags=("group",), values=(
                tr("Ø {0} Mon.", n), self.money(total_inc / n), self.money(total_exp / n),
                self.signed_money(total_balance / n),
                self.percent_text(total_balance / total_inc * 100) if total_inc > 0 else "—",
                self.money(sum(r[4] for r in recorded) / n), self.money(sum(r[5] for r in recorded) / n)))

        def tile(key, text, tone=0, sub=" "):
            value, delta = self.year_kpi[key]
            value.configure(text=text, style=("KpiValue", "KpiPos", "KpiNeg")[0 if tone == 0 else 1 if tone > 0 else 2] + ".TLabel")
            delta.configure(text=sub)
        count_text = tr("{0} von 12 Monaten erfasst", len(recorded))
        if recorded:
            tile("income", self.money(total_inc), sub=count_text)
            tile("expenses", self.money(total_exp), sub=tr("Ø {0} / Monat", self.money(total_exp / len(recorded))))
            tile("balance", self.signed_money(total_balance),
                 1 if total_balance > 0.005 else -1 if total_balance < -0.005 else 0,
                 sub=tr("Ø {0} / Monat", self.signed_money(total_balance / len(recorded))))
            if total_inc > 0:
                rate = total_balance / total_inc * 100
                tile("rate", self.percent_text(rate), 1 if rate > 0 else -1 if rate < 0 else 0,
                     sub=tr("der Einnahmen übrig"))
            else:
                tile("rate", "—", sub=tr("keine Einnahmen erfasst"))
        else:
            for key in self.year_kpi:
                tile(key, "—", sub=tr("noch keine Monate erfasst") if key == "income" else " ")
        self.draw_year_chart()

    def schedule_year_redraw(self, _event=None):
        if (hasattr(self, "tabs") and self.tabs.select() == str(self.yearly_tab)
                and self._year_redraw_after is None):
            self._year_redraw_after = self.root.after(50, self.draw_year_chart)

    def draw_year_chart(self):
        """Grouped monthly bars (income/expenses) with a balance marker per month."""
        if self._year_redraw_after is not None:
            try:
                self.root.after_cancel(self._year_redraw_after)
            except tk.TclError:
                pass
            self._year_redraw_after = None
        c, f = self.colors, self.font_family
        cv = self.year_chart
        cv.delete("all")
        cv.configure(bg=c["surface"])
        w = max(cv.winfo_width(), 400)
        h = max(cv.winfo_height(), 170)
        data = self._year_data
        # Legend
        x = 0
        for label, color in ((tr("Einnahmen"), c["green"]), (tr("Ausgaben"), c["red"]),
                             (tr("Überschuss"), c["accent"]), (tr("Defizit"), c["fg"])):
            if label in (tr("Überschuss"), tr("Defizit")):
                cv.create_line(x, 10, x + 14, 10, fill=color, width=3)
            else:
                cv.create_rectangle(x, 5, x + 10, 15, fill=color, outline="")
            cv.create_text(x + 18, 10, anchor="w", text=label, fill=c["muted"], font=(f, 9))
            x += 100
        top, bottom = 28, h - 22
        peak = max([max(r[2], r[3]) for r in data if r[1]] + [1])
        span = bottom - top
        cv.create_line(0, bottom, w, bottom, fill=c["line"])
        slot = w / 12
        bar = max(4, min(18, slot * 0.28))
        for index, (mo, has_values, inc, exp, _fixed, _variable) in enumerate(data):
            cx = slot * index + slot / 2
            cv.create_text(cx, bottom + 11, text=month_short()[index],
                           fill=c["fg"] if has_values else c["muted"], font=(f, 9))
            if not has_values:
                cv.create_line(cx - bar, bottom - 1, cx + bar, bottom - 1, fill=c["track"], width=2)
                continue
            for offset, value, color in ((-bar - 1, inc, c["green"]), (1, exp, c["red"])):
                height = span * value / peak
                cv.create_rectangle(cx + offset, bottom - height, cx + offset + bar, bottom,
                                    fill=color, outline="")
            balance = inc - exp
            if balance:
                y = bottom - span * min(abs(balance), peak) / peak
                # Height = size of the balance; colour shows surplus (accent) or deficit (red).
                cv.create_line(cx - bar - 4, y, cx + bar + 4, y, width=3, capstyle="round",
                               fill=c["accent"] if balance > 0 else c["fg"])
