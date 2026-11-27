# MCP für Roundnet Coach

Erweiterung für die bestehende Django-5.2-Anwendung (WSGI). Ein Endpoint `/mcp` mit vier Tools: `search_exercises`, `get_exercise`, `create_session`, `get_session`. Die vorhandenen Models, Views und URLs der Webseite bleiben bestehen. Der MCP-Zugriff folgt dem gemeinsamen Katalog des Coaching-Teams; kein Eigentümerfilter. Archivierte Übungen und Sessions werden nicht separat über MCP angeboten; bestehende Sessions können weiterhin Verweise auf inzwischen archivierte Übungen enthalten. Keine Kalendertermine, Updates oder Löschungen.

## 1. Dateien kopieren und installieren

Die Ordner `core`, `exercises`, `training_sessions` dieses ZIPs in die gleichnamigen Ordner des Repositorys kopieren (Dateien ergänzen, Ordner nicht ersetzen). `requirements-mcp.txt` ins Repository-Root kopieren. Im Projekt-Venv:

```bash
pip install -r requirements.txt -r requirements-mcp.txt
pip check
```

Das MCP-SDK bleibt bewusst auf Hauptversion 1, weil der Django-Adapter FastMCP-v1-Schnittstellen verwendet. Nach einem erfolgreichen Test den aufgelösten Paketstand für das Deployment festhalten.

## 2. settings.py ergänzen

In `roundnet_coach_platform/settings.py` nach der Definition von `INSTALLED_APPS` ergänzen:

```python
INSTALLED_APPS += [
    'rest_framework',
    'rest_framework.authtoken',
    'mcp_server',
]

DJANGO_MCP_GLOBAL_SERVER_CONFIG = {
    'name': 'Roundnet Coach',
    'instructions': (
        'Use existing exercise IDs from the shared catalog. '
        'Only create a training session when the user explicitly asks to save it.'
    ),
    'stateless': True,
}
DJANGO_MCP_GET_SERVER_INSTRUCTIONS_TOOL = False
DJANGO_MCP_AUTHENTICATION_CLASSES = [
    'core.mcp_security.MCPTokenAuthentication',
]
ROUNDNET_MCP_ALLOWED_ORIGINS = []
```

Die Bibliothek entdeckt `mcp.py` in den installierten Django Apps automatisch. Keine weiteren Importe in den AppConfig-Klassen.

**Vor Produktion:** Im öffentlichen Repository ist ein Platzhalter für `SECRET_KEY` sichtbar. Falls dieser auch produktiv aktiv ist, durch einen zufällig generierten geheimen Wert ersetzen (z. B. per Environment-Variable in der WSGI-Umgebung). Den Wert nicht ins Repository schreiben. HTTPS in PythonAnywhere erzwingen und produktiv `SESSION_COOKIE_SECURE = True` sowie `CSRF_COOKIE_SECURE = True` setzen. `DEBUG = False` beibehalten. Den tatsächlichen Host in `ALLOWED_HOSTS` begrenzen. Keine Tokens per Query-Parameter oder im Git speichern. Bei Rotation des Django-Secrets können bestehende Logins ungültig werden.

## 3. urls.py ergänzen

In `roundnet_coach_platform/urls.py` zu den Imports hinzufügen:

```python
from mcp_server.views import MCPServerStreamableHttpView
from core.mcp_security import MCPPermission, MCPTokenAuthentication
```

In `urlpatterns` ergänzen:

```python
path(
    'mcp',
    MCPServerStreamableHttpView.as_view(
        authentication_classes=[MCPTokenAuthentication],
        permission_classes=[MCPPermission],
    ),
    name='roundnet-mcp',
),
```

Nicht zusätzlich `include('mcp_server.urls')` registrieren: Die explizite Route erzwingt Token, aktive Coach-/Admin-Rolle und Origin-Prüfung. Native Clients senden normalerweise keinen Origin. Browser-Origins nur gezielt freigeben. Endpoint ohne abschließenden Slash.

## 4. Migrationen und Tests

Vor Deployment die Datenbank sichern. Im Projekt-Venv:

