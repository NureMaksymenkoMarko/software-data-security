import json
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from rsa_core import (generate_keys, probable_prime, encrypt_text, decrypt_text,
                      parse_public)
from server import make_server


class RSATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys()

    def test_known_vector(self):
        self.assertEqual(pow(65, 17, 3233), 2790)
        self.assertEqual(pow(2790, 2753, 3233), 65)

    def test_prime_checks(self):
        self.assertTrue(probable_prime(7919))
        for value in (0, 1, 4, 9, 561, 1105):
            self.assertFalse(probable_prime(value))

    def test_key_bits(self):
        self.assertEqual(self.public.n.bit_length(), 2048)
        self.assertEqual(self.public.e, 65537)
        self.assertEqual(parse_public(self.public.wire()), self.public)

    def test_unicode(self):
        for message in ("Привіт, RSA! 🔐", "\x00first\x00", "\ufeff", "А" * 2048):
            with self.subTest(message=message[:10]):
                self.assertEqual(decrypt_text(encrypt_text(message, self.public), self.private), message)

    def test_limits(self):
        for message in ("", "x" * 4097):
            with self.assertRaises(ValueError):
                encrypt_text(message, self.public)

    def test_invalid_public(self):
        for value in ({}, {"n": "12", "e": 65537}, {"n": self.public.wire()["n"], "e": 3}):
            with self.assertRaises(ValueError):
                parse_public(value)

    def test_invalid_ciphertext(self):
        for value in ([], ["xyz"], ["0"*512], [format(self.public.n, "x")]):
            with self.assertRaises(ValueError):
                decrypt_text(value, self.private)


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.public, cls.private = generate_keys()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_web_page(self):
        with urlopen(self.url) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn(b"RSA", resp.read())

    def test_public_key_only(self):
        with urlopen(self.url + "/api/public-key") as resp:
            value = json.load(resp)
            self.assertEqual(set(value["publicKey"]), {"n", "e"})
            self.assertEqual(parse_public(value["publicKey"]), self.server.public)

    def test_encrypted_echo(self):
        message = "Перевірка RSA 🔐"
        value = {"clientPublicKey": self.public.wire(), "ciphertext": encrypt_text(message, self.server.public)}
        req = Request(self.url + "/api/exchange", json.dumps(value).encode(), {"Content-Type": "application/json"})
        with urlopen(req) as resp:
            response = json.load(resp)
            self.assertEqual(set(response), {"ciphertext", "status"})
            self.assertEqual(decrypt_text(response["ciphertext"], self.private), message)

    def test_bad_request(self):
        req = Request(self.url + "/api/exchange", b"{}", {"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as cm:
            urlopen(req)
        self.assertEqual(cm.exception.code, 400)
        cm.exception.close()


if __name__ == "__main__":
    unittest.main()
