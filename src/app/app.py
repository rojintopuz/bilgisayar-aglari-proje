"""Akıllı Kampüs portalı - web uygulaması (T06, Grup 4).

Aynı kod hem app1 hem app2 olarak çalışır. Hangisi olduğunu
INSTANCE_ID ortam değişkeninden öğrenir.
"""

import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INSTANCE_ID = os.environ.get("INSTANCE_ID", "bilinmiyor")
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, body):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Instance-Id", INSTANCE_ID)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "instance": INSTANCE_ID})
        elif self.path == "/":
            self._send_json(200, {
                "service": "Akıllı Kampüs Portalı (g04)",
                "instance": INSTANCE_ID,
            })
        else:
            self._send_json(404, {"error": "bulunamadı", "instance": INSTANCE_ID})


def stop(signum, frame):
    print(f"{INSTANCE_ID}: kapanma sinyali alındı, çıkılıyor", flush=True)
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"{INSTANCE_ID}: {PORT} portunda çalışıyor", flush=True)
    server.serve_forever()
