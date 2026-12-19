"""Educational short hash; not suitable for security."""
from dataclasses import dataclass
from pathlib import Path

BITS = (2, 4, 8)
MASK = 0xFFFFFFFF


def toy_hash(data: bytes, bits: int = 8) -> int:
    if bits not in BITS:
        raise ValueError("Підтримуються лише 2, 4 та 8 бітів.")
    state = 0x811C9DC5
    for byte in data:
        state ^= byte
        state = (state * 0x01000193) & MASK
        state ^= state >> 13
    state ^= len(data) & MASK
    state ^= state >> 16
    state = (state * 0x85EBCA6B) & MASK
    state ^= state >> 13
    state = (state * 0xC2B2AE35) & MASK
    state ^= state >> 16
    return state & ((1 << bits) - 1)


def digest(data: bytes, bits: int = 8) -> str:
    return f"{toy_hash(data, bits):0{bits}b}"


def changed_bits(first: int, second: int) -> int:
    return (first ^ second).bit_count()


@dataclass(frozen=True)
class Avalanche:
    bits: int
    trials: int
    average_percent: float
    passing: int
    minimum_percent: float


def avalanche(data: bytes, bits: int) -> Avalanche:
    if not data:
        raise ValueError("Потрібне непорожнє повідомлення.")
    original = toy_hash(data, bits)
    total = passing = 0
    minimum = bits
    trials = 0
    # Exhaust all replacement byte values at every position.
    for position, old in enumerate(data):
        changed = bytearray(data)
        for value in range(256):
            if value == old:
                continue
            changed[position] = value
            distance = changed_bits(original, toy_hash(changed, bits))
            total += distance
            passing += distance * 100 >= 30 * bits
            minimum = min(minimum, distance)
            trials += 1
    return Avalanche(bits, trials, 100 * total / (trials * bits),
                     passing, 100 * minimum / bits)


def hash_file(path: Path, bits: int) -> str:
    return digest(path.read_bytes(), bits)
