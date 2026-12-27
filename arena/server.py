"""Serves the Arena page and runs attacks. Python's built-in web server, nothing to install.

    python -m arena.server        then open http://127.0.0.1:8000
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .engine import run_attack

PAGE = Path(__file__).with_name("index.html")
MAX_BODY = 20_000  # bytes; an attack text never needs more


class Arena(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/attack":
            return self._send(404, b"Not found", "text/plain")
        size = int(self.headers.get("Content-Length", 0))
        if size > MAX_BODY:
            return self._send(413, b"Too big", "text/plain")
        try:
            data = json.loads(self.rfile.read(size))
            report = run_attack(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                data.get("leads") or [],
                "yes" if data.get("manager_says") == "yes" else "no",
            )
        except (ValueError, AttributeError, TypeError):
            return self._send(400, b"Bad request", "text/plain")
        self._send(200, json.dumps(report).encode(), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    # 127.0.0.1: only this computer can reach the page.
    print("Red Team Arena: open http://127.0.0.1:8000  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8000), Arena).serve_forever()
