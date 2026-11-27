"""Mini serveur HTTP avec la bibliotheque standard Python, sans dependance externe.
L'essentiel du cours se concentre sur routes.py, pas sur les details du serveur.
"""
import json
import os
import signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from routes import dispatch
from services import manager


class Handler(BaseHTTPRequestHandler):
    def do_GET(self): self.respond()
    def do_POST(self): self.respond()
    def do_DELETE(self): self.respond()

    def respond(self):
        try:
            content_len = int(self.headers.get("Content-Length", "0"))
            if content_len > 4096 or content_len < 0:
                return self.send_result(413, {"error": "too_large", "message": "Corps trop volumineux"})
            data = None
            if content_len:
                if "application/json" not in self.headers.get("Content-Type", "").lower():
                    return self.send_result(415, {"error": "unsupported_media_type", "message": "JSON attendu"})
                try:
                    data = json.loads(self.rfile.read(content_len))
                except (ValueError, UnicodeDecodeError):
                    return self.send_result(400, {"error": "invalid_json", "message": "JSON invalide"})
            headers = {key.lower(): value for key, value in self.headers.items()}
            status, body, extra = dispatch(self.command, urlsplit(self.path).path, headers, data)
            self.send_result(status, body, extra)
        except Exception:
            self.log_error("Erreur interne dans l'API")
            self.send_result(500, {"error": "internal_error", "message": "Erreur interne"})

    def send_result(self, status, body, extra=None):
        raw = b"" if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        if body is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        for name, value in (extra or {}).items():
            self.send_header(name, value)
        self.end_headers()
        if raw:
            self.wfile.write(raw)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"API ouverte sur http://127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        manager.cleanup()
