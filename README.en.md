# Hearthbook

A lean, modern household budget app for Linux – local, offline and without individual transactions.
Formerly “Haushaltsbuch Lokal”. 🇩🇪 **[Deutsche Version](README.md)**

**[Product page & installation](https://pr3mutos88.github.io/hearthbook/en/)** · Version 40.2 · **[Manual](https://pr3mutos88.github.io/hearthbook/manual.html)**

![Hearthbook overview with key figures, chart and upcoming payments (sample data)](handbuch_bilder/en/uebersicht.png)

## Downloads

| File | For |
|---|---|
| [`hearthbook_all.deb`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/hearthbook_all.deb) | Linux Mint, Ubuntu, Debian – double-click to install (without automatic updates) |
| [`Hearthbook.zip`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook.zip) | Linux without administrator rights (`bash installieren.sh`) or Windows |
| [`Hearthbook-Manual.pdf`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook-Manual.pdf) | Printable manual |
| [`Hearthbook-Handbuch.pdf`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook-Handbuch.pdf) | German manual |
| [`SHA256SUMS.txt`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/SHA256SUMS.txt) | Checksums of all files |

**Requirements:** Linux (Mint, Ubuntu, Debian and others) or Windows with Python 3.8 or later and
Tkinter. The `.deb` package installs both if needed.

## Installation and updates

Recommended – with automatic updates, once per computer:

```bash
wget -qO /tmp/hearthbook-setup.sh https://pr3mutos88.github.io/hearthbook/setup.sh
less /tmp/hearthbook-setup.sh      # optional: read the script
sudo bash /tmp/hearthbook-setup.sh
```

The script checks the signing key against its fingerprint, adds the package source and installs
the app. New versions then arrive through the **Update Manager** or `sudo apt upgrade`.
Fully automatic on Linux Mint:

```bash
sudo mintupdate-automation upgrade enable
```

**Upgrading from “Haushaltsbuch Lokal”:** Hearthbook replaces the old package automatically and moves
all data from `~/.haushaltsbuch_lokal` to `~/.hearthbook` on first start.

## Features

- **Overview:** income, expenses, balance and savings rate compared with the previous month, chart and analysis.
- **Monthly figures:** two totals per month, “Copy previous month”, optional split into categories, CSV export.
- **Year view:** all months in one chart, yearly totals, average and savings rate.
- **Fixed costs:** grouped by area, monthly, quarterly or yearly – with due dates,
  payments due in the next 90 days and the monthly reserve they need.
- **Savings plan & interest:** forecast for your freely available balance.
- **Savings goals:** saving rate, expected date and the rate needed by the target date.
- **Profiles** for separate household books, **light and dark theme**, **English or German** interface.
- **Backups:** automatically on start, plus on exit to a folder of your choice (USB stick, cloud folder).
- **Privacy:** no network connections, no cloud, no bank connection. All data lives in `~/.hearthbook/`.

| Fixed costs | Savings goals |
|---|---|
| ![Fixed costs grouped by area (sample data)](handbuch_bilder/en/fixkosten.png) | ![Savings goals with forecast (sample data)](handbuch_bilder/en/sparziele.png) |

## Folder structure

```
hearthbook.py            start file
hearthbook_app/          program code (UI, database, languages, sections in pages/)
tests/                   automated tests and UI smoke test
werkzeuge/               packaging (.deb, ZIP, manuals), install without admin rights, screenshots
scripts/                 product page, signed package source, setup script
handbuch_bilder/         screenshots with made-up sample data (en/ for English)
HANDBUCH.md, MANUAL.md   manuals (German, English)
.github/workflows/       tests, releases and product page via GitHub Actions
```

## Development

Plain Python 3 with Tkinter and SQLite, no extra runtime packages. Code comments are mostly German;
German is the source language of the interface texts (`hearthbook_app/i18n_en.py` holds the English ones).

```bash
python3 hearthbook.py                          # run without installing
python3 -m unittest discover -s tests -v       # tests
python3 werkzeuge/paket_bauen.py               # .deb, ZIP and manuals into dist/
```

Releasing: [RELEASING.md](RELEASING.md) (German). Changes: [CHANGELOG.md](CHANGELOG.md).
Security: [SECURITY.md](SECURITY.md).

---

© 2026 Maximilian Baumbach · Alle Rechte vorbehalten.

Eigentümer und Ersteller von Programm, Skripten, Handbuch, Produktseite und Grafiken ist Maximilian Baumbach. Das veröffentlichte Programm darf zum privaten Gebrauch genutzt werden. Der Quellcode ist zur Ansicht veröffentlicht; eine weitergehende Lizenz wird nicht erteilt. Vervielfältigung, Weitergabe oder Veränderung – auch auszugsweise – nur mit schriftlicher Zustimmung des Eigentümers.
