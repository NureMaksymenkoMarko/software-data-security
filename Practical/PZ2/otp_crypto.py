import base64
import binascii
import secrets
from dataclasses import dataclass

import onetimepad


@dataclass(frozen=True)
class EncryptionResult:
    ciphertext: str
    key: str


def _encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _decode(value: str) -> bytes:
    try:
        return base64.b64decode(value.strip(), validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("Invalid Base64 data") from error


def encrypt_message(message: str) -> EncryptionResult:
    if not message:
        raise ValueError("Message cannot be empty")

    plaintext = message.encode("utf-8")
    key = secrets.token_bytes(len(plaintext))

    encrypted = onetimepad.encrypt(
        plaintext.decode("latin-1"),
        key.decode("latin-1"),
    )

    encrypted_bytes = (
        bytes.fromhex(encrypted)
        .decode("utf-8")
        .encode("latin-1")
    )

    return EncryptionResult(
        ciphertext=_encode(encrypted_bytes),
        key=_encode(key),
    )


def decrypt_message(ciphertext: str, key: str) -> str:
    encrypted = _decode(ciphertext)
    key_bytes = _decode(key)

    if not encrypted:
        raise ValueError("Ciphertext cannot be empty")

    if len(encrypted) != len(key_bytes):
        raise ValueError("Key length must equal ciphertext length")

    armored = encrypted.decode("latin-1").encode("utf-8").hex()

    plaintext = onetimepad.decrypt(
        armored,
        key_bytes.decode("latin-1"),
    )

    try:
        return plaintext.encode("latin-1").decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Invalid decrypted UTF-8 data") from error
