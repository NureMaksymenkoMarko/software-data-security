"""Локальний сервер-посередник: зберігає відкриті ключі та шифротекст."""
import base64
import json
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STATIC = Path(__file__).parent / "static"
PORT = 8000
TTL = 120
MAX_USERS = 30

class Room:
    def __init__(self):
        self.users = {}
        self.lock = threading.Lock()
        self.last_packets = []

    def expire(self):
        now = time.monotonic()
        for token in list(self.users):
            if now - self.users[token]["seen"] > TTL:
                del self.users[token]

    def handle(self, action, data):
        with self.lock:
            self.expire()
            if action == "join":
                name, public = data.get("name"), data.get("public")
                if not isinstance(name, str) or not 1 <= len(name.strip()) <= 30:
                    raise ValueError("Введіть ім’я (1–30 символів).")
                if not isinstance(public, str) or not re.fullmatch(r"[0-9a-f]{1,512}", public):
                    raise ValueError("Некоректний відкритий ключ.")
                if len(self.users) >= MAX_USERS:
                    raise ValueError("Кімната заповнена.")
                if any(u["name"].casefold() == name.strip().casefold() for u in self.users.values()):
                    raise ValueError("Це ім’я вже зайняте.")
                token = secrets.token_urlsafe(32)
                uid = secrets.token_hex(8)
                self.users[token] = dict(id=uid, name=name.strip(), public=public,
                                         seen=time.monotonic(), inbox=[])
                return {"token": token, "id": uid}
            token = data.get("token")
            if not isinstance(token, str) or token not in self.users:
                raise ValueError("Сесію завершено. Увійдіть знову.")
            sender = self.users[token]
            sender["seen"] = time.monotonic()
            if action == "leave":
                del self.users[token]
                return {}
            if action == "poll":
                inbox = sender["inbox"][:]
                sender["inbox"].clear()
                return {"users": [{k: u[k] for k in ("id", "name", "public")}
                                  for u in self.users.values()],
                        "messages": inbox, "packets": self.last_packets[-8:]}
            if action == "send":
                envelopes = data.get("envelopes")
                if not isinstance(envelopes, list) or not 1 <= len(envelopes) < MAX_USERS:
                    raise ValueError("Немає отримувачів або некоректний пакет.")
                recipients = {u["id"]: u for u in self.users.values() if u is not sender}
                checked = []
                seen = set()
                for e in envelopes:
                    if not isinstance(e, dict) or set(e) != {"to", "iv", "ciphertext"}:
                        raise ValueError("Некоректний формат пакета.")
                    to = e["to"]
                    if not isinstance(to, str) or to not in recipients or to in seen:
                        raise ValueError("Склад учасників змінився. Спробуйте ще раз.")
                    seen.add(to)
                    try:
                        iv = base64.b64decode(e["iv"], validate=True)
                        cipher = base64.b64decode(e["ciphertext"], validate=True)
                    except (ValueError, TypeError):
                        raise ValueError("Некоректне кодування пакета.") from None
                    if len(iv) != 12 or not 16 <= len(cipher) <= 12016:
                        raise ValueError("Некоректний розмір пакета.")
                    checked.append((recipients[to], {**e, "from": sender["id"], "name": sender["name"],
                                                        "public": sender["public"]}))
                for recipient, packet in checked:
                    recipient["inbox"].append(packet)
                    self.last_packets.append({k: packet[k] for k in ("from", "to", "iv", "ciphertext")})
                self.last_packets = self.last_packets[-8:]
                return {"delivered": len(checked)}
            raise ValueError("Невідома дія.")

ROOM = Room()

class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload, content_type="application/json; charset=utf-8"):
        if isinstance(payload, dict):
            payload = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        files = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
                 "/app.js": ("app.js", "text/javascript"), "/crypto.mjs": ("crypto.mjs", "text/javascript")}
        item = files.get(urlsplit(self.path).path)
        if not item:
            self.respond(404, {"error": "Не знайдено"})
            return
        name, mime = item
        self.respond(200, (STATIC / name).read_bytes(), mime + "; charset=utf-8")

    def do_POST(self):
        try:
            path = urlsplit(self.path).path
            if not path.startswith("/api/"):
                raise ValueError("Невідома адреса.")
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 500000:
                raise ValueError("Некоректний розмір запиту.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Некоректний запит.")
            self.respond(200, ROOM.handle(path[5:], data))
        except (ValueError, UnicodeError) as exc:
            self.respond(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    print(f"ЛР №4: http://localhost:{PORT}", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nСервер зупинено.")
