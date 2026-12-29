# Zen-Erweiterung: Entwurf

Stand: 29.12.2026, Zen 1.28b (Gecko 162).

## Ziel

Zen soll sich wie Arc verhalten: Plugins je Workspace, Tab-Wechsel mit Vorschau
nach letzter Nutzung, sichtbare Plugin-Leiste, sinnvoll sortierte Ctrl+T-Liste.
Sicher und mit möglichst wenig Pflege bei Zen-Updates.

## Verhalten

1. **Plugins je Workspace.** Arbeit (Container "Work"): 1Password. Uni und
   Privat (kein Container): Apple Passwörter. uBlock überall. Ein gesperrtes
   Plugin sieht weder Tabs noch Anfragen und führt keine Skripte auf Seiten aus.
2. **Tasten.** Option+Tab öffnet Zens eigene Vorschau-Übersicht nach letzter
   Nutzung, Ctrl+Tab wechselt zum nächsten Workspace. Shift kehrt um.
3. **Plugin-Leiste.** Kacheln unter der URL, nur die im Workspace erlaubten.
   Bestehende Essentials werden normale angepinnte Tabs.
4. **Ctrl+T.** Bei leerer Eingabe: offene Tabs nach letzter Nutzung, danach
   kürzlich geschlossene.

## Nicht-Ziele

Kein Zen-Fork, keine Änderung am App-Paket, keine Netzwerkzugriffe des Add-ons.

## Leitplanken

- Jede Funktion ist einzeln gekapselt. Fehlt eine interne Schnittstelle,
  schaltet sich nur diese Funktion ab, Zen läuft normal weiter.
- Ausnahme Trennung: Greift sie nicht, muss das sichtbar sein.
- Entwicklung und Tests nur in einem eigenen Testprofil.

## Ansätze

- **Kleines Add-on im Profil plus Zen-Einstellungen (gewählt).** Übersteht
  App-Updates. Preis: Signaturprüfung aus, Experiment-APIs an.
- Skriptlader im App-Paket: von Updates überschreibbar, verletzt die Signatur.
- Eigener Zen-Build: Nacharbeit bei jedem Update.
- Getrennte Firefox-Profile: harte Trennung, aber nicht in einem Fenster.

## Risiko, das zuerst geklärt wird

Zens Container-Isolation deckt Tabs und Anfragen ab, nicht die im Manifest
deklarierten Seitenskripte. Das Add-on muss diese auf Container beschränken.
Gelingt das nicht, wird vor dem Weiterbauen Rücksprache gehalten.
