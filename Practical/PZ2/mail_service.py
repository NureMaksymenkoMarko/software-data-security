import base64
import smtplib
import poplib

from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate, make_msgid


HOST = "127.0.0.1"
SMTP_PORT = 1025
POP3_PORT = 1110

SENDER = "sender@example.test"
RECIPIENT = "receiver@example.test"

SUBJECT = "OTP encrypted message"


def validate_ciphertext(ciphertext):
    ciphertext = ciphertext.strip()

    if not ciphertext:
        raise ValueError("Empty ciphertext")

    base64.b64decode(ciphertext, validate=True)
    return ciphertext


def send_encrypted_mail(ciphertext):
    ciphertext = validate_ciphertext(ciphertext)

    message = EmailMessage()
    message["From"] = SENDER
    message["To"] = RECIPIENT
    message["Subject"] = SUBJECT
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid()
    message.set_content("OTP1:" + ciphertext)

    with smtplib.SMTP(HOST, SMTP_PORT, timeout=5) as client:
        client.send_message(message)


def receive_encrypted_mail():
    client = poplib.POP3(HOST, POP3_PORT, timeout=5)

    try:
        client.user("demo")
        client.pass_("demo-only")

        count, _ = client.stat()

        for number in range(count, 0, -1):
            _, lines, _ = client.retr(number)

            raw_message = b"\r\n".join(lines) + b"\r\n"

            message = BytesParser(
                policy=policy.default
            ).parsebytes(raw_message)

            if message["Subject"] != SUBJECT:
                continue

            if str(message["To"]) != RECIPIENT:
                continue

            body = message.get_body(
                preferencelist=("plain",)
            )

            if body is None:
                continue

            content = body.get_content().strip()

            if content.startswith("OTP1:"):
                return validate_ciphertext(content[5:])

        raise ValueError("No encrypted messages found")

    finally:
        try:
            client.quit()
        except (OSError, poplib.error_proto):
            client.close()
