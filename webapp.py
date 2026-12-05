#!/usr/bin/env python3
"""Web-Dashboard für die aufgezeichneten Solardaten.

Benötigt nur Python 3 (Standardbibliothek), keine zusätzlichen Pakete.
Konfiguration über Umgebungsvariablen:
  DB_PATH   Pfad der SQLite-Datenbank (Standard: data/solar.db)
  HOST      Bind-Adresse (Standard: 0.0.0.0, erreichbar im ganzen Netzwerk)
  PORT      Port (Standard: 8000)
"""

import csv
import io
import json
import os
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("DB_PATH", str(BASE_DIR / "data" / "solar.db"))
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))

RANGES = {"24h": 24 * 3600, "7d": 7 * 86400, "30d": 30 * 86400}
MAX_POINTS = 800


def get_db():
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def send_json(handler, status, data):
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def latest():
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 1").fetchone()
        if row is None:
            return 503, {"ok": False, "error": "Noch keine Daten aufgezeichnet."}
        return 200, {"ok": True, "latest": dict(row)}
    finally:
        conn.close()


def history(args):
    key = args.get("range", ["24h"])[0]
    conn = get_db()
    try:
        if key in RANGES:
            rows = conn.execute(
                "SELECT * FROM readings WHERE ts >= ? ORDER BY ts",
                (time.time() - RANGES[key],),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM readings ORDER BY ts").fetchall()
        readings = [dict(r) for r in rows]
        step = max(1, len(readings) // MAX_POINTS)
        if step > 1:
            readings = readings[::step]
        return 200, {"ok": True, "range": key, "count": len(readings), "readings": readings}
    finally:
        conn.close()


def days():
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT date(ts, 'unixepoch', 'localtime') AS tag,"
            " MAX(e_day) AS ertrag_wh,"
            " MAX(p_pv) AS max_p_pv,"
            " AVG(NULLIF(p_pv, 0)) AS avg_p_pv"
            " FROM readings GROUP BY tag ORDER BY tag DESC LIMIT 60"
        ).fetchall()
        return 200, {"ok": True, "days": [dict(r) for r in rows]}
    finally:
        conn.close()


def export_csv():
    conn = get_db()
    try:
        rows = conn.execute("SELECT * FROM readings ORDER BY ts").fetchall()
    finally:
        conn.close()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Zeitstempel", "PV-Leistung(W)", "Netzleistung(W)", "Verbrauch(W)",
                     "Ertrag-Tag(Wh)", "Ertrag-Jahr(Wh)", "Ertrag-Gesamt(Wh)",
                     "Wechselrichter(W)", "Autarkie(%)", "Eigenverbrauch(%)"])
    for row in rows:
        data = dict(row)
        writer.writerow([
            data["ts"], data["p_pv"], data["p_grid"], data["p_load"],
            data["e_day"], data["e_year"], data["e_total"],
            data["inverter_p"], data["autonomy"], data["self_consumption"],
        ])
    return output.getvalue()


class RequestHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        path = urlparse(self.path).path
        args = parse_qs(urlparse(self.path).query)

        if path in ("/", "/index.html"):
            return self.send_file("index.html", "text/html; charset=utf-8")
        if path.startswith("/static/"):
            name = os.path.basename(path)
            return self.send_file(name, self.mimetype(name))

        try:
            if path == "/api/latest":
                status, data = latest()
                return send_json(self, status, data)
            if path == "/api/history":
                status, data = history(args)
                return send_json(self, status, data)
            if path == "/api/days":
                status, data = days()
                return send_json(self, status, data)
            if path == "/api/export.csv":
                body = export_csv().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition",
                                 "attachment; filename=solar-daten.csv")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
        except sqlite3.OperationalError as exc:
            return send_json(self, 503, {"ok": False, "error": f"Datenbank: {exc}"})
        except Exception as exc:
            return send_json(self, 500, {"ok": False, "error": str(exc)})

        self.send_error(404, "Nicht gefunden")

    def mimetype(self, name):
        return {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".png": "image/png",
            ".svg": "image/svg+xml",
            ".ico": "image/x-icon",
        }.get(os.path.splitext(name)[1], "application/octet-stream")

    def send_file(self, name, mimetype):
        file_path = BASE_DIR / "static" / name
        try:
            body = file_path.read_bytes()
        except OSError:
            return self.send_error(404, "Datei nicht gefunden")
        self.send_response(200)
        self.send_header("Content-Type", mimetype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    print(f"Web-Dashboard läuft auf http://{HOST}:{PORT} (DB: {DB_PATH})", flush=True)
    server.serve_forever()
