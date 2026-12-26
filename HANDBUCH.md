# Hearthbook – Handbuch

**Version 40.2** · © Maximilian Baumbach · [Produktseite](https://pr3mutos88.github.io/hearthbook/) · [GitHub](https://github.com/Pr3mutoS88/hearthbook)

Hearthbook ist ein schlankes Haushaltsbuch für Linux Mint und Ubuntu. Statt jede Buchung einzeln zu erfassen, trägst du pro Monat nur wenige Summen ein. Die App rechnet die Fixkosten automatisch ein und zeigt dir Kennzahlen, Tendenzen, anstehende Jahreszahlungen, einen Jahresverlauf, eine Sparplan-Prognose und den Stand deiner Sparziele.

> **Deine Daten bleiben auf deinem Rechner.** Die App baut keine Internetverbindung auf, nutzt keine Cloud und keine Bankanbindung.

## Inhalt

1. [Installation](#1-installation)
2. [Die Oberfläche im Überblick](#2-die-oberflache-im-uberblick)
3. [Erste Schritte](#3-erste-schritte)
4. [Übersicht](#4-ubersicht)
5. [Monatswerte](#5-monatswerte)
6. [Jahresverlauf](#6-jahresverlauf)
7. [Fixkosten](#7-fixkosten)
8. [Sparplan & Zinsen](#8-sparplan-zinsen)
9. [Sparziele](#9-sparziele)
10. [Profile](#10-profile)
11. [Datensicherung und Wiederherstellung](#11-datensicherung-und-wiederherstellung)
12. [Design und Sprache](#12-design-und-sprache)
13. [Tastenkürzel](#13-tastenkurzel)
14. [Häufige Fragen](#14-haufige-fragen)

Anhang: [A – Installation ohne Administratorrechte](#anhang-a-installation-ohne-administratorrechte) · [B – Windows](#anhang-b-windows) · [C – Speicherorte](#anhang-c-speicherorte) · [D – Für Entwickler](#anhang-d-fur-entwickler) · [E – Versionsverlauf](#anhang-e-versionsverlauf)

---

## 1. Installation

Einmal pro Rechner im **Terminal** ausführen (Linux Mint, Ubuntu, Debian):

```bash
wget -qO /tmp/hearthbook-setup.sh https://pr3mutos88.github.io/hearthbook/setup.sh
sudo bash /tmp/hearthbook-setup.sh
```

Das Skript richtet die Paketquelle von Hearthbook ein, prüft dabei den Signierschlüssel anhand seines Fingerprints und installiert die App. Falls Python 3 oder Tkinter fehlen, werden sie automatisch mitinstalliert. Wer das Skript vorher ansehen möchte: `less /tmp/hearthbook-setup.sh`.

Danach findest du **Hearthbook** im Anwendungsmenü unter **Büro** – oder du tippst im Menü einfach „Hearthbook“. Per Rechtsklick auf den Eintrag kannst du die App zu den **Favoriten** oder zur **Leiste** hinzufügen.

**Updates** kommen ab jetzt wie bei jedem anderen Programm über die **Aktualisierungsverwaltung** bzw. `sudo apt upgrade`. Ganz ohne Klick unter Linux Mint: `sudo mintupdate-automation upgrade enable`.

**Alternative ohne Paketquelle:** Auf der [Release-Seite](https://github.com/Pr3mutoS88/hearthbook/releases) gibt es die Datei [`hearthbook_all.deb`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/hearthbook_all.deb). Doppelklick → **Paket installieren** → Passwort eingeben. So installiert gibt es keine automatischen Updates.

**Aktualisieren:** Mit Paketquelle automatisch; sonst eine neuere `.deb`-Datei genauso installieren. Deine Daten bleiben immer erhalten.

**Deinstallieren:** In der *Anwendungsverwaltung* nach „Hearthbook“ suchen und **Entfernen** wählen. Deine Daten bleiben dabei erhalten (siehe [Anhang C](#anhang-c-speicherorte)). Die Paketquelle entfernst du mit `sudo rm /etc/apt/sources.list.d/hearthbook.sources /etc/apt/keyrings/hearthbook.asc`.

**Umstieg von „Haushaltsbuch Lokal“:** Bis Version 40.1 hieß die App „Haushaltsbuch Lokal“. Hearthbook ersetzt das alte Paket bei der Installation automatisch und übernimmt beim ersten Start alle Daten aus `~/.haushaltsbuch_lokal` nach `~/.hearthbook` – es geht nichts verloren, und der alte Pfad funktioniert als Verknüpfung weiter. Wurde die App früher aus einem Ordner gestartet (z. B. `Dokumente/haushaltsbuch`), kannst du diesen Ordner nach der Installation löschen. Erscheint die App danach doppelt im Menü, siehe [Häufige Fragen](#14-haufige-fragen).

---

## 2. Die Oberfläche im Überblick

![Die Oberfläche mit nummerierten Bereichen](handbuch_bilder/oberflaeche.png)

1. **Bereiche** – Übersicht, Monatswerte, Jahresverlauf, Fixkosten, Sparplan & Zinsen und Sparziele. Der aktive Bereich ist farbig markiert.
2. **Monat wählen** – mit ‹ und › blättern, einen Monat im Format `MM.JJJJ` eintippen (Eingabetaste) oder mit *Aktueller Monat* zurückspringen.
3. **Kennzahlen** – Einnahmen, Ausgaben, Saldo und Sparquote mit Veränderung zum Vormonat.
4. **Diagramm** – Einnahmen und Ausgaben, die Aufteilung der Einnahmen und – falls erfasst – die variablen Kosten nach Kategorie.
5. **Analyse & Tendenzen** – Vergleich zum Vormonat, Durchschnitt, Kostenstruktur und ein farbiger Hinweis.
6. **Anstehende Zahlungen** – Quartals- und Jahreszahlungen der nächsten 90 Tage und die nötige monatliche Rücklage.
7. **Profil** – zwischen getrennten Haushaltsbüchern wechseln und Profile verwalten.
8. **Datensicherung, Design, Sprache und Handbuch** – Sicherung einrichten, helles/dunkles Design umschalten, zwischen Deutsch und Englisch wechseln, dieses Handbuch öffnen.

Ganz unten steht, wo deine Datenbank liegt. Mit **Strg+1** bis **Strg+6** wechselst du direkt zwischen den Bereichen.

---

## 3. Erste Schritte

So richtest du Hearthbook in wenigen Minuten ein:

1. **Fixkosten eintragen** (Bereich *Fixkosten*) – alle regelmäßigen Zahlungen wie Miete, Strom, Versicherungen und Abos. Bei Quartals- und Jahreskosten den **Fälligkeitsmonat** wählen.
2. **Sparplan einstellen** (Bereich *Sparplan & Zinsen*) – monatliche Sparrate, investierten Anteil und Zinssatz eintragen und **Prognose berechnen**.
3. **Ersten Monat erfassen** (Bereich *Monatswerte*) – Einnahmen und variable Kosten eintragen und **Monatswerte speichern**.
4. **Auswerten** (Bereich *Übersicht*) – Kennzahlen, Diagramm und anstehende Zahlungen ansehen.
5. **Datensicherung einrichten** (Seitenleiste → *Datensicherung …*) – einen USB-Stick oder Cloud-Ordner als zusätzlichen Sicherungsort wählen.

Danach genügt es, einmal im Monat die Einnahmen und variablen Kosten einzutragen.

---

## 4. Übersicht

![Bereich Übersicht](handbuch_bilder/uebersicht.png)

Die Übersicht zeigt den gewählten Monat auf einen Blick.

- **Kennzahlen:** *Einnahmen* und *Ausgaben* mit der Veränderung zum Vormonat (grün = günstig, rot = ungünstig), *Saldo* (Überschuss oder Defizit) und *Sparquote* (Anteil der Einnahmen, der übrig bleibt).
- **Einnahmen und Ausgaben:** Die Balken vergleichen beide Summen. Darunter siehst du, wie sich die Einnahmen auf Fixkosten, variable Kosten und Überschuss aufteilen. Wurden die variablen Kosten aufgeschlüsselt, folgen die Kategorien; eine Differenz erscheint als „nicht zugeordnet“.
- **Analyse & Tendenzen:** Veränderung zum Vormonat, Durchschnitt der bis zu drei Vormonate und die Kostenstruktur. Der farbige Hinweis fasst den Monat zusammen.
- **Quartals- & Jahreszahlungen:** Was in den nächsten 90 Tagen ab heute fällig wird, und die **Rücklage pro Monat**, die du für diese größeren Posten zurücklegen solltest. Positionen ohne Fälligkeitsmonat werden gezählt, damit du sie ergänzen kannst.
- **Lückenanzeige:** Unter der Überschrift steht, bis zu welchem Monat alles erfasst ist, oder welche Monate noch fehlen.

> Ein Monat zählt erst als erfasst, wenn Einnahmen oder variable Kosten gespeichert sind. Reine Fixkosten fließen nicht in Durchschnitt und Vergleich ein.

---

## 5. Monatswerte

![Bereich Monatswerte](handbuch_bilder/monatswerte.png)

Hier erfasst du pro Monat zwei Summen – Einzelbuchungen sind nicht nötig.

1. **Monat** im Format `MM.JJJJ` eintragen (Eingabetaste lädt vorhandene Werte).
2. **Einnahmen gesamt** und **Variable Kosten** eintragen (z. B. `1.234,56` oder `1234,56`).
3. **Monatswerte speichern** (oder Eingabetaste).

**Fixkosten** und **Ausgaben gesamt** rechnet die App selbst aus: *Ausgaben gesamt = Fixkosten + variable Kosten*.

- **Vormonat übernehmen** trägt Einnahmen, variable Kosten und deren Aufteilung des Vormonats als Startwerte ein. Gespeichert wird erst mit *Monatswerte speichern*.
- **Monat laden** zeigt gespeicherte Werte; ein **Doppelklick** auf eine Zeile der Tabelle tut dasselbe.
- **Monat löschen** entfernt die Werte des eingetragenen Monats (mit Rückfrage).
- **CSV exportieren** speichert alle Monatswerte als Tabelle für Excel oder LibreOffice Calc.
- Monate mit **Defizit** sind in der Tabelle rot.

> Gespeicherte Monate behalten ihren damaligen Fixkostenanteil. Änderst du später die Fixkostenliste, bleibt die Vergangenheit unverändert.

### Variable Kosten aufschlüsseln (optional)

![Dialog Variable Kosten aufschlüsseln](handbuch_bilder/kategorien.png)

Mit **Variable Kosten aufschlüsseln …** verteilst du die variablen Kosten grob auf Kategorien – etwa Lebensmittel, Freizeit oder Kleidung. Die Summe wird live angezeigt und mit **Übernehmen** als variable Kosten eingetragen. Leere Felder zählen nicht. Weicht die Summe beim Speichern von den eingetragenen variablen Kosten ab, fragt die App nach.

---

## 6. Jahresverlauf

![Bereich Jahresverlauf](handbuch_bilder/jahresverlauf.png)

Der Jahresverlauf zeigt alle Monate eines Jahres nebeneinander.

- **Kennzahlen** für das Jahr: Summe der Einnahmen und Ausgaben, Saldo, Sparquote und Durchschnitt pro Monat.
- **Diagramm:** grüne und rote Balken für Einnahmen und Ausgaben. Die Markierung zeigt den Überschuss (blau) bzw. das Defizit (schwarz) – je höher, desto größer.
- **Tabelle** mit allen Monaten und einer Durchschnittszeile. Nicht erfasste Monate sind grau.
- **Jahr wechseln** mit ‹ und ›. Ein **Doppelklick** auf einen Monat öffnet ihn in der Übersicht.

---

## 7. Fixkosten

![Bereich Fixkosten](handbuch_bilder/fixkosten.png)

Hier pflegst du alle regelmäßigen Zahlungen. Die Liste ist nach **Bereichen** gruppiert (z. B. Wohnen, Mobilität, Versicherungen). Jede Bereichszeile zeigt die Anzahl der Positionen, die monatliche Zwischensumme und den Status. Mit dem kleinen Pfeil klappst du einen Bereich auf oder zu. Oben rechts steht die Summe aller aktiven Fixkosten pro Monat.

**Neue Position anlegen**

1. **Neue Position** klicken – oder eine Bereichszeile anklicken, dann ist der Bereich schon vorausgefüllt.
2. **Bezeichnung**, **Zahlbetrag** (der tatsächlich abgebuchte Betrag) und **Zahlungsintervall** eintragen.
3. Bei *Quartalsweise* oder *Jährlich* den **Fälligkeitsmonat** wählen (bei Quartalskosten der erste Zahlungsmonat im Jahr).
4. **Bereich** wählen oder einen neuen eintippen, dann **Speichern**.

**Bearbeiten:** Position anklicken, Werte ändern, **Speichern**.
**Pausieren:** **Aktiv / pausiert** – die Position bleibt erhalten, zählt aber nicht mit (grau).
**Löschen:** **Position löschen** oder die **Entf**-Taste (mit Rückfrage).

Quartalsbeträge werden für die Monatsrechnung durch 3 geteilt, Jahresbeträge durch 12 – so siehst du in der Spalte *Monatsanteil*, was eine Zahlung pro Monat kostet. Die Spalte *Fällig* zeigt Tag und Monate, z. B. „01. Jan/Apr/Jul/Okt“.

---

## 8. Sparplan & Zinsen

![Bereich Sparplan & Zinsen](handbuch_bilder/sparplan.png)

Die Prognose zeigt, wie sich dein frei verfügbares Guthaben entwickelt.

- **Monatliche Einzahlung** und **davon Investition**: Der investierte Teil (z. B. ein ETF-Sparplan) wird abgezogen; der Rest fließt ins frei verfügbare Guthaben.
- **Jährlicher Zinssatz**, **Startguthaben** und **Prognose** (1 bis 120 Monate).
- **Anbieter / Konto** (optional) erscheint in der Überschrift.
- **Prognose berechnen** (oder Eingabetaste) speichert die Werte und berechnet Endbestand, Zinsen und Einzahlungen.

> Der Jahreszins wird für jeden Monat durch 12 geteilt; die Einzahlung zählt ab Monatsbeginn. Gebühren, Steuern und Zinsänderungen sind nicht berücksichtigt – es ist eine Modellrechnung, keine Zusage.

---

## 9. Sparziele

![Bereich Sparziele](handbuch_bilder/sparziele.png)

Für jedes Ziel – Urlaub, Notgroschen, Anschaffung – trägst du ein:

- **Bezeichnung** und **Zielbetrag**,
- **Bereits gespart**,
- **Sparrate / Monat**,
- optional ein **Zieldatum** (`TT.MM.JJJJ`).

Die Spalte **Prognose** zeigt, wann das Ziel voraussichtlich erreicht ist, z. B. „ca. 06.2027“. Reicht die Sparrate bis zum Zieldatum nicht, ist das Ziel **rot** und die **nötige Rate** wird angezeigt. Erreichte Ziele sind **grün**.

**Einzahlung buchen …** erhöht den gesparten Betrag eines Ziels; ein negativer Betrag bucht eine Entnahme.

Oben steht, wie viel deines freien Sparplan-Betrags (Einzahlung minus Investition) durch die Sparraten bereits **verplant** ist. Ist mehr verplant als frei verfügbar, wird der Hinweis rot.

---

## 10. Profile

![Dialog Profile verwalten](handbuch_bilder/profile.png)

Mit Profilen führst du getrennte Haushaltsbücher – etwa für ein gemeinsames Konto. Jedes Profil hat eigene Monatswerte, Fixkosten, Sparplan-Einstellungen und Sparziele.

- **Profil wechseln:** unten in der Seitenleiste auswählen.
- **Profil anlegen:** *Profile verwalten* → Namen eintragen → **Profil anlegen**. Ist *Alle Daten des Vorlageprofils kopieren* angehakt, startet das neue Profil mit einer unabhängigen Kopie.
- **Umbenennen / löschen:** Profil in der Liste wählen und die passende Schaltfläche nutzen. Das Profil „Standard“ bleibt immer erhalten.

> Profile trennen die Daten, sind aber kein Passwortschutz.

---

## 11. Datensicherung und Wiederherstellung

![Dialog Datensicherung](handbuch_bilder/datensicherung.png)

**Automatisch beim Start:** Bei jedem Start legt die App eine Sicherung im Datenordner an. Die fünf neuesten bleiben erhalten.

**Zusätzlicher Sicherungsordner – empfohlen:** Eine Sicherung auf demselben Rechner schützt nicht vor einem Festplattenschaden. Richte deshalb einen zweiten Ort ein:

1. Seitenleiste → **Datensicherung …**
2. **Ordner wählen …** – z. B. auf einem USB-Stick, einer externen Festplatte oder in einem Cloud-Ordner.
3. **Beim Beenden automatisch in diesen Ordner sichern** angehakt lassen.

Ab jetzt entsteht dort bei jedem Beenden eine Datei `hearthbook-JJJJ-MM-TT.sqlite3` (eine pro Tag, die zehn neuesten bleiben). **Jetzt sichern** sichert sofort und prüft den Ordner. Ist der Ordner beim Beenden nicht erreichbar – etwa weil der USB-Stick fehlt –, wird das im Dialog angezeigt; das Beenden wird nie blockiert.

**Einmalig sichern unter …** speichert eine Sicherung an einem frei wählbaren Ort.

### Wiederherstellen

1. Hearthbook schließen.
2. Im Dateimanager mit **Strg+H** versteckte Ordner einblenden und `~/.hearthbook` öffnen.
3. Die Datei `hearthbook.sqlite3` zur Sicherheit umbenennen, z. B. in `hearthbook.sqlite3.alt`.
4. Die gewünschte Sicherungsdatei hierher kopieren und in **`hearthbook.sqlite3`** umbenennen.
5. Hearthbook starten.

---

## 12. Design und Sprache

![Dunkles Design](handbuch_bilder/dunkles_design.png)

Unten in der Seitenleiste schaltest du zwischen **hellem und dunklem Design** um. Die Wahl wird gespeichert und gilt beim nächsten Start weiter.

Darunter wechselst du die **Sprache** zwischen **Deutsch** und **English**. Die Oberfläche wird sofort neu aufgebaut; gespeicherte Daten bleiben unverändert, nur noch nicht gespeicherte Eingaben in Formularen gehen verloren. Auch Zahlen und Datumsangaben folgen der Sprache:

| | Deutsch | English |
|---|---|---|
| Betrag | 1.234,56 € | €1,234.56 |
| Datum | 31.12.2026 | 31/12/2026 |
| Monat | 10.2026 | 10/2026 |

Beträge und Daten werden in beiden Schreibweisen angenommen. Beim allerersten Start richtet sich die Sprache nach der Systemsprache. Das Handbuch öffnet sich in der gewählten Sprache.

---

## 13. Tastenkürzel

| Taste | Wirkung |
|---|---|
| Strg+1 … Strg+6 | Bereich wechseln (Übersicht … Sparziele) |
| Eingabetaste | im Formular speichern; im Monatsfeld den Monat laden |
| Entf | ausgewählte Fixkostenposition bzw. Sparziel löschen (mit Rückfrage) |
| Esc | Dialog schließen |
| Doppelklick | Monat bearbeiten (Monatswerte) bzw. in der Übersicht öffnen (Jahresverlauf) |

---

## 14. Häufige Fragen

**Die App steht doppelt im Menü oder es startet eine alte Version.**
Ein älterer, selbst angelegter Menüeintrag hat Vorrang. Im Dateimanager mit **Strg+H** versteckte Ordner einblenden und die Datei `~/.local/share/applications/haushaltsbuch.desktop` bzw. `hearthbook.desktop` löschen. Danach gilt der Eintrag des Pakets.

**Die Übersicht zeigt „noch keine Werte“, obwohl Fixkosten eingetragen sind.**
Fixkosten allein gelten nicht als erfasster Monat. Sobald Einnahmen oder variable Kosten gespeichert sind, zählt der Monat.

**Eine Quartals- oder Jahreszahlung fehlt bei den anstehenden Zahlungen.**
Im Bereich *Fixkosten* den Fälligkeitsmonat ergänzen. Angezeigt werden nur aktive Positionen der nächsten 90 Tage.

**Die Sicherung in den Ordner schlägt fehl.**
Der Ordner ist nicht erreichbar (USB-Stick nicht eingesteckt) oder nicht beschreibbar. Den letzten Fehler zeigt der Dialog *Datensicherung*; **Jetzt sichern** prüft den Ordner sofort.

**Kann ich Hearthbook auf einem zweiten Rechner nutzen?**
Ja: dort installieren und eine Sicherungsdatei wie unter [Wiederherstellen](#wiederherstellen) beschrieben einspielen. Gleichzeitiges Arbeiten auf zwei Rechnern über einen Cloud-Ordner wird nicht unterstützt.

**Die App startet nicht.**
Im Terminal `hearthbook` eingeben und die Meldung lesen. Fehlt Tkinter: `sudo apt install python3-tk`. Fehler nach dem Start werden in `~/.hearthbook/error.log` protokolliert.

---

## Anhang A: Installation ohne Administratorrechte

Wenn du kein Administrator-Passwort eingeben kannst, gibt es auf der [Release-Seite](https://github.com/Pr3mutoS88/hearthbook/releases) die Datei **[`Hearthbook.zip`](https://github.com/Pr3mutoS88/hearthbook/releases/latest/download/Hearthbook.zip)**:

1. Die ZIP-Datei entpacken.
2. Im entpackten Ordner per Rechtsklick **Im Terminal öffnen** und eingeben: `bash installieren.sh`
3. Die App wird nach `~/.local/share/hearthbook` kopiert und erscheint im Anwendungsmenü. Der entpackte Ordner kann danach gelöscht werden.

Entfernen mit `bash installieren.sh --deinstallieren` – die Daten bleiben erhalten. Voraussetzung ist Tkinter; fehlt es, nennt das Skript den Befehl `sudo apt install python3-tk`.

## Anhang B: Windows

1. Python 3 von [python.org](https://www.python.org/downloads/) installieren und dabei **„Add python.exe to PATH“** anhaken.
2. Die Datei `Hearthbook.zip` von der [Release-Seite](https://github.com/Pr3mutoS88/hearthbook/releases) an einen festen Ort entpacken, z. B. nach `Dokumente\Hearthbook`.
3. Doppelklick auf **`Hearthbook_starten.bat`**. Für den schnellen Zugriff eine Verknüpfung auf den Desktop legen.

Der Datenordner liegt unter Windows in `%USERPROFILE%\.hearthbook`.

## Anhang C: Speicherorte

| Was | Ort |
|---|---|
| Datenbank | `~/.hearthbook/hearthbook.sqlite3` |
| Automatische Sicherungen | `~/.hearthbook/backups/` |
| Design, Sprache und Sicherungsordner | `~/.hearthbook/settings.json` |
| Fehlerprotokoll | `~/.hearthbook/error.log` |
| Programm (Paket) | `/opt/hearthbook` |
| Programm (ohne Administratorrechte) | `~/.local/share/hearthbook` |

Der Ordner `.hearthbook` ist versteckt – im Dateimanager mit **Strg+H** einblenden. Beim Deinstallieren bleibt er erhalten; erst wenn du ihn selbst löschst, sind die Daten entfernt.

## Anhang D: Für Entwickler

Reines Python 3 (ab 3.8) mit Tkinter und SQLite, keine zusätzlichen Pakete. `hearthbook --version` gibt die Version aus.

```
hearthbook.py              Startdatei
hearthbook_app/            Programmcode
  app.py                      Hauptfenster, Navigation, Programmstart
  config.py                   Version, Speicherorte, Farbpalette, Bereiche
  theme.py                    Schrift, Farben, Bausteine (Karte, Tabelle)
  formatting.py               Zahlen-, Datums- und Monatsformate (Deutsch/Englisch)
  i18n.py, i18n_en.py         Sprachumschaltung und englische Texte
  finance.py                  Rechenfunktionen ohne Oberfläche
  database.py                 Schema, Migrationen, Auswertungen, Caches
  backup.py                   Sicherungen
  profiles.py                 Profilverwaltung
  pages/                      je Bereich ein Modul
tests/                        automatische Tests
werkzeuge/paket_bauen.py      baut .deb, ZIP und Handbücher (HTML/PDF)
werkzeuge/handbuch_screenshots.py  Abbildungen mit Beispieldaten
```

- **Tests:** `python3 -m unittest discover -s tests -v`
- **Quellcode:** [github.com/Pr3mutoS88/hearthbook](https://github.com/Pr3mutoS88/hearthbook) – Veröffentlichung siehe `RELEASING.md`.
- **Installationsdateien bauen:** `python3 werkzeuge/paket_bauen.py` (benötigt `dpkg-deb`; Pillow, markdown und Playwright sind optional für Symbole, HTML- und PDF-Handbuch).

## Anhang E: Versionsverlauf

- **40.2** – Neuer Name **Hearthbook** (vorher „Haushaltsbuch Lokal“), Daten werden automatisch übernommen; erste öffentliche Version auf GitHub; Installation über eine signierte Paketquelle mit automatischen Updates; Produktseite; englische Oberfläche mit Sprachumschalter und englisches Handbuch.
- **40.1** – Handbuch mit Abbildungen; Layout-Korrekturen für größere Schriften (Profile, Jahresverlauf, Sparziele, Kategorien); robustere Schriftwahl.
- **40** – Installationspaket (.deb) und Installationsskript; Handbuch aus der App aufrufbar; schnellere Auswertungen; Durchschnitt und Vormonatsvergleich ignorieren reine Fixkosten-Monate; neue Installationen starten ohne Beispieldaten.
- **39** – Fälligkeiten von Quartals-/Jahreskosten mit Rücklage; Jahresverlauf; Sparziele; Vormonat übernehmen; Kategorien für variable Kosten; zusätzlicher Sicherungsordner; Aufteilung in Module und Tests.
- **38** – Sparplan anbieterneutral mit optionalem Anbieterfeld.
- **37** – Fixkosten nach Bereichen gruppiert; vergangene Monate vor Änderungen geschützt.
- **36** – Neues Erscheinungsbild mit Seitenleiste, Kennzahl-Kacheln und hellem/dunklem Design.
- **33–35** – Automatische Sicherungen, Lückenanzeige, CSV-Export, Prüfungen zur Datenintegrität.
- **18–31** – Profile, deutsche Datums- und Betragsformate, Stabilisierung und Leistung.
- **4–17** – Monatswerte statt Einzelbuchungen, Fixkosten mit Intervallen, Linux-Menüeintrag.
