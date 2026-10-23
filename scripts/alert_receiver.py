import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "outputs" / "alerts.jsonl"
LOG.parent.mkdir(parents=True, exist_ok=True)


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/alerts":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1_000_000:
                self.send_error(413)
                return
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
        except (ValueError, json.JSONDecodeError):
            self.send_error(400)
            return

        record = {
            "received_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        with LOG.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")

        for alert in payload.get("alerts", []):
            print(
                alert.get("status", "unknown").upper(),
                alert.get("labels", {}).get("alertname", "unknown"),
                flush=True,
            )
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8012), Receiver)
    print("Local alert receiver: 127.0.0.1:8012", flush=True)
    print("Notification log:", LOG, flush=True)
    server.serve_forever()
