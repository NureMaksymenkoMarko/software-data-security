"""Educational textbook RSA; never use this protocol for confidential data."""
from dataclasses import dataclass
from math import gcd
import secrets

E = 65537
KEY_BITS = 2048
MAX_BYTES = 4096
SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53)


def probable_prime(n, rounds=32):
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits):
    while True:
        n = secrets.randbits(bits) | (3 << (bits - 2)) | 1
        if gcd(n - 1, E) == 1 and probable_prime(n):
            return n


@dataclass(frozen=True)
class PublicKey:
    n: int
    e: int = E

    def wire(self):
        return {"n": format(self.n, "x"), "e": self.e}


@dataclass(frozen=True)
class PrivateKey:
    n: int
    d: int


def generate_keys():
    p, q = generate_prime(KEY_BITS // 2), generate_prime(KEY_BITS // 2)
    while p == q:
        q = generate_prime(KEY_BITS // 2)
    n = p * q
    phi = (p - 1) * (q - 1)
    d = pow(E, -1, phi)
    return PublicKey(n), PrivateKey(n, d)


def parse_public(value):
    if not isinstance(value, dict) or set(value) != {"n", "e"}:
        raise ValueError("Некоректний відкритий ключ.")
    n_hex = value["n"]
    if not isinstance(n_hex, str) or len(n_hex) != 512 or any(c not in "0123456789abcdef" for c in n_hex):
        raise ValueError("Модуль має бути 2048-бітовим HEX-числом.")
    n = int(n_hex, 16)
    if n.bit_length() != KEY_BITS or n % 2 == 0 or type(value["e"]) is not int or value["e"] != E:
        raise ValueError("Некоректні параметри ключа.")
    return PublicKey(n)


def encrypt_text(text, key):
    data = text.encode("utf-8")
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Введіть від 1 до 4096 байтів UTF-8.")
    # Marker 0x01 preserves leading zero bytes. This is NOT secure padding.
    size = (key.n.bit_length() - 1) // 8 - 1
    if size < 1:
        raise ValueError("Замалий модуль.")
    width = (key.n.bit_length() + 7) // 8 * 2
    return [
        format(pow(int.from_bytes(b"\x01" + data[i:i+size], "big"), key.e, key.n), f"0{width}x")
        for i in range(0, len(data), size)
    ]


def decrypt_text(blocks, key):
    size = (key.n.bit_length() - 1) // 8 - 1
    width = (key.n.bit_length() + 7) // 8 * 2
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= (MAX_BYTES + size - 1) // size:
        raise ValueError("Некоректна кількість блоків.")
    data = bytearray()
    for block in blocks:
        if not isinstance(block, str) or len(block) != width or any(c not in "0123456789abcdef" for c in block):
            raise ValueError("Некоректний HEX-блок.")
        c = int(block, 16)
        if not 0 <= c < key.n:
            raise ValueError("Шифроблок поза діапазоном.")
        m = pow(c, key.d, key.n)
        raw = m.to_bytes(max(1, (m.bit_length() + 7) // 8), "big")
        if not 2 <= len(raw) <= size + 1 or raw[0] != 1:
            raise ValueError("Некоректна структура відкритого блока.")
        data.extend(raw[1:])
    if len(data) > MAX_BYTES:
        raise ValueError("Повідомлення завелике.")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Некоректний UTF-8.") from exc
