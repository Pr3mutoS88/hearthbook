# Hearthbook – Manual

**Version 40.2** · © Maximilian Baumbach · [Product page](https://pr3mutos88.github.io/hearthbook/en/) · [GitHub](https://github.com/Pr3mutoS88/hearthbook)

Hearthbook is a lean household budget app for Linux Mint and Ubuntu. Instead of recording every single transaction, you enter just a few totals per month. The app adds your fixed costs automatically and shows key figures, trends, upcoming yearly payments, a year view, a savings forecast and the progress of your savings goals.

> **Your data stays on your computer.** The app makes no internet connection and uses no cloud and no bank connection.

## Contents

1. [Installation](#1-installation)
2. [The interface at a glance](#2-the-interface-at-a-glance)
3. [Getting started](#3-getting-started)
4. [Overview](#4-overview)
5. [Monthly figures](#5-monthly-figures)
6. [Year view](#6-year-view)
7. [Fixed costs](#7-fixed-costs)
8. [Savings plan & interest](#8-savings-plan-interest)
9. [Savings goals](#9-savings-goals)
10. [Profiles](#10-profiles)
11. [Backup and restore](#11-backup-and-restore)
12. [Theme and language](#12-theme-and-language)
13. [Keyboard shortcuts](#13-keyboard-shortcuts)
14. [FAQ](#14-faq)

Appendix: [A – Installing without administrator rights](#appendix-a-installing-without-administrator-rights) · [B – Windows](#appendix-b-windows) · [C – File locations](#appendix-c-file-locations) · [D – For developers](#appendix-d-for-developers) · [E – Version history](#appendix-e-version-history)

---

## 1. Installation

Run this once per computer in a **terminal** (Linux Mint, Ubuntu, Debian):

```bash
wget -qO /tmp/hearthbook-setup.sh https://pr3mutos88.github.io/hearthbook/setup.sh
sudo bash /tmp/hearthbook-setup.sh
```

The script adds the Hearthbook package source, checks the signing key against its fingerprint and installs the app. If Python 3 or Tkinter are missing, they are installed as well. To read the script first: `less /tmp/hearthbook-setup.sh`.

Afterwards you will find **Hearthbook** in the application menu under **Office** – or simply type “Hearthbook” in the menu. Right-click the entry to add the app to your **favourites** or the **panel**.

**Updates** now arrive like for any other program through the **Update Manager** or `sudo apt upgrade`. Fully automatic on Linux Mint: `sudo mintupdate-automation upgrade enable`.

**Alternative without the package source:** The [releases page](https://github.com/Pr3mutoS88/hearthbook/releases) offers the file [`hearthbook_all.deb`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/hearthbook_all.deb). Double-click → **Install package** → enter your password. Installed this way, there are no automatic updates.

**Updating:** automatic with the package source; otherwise install a newer `.deb` file the same way. Your data is always kept.

**Uninstalling:** Search for “Hearthbook” in the *Software Manager* and choose **Remove**. Your data is kept (see [Appendix C](#appendix-c-file-locations)). Remove the package source with `sudo rm /etc/apt/sources.list.d/hearthbook.sources /etc/apt/keyrings/hearthbook.asc`.

**Upgrading from “Haushaltsbuch Lokal”:** Up to version 40.1 the app was called “Haushaltsbuch Lokal”. Hearthbook replaces the old package automatically when installed and moves all data from `~/.haushaltsbuch_lokal` to `~/.hearthbook` on first start – nothing is lost, and the old path keeps working as a link. If you used to start the app from a folder (e.g. `Documents/haushaltsbuch`), you can delete that folder after installing. If the app then appears twice in the menu, see the [FAQ](#14-faq).

---

## 2. The interface at a glance

![The interface with numbered areas](handbuch_bilder/en/oberflaeche.png)

1. **Sections** – Overview, Monthly figures, Year view, Fixed costs, Savings plan & interest and Savings goals. The active section is highlighted.
2. **Choose a month** – step with ‹ and ›, type a month as `MM/YYYY` (Enter) or jump back with *Current month*.
3. **Key figures** – income, expenses, balance and savings rate with the change from the previous month.
4. **Chart** – income and expenses, how the income was used and – if entered – the variable costs by category.
5. **Analysis & trends** – comparison with the previous month, average, cost structure and a coloured summary.
6. **Upcoming payments** – quarterly and yearly payments in the next 90 days and the monthly reserve they need.
7. **Profile** – switch between separate household books and manage profiles.
8. **Backup, theme, language and manual** – set up backups, switch between light and dark theme, switch between German and English, open this manual.

The bottom line shows where your database is stored. **Ctrl+1** to **Ctrl+6** switch directly between the sections.

---

## 3. Getting started

Set up Hearthbook in a few minutes:

1. **Enter fixed costs** (section *Fixed costs*) – all regular payments such as rent, electricity, insurance and subscriptions. For quarterly and yearly costs, choose the **due month**.
2. **Set up the savings plan** (section *Savings plan & interest*) – enter the monthly deposit, the invested share and the interest rate, then **Calculate forecast**.
3. **Record your first month** (section *Monthly figures*) – enter income and variable costs and click **Save monthly figures**.
4. **Review** (section *Overview*) – look at the key figures, the chart and upcoming payments.
5. **Set up backups** (sidebar → *Backup …*) – choose a USB stick or cloud folder as an additional backup location.

After that, entering income and variable costs once a month is all it takes.

---

## 4. Overview

![Overview section](handbuch_bilder/en/uebersicht.png)

The overview shows the selected month at a glance.

- **Key figures:** *Income* and *Expenses* with the change from the previous month (green = favourable, red = unfavourable), *Balance* (surplus or deficit) and *Savings rate* (share of income left over).
- **Income and expenses:** The bars compare both totals. Below, you see how the income splits into fixed costs, variable costs and surplus. If the variable costs were split into categories, these follow; any difference appears as “not assigned”.
- **Analysis & trends:** change from the previous month, average of up to three previous months and the cost structure. The coloured note sums up the month.
- **Quarterly & yearly payments:** what falls due in the next 90 days from today, and the **reserve per month** you should put aside for these larger items. Items without a due month are counted so you can add it.
- **Gap indicator:** below the heading you can see up to which month everything is recorded, or which months are still missing.

> A month only counts as recorded once income or variable costs are saved. Fixed costs alone do not count towards averages and comparisons.

---

## 5. Monthly figures

![Monthly figures section](handbuch_bilder/en/monatswerte.png)

Here you enter two totals per month – no individual transactions needed.

1. Enter the **month** as `MM/YYYY` (Enter loads existing figures).
2. Enter **Total income** and **Variable costs** (e.g. `1,234.56` or `1234.56`).
3. Click **Save monthly figures** (or press Enter).

The app calculates **fixed costs** and **total expenses** itself: *total expenses = fixed costs + variable costs*.

- **Copy previous month** fills in the previous month's income, variable costs and their split as starting values. Nothing is saved until you click *Save monthly figures*.
- **Load month** shows saved figures; **double-clicking** a row in the table does the same.
- **Delete month** removes the figures of the entered month (after confirmation).
- **Export CSV** saves all monthly figures as a table for Excel or LibreOffice Calc.
- Months with a **deficit** are shown in red.

> Saved months keep their fixed-cost share from back then. If you change the fixed-cost list later, the past stays unchanged.

### Splitting variable costs (optional)

![Split variable costs dialog](handbuch_bilder/en/kategorien.png)

With **Split variable costs …** you roughly divide the variable costs into categories – such as groceries, leisure or clothing. The total is shown live and entered as variable costs with **Apply**. Empty fields do not count. If the total differs from the entered variable costs when saving, the app asks what to do.

---

## 6. Year view

![Year view section](handbuch_bilder/en/jahresverlauf.png)

The year view shows all months of a year side by side.

- **Key figures** for the year: total income and expenses, balance, savings rate and average per month.
- **Chart:** green and red bars for income and expenses. The marker shows the surplus (blue) or deficit (black) – the higher, the larger.
- **Table** with all months and an average row. Months without figures are grey.
- **Change year** with ‹ and ›. **Double-clicking** a month opens it in the overview.

---

## 7. Fixed costs

![Fixed costs section](handbuch_bilder/en/fixkosten.png)

Here you maintain all regular payments. The list is grouped into **areas** (e.g. home, transport, insurance). Each area row shows the number of items, the monthly subtotal and the status. The small arrow expands or collapses an area. The top right shows the total of all active fixed costs per month.

**Adding an item**

1. Click **New item** – or click an area row, which pre-fills the area.
2. Enter the **name**, the **amount** (what is actually charged) and the **payment interval**.
3. For *Quarterly* or *Yearly*, choose the **due month** (for quarterly costs, the first payment month of the year).
4. Choose an **area** or type a new one, then **Save**.

**Edit:** click the item, change the values, **Save**.
**Pause:** **Active / paused** – the item is kept but not counted (grey).
**Delete:** **Delete item** or the **Del** key (after confirmation).

Quarterly amounts are divided by 3 and yearly amounts by 12 for the monthly calculation – the *Per month* column shows what a payment costs per month. The *Due* column shows the day and months, e.g. “day 1 Jan/Apr/Jul/Oct”.

---

## 8. Savings plan & interest

![Savings plan & interest section](handbuch_bilder/en/sparplan.png)

The forecast shows how your freely available balance develops.

- **Monthly deposit** and **of which invested**: the invested part (e.g. an ETF savings plan) is deducted; the rest goes into the freely available balance.
- **Annual interest rate**, **starting balance** and **forecast** (1 to 120 months).
- **Provider / account** (optional) appears in the heading.
- **Calculate forecast** (or Enter) saves the values and calculates the end balance, interest and deposits.

> The annual rate is divided by 12 for each month; the deposit counts from the start of the month. Fees, taxes and rate changes are not taken into account – it is a model calculation, not a promise.

---

## 9. Savings goals

![Savings goals section](handbuch_bilder/en/sparziele.png)

For each goal – a holiday, an emergency fund, a purchase – you enter:

- **Name** and **target amount**,
- **Already saved**,
- **Saving rate / month**,
- optionally a **target date** (`DD/MM/YYYY`).

The **Forecast** column shows when the goal is likely to be reached, e.g. “approx. 06/2027”. If the saving rate is not enough by the target date, the goal turns **red** and the **required rate** is shown. Reached goals are **green**.

**Record deposit …** increases the saved amount of a goal; a negative amount records a withdrawal.

At the top you see how much of the free savings-plan amount (deposit minus investment) is already **planned** by the saving rates. If more is planned than available, the note turns red.

---

## 10. Profiles

![Manage profiles dialog](handbuch_bilder/en/profile.png)

Profiles let you keep separate household books – for example for a joint account. Each profile has its own monthly figures, fixed costs, savings plan settings and savings goals.

- **Switch profile:** choose it at the bottom of the sidebar.
- **Create a profile:** *Manage profiles* → enter a name → **Create profile**. If *Copy all data of the template profile* is ticked, the new profile starts with an independent copy.
- **Rename / delete:** select the profile in the list and use the matching button. The “Standard” profile always remains.

> Profiles separate data, but they are not password protection.

---

## 11. Backup and restore

![Backup dialog](handbuch_bilder/en/datensicherung.png)

**Automatically on start:** Each time the app starts, it saves a backup in its data folder. The five newest are kept.

**Additional backup folder – recommended:** A backup on the same computer does not protect against a disk failure. So set up a second location:

1. Sidebar → **Backup …**
2. **Choose folder …** – e.g. on a USB stick, an external drive or in a cloud folder.
3. Leave **Back up to this folder automatically on exit** ticked.

From now on, a file `hearthbook-YYYY-MM-DD.sqlite3` is created there every time you close the app (one per day, the ten newest are kept). **Back up now** backs up immediately and checks the folder. If the folder is not reachable on exit – for example because the USB stick is missing – the dialog shows it; closing the app is never blocked.

**Save a copy as …** saves a backup to any location you choose.

### Restoring

1. Close Hearthbook.
2. In the file manager, press **Ctrl+H** to show hidden folders and open `~/.hearthbook`.
3. Rename the file `hearthbook.sqlite3` to be safe, e.g. to `hearthbook.sqlite3.old`.
4. Copy the backup file you want here and rename it to **`hearthbook.sqlite3`**.
5. Start Hearthbook.

---

## 12. Theme and language

![Dark theme](handbuch_bilder/en/dunkles_design.png)

At the bottom of the sidebar you switch between the **light and dark theme**. Your choice is saved and kept for the next start.

Below that you switch the **language** between **Deutsch** and **English**. The interface is rebuilt immediately; saved data is unchanged, only unsaved input in forms is discarded. Numbers and dates follow the language too:

| | Deutsch | English |
|---|---|---|
| Amount | 1.234,56 € | €1,234.56 |
| Date | 31.12.2026 | 31/12/2026 |
| Month | 10.2026 | 10/2026 |

Amounts and dates are accepted in both styles. On the very first start, the language follows the system language. The manual opens in the selected language.

---

## 13. Keyboard shortcuts

| Key | Action |
|---|---|
| Ctrl+1 … Ctrl+6 | switch section (Overview … Savings goals) |
| Enter | save in a form; load the month in the month field |
| Del | delete the selected fixed-cost item or savings goal (after confirmation) |
| Esc | close a dialog |
| Double-click | edit a month (Monthly figures) or open it in the overview (Year view) |

---

## 14. FAQ

**The app appears twice in the menu, or an old version starts.**
An older menu entry you created yourself takes priority. In the file manager, press **Ctrl+H** to show hidden folders and delete the file `~/.local/share/applications/haushaltsbuch.desktop` or `hearthbook.desktop`. The package's entry then applies.

**The overview says “no figures yet” although fixed costs are entered.**
Fixed costs alone do not count as a recorded month. As soon as income or variable costs are saved, the month counts.

**A quarterly or yearly payment is missing from the upcoming payments.**
Add the due month in the *Fixed costs* section. Only active items due in the next 90 days are shown.

**Backing up to the folder fails.**
The folder is not reachable (USB stick not plugged in) or not writable. The *Backup* dialog shows the last error; **Back up now** checks the folder right away.

**Can I use Hearthbook on a second computer?**
Yes: install it there and restore a backup file as described under [Restoring](#restoring). Working on two computers at the same time through a cloud folder is not supported.

**The app does not start.**
Type `hearthbook` in a terminal and read the message. If Tkinter is missing: `sudo apt install python3-tk`. Errors after start-up are logged in `~/.hearthbook/error.log`.

---

## Appendix A: Installing without administrator rights

If you cannot enter an administrator password, the [releases page](https://github.com/Pr3mutoS88/hearthbook/releases) offers the file **[`Hearthbook.zip`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook.zip)**:

1. Extract the ZIP file.
2. Right-click inside the extracted folder, choose **Open in Terminal** and enter: `bash installieren.sh`
3. The app is copied to `~/.local/share/hearthbook` and appears in the application menu. You can delete the extracted folder afterwards.

Remove it with `bash installieren.sh --deinstallieren` – your data is kept. Tkinter is required; if it is missing, the script shows the command `sudo apt install python3-tk`.

## Appendix B: Windows

1. Install Python 3 from [python.org](https://www.python.org/downloads/) and tick **“Add python.exe to PATH”**.
2. Extract `Hearthbook.zip` from the [releases page](https://github.com/Pr3mutoS88/hearthbook/releases) to a permanent location, e.g. `Documents\Hearthbook`.
3. Double-click **`Hearthbook_starten.bat`**. For quick access, put a shortcut on the desktop.

On Windows the data folder is `%USERPROFILE%\.hearthbook`.

## Appendix C: File locations

| What | Location |
|---|---|
| Database | `~/.hearthbook/hearthbook.sqlite3` |
| Automatic backups | `~/.hearthbook/backups/` |
| Theme, language and backup folder | `~/.hearthbook/settings.json` |
| Error log | `~/.hearthbook/error.log` |
| Program (package) | `/opt/hearthbook` |
| Program (without administrator rights) | `~/.local/share/hearthbook` |

The `.hearthbook` folder is hidden – show it in the file manager with **Ctrl+H**. It is kept when uninstalling; your data is only gone once you delete it yourself.

## Appendix D: For developers

Plain Python 3 (3.8 or later) with Tkinter and SQLite, no extra packages. `hearthbook --version` prints the version. The code and its comments are mostly German; German is also the source language for the interface texts.

```
hearthbook.py              start file
hearthbook_app/            program code
  app.py                      main window, navigation, start-up
  config.py                   version, file locations, colour palette, sections
  theme.py                    font, colours, building blocks (card, table)
  formatting.py               number, date and month formats (German/English)
  i18n.py, i18n_en.py         language switch and English texts
  finance.py                  calculations without UI
  database.py                 schema, migrations, analyses, caches
  backup.py                   backups
  profiles.py                 profile management
  pages/                      one module per section
tests/                        automated tests
werkzeuge/paket_bauen.py      builds .deb, ZIP and manuals (HTML/PDF)
werkzeuge/handbuch_screenshots.py  screenshots with sample data
```

- **Tests:** `python3 -m unittest discover -s tests -v`
- **Source code:** [github.com/Pr3mutoS88/hearthbook](https://github.com/Pr3mutoS88/hearthbook) – releasing is described in `RELEASING.md`.
- **Building the installation files:** `python3 werkzeuge/paket_bauen.py` (needs `dpkg-deb`; Pillow, markdown and Playwright are optional for icons and the HTML and PDF manuals).

## Appendix E: Version history

- **40.2** – New name **Hearthbook** (formerly “Haushaltsbuch Lokal”), data is taken over automatically; first public release on GitHub; installation from a signed package source with automatic updates; product page; English interface with language switch and English manual.
- **40.1** – Manual with screenshots; layout fixes for larger fonts; more robust font selection.
- **40** – Installation package (.deb) and install script; manual available from the app; faster analyses; averages and comparisons ignore months with fixed costs only; new installations start without sample data.
- **39** – Due months for quarterly/yearly costs with reserve; year view; savings goals; copy previous month; categories for variable costs; additional backup folder; split into modules and tests.
- **38** – Provider-neutral savings plan with optional provider field.
- **37** – Fixed costs grouped by area; past months protected from changes.
- **36** – New look with sidebar, key-figure tiles and light/dark theme.
- **33–35** – Automatic backups, gap indicator, CSV export, data-integrity checks.
- **18–31** – Profiles, German date and amount formats, stability and performance.
- **4–17** – Monthly totals instead of individual transactions, fixed costs with intervals, Linux menu entry.
