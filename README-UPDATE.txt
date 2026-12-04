AKTIEN-SCANNER – UPDATE 2

Diese Version ergänzt den vorhandenen PWA-Prototyp um:
- scanner.py: erzeugt neben CSV nun scanner_results.json
- app.js: lädt beim Öffnen die JSON-Ergebnisse; wenn sie fehlen, bleiben Beispieldaten sichtbar
- .github/workflows/daily-scan.yml: GitHub Actions Workflow für einen werktäglichen Scan und Commit der Ergebnisse
- requirements.txt und universe.csv

WICHTIG: Solange der Workflow nicht eingerichtet und erfolgreich gelaufen ist, zeigt die App weiterhin Demo-Daten. Der erste Lauf kann manuell unter GitHub > Actions > Daily stock scan > Run workflow gestartet werden.

Der Workflow läuft geplant Mo-Fr um 21:30 UTC. Das entspricht in Deutschland 22:30 Uhr im Winter bzw. 23:30 Uhr im Sommer. Geplante GitHub-Actions-Läufe können verzögert starten.

Yahoo Finance via yfinance ist eine inoffizielle Datenquelle. Ergebnisse können fehlen oder fehlerhaft sein. Keine Anlageempfehlung, keine Orders, kein Backtest.
