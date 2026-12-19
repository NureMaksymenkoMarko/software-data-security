import base64

import pytest

from otp_crypto import encrypt_message, decrypt_message


@pytest.mark.parametrize("message", [
    "Hello, world!",
    "Привіт, Україно!",
    "Безпека програм та даних",
    "1234567890 !@#$%",
    "Encrypted message 🔐",
    "First line\nSecond line",
])
def test_roundtrip(message):
    result = encrypt_message(message)
    assert decrypt_message(result.ciphertext, result.key) == message


def test_key_length():
    message = "Привіт!"
    result = encrypt_message(message)

    assert len(base64.b64decode(result.key)) == len(
        message.encode("utf-8")
    )


def test_fresh_keys():
    first = encrypt_message("One-time pad example")
    second = encrypt_message("One-time pad example")

    assert first.key != second.key


def test_known_xor_vector(monkeypatch):
    monkeypatch.setattr(
        "otp_crypto.secrets.token_bytes",
        lambda size: b"\xff" * size,
    )

    result = encrypt_message("ABC")

    assert base64.b64decode(result.ciphertext) == b"\xbe\xbd\xbc"
    assert decrypt_message(result.ciphertext, result.key) == "ABC"


def test_empty_message():
    with pytest.raises(ValueError):
        encrypt_message("")


def test_invalid_key_length():
    result = encrypt_message("Hello")

    with pytest.raises(ValueError):
        decrypt_message(result.ciphertext, "YQ==")


def test_invalid_base64():
    with pytest.raises(ValueError):
        decrypt_message("%%%", "YQ==")
