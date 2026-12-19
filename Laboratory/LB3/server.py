import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from hash_core import BITS, digest

ROOT = Path(__file__).resolve().parent / "web"
MAX_UPLOAD = 5 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type="application/json; charset=utf-8"):
        if isinstance(body, dict):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        pages = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/style.css": ("style.css", "text/css; charset=utf-8"),
                 "/app.js": ("app.js", "text/javascript; charset=utf-8")}
        if self.path not in pages:
            self.respond(404, {"error": "Ресурс не знайдено."})
            return
        file, content_type = pages[self.path]
        self.respond(200, (ROOT / file).read_bytes(), content_type)

    def do_POST(self):
        if self.path != "/api/hash":
            self.respond(404, {"error": "Ресурс не знайдено."})
            return
        try:
            if self.headers.get("Content-Type") != "application/octet-stream":
                raise ValueError
            size = int(self.headers.get("Content-Length", "-1"))
            if not 0 <= size <= MAX_UPLOAD:
                raise ValueError
            data = self.rfile.read(size)
            if len(data) != size:
                raise ValueError
            self.respond(200, {"bytes": len(data),
                               "digests": {str(bits): digest(data, bits) for bits in BITS}})
        except (ValueError, TypeError):
            self.respond(400, {"error": "Некоректний запит або файл більший за 5 МіБ."})


def make_server(port=8083):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8083)
    args = parser.parse_args()
    with make_server(args.port) as server:
        print(f"Hash server: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
