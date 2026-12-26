"""Datensicherung: automatische Startsicherung, manuelle Sicherung, zusätzlicher Sicherungsordner."""
import sqlite3
import time
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from pathlib import Path
from datetime import date, datetime
from .config import DATA_DIR, DB_PATH, BACKUP_DIR, EXTERNAL_BACKUPS_KEPT
from .i18n import tr


class BackupMixin:
    def external_backup(self):
        """Copy the database into the chosen backup folder (one file per day, newest 10 kept).

        Returns (ok, message). Never raises: a missing USB stick or offline network
        drive must not block closing the app.
        """
        prefs = self.load_ui_prefs()
        folder = prefs.get("backup_dir") or ""
        stamp = datetime.now().isoformat(timespec="seconds")
        if not folder:
            return False, tr("Kein Sicherungsordner festgelegt.")
        directory = Path(folder).expanduser()
        if not directory.is_dir():
            message = tr("Ordner nicht erreichbar: {0}", directory)
            self.save_ui_prefs(last_external_backup_error=f"{stamp} · {message}")
            return False, message
        target = directory / f"hearthbook-{date.today().isoformat()}.sqlite3"
        temporary = directory / f".hearthbook-{time.time_ns()}.tmp"
        destination = None
        try:
            if target.resolve() == DB_PATH.resolve():
                raise ValueError(tr("Der Sicherungsordner darf nicht die aktive Datenbank überschreiben."))
            destination = sqlite3.connect(temporary)
            self.conn.backup(destination)
            destination.close()
            destination = None
            temporary.replace(target)
            # Files from before the rename (haushaltsbuch-…) count towards the limit as well.
            backups = sorted([*directory.glob("hearthbook-????-??-??.sqlite3"),
                              *directory.glob("haushaltsbuch-????-??-??.sqlite3")],
                             key=lambda p: p.name.split("-", 1)[1], reverse=True)
            for old in backups[EXTERNAL_BACKUPS_KEPT:]:
                try:
                    old.unlink()
                except OSError:
                    pass
            self.save_ui_prefs(last_external_backup=stamp, last_external_backup_error="")
            return True, tr("Gesichert: {0}", target)
        except Exception as e:
            message = tr("Sicherung fehlgeschlagen: {0}", e)
            self.save_ui_prefs(last_external_backup_error=f"{stamp} · {message}")
            return False, message
        finally:
            if destination is not None:
                destination.close()
            if temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    pass

    def backup_dialog(self):
        win = tk.Toplevel(self.root)
        win.title(tr("Datensicherung"))
        win.transient(self.root)
        win.configure(bg=self.colors["bg"])
        win.minsize(560, 0)
        frame = ttk.Frame(win, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr("Datensicherung"), font=(self.font_family, 15, "bold")).pack(anchor="w")
        ttk.Label(frame, wraplength=520, justify="left", style="PageSub.TLabel",
                  text=tr("Beim Start legt die App automatisch eine Sicherung an (die {0} neuesten bleiben) in:\n{1}", 5, BACKUP_DIR)).pack(anchor="w", pady=(4, 14))

        shell, card = self.card(frame, padding=(18, 14, 18, 14))
        shell.pack(fill="x")
        ttk.Label(card, text=tr("Zusätzlicher Sicherungsordner"), style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, wraplength=480, justify="left", style="CardSmall.TLabel",
                  text=tr("Zum Beispiel ein USB-Stick, eine externe Festplatte oder ein Cloud-Sync-Ordner. Pro Tag entsteht eine Datei, die {0} neuesten bleiben erhalten.", EXTERNAL_BACKUPS_KEPT)
                  ).pack(anchor="w", pady=(2, 10))
        folder_label = ttk.Label(card, text="", style="CardValue.TLabel", wraplength=480, justify="left")
        folder_label.pack(anchor="w")
        status_label = ttk.Label(card, text="", style="CardSmall.TLabel", wraplength=480, justify="left")
        status_label.pack(anchor="w", pady=(4, 0))
        on_exit = tk.BooleanVar(value=bool(self.load_ui_prefs().get("backup_on_exit", True)))

        def render():
            prefs = self.load_ui_prefs()
            folder = prefs.get("backup_dir") or ""
            folder_label.configure(text=folder or tr("Nicht festgelegt"))
            last = prefs.get("last_external_backup") or ""
            error = prefs.get("last_external_backup_error") or ""
            lines = []
            if last:
                lines.append(tr("Letzte Sicherung: ") + datetime.fromisoformat(last).strftime(tr("%d.%m.%Y %H:%M")))
            if error:
                lines.append(tr("Letzter Fehler: ") + error)
            status_label.configure(text="\n".join(lines),
                                   style="Status.TLabel" if not error else "CardValueNeg.TLabel")
            state = "normal" if folder else "disabled"
            for widget in (remove_button, now_button, exit_check):
                widget.configure(state=state)

        def choose():
            folder = filedialog.askdirectory(parent=win, title=tr("Sicherungsordner wählen"),
                                             initialdir=self.load_ui_prefs().get("backup_dir") or str(Path.home()))
            if folder:
                if Path(folder).resolve() == DATA_DIR.resolve():
                    messagebox.showwarning(tr("Sicherungsordner"),
                                           tr("Bitte einen Ordner außerhalb des Datenordners der App wählen – sonst schützt die Sicherung nicht vor Datenverlust."), parent=win)
                    return
                self.save_ui_prefs(backup_dir=folder, backup_on_exit=on_exit.get(), last_external_backup_error="")
                render()

        def remove():
            self.save_ui_prefs(backup_dir="", last_external_backup_error="")
            render()

        def backup_now():
            ok, message = self.external_backup()
            render()
            (messagebox.showinfo if ok else messagebox.showerror)(tr("Datensicherung"), message, parent=win)

        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x", pady=(12, 0))
        ttk.Button(row, text=tr("Ordner wählen …"), command=choose).pack(side="left")
        remove_button = ttk.Button(row, text=tr("Entfernen"), command=remove)
        remove_button.pack(side="left", padx=(8, 0))
        now_button = ttk.Button(row, text=tr("Jetzt sichern"), style="Accent.TButton", command=backup_now)
        now_button.pack(side="right")
        exit_check = ttk.Checkbutton(card, text=tr("Beim Beenden automatisch in diesen Ordner sichern"),
                                     variable=on_exit, style="Card.TCheckbutton",
                                     command=lambda: self.save_ui_prefs(backup_on_exit=on_exit.get()))
        exit_check.pack(anchor="w", pady=(12, 0))

        bottom = ttk.Frame(frame)
        bottom.pack(fill="x", pady=(16, 0))
        ttk.Button(bottom, text=tr("Einmalig sichern unter …"), command=self.backup_database).pack(side="left")
        ttk.Button(bottom, text=tr("Schließen"), command=win.destroy).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())
        render()
        win.grab_set()
        return win

    @staticmethod
    def csv_export_target(path):
        """Reject SQLite databases and sidecar files as CSV export targets."""
        target = Path(path).expanduser()
        protected_paths = (DB_PATH, Path(str(DB_PATH) + "-wal"), Path(str(DB_PATH) + "-shm"))
        target_resolved = target.resolve()
        if any(target_resolved == protected.resolve() for protected in protected_paths):
            raise ValueError(tr("Die aktive Datenbank und ihre SQLite-Dateien sind als CSV-Ziel geschützt."))
        if target.exists():
            with target.open("rb") as existing:
                if existing.read(16) == b"SQLite format 3\x00":
                    raise ValueError(tr("Eine SQLite-Datenbank darf nicht mit einer CSV-Datei überschrieben werden."))
        return target

    def backup_database(self):
        default_name = f"hearthbook-backup-{date.today().isoformat()}.sqlite3"
        path = filedialog.asksaveasfilename(
            title=tr("Datenbanksicherung speichern"), defaultextension=".sqlite3",
            filetypes=[(tr("SQLite-Datenbank"), "*.sqlite3"), (tr("Alle Dateien"), "*.*")],
            initialfile=default_name)
        if not path:
            return
        target = Path(path).expanduser()
        protected_paths = (
            DB_PATH, Path(str(DB_PATH) + "-wal"), Path(str(DB_PATH) + "-shm"),
            Path(str(DB_PATH) + "-journal"))
        target_resolved = target.resolve()
        if any(target_resolved == protected.resolve() for protected in protected_paths):
            messagebox.showerror(
                tr("Sicherung"),
                tr("Die aktive Datenbank und ihre SQLite-Dateien sind als Sicherungsziel geschützt."),
                parent=self.root)
            return
        if target.exists() and not messagebox.askyesno(
                tr("Sicherung überschreiben"),
                tr("Die Datei „{0}“ existiert bereits. Soll sie ersetzt werden?", target.name),
                parent=self.root):
            return
        temporary_target = target.with_name(f".{target.name}.{time.time_ns()}.tmp")
        destination = None
        try:
            destination = sqlite3.connect(temporary_target)
            self.conn.backup(destination)
            destination.close()
            destination = None
            temporary_target.replace(target)
            messagebox.showinfo(tr("Sicherung erstellt"), tr("Die Datenbank wurde gesichert unter:\n{0}", target), parent=self.root)
        except Exception as e:
            messagebox.showerror(tr("Sicherung fehlgeschlagen"), str(e), parent=self.root)
        finally:
            if destination is not None:
                destination.close()
            if temporary_target.exists():
                try:
                    temporary_target.unlink()
                except OSError:
                    pass

    def create_rolling_backup(self):
        """Save a consistent pre-migration database copy and retain the newest five."""
        if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
            return
        backup_dir = BACKUP_DIR
        target = None
        temporary_target = None
        destination = None
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            target = backup_dir / f"auto-{stamp}.sqlite3"
            temporary_target = backup_dir / f".auto-{stamp}.tmp"
            destination = sqlite3.connect(temporary_target)
            self.conn.backup(destination)
            destination.close()
            destination = None
            temporary_target.replace(target)
        except Exception as e:
            if destination is not None:
                destination.close()
                destination = None
            if temporary_target is not None and temporary_target.exists():
                try:
                    temporary_target.unlink()
                except OSError:
                    pass
            messagebox.showwarning(
                tr("Automatische Sicherung"),
                tr("Die automatische Datenbanksicherung konnte nicht erstellt werden.\n\n{0}", e),
                parent=self.root)
            return
        finally:
            if destination is not None:
                destination.close()
        try:
            # Older versions named the files automatisch-<stamp>; sort both by their time stamp.
            backups = sorted([*backup_dir.glob("auto-*.sqlite3"), *backup_dir.glob("automatisch-*.sqlite3")],
                             key=lambda item: item.stem.split("-", 1)[1], reverse=True)
            for old_backup in backups[5:]:
                old_backup.unlink()
        except OSError as e:
            messagebox.showwarning(
                tr("Sicherung erstellt"),
                tr("Eine automatische Sicherung wurde erstellt, ältere Sicherungen konnten aber nicht vollständig auf fünf begrenzt werden.\n\n{0}", e),
                parent=self.root)
