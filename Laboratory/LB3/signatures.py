"""Educational RSA signature of an explicitly tagged SHORT digest."""
from hashlib import sha256
from hmac import compare_digest
from hash_core import digest

# DER DigestInfo prefix for SHA-256 (PKCS#1 v1.5 encoding).
PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def digest_message(data: bytes, bits: int) -> bytes:
    return f"LB3-toy-hash:{bits}:{digest(data, bits)}".encode("ascii")


def encoded_message(data: bytes, bits: int, size: int) -> bytes:
    payload = PREFIX + sha256(digest_message(data, bits)).digest()
    padding = size - len(payload) - 3
    if padding < 8:
        raise ValueError("Замалий ключ RSA.")
    return b"\x00\x01" + b"\xff" * padding + b"\x00" + payload


def sign(data: bytes, bits: int, private) -> bytes:
    size = (private.n.bit_length() + 7) // 8
    encoded = encoded_message(data, bits, size)
    return pow(int.from_bytes(encoded, "big"), private.d, private.n).to_bytes(size, "big")


def verify(data: bytes, bits: int, signature: bytes, public) -> bool:
    size = (public.n.bit_length() + 7) // 8
    if len(signature) != size:
        return False
    value = int.from_bytes(signature, "big")
    if value >= public.n:
        return False
    recovered = pow(value, public.e, public.n).to_bytes(size, "big")
    return compare_digest(recovered, encoded_message(data, bits, size))
