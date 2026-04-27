# Roundnet Coaching Platform

Interne Django-App für ein Coaching-Team im Roundnet-Verein.

## Enthaltene Funktionen

- Login-geschützte Plattform für Coaches und Admins
- Übungskatalog mit Filtern, Tags, Bildern und Änderungsverlauf
- Sessions mit geordneten Übungsbausteinen und freien Programmpunkten
- Kalenderansicht für Trainingseinheiten
- Wiederkehrende Trainingsserien mit automatischer Termin-Erzeugung
- Mehrere Coaches pro Einheit
- Regel: Trainingseinheiten dürfen nur von Ersteller:in oder Admin bearbeitet werden
- Selbst-Eintragung / Austragung als Coach für eine Einheit
- Saison-Auswertung: Anzahl durchgeführter Einheiten pro Coach
- Session-Snapshot bei abgeschlossenen Einheiten für historische Korrektheit
- Geschützte Bildauslieferung hinter Login

## Projektstruktur

- `accounts` – Custom User mit Rollen
- `core` – Dashboard, geschützte Medien, gemeinsame Logik
- `exercises` – Übungen, Tags, Änderungsverlauf
- `training_sessions` – Sessions und Session-Bausteine
- `planning` – Gruppen, Saisons, Serien, Trainingseinheiten
- `reporting` – Saison-Auswertung

## Schnellstart lokal

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_roundnet_basics
python manage.py createsuperuser
python manage.py runserver
```

Dann im Browser öffnen:

- App: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`

## Standard-Gruppen

Der Befehl

```bash
python manage.py seed_roundnet_basics
```

legt diese Gruppen an:

- Alle
- Leistungstraining

## Wichtige fachliche Regeln in der aktuellen Version

- Inhalte sind nur nach Login sichtbar.
- Alle eingeloggten Coaches können Übungen und Sessions sehen und bearbeiten.
- Trainingseinheiten und Trainingsserien können nur von Ersteller:in oder Admin bearbeitet werden.
- Coaches können sich trotzdem selbst zu Einheiten hinzufügen oder wieder entfernen.
- Eine Einheit zählt für die Auswertung nur dann, wenn der Status `durchgeführt` ist.
- Wenn eine Einheit auf `durchgeführt` gesetzt wird und eine Session verknüpft ist, wird ein Session-Snapshot gespeichert.
- Änderungen an einer Session verändern dadurch vergangene, bereits durchgeführte Einheiten nicht mehr rückwirkend.

## Deployment-Hinweise für PythonAnywhere

Für den Start ist die App auf SQLite konfiguriert. Für echtes Hosting auf PythonAnywhere solltest du in einem nächsten Schritt:

1. `SECRET_KEY` ersetzen
2. `DEBUG = False` setzen
3. `ALLOWED_HOSTS` auf deine Domain begrenzen
4. Datenbank auf MySQL umstellen
5. statische Dateien mit `collectstatic` ausliefern
6. geschützte Uploads weiterhin über Django-Views ausliefern

## Nächste sinnvolle Ausbaustufen

- bessere Formular-UX für Handy und Tablet
- Inline-Bearbeitung im Session-Builder
- feinere Admin- und Rollenverwaltung
- CSV-/Excel-Import
- Kalender mit Drag-and-drop
- Export / Abrechnungsansichten
- Benachrichtigungen per E-Mail
- Umstellung auf MySQL-Settings für PythonAnywhere
- Umgebungsvariablen statt hart codierter Settings

## Tests

```bash
python manage.py test
```

Aktuell enthalten:

- Login-Schutz der Übungsseiten
- Change-Log bei Übungsänderungen
- Bearbeitungsrechte für Trainingseinheiten
- Selbst-Eintragung / Austragung von Coaches
- Session-Snapshot bei abgeschlossenen Einheiten
