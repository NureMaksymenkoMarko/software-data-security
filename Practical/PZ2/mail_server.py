import socketserver
import threading

MAILBOX = []
LOCK = threading.Lock()


class Connection(socketserver.StreamRequestHandler):
    def reply(self, text):
        self.wfile.write(text.encode("ascii") + b"\r\n")

    def read(self):
        return self.rfile.readline(65537)


class SMTPHandler(Connection):
    def handle(self):
        self.reply("220 Local SMTP server")

        while True:
            line = self.read()
            if not line:
                return

            command = line.decode("ascii", errors="replace").strip()
            verb = command.split(" ", 1)[0].upper()

            if verb in ("EHLO", "HELO", "MAIL", "RCPT", "RSET", "NOOP"):
                self.reply("250 OK")

            elif verb == "DATA":
                self.reply("354 End data with <CRLF>.<CRLF>")
                message = bytearray()

                while True:
                    part = self.read()

                    if not part:
                        return

                    if part == b".\r\n":
                        break

                    if part.startswith(b".."):
                        part = part[1:]

                    message.extend(part)

                    if len(message) > 1_000_000:
                        self.reply("552 Message too large")
                        return

                with LOCK:
                    MAILBOX.append(bytes(message))

                print("SMTP: encrypted email received", flush=True)
                self.reply("250 Message accepted")

            elif verb == "QUIT":
                self.reply("221 Goodbye")
                return

            else:
                self.reply("502 Command not implemented")


class POP3Handler(Connection):
    def handle(self):
        self.reply("+OK Local POP3 server")
        authenticated = False
        username = ""
        messages = []

        while True:
            line = self.read()
            if not line:
                return

            parts = line.decode("ascii", errors="replace").strip().split()
            if not parts:
                continue

            command = parts[0].upper()

            if command == "USER":
                username = parts[1] if len(parts) == 2 else ""
                self.reply("+OK")

            elif command == "PASS":
                if username == "demo" and parts[1:] == ["demo-only"]:
                    authenticated = True

                    with LOCK:
                        messages = list(MAILBOX)

                    self.reply("+OK Authenticated")
                else:
                    self.reply("-ERR Invalid credentials")

            elif command == "QUIT":
                self.reply("+OK Goodbye")
                return

            elif not authenticated:
                self.reply("-ERR Authentication required")

            elif command == "STAT":
                self.reply(
                    f"+OK {len(messages)} {sum(map(len, messages))}"
                )

            elif command == "RETR":
                try:
                    index = int(parts[1]) - 1

                    if not 0 <= index < len(messages):
                        raise IndexError

                    message = messages[index]
                except (IndexError, ValueError):
                    self.reply("-ERR Message not found")
                    continue

                self.reply(f"+OK {len(message)} octets")

                for item in message.splitlines():
                    if item.startswith(b"."):
                        item = b"." + item

                    self.wfile.write(item + b"\r\n")

                self.reply(".")
                print("POP3: encrypted email retrieved", flush=True)

            elif command == "NOOP":
                self.reply("+OK")

            else:
                self.reply("-ERR Command not implemented")


class LocalServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    with LocalServer(("127.0.0.1", 1025), SMTPHandler) as smtp:
        with LocalServer(("127.0.0.1", 1110), POP3Handler) as pop3:
            threading.Thread(
                target=smtp.serve_forever,
                daemon=True,
            ).start()

            print("Local mail server started")
            print("SMTP: 127.0.0.1:1025")
            print("POP3: 127.0.0.1:1110")
            print("Press Ctrl+C to stop")

            try:
                pop3.serve_forever()
            except KeyboardInterrupt:
                print("Server stopped")
            finally:
                smtp.shutdown()


if __name__ == "__main__":
    main()
