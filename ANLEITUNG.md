# Anleitung: Solar-Daten des Fronius Wechselrichters aufzeichnen und im Browser anzeigen

Diese Anleitung beschreibt Schritt für Schritt, wie Sie auf einem Raspberry Pi
(Raspberry Pi OS / Debian) die Daten eines Fronius Wechselrichters aufzeichnen
und auf dem Computer im Internet-Browser anzeigen.

**Voraussetzungen:** Raspberry Pi mit Debian, beide Geräte im gleichen Netzwerk,
Sie können sich auf dem Raspberry Pi anmelden (direkt mit Tastatur/Monitor oder
per SSH von Ihrem Computer).

---

## 1. IP-Adresse des Fronius Wechselrichters herausfinden

Der Wechselrichter hat einen eigenen Webserver mit der **Solar API v1**
(Symo, Galvo, Primo, Symo GEN24 – bei Fronius ab ca. 2012 serienmäßig).

1. Finden Sie die IP-Adresse des Wechselrichters, z. B. über
   - die Anzeige am Wechselrichter: `SETUP → Netzwerk → Ethernet/Status`,
   - Ihren Router (Web-Oberfläche, Liste der Netzwerkgeräte, Name enthält oft „Fronius“),
   - oder das Fronius Solar.web-App-Menü.
2. Test am Computer: Öffnen Sie im Browser

   ```
   http://<IP-DES-WECHSELRICHTERS>/solar_api/v1/GetPowerFlowRealtimeData.fcgi
   ```

   Es muss eine JSON-Seite mit Werten wie `P_PV` (aktuelle PV-Leistung in Watt)
   und `E_Day` (Ertrag heute in Wh) erscheinen. Notieren Sie die IP-Adresse.

**Wichtig:** Weisen Sie dem Wechselrichter (und besser auch dem Raspberry Pi)
im Router eine **feste IP-Adresse** zu (DHCP-Reservierung), damit die Adresse
sich nicht ändert.

---

## 2. Projekt auf den Raspberry Pi kopieren

Kopieren Sie den Ordner `fronius-logger` auf den Raspberry Pi, z. B. per USB-Stick
oder von Ihrem Computer aus per SCP:

```bash
# vom Computer aus (Windows: in PowerShell, Mac/Linux im Terminal):
scp -r fronius-logger pi@<IP-DES-RASPBERRY-PI>:~
```

Alternativ direkt auf dem Raspberry Pi herunterladen, falls das Projekt in einem
Git-Repository liegt:

```bash
git clone <REPOSITORY-URL>
```

---

## 3. Installation mit einem Befehl

Auf dem Raspberry Pi:

```bash
cd fronius-logger
chmod +x install.sh
sudo ./install.sh <IP-DES-WECHSELRICHTERS>
```

Das Skript macht automatisch:

1. Stellt sicher, dass Python 3 installiert ist (auf Raspberry Pi OS/Debian
   ohnehin vorhanden; die Programme nutzen nur die Python-Standardbibliothek).
2. Kopiert die Programme nach `/opt/fronius-logger/`.
3. Erstellt die Konfigurationsdatei `/opt/fronius-logger/config` mit Ihrer
   Wechselrichter-IP.
4. Testet die Verbindung zum Wechselrichter.
5. Richtet die beiden Dienste als **Autostart-Dienste** (systemd) ein und startet sie.

Am Ende zeigt das Skript die Adresse des Dashboards an, z. B.
`http://192.168.1.100:8000`.

---

## 4. Dashboard auf dem Computer öffnen

Öffnen Sie im Browser (Chrome, Firefox, Edge, Safari …) auf dem Computer:

```
http://<IP-DES-RASPBERRY-PI>:8000
```

Die IP des Raspberry Pi steht in der Ausgabe des Installationsskripts
(`hostname -I` auf dem Pi zeigt sie ebenfalls).

Das Dashboard zeigt:

- **Aktuelle Werte:** PV-Leistung, Netzleistung (negativ = Einspeisung),
  Hausverbrauch, Ertrag heute/Jahr/gesamt. Aktualisierung alle 30 Sekunden.
- **Verlauf:** Leistungsdiagramm für die letzten 24 Stunden, 7 Tage, 30 Tage
  oder die gesamte aufgezeichnete History.
- **Tageserträge:** Tabelle mit Ertrag pro Tag und maximaler PV-Leistung.
- **CSV-Download:** Link „Daten als CSV herunterladen“ oben rechts – damit
  speichern Sie die komplette History als Datei auf Ihrem Computer
  (öffnbar in Excel/LibreOffice).

