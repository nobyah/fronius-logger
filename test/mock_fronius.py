import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

STATE = {"p_pv": 2400, "e_day": 12300, "tick": 0}


def handler_factory():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/solar_api/v1/GetPowerFlowRealtimeData.fcgi"):
                STATE["tick"] += 1
                STATE["p_pv"] = 2000 + STATE["tick"] * 7
                STATE["e_day"] += 1
                body = {
                    "Head": {"Status": {"Code": 0, "Reason": "ok"}},
                    "Body": {
                        "Data": {
                            "Site": {
                                "Mode": "meter",
                                "P_PV": STATE["p_pv"],
                                "P_Grid": -300,
                                "P_Load": STATE["p_pv"] - 300,
                                "E_Day": STATE["e_day"],
                                "E_Year": 456000,
                                "E_Total": 9876543,
                                "Meter_Location": "grid",
                                "rel_Autonomy": 87.5,
                                "rel_SelfConsumption": 92.1,
                            },
                            "Inverters": {"1": {"DT": 1, "P": STATE["p_pv"]}},
                        }
                    },
                }
                payload = json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, *args):
            pass

    return Handler


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8066), handler_factory())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    while True:
        time.sleep(1)