```bash
python manage.py migrate
python manage.py check
python manage.py mcp_inspect
python manage.py test core.test_mcp
```

Nur DRF-Token-Tabellen kommen hinzu; keine Änderungen an Exercise oder TrainingSession. Die Tests prüfen Filter, Pagination, Rollenprüfung im Tool, Session-Erstellung, Transaktions-Rollback, HTTP-Authentifizierung, Origin, Tool-Discovery und einen tatsächlichen MCP-Schreibaufruf auf der Testdatenbank.

Der Code wurde anhand der öffentlich sichtbaren Repository-Dateien erstellt und per Python-Syntaxprüfung geprüft. Ein echter Django-Testlauf war in der Erstellungsumgebung nicht möglich (kein Netzwerkzugriff im Container und fehlende Django-/MCP-Pakete). Die Tests oben sind deshalb vor dem Deployment zwingend auszuführen.

## 5. Token und PythonAnywhere

Für einen bestehenden aktiven Benutzer:

```bash
python manage.py drf_create_token DEIN_USERNAME
```

Im PythonAnywhere-Web-Tab Reload klicken (und HTTPS erzwingen). Verwende die bestehende virtuelle Umgebung. Der Endpoint lautet `https://DEINNAME.pythonanywhere.com/mcp`.

MCP Inspector lokal starten:

```bash
npx @modelcontextprotocol/inspector
```

Transport: Streamable HTTP. Header: `Authorization: Token DEIN_TOKEN` (nicht Bearer). Wenn der Client keinen eigenen Header setzen kann, funktioniert diese Authentifizierung nicht. OAuth für ChatGPT/Claude als separaten Ausbauschritt implementieren; das hier ist kein OAuth-Server.

Alternativ direkter Test der Tool-Discovery (Shell, Token nicht in die History kopieren):

```bash
read -rs MCP_TOKEN; echo
curl -sS 'https://DEINNAME.pythonanywhere.com/mcp' \
  -H "Authorization: Token $MCP_TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
unset MCP_TOKEN
```

## 6. Tool-Beispiele

Suche: `search_exercises({"focus_theme":"Defence","difficulty":3,"player_count":"4"})`. `player_count` ist die Gruppengröße pro Übung, nicht die gesamte Trainingsgruppe. Die Suche liefert `next_offset` zur Pagination.

`get_exercise({"exercise_id":12})` liefert u. a. Aufbau, Material, Ablauf und einen Link. IDs sind Beispiele, vorher suchen.

`create_session` akzeptiert folgende Argumente:

```json
{
  "title": "Defence & Setting",
  "goal": "Ruhige Defensive und präzise Sets",
  "items": [
    {"item_type":"free_block","title":"Warm-up","planned_duration_minutes":15},
    {"item_type":"exercise","exercise_id":12,"planned_duration_minutes":20},
    {"item_type":"exercise","exercise_id":24,"planned_duration_minutes":25},
    {"item_type":"free_block","title":"Freies Spiel","planned_duration_minutes":30}
  ]
}
```

Die IDs 12 und 24 sind Platzhalter. Ohne Dauer bei einer Übung gilt die Katalogdauer. Freie Blöcke benötigen Titel und Dauer. Die Session wird atomar mit Reihenfolge und Nutzerbezug gespeichert. Ergebnis enthält Session-ID, Gesamtdauer, Bausteine und URL. `get_session({"session_id":42})` liest die gespeicherte Vorlage aus.

**MVP-Grenze:** Kein persistenter Idempotency-Key, damit keine neue fachliche Tabelle nötig ist. Wiederholte erfolgreiche Create-Aufrufe können Duplikate anlegen. Nach einem Timeout nicht blind wiederholen; zunächst über die Website prüfen. Die Docstring-Anweisung an den Agenten ersetzt keine technische Bestätigung oder Idempotenz. Für produktive automatisierte Retries einen eindeutigen Request-Key pro Nutzer mit DB-Unique-Constraint ergänzen. Bei Bedarf kann später eine separate OAuth-Berechtigung für Schreibzugriffe ergänzt werden.
