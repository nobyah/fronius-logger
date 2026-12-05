#!/usr/bin/env python3
"""Zeichnet die Echtzeitdaten eines Fronius Wechselrichters in eine SQLite-Datenbank auf.

Benötigt nur Python 3 (Standardbibliothek), keine zusätzlichen Pakete.
Konfiguration über Umgebungsvariablen (siehe Datei 'config'):
  FRONIUS_IP      IP-Adresse des Wechselrichters
  POLL_INTERVAL   Abfrageintervall in Sekunden (Standard: 30)
  DB_PATH         Pfad der SQLite-Datenbank
"""

import json
import os
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime

INVERTER_IP = os.environ.get("FRONIUS_IP", "192.168.1.50")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", "30"))
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "data", "solar.db"))

API_URL = f"http://{INVERTER_IP}/solar_api/v1/GetPowerFlowRealtimeData.fcgi"

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    p_pv INTEGER,
    p_grid INTEGER,
    p_load INTEGER,
    e_day REAL,
    e_year REAL,
    e_total REAL,
    inverter_p INTEGER,
    autonomy REAL,
    self_consumption REAL
);
CREATE INDEX IF NOT EXISTS idx_readings_ts ON readings (ts);
"""


def log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.executescript(SCHEMA)
    return conn


def fetch_json(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def read_inverter():
    data = fetch_json(API_URL)
    status = data.get("Head", {}).get("Status", {})
    if status.get("Code") != 0:
        raise RuntimeError(
            f"Wechselrichter meldet Status {status.get('Code')}: {status.get('Reason')}"
        )
    body = data.get("Body", {}).get("Data", {})
    site = body.get("Site", {})
    inverters = body.get("Inverters", {})
    return {
        "p_pv": site.get("P_PV"),
        "p_grid": site.get("P_Grid"),
        "p_load": site.get("P_Load"),
        "e_day": site.get("E_Day"),
        "e_year": site.get("E_Year"),
        "e_total": site.get("E_Total"),
        "inverter_p": sum(v.get("P") or 0 for v in inverters.values()) or None,
        "autonomy": site.get("rel_Autonomy"),
        "self_consumption": site.get("rel_SelfConsumption"),
    }


def insert(conn, row):
    conn.execute(
        "INSERT INTO readings (ts, p_pv, p_grid, p_load, e_day, e_year, e_total,"
        " inverter_p, autonomy, self_consumption)"
        " VALUES (:ts, :p_pv, :p_grid, :p_load, :e_day, :e_year, :e_total,"
        " :inverter_p, :autonomy, :self_consumption)",
        row,
    )
    conn.commit()


def main():
    log(f"Starte Aufzeichnung. Wechselrichter: {INVERTER_IP}, Intervall: {POLL_INTERVAL}s")
    log(f"Datenbank: {DB_PATH}")
    conn = get_db()
    errors = 0
    while True:
        try:
            row = read_inverter()
            row["ts"] = time.time()
            insert(conn, row)
            if errors:
                errors = 0
                log("Verbindung wiederhergestellt.")
            log(
                f"PV: {row['p_pv']} W | Netz: {row['p_grid']} W | "
                f"Last: {row['p_load']} W | Ertrag heute: {row['e_day']} Wh"
            )
        except Exception as exc:
            errors += 1
            if errors <= 3 or errors % 20 == 0:
                log(f"Fehler beim Abfragen von {INVERTER_IP}: {exc}")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Beendet.")
        sys.exit(0)
