import unittest

from des_app import (
    WEAK_KEYS, SEMI_WEAK_KEYS, block, decrypt_text, encrypt_text,
    parse_key, subkeys,
)


class DESTests(unittest.TestCase):
    def setUp(self):
        self.key = parse_key("133457799BBCDFF1")

    def test_standard_vector(self):
        self.assertEqual(block(bytes.fromhex("0123456789ABCDEF"), self.key).hex(),
                         "85e813540f0ab405")

    def test_standard_decryption(self):
        self.assertEqual(block(bytes.fromhex("85E813540F0AB405"), self.key, True).hex(),
                         "0123456789abcdef")

    def test_second_vector(self):
        self.assertEqual(block(bytes.fromhex("0000000000000000"),
                               parse_key("8001010101010101")).hex(), "95a8d72813daa94d")

    def test_key_schedule(self):
        keys = subkeys(self.key)
        self.assertEqual(len(keys), 16)
        self.assertEqual(keys[0], 0x1B02EFFC7072)
        self.assertEqual(keys[-1], 0xCB3D8B0E17F5)
        self.assertTrue(all(0 <= k < 2**48 for k in keys))

    def test_unicode_round_trip(self):
        for text in ("", "Привіт, DES!", "Hello", "12345678", "123456789",
                     "Рядок\n🔐", "A" * 100):
            with self.subTest(text=text):
                self.assertEqual(decrypt_text(encrypt_text(text, self.key), self.key), text)

    def test_pkcs7_block_lengths(self):
        for n in range(20):
            with self.subTest(n=n):
                self.assertEqual(len(bytes.fromhex(encrypt_text("A" * n, self.key))),
                                 (n // 8 + 1) * 8)

    def test_all_weak_keys_and_parity_variants(self):
        self.assertEqual((len(WEAK_KEYS), len(SEMI_WEAK_KEYS)), (4, 12))
        for raw in WEAK_KEYS + SEMI_WEAK_KEYS:
            # Усі 256 комбінацій бітів парності кожного ключа.
            key = bytes.fromhex(raw)
            for mask in range(256):
                alternate = bytes(byte ^ ((mask >> i) & 1) for i, byte in enumerate(key))
                with self.subTest(key=raw, mask=mask):
                    with self.assertRaises(ValueError):
                        parse_key(alternate.hex())

    def test_key_parity_does_not_change_cipher(self):
        data = b"12345678"
        alternate = bytes(x ^ 1 for x in self.key)
        self.assertEqual(block(data, alternate), block(data, self.key))

    def test_invalid_key_format(self):
        for key in ("", "123", "G" * 16, "0" * 15, "12 4567890ABCDEF"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    parse_key(key)

    def test_invalid_ciphertext(self):
        for value in ("", "not hex", "AA", "0"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decrypt_text(value, self.key)

    def test_invalid_padding(self):
        invalid = block(b"ABCDEFG\x00", self.key).hex()
        with self.assertRaises(ValueError):
            decrypt_text(invalid, self.key)

    def test_invalid_utf8(self):
        invalid = block(b"\xff" + b"\x07" * 7, self.key).hex()
        with self.assertRaises(ValueError):
            decrypt_text(invalid, self.key)

    def test_invalid_block_length(self):
        with self.assertRaises(ValueError):
            block(b"short", self.key)


if __name__ == "__main__":
    unittest.main()
