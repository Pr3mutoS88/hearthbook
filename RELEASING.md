# Neue Version veröffentlichen

Releases laufen automatisch über GitHub Actions.

```
APP_VERSION in hearthbook_app/config.py erhöhen (z. B. 40.2 → 40.3)
Versionsverlauf in HANDBUCH.md und CHANGELOG.md ergänzen
        │  git push
        ▼
Release-Workflow: Tests → .deb, ZIP, Handbuch (HTML/PDF) bauen
        ├─► GitHub-Release v40.3: hearthbook_all.deb, Hearthbook.zip, Handbücher, SHA256SUMS.txt
        │   (Dateinamen ohne Version → releases/latest/download/<Datei> zeigt immer auf die neueste)
        └─► signierte Paketquelle + Produktseite auf GitHub Pages
        │
        ▼
alle eingerichteten Rechner: Aktualisierungsverwaltung / apt upgrade
```

- Ein Release entsteht nur, wenn es zur Version in `config.py` noch keinen Tag `v<Version>` gibt.
- Von Hand starten: `gh workflow run release.yml` (Actions → Release → Run workflow).
- Änderungen nur an der Produktseite (`scripts/site-template*.html`), an Abbildungen oder an `setup.sh`
  veröffentlicht der Workflow „Produktseite“ ohne neue App-Version.

## Vor jedem Release

- Paket testen: Neuinstallation, Update mit erhaltenen Daten, Programmstart.
- Nach Passwörtern, Schlüsseln, echten Daten und privaten Pfaden suchen – auch in Paketen und PDFs.
- Nach dem Release jeden Download-Link der Produktseite abrufen.

## Einmalige Einrichtung (bereits erledigt)

1. Signierschlüssel erzeugen und als Secret hinterlegen:

   ```bash
   export GNUPGHOME="$(mktemp -d)"
   gpg --batch --passphrase '' --quick-gen-key "Hearthbook Releases" ed25519 sign never
   gpg --armor --export-secret-keys > hearthbook-signierschluessel-PRIVAT.asc
   gh secret set APT_SIGNING_KEY < hearthbook-signierschluessel-PRIVAT.asc
   rm -rf "$GNUPGHOME"; unset GNUPGHOME
   ```

   Die Datei `hearthbook-signierschluessel-PRIVAT.asc` sicher aufbewahren (USB-Stick,
   Passwort-Manager) und vom Rechner löschen. Geht sie verloren, braucht es einen neuen
   Schlüssel – dann auf jedem Rechner das Einrichtungsskript erneut ausführen.

2. GitHub Pages auf „GitHub Actions“ stellen:
   `gh api -X POST repos/Pr3mutoS88/hearthbook/pages -f build_type=workflow`
