"""RSA key generation reused from Laboratory/LB2; educational implementation."""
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