---

## 5. Wo werden die Daten gespeichert?

- **Hauptspeicher:** SQLite-Datenbank auf dem Raspberry Pi unter
  `/opt/fronius-logger/data/solar.db`.
  Die Aufzeichnung läuft dauerhaft (Standard: alle 30 Sekunden ein Messwert,
  ca. 2.880 Werte/Tag, einige MB pro Jahr – kein Platzproblem).
- **Kopie auf dem Computer:** über den CSV-Download im Dashboard, jederzeit
  manuell möglich. Das CSV enthält alle Messwerte inkl. Zeitstempel.

### Datensicherung (empfohlen)

Die Datenbank regelmäßig auf den Computer oder einen USB-Stick sichern, z. B.
vom Computer aus:

```bash
scp pi@<IP-DES-RASPBERRY-PI>:/opt/fronius-logger/data/solar.db solar-backup.db
```

Rückspielen: Datei nach `/opt/fronius-logger/data/solar.db` kopieren und
`sudo systemctl restart fronius-logger fronius-web` ausführen.

---

## 6. Die Programme im Überblick

| Datei (unter `/opt/fronius-logger/`) | Aufgabe |
|---|---|
| `fronius_logger.py` | Fragt den Wechselrichter zyklisch ab (`GetPowerFlowRealtimeData.fcgi`, Solar API v1) und schreibt jeden Messwert in die SQLite-Datenbank. Läuft als Dienst `fronius-logger`. |
| `webapp.py` | Webserver (Python-Standardbibliothek) mit dem Dashboard und den Datenschnittstellen (`/api/latest`, `/api/history`, `/api/days`, `/api/export.csv`). Läuft als Dienst `fronius-web`. |
| `static/index.html` | Die sichtbare Dashboard-Oberfläche (HTML/JavaScript, wird vom Browser geladen). |
| `config` | Einstellungen (Wechselrichter-IP, Abfrageintervall, Port …). |
| `data/solar.db` | Die aufgezeichneten Daten (SQLite). |

Dienste (systemd):

| Dienst | Befehle |
|---|---|
| Aufzeichnung | `systemctl status fronius-logger` / `restart` / `stop` / `start` |
| Web-Dashboard | `systemctl status fronius-web` / `restart` / `stop` / `start` |

Beide Dienste starten automatisch beim Einschalten des Raspberry Pi.

---

## 7. Einstellungen ändern

Konfigurationsdatei bearbeiten:

```bash
sudo nano /opt/fronius-logger/config
```

| Einstellung | Bedeutung | Standard |
|---|---|---|
| `FRONIUS_IP` | IP-Adresse des Wechselrichters | – |
| `POLL_INTERVAL` | Abfrageintervall in Sekunden | `30` |
| `PORT` | Port des Dashboards | `8000` |
| `DB_PATH` | Speicherort der Datenbank | `/opt/fronius-logger/data/solar.db` |

Nach Änderungen: `sudo systemctl restart fronius-logger fronius-web`.

Beispiel: feinere Aufzeichnung alle 10 Sekunden → `POLL_INTERVAL=10`.

---

## 8. Fehlerbehebung

| Problem | Lösung |
|---|---|
| Dashboard nicht erreichbar | Auf dem Pi prüfen: `systemctl status fronius-web`. IP prüfen: `hostname -I`. Gleiches Netzwerk (kein Gast-WLAN)? |
| „Keine aktuellen Daten“ im Dashboard | `systemctl status fronius-logger`, dann `journalctl -u fronius-logger -n 20`. Meist falsche Wechselrichter-IP → `config` korrigieren und Dienste neu starten. |
| Wechselrichter-URL liefert im Browser nichts | Firewall/Netzwerk prüfen; am Wechselrichter ggf. Benutzerverwaltung/„Basis-Zugang“ aktivieren (SETUP-Menü). |
| Port 8000 belegt | In `config` anderen `PORT` setzen und Dienste neu starten; Dashboard dann mit neuem Port aufrufen. |
| Uhrzeit falsch (verfälscht Verlauf) | Auf dem Pi Zeitzonen-/Zeitsynchronisation prüfen: `timedatectl`. |

---

## 9. Datenschutz-/Netzwerk-Hinweis

Das Dashboard ist nur innerhalb Ihres Heimnetzes erreichbar (der Raspberry Pi
lauscht im lokalen Netz, kein Router-Port-Forwarding eingerichtet). Bitte
öffnen Sie bewusst **keinen** Port im Router nach außen, wenn Sie das Dashboard
nicht aus dem Internet erreichbar machen wollen.
