# Übung 5 – Aufgabe 2 und 3

## Aufgabe 2: Test Coverage erweitern

### Vorgehen
Gemessen wurde mit `pytest-cov` (das Python-Gegenstück zu JaCoCo), zusätzlich mit Zweigabdeckung (`--cov-branch`), damit auch `if`-Zweige auffallen, die nie in beide Richtungen laufen. Bisher misst die CI nur den Ordner `meditrack/`; für diese Aufgabe wurde auch `frontend/` einbezogen, weil dort inzwischen fachlich wichtige Abläufe liegen (Messung erfassen, Alarm-Mail, Warnmeldung bestätigen). Mit `radon cc` wurden die komplexesten Funktionen ermittelt, um die Tests gezielt dort zu schreiben.

### Ergebnis

| | Vorher | Nachher |
|---|---|---|
| Anzahl Tests | 286 | 331 |
| `meditrack/` (wie in der CI, inkl. Zweige) | 96,7 % (nur Zeilen) | 98 % |
| `meditrack/` + `frontend/` (inkl. Zweige) | 90 % | 97 % |
| `frontend/app.py` (inkl. Zweige) | 76 % | 98 % |
| Vitaldaten-Fachlogik (Service, Modell, Prüfung, Repository) | 86–94 % | 100 % |

### Neue Tests (45)
- **`test_vitaldaten_service.py` (neu, 22 Tests):** fehlende Grenzwertregel, Werte genau auf der Grenze, Unter- und Überschreitung mit korrekt gemeldeter Grenze, keine Events bei ungültiger Messung, unbekannter Patient, chronologischer Verlauf, falscher Vitaltyp im Prüf-Service, Schweregrad genau an den Schwellen 5 %, 15 % und 30 %, identische Grenzen ohne Division durch null, Regel-Repository.
- **`test_grenzwertregel.py` (+7):** Grenzwertregel mit Vitaltyp und Einheit, ungültiger Vitaltyp, ungültige Einheit.
- **`test_vitalmessung.py` (+3):** Messung in der Zukunft, auch mit Zeitzone.
- **`test_frontend_backend.py` (+1):** unbekannter Vitaltyp.
- **`test_frontend_ui.py` (+12):** Alarm-Mail bei kritischem Wert (mit Attrappe statt echtem Mailserver), Fehler beim Mailversand, Warnmeldung bestätigen, Behandlung dokumentieren mit und ohne Maßnahme, Abmelden, unterschiedliche Passwörter bei der Registrierung, leere Zustände ohne Demodaten, Admin-Konto aus der Umgebung.

### Bewusst nicht abgedeckt
- Die abstrakten Methoden der Repository-Schnittstellen (nur `pass`, kein ausführbarer Code).
- `frontend/llm.py` (0 %): Die vorgeschlagenen Tests mit einer Attrappe der Claude-API wurden nicht übernommen.
- Drei kleine Stellen in `frontend/app.py`: SMTP-Login mit Benutzerkonto, Fehler beim Speichern einer Messung über das Formular, Patientenkonto ohne verknüpfte Akte.

### LLM-Einsatz
Das LLM (Claude Code) hat für die komplexen Stellen Grenzfälle vorgeschlagen. Übernommen wurden unter anderem Werte genau auf den Schwellen der Schweregrad-Einstufung, identische Grenzwerte (Division durch null), Zeitpunkte mit Zeitzone und ein nicht erreichbarer Mailserver. Nicht übernommen wurden Tests, die das Aussehen der Diagramme prüfen, weil sie bei jeder Designänderung brechen würden, ohne Fehler in der Logik zu finden.

---

## Aufgabe 3: Technische Schulden und Regelverletzungen

### Werkzeuge
SonarQube benötigt einen eigenen Server. Stattdessen wurden die gleichwertigen Python-Werkzeuge genutzt:

| Werkzeug | Prüft |
|---|---|
| `pylint` | Regelverletzungen und doppelten Code (`duplicate-code`) |
| `radon` | Komplexität (`cc`) und Wartbarkeitsindex (`mi`) |
| `pip list --outdated` | veraltete Abhängigkeiten |
| `pip-audit` | bekannte Sicherheitslücken in Abhängigkeiten |
| `flake8` | Stil (wie in der CI) |

### Kennzahlen
- **pylint:** 7,58/10 mit Standardeinstellungen, 9,41/10 mit der Projektregel (Zeilenlänge 127) und ohne Docstring-Pflicht.
- **flake8:** 0 Meldungen.
- **pip-audit:** keine bekannten Sicherheitslücken.
- **Doppelter Code:** pylint findet keine Duplikate ab 4 Zeilen.
- **Wartbarkeitsindex:** alle Dateien Note A; am schwächsten `frontend/app.py` (30,7) und `vitaldatenueberwachung/domain/model.py` (36,0).

### Technische Schulden nach Schweregrad

