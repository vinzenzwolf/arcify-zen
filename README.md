# Arcify Zen

Macht den [Zen Browser](https://zen-browser.app) ein Stück mehr wie Arc. Ein
kleines Add-on im Profil, kein Fork: Die App bleibt unverändert und bekommt
weiter ihre normalen Updates. Getestet mit Zen 1.28b auf macOS.

## Funktionen

- **Plugins je Workspace.** Zum Beispiel 1Password nur bei der Arbeit, Apple
  Passwörter nur privat. Ein gesperrtes Plugin führt dort keine Skripte aus und
  sieht weder Tabs noch Anfragen.
- **Plugin-Leiste.** Plugins liegen als Kacheln unter der URL, je Workspace nur
  die erlaubten. Bestehende Essentials werden einmalig normale angepinnte Tabs.
- **Ctrl+T.** Zeigt offene Tabs nach letzter Nutzung, darunter kürzlich
  geschlossene.
- **Tasten:**

| Taste | Wirkung |
|---|---|
| Option+Tab | Tab-Übersicht mit Vorschau, nach letzter Nutzung. Loslassen wechselt. |
| Ctrl+Tab | Nächster Workspace |
| mit Shift | jeweils rückwärts |

## Einrichten

1. In den Workspace wechseln, in den die Logo-Tabs (Essentials) sollen.
2. `about:config` öffnen und umstellen:
   - `xpinstall.signatures.required` auf `false`
   - `extensions.experiments.enabled` auf `true`
3. `about:addons` öffnen, Zahnrad, "Add-on aus Datei installieren",
   `dist/arcify-zen.xpi` wählen.
4. 1Password aus dem offiziellen Store installieren und anmelden.
5. Offene Seiten neu laden oder Zen neu starten.

Die zwei Schalter erlauben Add-ons ohne Mozilla-Signatur und mit vollem
Browserzugriff. Sie müssen so bleiben, solange Arcify Zen läuft. Deshalb Add-ons
nur aus dem offiziellen Store installieren.

## Regeln ändern

Startregeln: Gibt es einen Container namens "Work", läuft 1Password nur dort und
Apple Passwörter überall sonst. Alle anderen Plugins laufen überall.

`about:addons`, Arcify Zen, Einstellungen. Die Regeln gelten je Container:
Workspaces mit demselben Container teilen sich eine Spalte.
Maßgeblich ist der Container des Tabs, nicht der gerade sichtbare Workspace.

## Entfernen

Arcify Zen in `about:addons` entfernen und beide Schalter zurückstellen. Die
umgewandelten Logo-Tabs bleiben normale angepinnte Tabs.

## Nach einem Zen-Update

Fällt eine Funktion aus, steht das auf der Einstellungsseite. Beim Ausfall der
Plugin-Trennung erscheint zusätzlich eine Mitteilung.

## Aufbau

- `addon/api.js` startet das Add-on, `addon/content/main.sys.mjs` lädt jede
  Funktion einzeln. Bricht eine, laufen die anderen weiter.
- `isolation` trennt Plugins, `bar` ist die Leiste, `keys` die Tasten, `recent`
  die Ctrl+T-Liste.
- Das Add-on macht keine Netzwerkzugriffe.
- Hintergründe zu den Entscheidungen: [docs/entwurf.md](docs/entwurf.md)

## Entwickeln

Tests starten ein unsichtbares Zen mit Wegwerfprofil:

    python3 tests/test_isolation.py
    python3 tests/test_all.py bedienung
    python3 tests/test_all.py neustart
    python3 tests/test_ausfall.py nichts   # oder isolation, keys, bar, recent

Paket bauen:

    cd addon && zip -qr -X ../dist/arcify-zen.xpi . -x '.*'
