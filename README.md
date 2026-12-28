# Hearthbook

Ein schlankes, modernes Haushaltsbuch für Linux – lokal, offline und ohne Einzelbuchungen.
Früher „Haushaltsbuch Lokal“. 🇬🇧 **[English version](README.en.md)**

**[Produktseite & Installation](https://pr3mutos88.github.io/hearthbook/)** · Version 40.2 · **[Handbuch](https://pr3mutos88.github.io/hearthbook/handbuch.html)**

![Übersicht von Hearthbook mit Kennzahlen, Diagramm und anstehenden Zahlungen (Beispieldaten)](handbuch_bilder/uebersicht.png)

## Downloads

| Datei | Für wen |
|---|---|
| [`hearthbook_all.deb`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/hearthbook_all.deb) | Linux Mint, Ubuntu, Debian – Doppelklick zum Installieren (ohne automatische Updates) |
| [`Hearthbook.zip`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook.zip) | Linux ohne Administratorrechte (`bash installieren.sh`) oder Windows |
| [`Hearthbook-Handbuch.pdf`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook-Handbuch.pdf) | Handbuch zum Ausdrucken |
| [`Hearthbook-Manual.pdf`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook-Manual.pdf) | Englisches Handbuch |
| [`SHA256SUMS.txt`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/SHA256SUMS.txt) | Prüfsummen aller Dateien |

**Systemvoraussetzungen:** Linux (Mint, Ubuntu, Debian und andere) oder Windows mit Python 3.8 oder neuer
und Tkinter. Das `.deb`-Paket installiert beides bei Bedarf mit.

## Installation und Update

Empfohlen – mit automatischen Updates, einmal pro Rechner:

```bash
wget -qO /tmp/hearthbook-setup.sh https://pr3mutos88.github.io/hearthbook/setup.sh
less /tmp/hearthbook-setup.sh      # optional: Skript ansehen
sudo bash /tmp/hearthbook-setup.sh
```

Das Skript prüft den Signierschlüssel anhand seines Fingerprints, richtet die Paketquelle ein und
installiert die App. Neue Versionen kommen danach über die **Aktualisierungsverwaltung** bzw.
`sudo apt upgrade`. Ganz ohne Klick unter Linux Mint:

```bash
sudo mintupdate-automation upgrade enable
```

**Umstieg von „Haushaltsbuch Lokal“:** Hearthbook ersetzt das alte Paket automatisch und übernimmt
beim ersten Start alle Daten aus `~/.haushaltsbuch_lokal` nach `~/.hearthbook`.

## Funktionen

- **Übersicht:** Einnahmen, Ausgaben, Saldo und Sparquote mit Vormonatsvergleich, Diagramm und Analyse.
- **Monatswerte:** zwei Summen pro Monat, „Vormonat übernehmen“, optionale Aufschlüsselung nach Kategorien, CSV-Export.
- **Jahresverlauf:** alle Monate im Diagramm, Jahressummen, Durchschnitt und Sparquote.
- **Fixkosten:** nach Bereichen gruppiert, monatlich, quartalsweise oder jährlich – mit Fälligkeiten,
  anstehenden Zahlungen der nächsten 90 Tage und der nötigen monatlichen Rücklage.
- **Sparplan & Zinsen:** Prognose für das frei verfügbare Guthaben.
- **Sparziele:** Sparrate, voraussichtliches Erreichen und nötige Rate bis zum Zieldatum.
- **Profile** für getrennte Haushaltsbücher, **helles und dunkles Design**, Oberfläche auf **Deutsch oder Englisch**.
- **Datensicherung:** automatisch beim Start, zusätzlich beim Beenden in einen Ordner deiner Wahl (USB-Stick, Cloud-Ordner).
- **Datenschutz:** keine Netzwerkverbindungen, keine Cloud, keine Bankanbindung. Alle Daten liegen in `~/.hearthbook/`.

| Fixkosten | Sparziele |
|---|---|
| ![Fixkosten nach Bereichen gruppiert (Beispieldaten)](handbuch_bilder/fixkosten.png) | ![Sparziele mit Prognose (Beispieldaten)](handbuch_bilder/sparziele.png) |

## Aufbau der Ordner

```
hearthbook.py            Startdatei
hearthbook_app/          Programmcode (Oberfläche, Datenbank, Sprachen, Bereiche in pages/)
tests/                   automatische Tests und Oberflächentest
werkzeuge/               Paketbau (.deb, ZIP, Handbücher), Installation ohne Adminrechte, Screenshots
scripts/                 Produktseite, signierte Paketquelle, Einrichtungsskript
handbuch_bilder/         Abbildungen mit erfundenen Beispieldaten (en/ für Englisch)
HANDBUCH.md, MANUAL.md   Handbücher (Deutsch, Englisch)
.github/workflows/       Tests, Release und Produktseite über GitHub Actions
```

## Entwicklung

Reines Python 3 mit Tkinter und SQLite, keine zusätzlichen Pakete zur Laufzeit.

```bash
python3 hearthbook.py                          # ohne Installation starten
python3 -m unittest discover -s tests -v       # Tests
python3 werkzeuge/paket_bauen.py               # .deb, ZIP und Handbücher nach dist/
```

Neue Versionen veröffentlichen: siehe [RELEASING.md](RELEASING.md). Änderungen: [CHANGELOG.md](CHANGELOG.md).
Sicherheit: [SECURITY.md](SECURITY.md).

---

© 2026 Maximilian Baumbach · Alle Rechte vorbehalten.

Eigentümer und Ersteller von Programm, Skripten, Handbuch, Produktseite und Grafiken ist Maximilian Baumbach. Das veröffentlichte Programm darf zum privaten Gebrauch genutzt werden. Der Quellcode ist zur Ansicht veröffentlicht; eine weitergehende Lizenz wird nicht erteilt. Vervielfältigung, Weitergabe oder Veränderung – auch auszugsweise – nur mit schriftlicher Zustimmung des Eigentümers.
