"""SQLite-Schema, Migrationen, Einstellungen und Auswertungsabfragen."""
import re
import time
import sqlite3
from tkinter import messagebox
from calendar import monthrange
from datetime import date
from .config import PLACEHOLDER_NOTE
from .finance import due_months, due_day_number
from .i18n import tr


class DatabaseMixin:
    def setup_db(self):
        c = self.conn.cursor()
        existing_tables = {
            row[0] for row in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        # Seed examples only when these tables are first introduced. Checking
        # their contents on every launch resurrected items users had deleted.
        seed_default_accounts = "accounts" not in existing_tables
        seed_default_fixed_costs = "fixed_cost_items" not in existing_tables
        c.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS profiles(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS accounts(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'Konto',
          opening REAL NOT NULL DEFAULT 0, profile_id INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS transactions(
          id INTEGER PRIMARY KEY, date TEXT NOT NULL, type TEXT NOT NULL,
          amount REAL NOT NULL, category TEXT NOT NULL, account_id INTEGER,
          description TEXT NOT NULL DEFAULT '', recurring_id INTEGER, profile_id INTEGER NOT NULL DEFAULT 1,
          FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS budgets(
          id INTEGER PRIMARY KEY, month TEXT NOT NULL, category TEXT NOT NULL,
          limit_amount REAL NOT NULL, profile_id INTEGER NOT NULL DEFAULT 1, UNIQUE(month,category,profile_id));
        CREATE TABLE IF NOT EXISTS goals(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, target REAL NOT NULL,
          saved REAL NOT NULL DEFAULT 0, due_date TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS recurring(
          id INTEGER PRIMARY KEY, day INTEGER NOT NULL DEFAULT 1, type TEXT NOT NULL,
          amount REAL NOT NULL, category TEXT NOT NULL, account_id INTEGER,
          description TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1,
          last_month TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1,
          FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS app_settings(
          key TEXT NOT NULL, value TEXT NOT NULL, profile_id INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(key, profile_id));
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS monthly_summary(
          month TEXT NOT NULL,
          income REAL NOT NULL DEFAULT 0,
          expenses REAL NOT NULL DEFAULT 0,
          fixed_costs REAL NOT NULL DEFAULT 0,
          variable_costs REAL NOT NULL DEFAULT 0,
          note TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(month, profile_id))
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS fixed_cost_items(
          id INTEGER PRIMARY KEY,
          name TEXT NOT NULL,
          amount REAL NOT NULL DEFAULT 0,
          frequency TEXT NOT NULL DEFAULT 'Monatlich',
          due_day TEXT NOT NULL DEFAULT '01.',
          group_name TEXT NOT NULL DEFAULT 'Fixkosten',
          active INTEGER NOT NULL DEFAULT 1,
          note TEXT NOT NULL DEFAULT '', profile_id INTEGER NOT NULL DEFAULT 1, UNIQUE(name, profile_id))
        """)
        # Migrate databases created by older app versions. Existing records stay in profile 1.
        c.execute("INSERT OR IGNORE INTO profiles(id,name) VALUES(1,'Standard')")
        settings_info = c.execute("PRAGMA table_info(app_settings)").fetchall()
        settings_pk = [r[1] for r in settings_info if r[5]]
        if settings_pk == ["key"]:
            c.execute("ALTER TABLE app_settings RENAME TO app_settings_old")
            c.execute("""CREATE TABLE app_settings(
                key TEXT NOT NULL, value TEXT NOT NULL, profile_id INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY(key,profile_id))""")
            c.execute("""INSERT INTO app_settings(key,value,profile_id)
                         SELECT key,value,1 FROM app_settings_old""")
            c.execute("DROP TABLE app_settings_old")
        def ensure_column(table, column, definition):
            cols = [row[1] for row in c.execute(f"PRAGMA table_info({table})").fetchall()]
            if column not in cols:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        for table in ("accounts", "transactions", "budgets", "goals", "recurring",
                      "app_settings", "monthly_summary", "fixed_cost_items"):
            ensure_column(table, "profile_id", "INTEGER NOT NULL DEFAULT 1")
        # The ledger is queried by profile/date and profile/account throughout the UI.
        # These indexes keep tab refreshes fast as the local history grows.
        c.execute("DROP INDEX IF EXISTS idx_transactions_profile_date")
        c.execute("CREATE INDEX IF NOT EXISTS idx_transactions_profile_date_id ON transactions(profile_id,date DESC,id DESC)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_transactions_profile_account ON transactions(profile_id,account_id)")
        # Upgrade legacy accounts tables that enforced UNIQUE(name) globally.
        # Multiple profiles must be allowed to have an account with the same name.
        # Rebuild without renaming the old table first, so existing foreign-key
        # declarations in transactions/recurring continue to target `accounts`.
        account_indexes = c.execute("PRAGMA index_list(accounts)").fetchall()
        legacy_account_unique = False
        for idx in account_indexes:
            if idx[2]:
                cols = [r[2] for r in c.execute(f"PRAGMA index_info('{idx[1]}')").fetchall()]
                if cols == ["name"]:
                    legacy_account_unique = True
                    break
        if legacy_account_unique:
            self.conn.commit()
            c.execute("PRAGMA foreign_keys=OFF")
            try:
                c.execute("BEGIN IMMEDIATE")
                c.execute("""CREATE TABLE accounts_new(
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'Konto', opening REAL NOT NULL DEFAULT 0,
                    profile_id INTEGER NOT NULL DEFAULT 1, UNIQUE(name,profile_id))""")
                c.execute("""INSERT INTO accounts_new(id,name,kind,opening,profile_id)
                             SELECT id,name,kind,opening,profile_id FROM accounts""")
                c.execute("DROP TABLE accounts")
                c.execute("ALTER TABLE accounts_new RENAME TO accounts")
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
            finally:
                c.execute("PRAGMA foreign_keys=ON")
            # Verify existing relationships after migration before continuing.
            fk_errors = c.execute("PRAGMA foreign_key_check").fetchall()
            if fk_errors:
                raise sqlite3.IntegrityError(
                    tr("Datenbankmigration: ungültige Fremdschlüssel nach Konten-Update: {0}", fk_errors[:3])
                )

        # Upgrade older databases whose original constraints allowed only one month
        # or one fixed-cost name globally. Rebuild those two tables so each profile
        # can maintain its own month and its own identically named costs.
        ms_info = c.execute("PRAGMA table_info(monthly_summary)").fetchall()
        ms_pk = [r[1] for r in sorted((r for r in ms_info if r[5]), key=lambda r: r[5])]
        if ms_pk != ["month", "profile_id"]:
            c.execute("ALTER TABLE monthly_summary RENAME TO monthly_summary_old")
            c.execute("""CREATE TABLE monthly_summary(
                month TEXT NOT NULL, income REAL NOT NULL DEFAULT 0,
                expenses REAL NOT NULL DEFAULT 0, fixed_costs REAL NOT NULL DEFAULT 0,
                variable_costs REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '',
                profile_id INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(month,profile_id))""")
            c.execute("""INSERT OR REPLACE INTO monthly_summary(month,income,expenses,fixed_costs,variable_costs,note,profile_id)
                         SELECT month,income,expenses,fixed_costs,variable_costs,note,profile_id FROM monthly_summary_old""")
            c.execute("DROP TABLE monthly_summary_old")
        fc_indexes = c.execute("PRAGMA index_list(fixed_cost_items)").fetchall()
        has_name_only_unique = False
        for idx in fc_indexes:
            if idx[2]:
                cols = [r[2] for r in c.execute(f"PRAGMA index_info('{idx[1]}')").fetchall()]
                if cols == ["name"]: has_name_only_unique = True
        if has_name_only_unique:
            c.execute("ALTER TABLE fixed_cost_items RENAME TO fixed_cost_items_old")
            c.execute("""CREATE TABLE fixed_cost_items(
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
                frequency TEXT NOT NULL DEFAULT 'Monatlich', due_day TEXT NOT NULL DEFAULT '01.', group_name TEXT NOT NULL DEFAULT 'Fixkosten',
                active INTEGER NOT NULL DEFAULT 1, note TEXT NOT NULL DEFAULT '',
                profile_id INTEGER NOT NULL DEFAULT 1, UNIQUE(name,profile_id))""")
            old_cols = [r[1] for r in c.execute("PRAGMA table_info(fixed_cost_items_old)").fetchall()]
            freq_expr = "frequency" if "frequency" in old_cols else "'Monatlich'"
            c.execute(f"""INSERT OR REPLACE INTO fixed_cost_items(id,name,amount,frequency,due_day,group_name,active,note,profile_id)
                         SELECT id,name,amount,{freq_expr},due_day,group_name,active,note,profile_id FROM fixed_cost_items_old""")
            c.execute("DROP TABLE fixed_cost_items_old")
        ensure_column("fixed_cost_items", "frequency", "TEXT NOT NULL DEFAULT 'Monatlich'")
        # V39: month of payment for quarterly/yearly costs (0 = not set), monthly
        # rate for savings goals and an optional split of the variable costs.
        ensure_column("fixed_cost_items", "due_month", "INTEGER NOT NULL DEFAULT 0")
        ensure_column("goals", "monthly_rate", "REAL NOT NULL DEFAULT 0")
        c.execute("""CREATE TABLE IF NOT EXISTS variable_cost_breakdown(
            month TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
            profile_id INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(month, category, profile_id))""")
        # Older databases may enforce budget uniqueness globally rather than per profile.
        budget_indexes = c.execute("PRAGMA index_list(budgets)").fetchall()
        legacy_budget_unique = False
        for idx in budget_indexes:
            if idx[2]:
                cols = [r[2] for r in c.execute(f"PRAGMA index_info('{idx[1]}')").fetchall()]
                if cols == ["month", "category"]:
                    legacy_budget_unique = True
        if legacy_budget_unique:
            c.execute("ALTER TABLE budgets RENAME TO budgets_old")
            c.execute("""CREATE TABLE budgets(
                id INTEGER PRIMARY KEY, month TEXT NOT NULL, category TEXT NOT NULL,
                limit_amount REAL NOT NULL, profile_id INTEGER NOT NULL DEFAULT 1,
                UNIQUE(month,category,profile_id))""")
            c.execute("""INSERT OR REPLACE INTO budgets(id,month,category,limit_amount,profile_id)
                         SELECT id,month,category,limit_amount,profile_id FROM budgets_old""")
            c.execute("DROP TABLE budgets_old")
        self.current_profile_id = 1
        self.current_profile_name = "Standard"
        # New databases start without example fixed costs: the app may be installed
        # elsewhere, and a personal starter list must not end up in other households.
        defaults = {"savings_monthly_deposit":"300", "savings_investment":"150",
                    "savings_annual_rate":"2.25", "savings_start_balance":"0",
                    "savings_months":"12"}
        for key, value in defaults.items():
            c.execute("INSERT OR IGNORE INTO app_settings(key,value) VALUES(?,?)", (key,value))
        # Never insert example amounts as if they were current household data.
        if seed_default_accounts and c.execute(
                "SELECT COUNT(*) FROM accounts WHERE profile_id=1").fetchone()[0] == 0:
            c.execute("INSERT INTO accounts(name,kind,opening,profile_id) VALUES('Girokonto','Konto',0,1)")
            c.execute("INSERT INTO accounts(name,kind,opening,profile_id) VALUES('Bargeld','Bargeld',0,1)")
        self.conn.commit()

    def database_revision(self):
        """Revision token for caches: own changes count immediately (total_changes),
        changes by another running instance (PRAGMA data_version) within about a second.
        Memoising the PRAGMA avoids one extra query per cache lookup."""
        changes = self.conn.total_changes
        now = time.monotonic()
        memo = getattr(self, "_revision_memo", None)
        if memo and memo[0] == changes and now - memo[1] < 1.0:
            return memo[2]
        revision = (changes, self.conn.execute("PRAGMA data_version").fetchone()[0])
        self._revision_memo = (changes, now, revision)
        return revision

    def month(self):
        """Interner Monatswert im ISO-Format JJJJ-MM."""
        return date.today().strftime("%Y-%m")

    def month_bounds(self, month=None):
        month = month or self.month()
        y, m = map(int, month.split("-"))
        return f"{y:04d}-{m:02d}-01", f"{y:04d}-{m:02d}-{monthrange(y,m)[1]:02d}"

    def totals(self, month=None):
        start, end = self.month_bounds(month)
        row = self.conn.execute("""SELECT
          COALESCE(SUM(CASE WHEN type='Einnahme' THEN amount ELSE 0 END),0) inc,
          COALESCE(SUM(CASE WHEN type='Ausgabe' THEN amount ELSE 0 END),0) exp
          FROM transactions WHERE date BETWEEN ? AND ? AND profile_id=?""", (start,end,self.current_profile_id)).fetchone()
        return float(row["inc"]), float(row["exp"])

    def setting(self, key, default="0"):
        row = self.conn.execute("SELECT value FROM app_settings WHERE key=? AND profile_id=?", (key, self.current_profile_id)).fetchone()
        return row["value"] if row else default

    def review_legacy_excel_seed(self):
        """Ask once before removing only rows created by the old V21 seed logic."""
        if self.setting("legacy_excel_seed_reviewed", "0") == "1":
            return
        rows = self.conn.execute(
            "SELECT month FROM monthly_summary WHERE profile_id=? AND note LIKE 'Aus Excel-Dummy übernommen.%' ORDER BY month",
            (self.current_profile_id,)).fetchall()
        if not rows:
            return
        months = ", ".join(self.display_month(row["month"]) for row in rows)
        remove = messagebox.askyesno(
            tr("Frühere Excel-Startwerte prüfen"),
            tr("V21 hat automatisch Excel-Startwerte für folgende Monate angelegt: ") + months +
            tr(".\n\nSollen nur diese markierten Zeilen gelöscht werden? Wenn du sie zwischenzeitlich selbst bearbeitet hast, wähle Nein und prüfe sie im Reiter „Monatswerte“."),
            parent=self.root)
        with self.conn:
            if remove:
                self.conn.execute(
                    "DELETE FROM monthly_summary WHERE profile_id=? AND note LIKE 'Aus Excel-Dummy übernommen.%'",
                    (self.current_profile_id,))
            self.set_setting("legacy_excel_seed_reviewed", "1")
        if remove:
            self.refresh_all()

    def set_setting(self, key, value):
        self.conn.execute("INSERT INTO app_settings(key,value,profile_id) VALUES(?,?,?) ON CONFLICT(key,profile_id) DO UPDATE SET value=excluded.value", (key, str(value), self.current_profile_id))

    FREQUENCY_FACTORS = {"Monatlich": 1, "Quartalsweise": 1/3, "Jährlich": 1/12}

    def upcoming_payments(self, days=90, today=None):
        """Quarterly/yearly payments due within `days`, plus reserve and missing-month info."""
        today = today or date.today()
        rows = self.conn.execute(
            "SELECT name,amount,frequency,due_day,due_month FROM fixed_cost_items "
            "WHERE active=1 AND profile_id=? AND frequency IN ('Quartalsweise','Jährlich')",
            (self.current_profile_id,)).fetchall()
        upcoming, reserve, missing = [], 0.0, 0
        horizon = today.toordinal() + days
        for r in rows:
            amount = float(r["amount"] or 0)
            reserve += amount * self.FREQUENCY_FACTORS.get(r["frequency"], 1)
            months = due_months(r["frequency"], int(r["due_month"] or 0))
            if not months:
                missing += 1
                continue
            for offset in range(13):
                index = today.year * 12 + today.month - 1 + offset
                year, month = index // 12, index % 12 + 1
                if month not in months:
                    continue
                when = date(year, month, min(due_day_number(r["due_day"]), monthrange(year, month)[1]))
                if today <= when and when.toordinal() <= horizon:
                    upcoming.append((when, r["name"], amount))
        upcoming.sort()
        return upcoming, reserve, missing

    def active_fixed_cost_total(self):
        rows = self.conn.execute("SELECT amount,frequency FROM fixed_cost_items WHERE active=1 AND profile_id=?", (self.current_profile_id,)).fetchall()
        return sum(float(r["amount"] or 0) * self.FREQUENCY_FACTORS.get(r["frequency"], 1) for r in rows)

    def month_summary(self, month):
        if len(self._summary_cache) > 64:
            self._summary_cache.clear()
        cache_key = (self.current_profile_id, month, self.database_revision())
        cached = self._summary_cache.get(cache_key)
        if cached is not None:
            return cached
        row = self.conn.execute("SELECT income,expenses,fixed_costs,variable_costs FROM monthly_summary WHERE month=? AND profile_id=?", (month, self.current_profile_id)).fetchone()
        if row:
            income = float(row["income"] or 0)
            expenses = float(row["expenses"] or 0)
            fixed = float(row["fixed_costs"] or 0)
            variable = float(row["variable_costs"] or 0)
            summary = (income, expenses, fixed, variable)
            self._summary_cache[cache_key] = summary
            return summary
        # Compatibility for profiles with transaction history but no monthly summary.
        income, expenses = self.totals(month)
        # Legacy transactions do not contain a reliable historical fixed-cost split.
        summary = (income, expenses, 0.0, expenses)
        if len(self._summary_cache) > 64:
            self._summary_cache.clear()
        self._summary_cache[cache_key] = summary
        return summary

    def recorded_months(self):
        """Set of YYYY-MM months that hold entered data (cached per database revision).

        A row created only by the fixed-cost sync is a placeholder, not entered data.
        Legacy single bookings still count for months without a monthly summary.
        One computation serves the overview, the year view and the gap status.
        """
        cache_key = (self.current_profile_id, self.database_revision())
        cached = getattr(self, "_recorded_months_cache", None)
        if cached and cached[0] == cache_key:
            return cached[1]
        recorded = set()
        for row in self.conn.execute(
                "SELECT month,income,variable_costs,note FROM monthly_summary WHERE profile_id=?",
                (self.current_profile_id,)):
            month = str(row["month"] or "")
            if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
                continue
            placeholder = (str(row["note"] or "").startswith(PLACEHOLDER_NOTE)
                           and not float(row["income"] or 0) and not float(row["variable_costs"] or 0))
            if not placeholder:
                recorded.add(month)
        for row in self.conn.execute(
                "SELECT DISTINCT substr(date,1,7) AS month FROM transactions WHERE profile_id=?",
                (self.current_profile_id,)):
            month = str(row["month"] or "")
            if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
                recorded.add(month)
        self._recorded_months_cache = (cache_key, recorded)
        return recorded

    def month_has_values(self, mo):
        """True when the month holds entered data, not just the automatic fixed-cost placeholder."""
        return mo in self.recorded_months()

    def preload_month_summaries(self, months):
        """Fill the summary cache for many months with one query (used by the year view)."""
        months = [m for m in months if m]
        if not months:
            return
        revision = self.database_revision()
        placeholders = ",".join("?" for _ in months)
        found = {}
        for row in self.conn.execute(
                f"SELECT month,income,expenses,fixed_costs,variable_costs FROM monthly_summary "
                f"WHERE profile_id=? AND month IN ({placeholders})", (self.current_profile_id, *months)):
            found[row["month"]] = (float(row["income"] or 0), float(row["expenses"] or 0),
                                   float(row["fixed_costs"] or 0), float(row["variable_costs"] or 0))
        if len(self._summary_cache) > 64:
            self._summary_cache.clear()
        for month, summary in found.items():
            self._summary_cache[(self.current_profile_id, month, revision)] = summary

    def month_breakdown(self, mo):
        rows = self.conn.execute(
            "SELECT category, amount FROM variable_cost_breakdown WHERE month=? AND profile_id=? AND amount<>0",
            (mo, self.current_profile_id)).fetchall()
        return {r["category"]: float(r["amount"]) for r in rows}

    def monthly_tracking_status(self):
        """Show gaps in saved monthly summaries through the last completed month."""
        cache_key = (self.current_profile_id, self.database_revision())
        cached = self._month_tracking_cache.get(cache_key)
        if cached is not None:
            return cached
        recorded = self.recorded_months()
        if not recorded:
            status = tr("Monatswerte: Bisher keine Monate erfasst.")
        else:
            current = self.month()
            year, month_number = map(int, current.split("-"))
            cutoff_index = year * 12 + month_number - 2  # the month before the current one
            cutoff = f"{cutoff_index // 12:04d}-{cutoff_index % 12 + 1:02d}"
            completed = {month for month in recorded if month <= cutoff}
            latest = max(recorded)
            if not completed:
                status = tr("Monatswerte: Noch kein abgeschlossener Monat erfasst · letzter Eintrag {0}.", self.display_month(latest))
            else:
                first_year, first_month = map(int, min(completed).split("-"))
                first_index = first_year * 12 + first_month - 1
                missing = []
                for month_index in range(first_index, cutoff_index + 1):
                    candidate = f"{month_index // 12:04d}-{month_index % 12 + 1:02d}"
                    if candidate not in completed:
                        missing.append(candidate)
                if missing:
                    shown = ", ".join(self.display_month(value) for value in missing[:3])
                    if len(missing) > 3:
                        shown += tr(" und {0} weitere", len(missing) - 3)
                    status = tr("Monatswerte offen: {0} · letzter Eintrag {1}.", shown, self.display_month(latest))
                else:
                    status = tr("Monatswerte lückenlos bis {0}.", self.display_month(cutoff))
                    if latest > cutoff:
                        status += tr(" Letzter Eintrag: {0}.", self.display_month(latest))
        self._month_tracking_cache = {cache_key: status}
        return status