| Schwere | Bereich | Befund | Ort |
|---|---|---|---|
| **Hoch** | Fehlerbehandlung | `send_mail` fängt jede Ausnahme (`except Exception`) und gibt nur `False` zurück. Scheitert die Alarm-Mail, wird das nirgends protokolliert. | `frontend/app.py:61` |
| **Mittel** | Abhängigkeiten | `fastapi`, `pydantic` und `sqlalchemy` stehen in `requirements.txt`, werden aber nirgends mehr importiert (nur noch in `old/`). Sie werden in jedem CI-Lauf unnötig installiert. | `requirements.txt` |
| **Mittel** | Abhängigkeiten | Keine festen Versionen (nur `streamlit>=1.37`). Ein neues Release kann den Build ohne Codeänderung brechen. | beide `requirements.txt` |
| **Mittel** | Abhängigkeiten | `anthropic` wird in `llm.py` importiert, steht aber in keiner `requirements.txt`. Die KI-Funktion fehlt nach einer Neuinstallation. | `frontend/llm.py:33` |
| **Mittel** | Komplexität | `seite_patient` (Komplexität 18) und `seite_uebersicht` (14) sind die komplexesten Funktionen des Projekts. | `frontend/app.py` |
| **Mittel** | Struktur | `MeditrackBackend` bündelt 16 Attribute und viele Methoden für alle Bereiche (Fassade, die zur „God Class“ wächst). | `meditrack/backend.py` |
| **Mittel** | Struktur | `alle_patienten` greift direkt auf das interne Dictionary des In-Memory-Repositorys zu, weil die Schnittstelle keine Listenabfrage hat. Mit einer echten Datenbank bricht das. | `meditrack/backend.py:137` |
| **Niedrig** | Duplizierung | Die Rangfolge der Schweregrade steht doppelt. | `meditrack/backend.py:157`, `frontend/app.py:24` |
| **Niedrig** | Duplizierung | `_ist_endliche_zahl` steht in zwei Bereichen (bewusst, um die Bereiche nicht zu koppeln). | Alarm- und Vitaldaten-Modell |
| **Niedrig** | Lesbarkeit | Wildcard-Import (`from meditrack.backend import *`) verschleiert, was das Frontend tatsächlich nutzt. | `frontend/backend.py:2` |
| **Niedrig** | Altlasten | Der Ordner `old/` enthält die frühere FastAPI-App, die nicht mehr genutzt wird. | `old/` |
| **Niedrig** | Stil | fehlende Docstrings, `dict()` statt Literal, überflüssiges `pass` | verteilt |

### Veraltete Abhängigkeiten
Veraltet sind nur `fastapi` (0.163.1 → 0.165.2), `pydantic` (2.14.3 → 2.14.4) und `SQLAlchemy` (2.1.8 → 2.1.10), also genau die Pakete, die nicht mehr benutzt werden. Statt sie zu aktualisieren, sollten sie entfernt werden.

### Bewertung der Werkzeug- und LLM-Ergebnisse
- **Falsch-Positiv:** pylint meldet viermal `no-member` (`'str' has no 'minimum' member`) bei `VITALTYPEN`. Das ist falsch: Die Typangabe `dict[str, tuple[str, Grenzwertregel]]` stimmt, pylint erkennt nur das Entpacken des Tupels nicht. Die Tests belegen, dass der Code funktioniert.
- **Nicht übernommen:** `too-few-public-methods` bei Services mit nur einer Methode. Ein Service mit genau einer Aufgabe ist im DDD gewollt.
- **Nicht übernommen:** Den Wildcard-Import als „Hoch“ einzustufen. Er betrifft nur eine Zeile, die das Backend an das Frontend weiterreicht.

### Maßnahmen zur Reduktion (Vorschläge, nach Priorität)
1. **Alarm-Mail:** gezielt `smtplib.SMTPException` und `OSError` abfangen und den Fehler protokollieren bzw. in der Oberfläche anzeigen.
2. **Abhängigkeiten aufräumen:** `fastapi`, `pydantic` und `sqlalchemy` entfernen, `anthropic` als optionale Abhängigkeit aufnehmen, `pytest` nur in einer Datei führen.
3. **Versionen festlegen:** getestete Versionen eintragen (z. B. `streamlit==…`) und regelmäßig mit `pip list --outdated` und `pip-audit` prüfen, idealerweise als zusätzlichen CI-Schritt.
4. **Repository-Schnittstelle erweitern:** eine Methode `alle()` in `PatientenRepository`, damit das Backend nicht mehr auf interne Daten zugreift.
5. **Komplexität senken:** `seite_patient` in kleinere Funktionen teilen (Kennzahlen, Diagramm, Verlauf).
6. **Doppelte Rangfolge** an einer Stelle definieren (z. B. am Enum `Schweregrad`).
7. **CI:** auch `frontend/` in die Coverage-Messung aufnehmen.
8. **Altlasten:** `old/` entfernen, sobald das Team sie nicht mehr braucht.

### LLM-Einsatz
Die Werkzeugausgaben wurden mit dem LLM (Claude Code) besprochen. Es hat die Befunde nach Schweregrad eingeordnet, die Maßnahmen vorgeschlagen und dabei die `no-member`-Meldungen als Falsch-Positiv erkannt. Die Einordnung wurde gegen den Code geprüft; die Maßnahmen sind noch nicht umgesetzt.
