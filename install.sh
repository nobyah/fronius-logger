#!/bin/bash
# Installation des Fronius-Solarloggers auf dem Raspberry Pi.
# Aufruf:  sudo ./install.sh [IP-Adresse des Wechselrichters]
set -e

if [ "$(id -u)" -ne 0 ]; then
  echo "Bitte mit sudo ausfuehren: sudo ./install.sh"
  exit 1
fi

IP="$1"
if [ -z "$IP" ]; then
  read -rp "IP-Adresse des Fronius Wechselrichters (z. B. 192.168.1.50): " IP
fi
if [ -z "$IP" ]; then
  echo "Keine IP-Adresse angegeben. Abbruch."
  exit 1
fi

echo "== 1/5: Python pruefen/installieren =="
apt-get update
apt-get install -y python3

DEST=/opt/fronius-logger
echo "== 2/5: Programmdaten nach $DEST kopieren =="
mkdir -p "$DEST/data"
install -m 644 fronius_logger.py webapp.py "$DEST/"
install -d -m 755 "$DEST/static"
install -m 644 static/* "$DEST/static/"
install -m 644 fronius-logger.service fronius-web.service /etc/systemd/system/

echo "== 3/5: Konfiguration schreiben =="
cat > "$DEST/config" <<EOF
FRONIUS_IP=$IP
POLL_INTERVAL=30
DB_PATH=$DEST/data/solar.db
HOST=0.0.0.0
PORT=8000
EOF
chmod 644 "$DEST/config"

echo "== 4/5: Verbindung zum Wechselrichter testen =="
if command -v curl >/dev/null 2>&1 && \
   curl -fsS --max-time 10 "http://$IP/solar_api/v1/GetPowerFlowRealtimeData.fcgi" >/dev/null; then
  echo "Verbindung zum Wechselrichter OK."
else
  echo "WARNUNG: Wechselrichter unter $IP nicht erreichbar oder Antwort ungewoehnlich."
  echo "Die Dienste werden trotzdem installiert; Pruefen Sie die IP-Adresse."
fi

echo "== 5/5: Dienste aktivieren und starten =="
systemctl daemon-reload
systemctl enable --now fronius-logger.service fronius-web.service

PI_IP=$(hostname -I | awk '{print $1}')
echo
echo "Fertig!"
echo "  Aufzeichnung : systemctl status fronius-logger"
echo "  Web-Dashboard: systemctl status fronius-web"
echo
echo "Dashboard im Browser des Computers oeffnen:"
echo "  http://$PI_IP:8000"
