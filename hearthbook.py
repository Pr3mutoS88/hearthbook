#!/usr/bin/env python3
"""Hearthbook – Startdatei.

Der Programmcode liegt im Ordner hearthbook_app/. Diese Datei bleibt der
Startpunkt, damit Linux-Menüeintrag und Windows-Startdatei unverändert funktionieren.
Start im Programmordner: python3 hearthbook.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter  # noqa: F401
except ImportError:
    sys.exit("Hearthbook: Tkinter fehlt / Tkinter is missing.\n"
             "Linux Mint/Ubuntu: sudo apt install python3-tk\n"
             "Windows: Python von python.org neu installieren (Tkinter ist dort enthalten).")

from hearthbook_app.config import *  # noqa: F401,F403  (für Tests und Skripte)
from hearthbook_app.finance import goal_forecast, due_months, due_day_number  # noqa: F401
from hearthbook_app.app import HouseholdBook, main  # noqa: F401

if __name__ == "__main__":
    main()
