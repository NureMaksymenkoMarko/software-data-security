"""Local HTTP server for a textbook RSA demonstration."""
import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from rsa_core import generate_keys, parse_public, encrypt_text, decrypt_text

WEB = Path(__file__).resolve().parent / "web"
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/style.css": ("style.css", "text/css; charset=utf-8"),
         "/app.mjs": ("app.mjs", "text/javascript; charset=utf-8"),
         "/rsa.mjs": ("rsa.mjs", "text/javascript; charset=utf-8")}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data, kind="application/json; charset=utf-8"):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8") if isinstance(data, dict) else data
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/public-key":
            self.respond(200, {"publicKey": self.server.public.wire()})
        elif self.path in FILES:
            filename, kind = FILES[self.path]
            self.respond(200, (WEB / filename).read_bytes(), kind)
        else:
            self.respond(404, {"error": "Ресурс не знайдено."})

    def do_POST(self):
        if self.path != "/api/exchange":
            self.respond(404, {"error": "Ресурс не знайдено."})
            return
        try:
            if self.headers.get("Content-Type", "").split(";")[0].lower() != "application/json":
                raise ValueError("Очікується JSON.")
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 20000:
                raise ValueError("Недопустимий розмір запиту.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or set(payload) != {"clientPublicKey", "ciphertext"}:
                raise ValueError("Некоректна структура запиту.")
            client = parse_public(payload["clientPublicKey"])
            message = decrypt_text(payload["ciphertext"], self.server.private)
            # Echo the entire message using the client's public key.
            ciphertext = encrypt_text(message, client)
            print(f"RSA exchange OK: {len(message.encode('utf-8'))} bytes; response encrypted", flush=True)
            self.respond(200, {"ciphertext": ciphertext, "status": "OK"})
        except (ValueError, TypeError, UnicodeError):
            self.respond(400, {"error": "Запит або шифротекст некоректний."})


def make_server(port=8082):
    public, private = generate_keys()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.public, server.private = public, private
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8082)
    args = parser.parse_args()
    print("Generating server RSA keys...", flush=True)
    with make_server(args.port) as server:
        print(f"RSA server: http://127.0.0.1:{server.server_port}", flush=True)
        print("2048-bit server key; educational textbook RSA only.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
