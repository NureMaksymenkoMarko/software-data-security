import threading
import pytest

import mail_server
import mail_service

from otp_crypto import encrypt_message, decrypt_message
from email import policy
from email.parser import BytesParser


@pytest.fixture
def local_mail(monkeypatch):
    with mail_server.LOCK:
        mail_server.MAILBOX.clear()

    with mail_server.LocalServer(
        ("127.0.0.1", 0), mail_server.SMTPHandler
    ) as smtp:
        with mail_server.LocalServer(
            ("127.0.0.1", 0), mail_server.POP3Handler
        ) as pop3:

            monkeypatch.setattr(
                mail_service, "SMTP_PORT", smtp.server_address[1]
            )

            monkeypatch.setattr(
                mail_service, "POP3_PORT", pop3.server_address[1]
            )

            threads = [
                threading.Thread(
                    target=server.serve_forever, daemon=True
                )
                for server in (smtp, pop3)
            ]

            for thread in threads:
                thread.start()

            try:
                yield
            finally:
                smtp.shutdown()
                pop3.shutdown()

                for thread in threads:
                    thread.join()


def test_mail_roundtrip(local_mail):
    message = "Привіт, Україно!"
    result = encrypt_message(message)

    mail_service.send_encrypted_mail(result.ciphertext)

    received = mail_service.receive_encrypted_mail()

    assert received == result.ciphertext
    assert decrypt_message(received, result.key) == message


def test_mail_does_not_include_key(local_mail):
    result = encrypt_message("Secret message")

    mail_service.send_encrypted_mail(result.ciphertext)

    with mail_server.LOCK:
        raw = mail_server.MAILBOX[-1]

    message = BytesParser(policy=policy.default).parsebytes(raw)
    body = message.get_content().strip()

    assert body == "OTP1:" + result.ciphertext
    assert result.key not in body
    assert "Secret message" not in body


def test_empty_mailbox(local_mail):
    with pytest.raises(ValueError):
        mail_service.receive_encrypted_mail()


def test_latest_message(local_mail):
    first = encrypt_message("First")
    second = encrypt_message("Second")

    mail_service.send_encrypted_mail(first.ciphertext)
    mail_service.send_encrypted_mail(second.ciphertext)

    assert mail_service.receive_encrypted_mail() == second.ciphertext


@pytest.mark.parametrize("ciphertext", ["", "%%%"])
def test_invalid_ciphertext(ciphertext):
    with pytest.raises(ValueError):
        mail_service.send_encrypted_mail(ciphertext)
