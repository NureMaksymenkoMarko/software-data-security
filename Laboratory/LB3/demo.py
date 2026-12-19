from pathlib import Path
from hashlib import sha256
from hash_core import BITS, digest, avalanche
from sample_files import generate_samples
from rsa_keys import generate_keys
from signatures import sign, verify

ROOT = Path(__file__).resolve().parent


def main():
    print("=== LB3: short hash and integrity ===")
    data = b"Hash function"
    for bits in BITS:
        result = avalanche(data, bits)
        print(f"{bits} bits: trials={result.trials}, average={result.average_percent:.2f}%, "
              f">=30%: {result.passing}/{result.trials}, min={result.minimum_percent:.1f}%")
    print("\n=== Automatic file collisions ===")
    for first, second, attempts in generate_samples(ROOT / "examples"):
        a, b = first.read_bytes(), second.read_bytes()
        print(f"{first.suffix}: attempts={attempts}, different bytes={a != b}")
        for bits in BITS:
            print(f"  {bits} bits: {digest(a, bits)} == {digest(b, bits)}")
        print(f"  SHA-256 differs: {sha256(a).digest() != sha256(b).digest()}")
        assert a != b and all(digest(a, n) == digest(b, n) for n in BITS)
    print("\n=== RSA signature of 8-bit digest ===")
    a = (ROOT / "examples/original.py").read_bytes()
    b = (ROOT / "examples/collision.py").read_bytes()
    public, private = generate_keys()
    signature = sign(a, 8, private)
    changed = next(a + bytes([n]) for n in range(256) if digest(a + bytes([n])) != digest(a))
    print(f"RSA modulus: {public.n.bit_length()} bits")
    print(f"Signature: {len(signature)} bytes")
    print(f"Original verifies: {verify(a, 8, signature, public)}")
    print(f"Different digest verifies: {verify(changed, 8, signature, public)}")
    print(f"Colliding file verifies: {verify(b, 8, signature, public)} (short hash limitation)")
    assert verify(a, 8, signature, public) and not verify(changed, 8, signature, public)
    assert verify(b, 8, signature, public)
    print("RESULT: PASS")


if __name__ == "__main__":
    main()
