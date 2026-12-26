"""Bereich „Übersicht“: Kennzahlen, Monatsdiagramm, Analyse, anstehende Zahlungen."""
import time
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from ..i18n import tr


class DashboardPage:
    def build_dashboard(self):
        tab = self.dashboard_tab
        actions, self.month_coverage_label = self.page_header(tab, tr("Finanzübersicht"))
        self.month_var = tk.StringVar(value=self.display_month(self.month()))
        ttk.Button(actions, text="‹", style="Step.TButton", width=2, takefocus=False,
                   command=lambda: self.step_dashboard_month(-1)).pack(side="left")
        month_entry = ttk.Entry(actions, textvariable=self.month_var, width=9, justify="center",
                                font=(self.font_family, 11, "bold"))
        month_entry.pack(side="left", padx=6)
        month_entry.bind("<Return>", lambda _e: self.refresh_dashboard())
        month_entry.bind("<KP_Enter>", lambda _e: self.refresh_dashboard())
        ttk.Button(actions, text="›", style="Step.TButton", width=2, takefocus=False,
                   command=lambda: self.step_dashboard_month(1)).pack(side="left")
        ttk.Button(actions, text=tr("Aktueller Monat"), takefocus=False,
                   command=self.show_current_month).pack(side="left", padx=(10, 0))

        # Key figures
        kpis = ttk.Frame(tab)
        kpis.pack(fill="x", pady=(0, 16))
        self.kpi = {}
        tiles = (("income", tr("EINNAHMEN")), ("expenses", tr("AUSGABEN")),
                 ("balance", tr("SALDO")), ("rate", tr("SPARQUOTE")))
        for column, (key, title) in enumerate(tiles):
            kpis.columnconfigure(column, weight=1, uniform="kpi")
            shell, body = self.card(kpis, padding=(18, 14, 18, 14))
            shell.grid(row=0, column=column, sticky="nsew",
                       padx=(0, 0 if column == len(tiles) - 1 else 12))
            ttk.Label(body, text=title, style="Eyebrow.TLabel").pack(anchor="w")
            value = ttk.Label(body, text="—", style="KpiValue.TLabel")
            value.pack(anchor="w", pady=(6, 2))
            delta = ttk.Label(body, text=" ", style="Delta.TLabel")
            delta.pack(anchor="w")
            self.kpi[key] = (value, delta)

        # Chart and analysis
        content = ttk.Frame(tab)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=3, uniform="dash")
        content.columnconfigure(1, weight=2, uniform="dash")
        content.rowconfigure(0, weight=1)

        chart_shell, chart = self.card(content, padding=(20, 16, 20, 16))
        chart_shell.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ttk.Label(chart, text=tr("Einnahmen und Ausgaben"), style="CardTitle.TLabel").pack(anchor="w")
        self.month_chart = tk.Canvas(chart, height=250, highlightthickness=0, borderwidth=0,
                                     background=self.colors["surface"])
        self.month_chart.pack(fill="both", expand=True, pady=(12, 0))
        self._chart_redraw_after = None
        self.month_chart.bind("<Configure>", self.schedule_chart_redraw)

        analysis_shell, analysis = self.card(content, padding=(20, 16, 20, 16))
        analysis_shell.grid(row=0, column=1, sticky="nsew")
        ttk.Label(analysis, text=tr("Analyse & Tendenzen"), style="CardTitle.TLabel").pack(anchor="w")
        self.analysis_rows = {}

        def section(title, first=False):
            ttk.Label(analysis, text=title, style="Eyebrow.TLabel").pack(
                anchor="w", pady=(10 if first else 16, 4))

        def row(key, label):
            line = ttk.Frame(analysis, style="Card.TFrame")
            line.pack(fill="x", pady=2)
            ttk.Label(line, text=label, style="CardMuted.TLabel").pack(side="left")
            value = ttk.Label(line, text="—", style="CardValue.TLabel")
            value.pack(side="right")
            self.analysis_rows[key] = value

        section(tr("IM VERGLEICH ZUM VORMONAT"), first=True)
        row("d_inc", tr("Einnahmen"))
        row("d_exp", tr("Ausgaben"))
        section(tr("DURCHSCHNITT DER BIS ZU 3 VORMONATE"))
        row("avg_exp", tr("Ø Ausgaben"))
        row("dev_exp", tr("Ausgaben ggü. Durchschnitt"))
        section(tr("KOSTENSTRUKTUR"))
        row("fixed", tr("Fixkosten"))
        row("variable", tr("Variable Kosten"))
        self.trend_banner = ttk.Label(analysis, text="", style="BannerNeutral.TLabel",
                                      wraplength=360, justify="left")
        self.trend_banner.pack(fill="x", pady=(14, 0))
        analysis.bind("<Configure>", lambda e: self.trend_banner.configure(
            wraplength=max(160, e.width - 30)), add="+")

        # Independent of the selected month: what is due from today on.
        section(tr("QUARTALS- & JAHRESZAHLUNGEN · NÄCHSTE 90 TAGE"))
        self.upcoming_slots = []
        for _ in range(3):
            line = ttk.Frame(analysis, style="Card.TFrame")
            line.pack(fill="x", pady=2)
            label = ttk.Label(line, text="", style="CardMuted.TLabel")
            label.pack(side="left")
            value = ttk.Label(line, text="", style="CardValue.TLabel")
            value.pack(side="right")
            self.upcoming_slots.append((label, value))
        row("reserve", tr("Rücklage dafür / Monat"))
        self.upcoming_hint = ttk.Label(analysis, text="", style="CardSmall.TLabel")
        self.upcoming_hint.pack(anchor="w", pady=(2, 0))

    def step_dashboard_month(self, delta):
        try:
            current = self.parse_month(self.month_var.get())
        except ValueError:
            current = self.month()
        self.month_var.set(self.display_month(self.shift_month(current, delta)))
        self.refresh_dashboard_data()

    def show_current_month(self):
        self.month_var.set(self.display_month(self.month()))
        self.refresh_dashboard_data()

    @staticmethod
    def _rounded_bar(canvas, x0, x1, y, thickness, color):
        """Horizontal bar with round ends, drawn as one thick line (fast and Tk-safe)."""
        radius = thickness / 2
        if x1 - x0 <= thickness:
            canvas.create_oval(x0, y - radius, x0 + thickness, y + radius, fill=color, outline="")
            return
        canvas.create_line(x0 + radius, y, x1 - radius, y, width=thickness,
                           capstyle="round", fill=color)

    def draw_month_chart(self):
        """Einnahmen/Ausgaben als Betragsbalken plus Aufteilung der Einnahmen."""
        if self._chart_redraw_after is not None:
            try:
                self.root.after_cancel(self._chart_redraw_after)
            except tk.TclError:
                pass
            self._chart_redraw_after = None
        c = self.colors
        f = self.font_family
        cv = self.month_chart
        cv.delete("all")
        cv.configure(bg=c["surface"])
        w = max(cv.winfo_width(), 300)
        h = max(cv.winfo_height(), 230)
        try:
            selected = self.parse_month(self.month_var.get() or self.display_month(self.month()))
        except ValueError:
            selected = self.month()
        inc, exp, fixed, variable = self.month_summary(selected)
        inc = max(0.0, inc)
        exp = max(0.0, exp)
        fixed = max(0.0, fixed)
        variable = max(0.0, variable)
        breakdown = self.month_breakdown(selected) if getattr(self, "_dashboard_has_values", True) else {}
        if (inc <= 0 and exp <= 0) or not getattr(self, "_dashboard_has_values", True):
            cv.create_text(w / 2, h / 2 - 10, text=tr("Für diesen Monat liegen noch keine Werte vor."),
                           fill=c["fg"], width=w - 40, justify="center", font=(f, 11, "bold"))
            cv.create_text(w / 2, h / 2 + 14, text=tr("Trage sie im Bereich „Monatswerte“ ein."),
                           fill=c["muted"], width=w - 40, justify="center", font=(f, 10))
            return
        # Spread the content when the card is taller than the minimum layout.
        g = 1.0 if breakdown else max(1.0, min(1.7, h / 250))
        x0, x1 = 2, w - 2
        thickness = 12
        scale = (x1 - x0) / max(inc, exp, 1)
        y = 10
        for label, value, color in ((tr("Einnahmen"), inc, c["green"]), (tr("Ausgaben"), exp, c["red"])):
            cv.create_text(x0, y, anchor="w", text=label, fill=c["muted"], font=(f, 10))
            cv.create_text(x1, y, anchor="e", text=self.money(value), fill=c["fg"], font=(f, 11, "bold"))
            y += 22 * g
            self._rounded_bar(cv, x0, x1, y, thickness, c["track"])
            if value > 0:
                self._rounded_bar(cv, x0, x0 + max(thickness, value * scale), y, thickness, color)
            y += 30 * g

        # Where did the money go? Segments add up to max(income, expenses).
        y += 6 * g
        cv.create_line(x0, y, x1, y, fill=c["line"])
        y += 20 * g
        surplus = inc - exp
        parts = []
        if fixed or variable:
            parts += [(tr("Fixkosten"), fixed, c["accent"]), (tr("Variable Kosten"), variable, c["amber"])]
        else:
            parts.append((tr("Ausgaben"), exp, c["red"]))
        if surplus > 0:
            parts.append((tr("Überschuss"), surplus, c["green"]))
        total = sum(value for _label, value, _color in parts) or 1
        cv.create_text(x0, y, anchor="w", text=tr("Aufteilung der Einnahmen") if surplus >= 0 else tr("Aufteilung der Ausgaben"),
                       fill=c["muted"], font=(f, 10))
        if surplus < 0:
            cv.create_text(x1, y, anchor="e", text=tr("Defizit {0}", self.money(-surplus)),
                           fill=c["red"], font=(f, 10, "bold"))
        y += 22 * g
        cursor = x0
        visible = [(label, value, color) for label, value, color in parts if value > 0]
        for position, (label, value, color) in enumerate(visible):
            width = (x1 - x0) * value / total
            end = x1 if position == len(visible) - 1 else cursor + width
            cv.create_rectangle(cursor, y - thickness / 2, max(cursor + 2, end - 2), y + thickness / 2,
                                fill=color, outline="")
            cursor += width
        y += 22 * g
        for label, value, color in parts:
            if y > h - 8:
                break
            cv.create_oval(x0, y - 4, x0 + 8, y + 4, fill=color, outline="")
            cv.create_text(x0 + 16, y, anchor="w", text=label, fill=c["fg"], font=(f, 10))
            share = value / inc * 100 if inc > 0 else None
            share_text = f"  ·  {self.share_text(share)}" if share is not None else ""
            cv.create_text(x1, y, anchor="e", text=self.money(value) + share_text,
                           fill=c["fg"], font=(f, 10))
            y += 22 * g

        if breakdown and y < h - 40:
            # Optional split of the variable costs, largest first.
            items = sorted(((tr(name), value) for name, value in breakdown.items()), key=lambda item: -item[1])
            rest = variable - sum(breakdown.values())
            if rest > 0.005:
                items.append((tr("nicht zugeordnet"), rest))
            y += 4
            cv.create_line(x0, y, x1, y, fill=c["line"])
            y += 18
            cv.create_text(x0, y, anchor="w", text=tr("Variable Kosten nach Kategorie"),
                           fill=c["muted"], font=(f, 10))
            y += 20
            largest = max(value for _label, value in items) or 1
            label_width = min(170, (x1 - x0) * 0.34)
            value_width = 92
            bar_x0, bar_x1 = x0 + label_width, x1 - value_width
            for label, value in items:
                if y > h - 10:
                    break
                cv.create_text(x0, y, anchor="w", text=label, fill=c["fg"], font=(f, 9))
                self._rounded_bar(cv, bar_x0, bar_x1, y, 8, c["track"])
                if value > 0 and bar_x1 > bar_x0:
                    self._rounded_bar(cv, bar_x0, bar_x0 + max(8, (bar_x1 - bar_x0) * value / largest),
                                      y, 8, c["amber"] if label != tr("nicht zugeordnet") else c["muted"])
                cv.create_text(x1, y, anchor="e", text=self.money(value), fill=c["fg"], font=(f, 9))
                y += 19

    def schedule_chart_redraw(self, event=None):
        # A canvas resize can emit several Configure events in one layout pass.
        # Coalesce them and avoid calling update_idletasks() from a redraw callback,
        # which can recursively produce more Configure events and peg a CPU core.
        if (hasattr(self, "month_chart") and hasattr(self, "tabs")
                and self.tabs.select() == str(self.dashboard_tab)
                and self._chart_redraw_after is None):
            self._chart_redraw_after = self.root.after(50, self._run_scheduled_chart_redraw)

    def _run_scheduled_chart_redraw(self):
        self._chart_redraw_after = None
        started = time.perf_counter()
        self.draw_month_chart()
        self.log_performance("chart-redraw", time.perf_counter() - started)

    def refresh_dashboard(self):
        try:
            mo = self.parse_month(self.month_var.get())
            self.month_var.set(self.display_month(mo))
        except ValueError as e:
            messagebox.showerror(tr("Monat prüfen"), str(e), parent=self.root)
            return
        self.refresh_dashboard_data()

    def refresh_dashboard_data(self):
        try:
            mo = self.parse_month(self.month_var.get() or self.display_month(self.month()))
            self.month_var.set(self.display_month(mo))
        except ValueError:
            mo = self.month()
            self.month_var.set(self.display_month(mo))
        self.month_coverage_label.configure(text=self.monthly_tracking_status())
        inc, exp, fixed, variable = self.month_summary(mo)
        balance = inc - exp
        savings_rate = (balance / inc * 100) if inc > 0 else None
        prev_mo = self.shift_month(mo, -1)
        # Placeholder months (only the automatic fixed costs) are not real comparison values.
        has_previous = self.month_has_values(prev_mo)
        p_inc, p_exp = self.month_summary(prev_mo)[:2] if has_previous else (0.0, 0.0)
        history_months = [self.shift_month(mo, -delta) for delta in (1, 2, 3)]
        hist_exp = [self.month_summary(m)[1] for m in history_months if self.month_has_values(m)]
        avg_exp = sum(hist_exp)/len(hist_exp) if hist_exp else 0
        has_values = self.month_has_values(mo)
        self._dashboard_has_values = has_values
        self.draw_month_chart()

        def change(curr, prev):
            """Return (text, direction) for a month-over-month change."""
            if prev == 0:
                return (tr("kein Vergleichswert"), 0) if curr == 0 else (tr("neu"), 1)
            pct = (curr - prev) / prev * 100
            return self.percent_text(pct, signed=True), (1 if pct > 0.05 else -1 if pct < -0.05 else 0)

        def set_value(label, text, tone=0, kind="Card"):
            styles = {"Card": ("CardValue", "CardValuePos", "CardValueNeg"),
                      "Kpi": ("KpiValue", "KpiPos", "KpiNeg"),
                      "Delta": ("Delta", "DeltaPos", "DeltaNeg")}[kind]
            label.configure(text=text, style=f"{styles[0 if tone == 0 else 1 if tone > 0 else 2]}.TLabel")

        # KPI tiles
        inc_change, inc_dir = change(inc, p_inc)
        exp_change, exp_dir = change(exp, p_exp)
        value, delta = self.kpi["income"]
        set_value(value, self.money(inc) if has_values else "—", kind="Kpi")
        set_value(delta, tr("{0} zum Vormonat", inc_change) if has_values and has_previous else tr("kein Vormonat erfasst"),
                  inc_dir if has_values and has_previous else 0, kind="Delta")
        value, delta = self.kpi["expenses"]
        set_value(value, self.money(exp) if has_values else "—", kind="Kpi")
        set_value(delta, tr("{0} zum Vormonat", exp_change) if has_values and has_previous else tr("kein Vormonat erfasst"),
                  -exp_dir if has_values and has_previous else 0, kind="Delta")
        value, delta = self.kpi["balance"]
        tone = 0 if not has_values or abs(balance) < 0.005 else (1 if balance > 0 else -1)
        set_value(value, self.signed_money(balance) if has_values else "—", tone, kind="Kpi")
        set_value(delta, tr("Überschuss") if balance > 0 else tr("Defizit") if balance < 0 else tr("ausgeglichen"),
                  kind="Delta")
        if not has_values:
            delta.configure(text=tr("noch keine Werte"))
        value, delta = self.kpi["rate"]
        if savings_rate is None:
            set_value(value, "—", kind="Kpi")
            set_value(delta, tr("keine Einnahmen erfasst"), kind="Delta")
        else:
            set_value(value, self.percent_text(savings_rate), 1 if savings_rate > 0 else -1 if savings_rate < 0 else 0, kind="Kpi")
            set_value(delta, tr("der Einnahmen übrig"), kind="Delta")

        # Analysis card
        rows = self.analysis_rows
        set_value(rows["d_inc"], inc_change if has_previous else "—", inc_dir if has_previous else 0)
        set_value(rows["d_exp"], exp_change if has_previous else "—", -exp_dir if has_previous else 0)
        set_value(rows["avg_exp"], self.money(avg_exp) if hist_exp else "—")
        deviation = exp - avg_exp
        set_value(rows["dev_exp"], self.signed_money(deviation) if hist_exp else "—",
                  (-1 if deviation > 0.005 else 1 if deviation < -0.005 else 0) if hist_exp else 0)
        fixed_share = f"  ·  {self.percent_text(fixed / exp * 100)}" if exp else ""
        variable_share = f"  ·  {self.percent_text(variable / exp * 100)}" if exp else ""
        set_value(rows["fixed"], self.money(fixed) + fixed_share)
        set_value(rows["variable"], self.money(variable) + variable_share)

        if not has_values:
            banner = (tr("Für diesen Monat sind noch keine Monatswerte hinterlegt. Öffne „Monatswerte“, trage die Summen ein und speichere sie."), "Neutral")
        elif balance > 0:
            banner = (tr("Positiver Monatsüberschuss von {0}.", self.money(balance)), "Pos")
        elif balance == 0:
            banner = (tr("Einnahmen und Ausgaben sind ausgeglichen."), "Neutral")
        else:
            banner = (tr("Achtung: Die Ausgaben übersteigen die Einnahmen um {0}.", self.money(-balance)), "Neg")
        self.trend_banner.configure(text=banner[0], style=f"Banner{banner[1]}.TLabel")

        upcoming, reserve, missing = self.upcoming_payments()
        for index, (label, value) in enumerate(self.upcoming_slots):
            if index < len(upcoming):
                when, name, amount = upcoming[index]
                label.configure(text=f"{self.short_date(when)}  {name}")
                value.configure(text=self.money(amount))
            else:
                label.configure(text=tr("Keine weiteren Zahlungen") if index == len(upcoming) else "")
                value.configure(text="")
        if len(upcoming) > len(self.upcoming_slots):
            self.upcoming_slots[-1][0].configure(
                text=tr("… und {0} weitere", len(upcoming) - len(self.upcoming_slots) + 1))
            self.upcoming_slots[-1][1].configure(
                text=self.money(sum(a for _w, _n, a in upcoming[len(self.upcoming_slots) - 1:])))
        set_value(rows["reserve"], self.money(reserve) if reserve else "—")
        self.upcoming_hint.configure(
            text=(tr("{0} ohne Fälligkeitsmonat – in „Fixkosten“ ergänzen", missing) if missing else ""))
