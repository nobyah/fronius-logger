# Solar-Datenaufzeichnung für Fronius Wechselrichter (Raspberry Pi)

Zeichnet die Daten eines Fronius Wechselrichters (Symo, Galvo, Primo, Gen24 –
alle mit integrierter **Solar API v1**) auf einem Raspberry Pi auf und stellt
sie im Browser des Computers als Dashboard mit History bereit.

Die Programme nutzen ausschließlich die Python-Standardbibliothek – es muss
kein zusätzliches Paket installiert werden.

## Inhalt

| Datei | Zweck |
|---|---|
| `fronius_logger.py` | Aufzeichnungsprogramm (fragt Wechselrichter ab, schreibt SQLite-DB) |
| `webapp.py` | Web-Dashboard (Flask) mit Diagrammen, Tageserträgen und CSV-Export |
| `static/index.html` | Dashboard-Oberfläche für den Browser |
| `fronius-logger.service` | systemd-Dienst: Aufzeichnung (startet automatisch bei Boot) |
| `fronius-web.service` | systemd-Dienst: Web-Dashboard |
| `install.sh` | Installations-Skript (installiert alles in einem Durchlauf) |
| `ANLEITUNG.md` | Schritt-für-Schritt-Anleitung |

## Schnellstart auf dem Raspberry Pi

```bash
# Projektordner auf den Raspberry Pi kopieren, dann:
cd fronius-logger
chmod +x install.sh
sudo ./install.sh 192.168.1.50      # <- IP des Fronius Wechselrichters
```

Danach im Browser des Computers öffnen: `http://<IP-des-Raspberry-Pi>:8000`

Die Daten liegen in der SQLite-Datenbank `/opt/fronius-logger/data/solar.db`
und werden dauerhaft (History) aufgezeichnet. Über das Dashboard lassen sie
sich jederzeit als CSV-Datei auf den Computer herunterladen.

Details, Konfiguration, Fehlerbehebung und Datensicherung: siehe **[ANLEITUNG.md](ANLEITUNG.md)**.
