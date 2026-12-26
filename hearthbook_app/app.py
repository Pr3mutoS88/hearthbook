"""Hauptfenster: Navigation, Seitenwechsel, Aktualisierung und Programmstart."""
import sqlite3
import shutil
import sys
import time
import traceback
import webbrowser
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import datetime
from .config import APP_NAME, APP_VERSION, DATA_DIR, DB_PATH, ERROR_LOG, PAGES, ICON_PATH, MANUAL_PATHS
from .theme import ThemeMixin
from .formatting import FormatMixin
from .database import DatabaseMixin
from .backup import BackupMixin
from .profiles import ProfilesMixin
from .pages.dashboard import DashboardPage
from .pages.monthly import MonthlyPage
from .pages.yearly import YearlyPage
from .pages.fixed_costs import FixedCostsPage
from .pages.savings import SavingsPage
from .pages.goals import GoalsPage
from .i18n import tr, set_language, language, system_language, LANGUAGES


class HouseholdBook(ThemeMixin, FormatMixin, DatabaseMixin, BackupMixin, ProfilesMixin, DashboardPage, MonthlyPage, YearlyPage, FixedCostsPage, SavingsPage, GoalsPage):
    def __init__(self, root):
        self.root = root
        self.font_family = self.pick_font()
        self.root.title(APP_NAME)
        icon_path = ICON_PATH
        try:
            self._window_icon = tk.PhotoImage(master=self.root, file=str(icon_path))
            self.root.iconphoto(True, self._window_icon)
        except tk.TclError:
            self._window_icon = None
        # Fit common laptop screens (1366×768) as well as larger monitors.
        width = min(1320, max(1040, self.root.winfo_screenwidth() - 80))
        height = min(880, max(640, self.root.winfo_screenheight() - 90))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(1040, 640)
        # Keep a recoverable snapshot before any schema migration or data-changing startup work.
        if DB_PATH.exists() and DB_PATH.stat().st_size:
            backup_path = DB_PATH.with_suffix('.sqlite3.pre-v18.bak')
            if not backup_path.exists():
                shutil.copy2(DB_PATH, backup_path)
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self.create_rolling_backup()
        self._tab_cache = {}
        self._summary_cache = {}
        self._month_tracking_cache = {}
        prefs = self.load_ui_prefs()
        self.dark = prefs.get("theme") == "dark"
        set_language(prefs.get("language") or system_language())
        self.setup_db()
        self.style = ttk.Style()
        try: self.style.theme_use("clam")
        except tk.TclError: pass
        self.apply_theme()
        self.build_ui()
        self.refresh_profile_selector()
        self.refresh_all()
        self.review_legacy_excel_seed()

    def build_ui(self):
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)

        # ── Sidebar ────────────────────────────────────────────────
        sidebar = ttk.Frame(shell, style="Sidebar.TFrame", padding=(14, 20, 14, 16),
                            width=round(232 * self.ui_scale()))
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ttk.Frame(shell, style="Divider.TFrame", width=1).pack(side="left", fill="y")

        brand = ttk.Frame(sidebar, style="Sidebar.TFrame")
        brand.pack(fill="x", pady=(0, 26), padx=(4, 0))
        self._brand_icon = None
        if self._window_icon is not None:
            try:
                factor = max(1, self._window_icon.width() // 34)
                self._brand_icon = self._window_icon.subsample(factor, factor)
                ttk.Label(brand, image=self._brand_icon, style="Side.TLabel").pack(side="left", padx=(0, 10))
            except tk.TclError:
                self._brand_icon = None
        brand_text = ttk.Frame(brand, style="Sidebar.TFrame")
        brand_text.pack(side="left")
        ttk.Label(brand_text, text=APP_NAME, style="Brand.TLabel").pack(anchor="w")
        ttk.Label(brand_text, text=tr("Lokal · Offline"), style="SideMuted.TLabel").pack(anchor="w")

        ttk.Label(sidebar, text=tr("BEREICHE"), style="SideEyebrow.TLabel").pack(anchor="w", padx=(6, 0), pady=(0, 6))
        self.nav_items = {}
        for index, (attribute, label) in enumerate(PAGES, start=1):
            row = ttk.Frame(sidebar, style="Sidebar.TFrame")
            row.pack(fill="x", pady=1)
            mark = ttk.Frame(row, style="NavMark.TFrame", width=3)
            mark.pack(side="left", fill="y")
            button = ttk.Button(row, text=tr(label), style="Nav.TButton", takefocus=False,
                                command=lambda a=attribute: self.show_page(a))
            button.pack(side="left", fill="x", expand=True, padx=(5, 0))
            self.nav_items[attribute] = (mark, button)
            self.root.bind_all(f"<Control-Key-{index}>", lambda _e, a=attribute: self.show_page(a))

        bottom = ttk.Frame(sidebar, style="Sidebar.TFrame")
        bottom.pack(side="bottom", fill="x")
        ttk.Label(bottom, text=tr("PROFIL"), style="SideEyebrow.TLabel").pack(anchor="w", padx=(2, 0), pady=(0, 6))
        self.profile_var = tk.StringVar(value=getattr(self, "current_profile_name", "Standard"))
        self.profile_combo = ttk.Combobox(bottom, textvariable=self.profile_var, state="readonly")
        self.profile_combo.pack(fill="x")
        self.profile_combo.bind("<<ComboboxSelected>>", self.switch_profile)
        ttk.Button(bottom, text=tr("Profile verwalten"), style="Side.TButton",
                   command=self.manage_profiles).pack(fill="x", pady=(8, 0))
        ttk.Frame(bottom, style="Divider.TFrame", height=1).pack(fill="x", pady=16)
        ttk.Button(bottom, text=tr("Datensicherung …"), style="Side.TButton",
                   command=self.backup_dialog).pack(fill="x")
        self.theme_btn = ttk.Button(bottom, style="Side.TButton", command=self.toggle_theme,
                                    text=tr("Helles Design") if self.dark else tr("Dunkles Design"))
        self.theme_btn.pack(fill="x", pady=(8, 0))
        # Language switch: two segments, the active language is highlighted.
        languages = ttk.Frame(bottom, style="Sidebar.TFrame")
        languages.pack(fill="x", pady=(8, 0))
        for column, (code, name) in enumerate(LANGUAGES.items()):
            languages.columnconfigure(column, weight=1, uniform="lang")
            ttk.Button(languages, text=name, takefocus=False,
                       style="SegActive.TButton" if code == language() else "Seg.TButton",
                       command=lambda c=code: self.switch_language(c)).grid(
                row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
        manual = ttk.Label(bottom, text=tr("Handbuch öffnen"), style="SideLink.TLabel", cursor="hand2")
        manual.pack(anchor="w", padx=(2, 0), pady=(14, 0))
        manual.bind("<Button-1>", lambda _e: self.open_manual())
        ttk.Label(bottom, text=tr("Version {0}", APP_VERSION), style="SideMuted.TLabel").pack(anchor="w", padx=(2, 0), pady=(6, 0))
        ttk.Label(bottom, text=tr("© Maximilian Baumbach"), style="SideMuted.TLabel").pack(anchor="w", padx=(2, 0))

        # ── Content ────────────────────────────────────────────────
        main = ttk.Frame(shell)
        main.pack(side="left", fill="both", expand=True)
        # Reserve the footer first so it stays visible even when the window is short.
        footer = ttk.Frame(main, padding=(32, 0, 32, 10))
        footer.pack(side="bottom", fill="x")
        ttk.Label(footer, text=tr("Alle Daten bleiben lokal auf diesem Gerät  ·  {0}", DB_PATH),
                  style="Footer.TLabel").pack(side="left")
        ttk.Label(footer, text=tr("Strg+1 … {0} wechselt die Bereiche", len(PAGES)), style="Footer.TLabel").pack(side="right")

        self.tabs = ttk.Notebook(main, style="Pages.TNotebook", takefocus=False)
        self.tabs.pack(side="top", fill="both", expand=True)
        for attribute, label in PAGES:
            page = ttk.Frame(self.tabs, padding=(32, 26, 32, 12))
            setattr(self, attribute, page)
            self.tabs.add(page, text=tr(label))
        self.tabs.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        self.build_dashboard()
        self.build_monthly_values()
        self.build_yearly()
        self.build_fixed_costs()
        self.build_savings_plan()
        self.build_goals()
        self.load_monthly_values()
        self.update_nav()

    def open_manual(self):
        manual = next((path for path in MANUAL_PATHS[language()] if path.exists()), None)
        if manual is None:
            messagebox.showinfo(tr("Handbuch"), tr("Das Handbuch wurde im Programmordner nicht gefunden."), parent=self.root)
            return
        try:
            opened = webbrowser.open(manual.as_uri())
        except webbrowser.Error:
            opened = False
        if not opened:
            messagebox.showinfo(tr("Handbuch"), tr("Das Handbuch liegt hier:\n{0}", manual), parent=self.root)

    def show_page(self, attribute):
        page = getattr(self, attribute, None)
        if page is None:
            return
        self.tabs.select(page)

    def update_nav(self):
        selected = self.tabs.select() if hasattr(self, "tabs") else ""
        for attribute, (mark, button) in getattr(self, "nav_items", {}).items():
            active = selected == str(getattr(self, attribute, ""))
            button.configure(style="NavActive.TButton" if active else "Nav.TButton")
            mark.configure(style="NavMarkActive.TFrame" if active else "NavMark.TFrame")

    def switch_language(self, code):
        """Switch the interface language and rebuild the window in place.

        Saved data is unaffected; unsaved typing in the forms is discarded, just as
        when switching profiles. Page, overview month and year view stay selected.
        """
        if code == language():
            return
        selected = next((attribute for attribute, _label in PAGES
                         if self.tabs.select() == str(getattr(self, attribute, ""))), "dashboard_tab")
        try:
            month = self.parse_month(self.month_var.get())
        except ValueError:
            month = self.month()
        year = self.year_value
        set_language(code)
        self.save_ui_prefs(language=code)
        self.cancel_pending_callbacks()
        for child in self.root.winfo_children():
            child.destroy()
        self._tab_cache.clear()
        self._month_tracking_cache = {}
        self.build_ui()
        self.refresh_profile_selector()
        self.month_var.set(self.display_month(month))
        self.year_value = year
        self.year_label.configure(text=str(year))
        self.show_page(selected)
        self.refresh_all()

    def cancel_pending_callbacks(self):
        for name in ("_search_after", "_chart_redraw_after", "_year_redraw_after"):
            callback_id = getattr(self, name, None)
            if callback_id is not None:
                try:
                    self.root.after_cancel(callback_id)
                except tk.TclError:
                    pass
                setattr(self, name, None)

    def toggle_theme(self):
        self.dark = not self.dark
        self.save_ui_prefs(theme="dark" if self.dark else "light")
        self.apply_theme()
        self.theme_btn.configure(text=tr("Helles Design") if self.dark else tr("Dunkles Design"))
        # Canvas and table tags are drawn from the palette; refresh the visible page.
        self.refresh_all()

    def on_tab_changed(self, _event=None):
        """Refresh only the page being shown; hidden tables need no redraw yet."""
        if (hasattr(self, "dashboard_tab") and self.tabs.select() != str(self.dashboard_tab)
                and self._chart_redraw_after is not None):
            try:
                self.root.after_cancel(self._chart_redraw_after)
            except tk.TclError:
                pass
            self._chart_redraw_after = None
        selected = self.tabs.select()
        try:
            tab_name = self.tabs.tab(selected, "text") if selected else "none"
        except tk.TclError:
            tab_name = "unknown"
        self.update_nav()
        started = time.perf_counter()
        refreshed = self.refresh_selected_tab()
        # Only slow page switches are logged (no file write on every click).
        self.log_performance(f"tab-change:{tab_name}:{'refresh' if refreshed else 'cached'}",
                             time.perf_counter() - started)

    def refresh_selected_tab(self, force=False):
        if not hasattr(self, "tabs"):
            return False
        selected = self.tabs.select()
        pages = (
            ("dashboard_tab", self.refresh_dashboard_data),
            ("monthly_tab", self.refresh_monthly_values),
            ("fixed_tab", self.refresh_fixed_costs),
            ("savings_tab", lambda: self.refresh_savings_plan(persist=False, show_error=False)),
            ("yearly_tab", self.refresh_yearly),
            ("goals_tab", self.refresh_goals),
        )
        for attribute, refresh in pages:
            page = getattr(self, attribute, None)
            if page is not None and selected == str(page):
                state = [self.current_profile_id, self.database_revision(), self.dark]
                if attribute == "dashboard_tab":
                    state.append(self.month_var.get())
                elif attribute == "savings_tab":
                    state.extend(var.get() for var in self.savings_vars.values())
                elif attribute == "yearly_tab":
                    state.append(self.year_value)
                state = tuple(state)
                if not force and self._tab_cache.get(attribute) == state:
                    return False
                started = time.perf_counter()
                try:
                    refresh()
                finally:
                    elapsed = time.perf_counter() - started
                    if elapsed >= 0.25:
                        self.log_performance(attribute, elapsed)
                self._tab_cache[attribute] = state
                return True
        return False

    @staticmethod
    def log_performance(operation, seconds, always=False):
        """Record timings without personal or financial values."""
        if seconds < 0.25 and not always:
            return
        try:
            path = DATA_DIR / "performance.log"
            if path.exists() and path.stat().st_size > 64 * 1024:
                path.write_text("", encoding="utf-8")
            with path.open("a", encoding="utf-8") as log:
                log.write(f"{datetime.now().isoformat(timespec='seconds')} {operation} {seconds:.3f}s\n")
        except OSError:
            pass

    def refresh_all(self):
        self.refresh_selected_tab(force=True)

    def close(self):
        prefs = self.load_ui_prefs()
        if prefs.get("backup_dir") and prefs.get("backup_on_exit", True):
            self.external_backup()  # result is recorded in the preferences, never blocks closing
        self.cancel_pending_callbacks()
        self.conn.close()
        self.root.destroy()


def main():
    if any(arg in ("--version", "-V") for arg in sys.argv[1:]):
        print(f"{APP_NAME} {APP_VERSION}")
        return
    root = None
    def report_error(exc_info, context):
        details = "".join(traceback.format_exception(*exc_info))
        try:
            log_path = ERROR_LOG
            if log_path.exists() and log_path.stat().st_size > 256 * 1024:
                # Keep the previous log once instead of growing without limit.
                log_path.replace(log_path.with_suffix(".log.alt"))
            with log_path.open("a", encoding="utf-8") as log:
                log.write(f"\n[{datetime.now().isoformat(timespec='seconds')}] {context}\n{details}")
        except OSError:
            pass
        if root is not None:
            try:
                messagebox.showerror(
                    tr("{0} – Fehler", APP_NAME),
                    tr("Die App ist auf einen Fehler gestoßen. Details wurden gespeichert unter:\n{0}\n\n{1}", ERROR_LOG, exc_info[1]),
                    parent=root)
            except tk.TclError:
                pass

    try:
        root = tk.Tk(className="Hearthbook")
        root.report_callback_exception = lambda exc, value, tb: report_error((exc, value, tb), "Tkinter callback")
        app = HouseholdBook(root)
        root.protocol("WM_DELETE_WINDOW", app.close)
        root.mainloop()
    except Exception:
        report_error(sys.exc_info(), "App startup/mainloop")
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass
