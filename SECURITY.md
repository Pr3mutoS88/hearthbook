# Sicherheit

## Sicherheitslücke melden

Bitte **kein** öffentliches Issue für Sicherheitsprobleme anlegen, sondern die private
Meldefunktion von GitHub nutzen: **Security → Report a vulnerability** in diesem Repository.

## Unterstützte Versionen

Nur die jeweils neueste Version erhält Korrekturen.

## Sicherheitsmodell in Kürze

- Die App baut keine Netzwerkverbindungen auf und lädt nichts nach.
- Alle Daten liegen lokal in `~/.hearthbook/` (SQLite, nicht verschlüsselt).
  Wer Zugriff auf das Benutzerkonto hat, kann die Daten lesen – wie bei jeder lokalen Datei.
- Beim Start wird vor jeder möglichen Änderung eine Sicherung angelegt; Datenbankänderungen
  laufen in Transaktionen.
- Updates über die Paketquelle sind signiert (ed25519). `setup.sh` installiert nur den Schlüssel
  mit dem darin hinterlegten Fingerprint, und apt weist unsignierte oder veränderte Pakete zurück.
