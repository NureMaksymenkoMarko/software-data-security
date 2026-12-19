import io
import json
import struct
import threading
import unittest
import zipfile
import zlib
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from hash_core import BITS, toy_hash, digest, avalanche
from sample_files import FORMATS, find_collision, make_file
from rsa_keys import generate_keys
from signatures import sign, verify
from server import make_server


class HashTests(unittest.TestCase):
    def test_determinism_and_size(self):
        for bits in BITS:
            value = digest(b"abc", bits)
            self.assertEqual(value, digest(b"abc", bits))
            self.assertEqual(len(value), bits)
            self.assertLess(toy_hash(b"abc", bits), 1 << bits)

    def test_nested_digest(self):
        for bits in BITS:
            self.assertEqual(digest(b"test", bits), digest(b"test", 8)[-bits:])

    def test_empty_and_invalid_size(self):
        self.assertEqual(len(digest(b"", 4)), 4)
        with self.assertRaises(ValueError):
            toy_hash(b"test", 3)

    def test_avalanche_exhaustive(self):
        for bits in BITS:
            value = avalanche(b"Hash function", bits)
            self.assertEqual(value.trials, 13 * 255)
            self.assertGreaterEqual(value.average_percent, 30)
            self.assertLess(value.passing, value.trials)


class CollisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = {ext: find_collision(ext) for ext in FORMATS}

    def test_all_file_collisions(self):
        for ext, (a, b, count) in self.samples.items():
            with self.subTest(ext=ext):
                self.assertNotEqual(a, b)
                self.assertGreater(count, 0)
                for n in BITS:
                    self.assertEqual(digest(a, n), digest(b, n))

    def test_docx_valid_and_modified(self):
        a, b, _ = self.samples["docx"]
        for value in (a, b):
            with zipfile.ZipFile(io.BytesIO(value)) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("word/document.xml", archive.namelist())
        with zipfile.ZipFile(io.BytesIO(a)) as first, zipfile.ZipFile(io.BytesIO(b)) as second:
            self.assertNotEqual(first.read("word/document.xml"), second.read("word/document.xml"))

    def test_python_valid_and_modified(self):
        a, b, _ = self.samples["py"]
        self.assertNotEqual(a, b)
        for value in (a, b):
            compile(value, "sample.py", "exec")

    def test_png_valid_and_modified(self):
        a, b, _ = self.samples["png"]
        pixels = []
        for value in (a, b):
            self.assertEqual(value[:8], b"\x89PNG\r\n\x1a\n")
            position = 8
            while position < len(value):
                size = struct.unpack(">I", value[position:position+4])[0]
                kind = value[position+4:position+8]
                data = value[position+8:position+8+size]
                crc = struct.unpack(">I", value[position+8+size:position+12+size])[0]
                self.assertEqual(crc, zlib.crc32(kind+data) & 0xFFFFFFFF)
                if kind == b"IDAT":
                    pixels.append(zlib.decompress(data))
                position += 12 + size
        self.assertEqual(len(pixels), 2)
        self.assertNotEqual(*pixels)


class SignatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys()

    def test_signature_and_tamper(self):
        a = make_file("py")
        sig = sign(a, 8, self.private)
        self.assertTrue(verify(a, 8, sig, self.public))
        self.assertFalse(verify(a, 8, sig[:-1], self.public))
        b = next(a + bytes([n]) for n in range(256) if digest(a+bytes([n])) != digest(a))
        self.assertFalse(verify(b, 8, sig, self.public))

    def test_short_digest_collision_preserves_signature(self):
        a, b, _ = find_collision("py")
        self.assertTrue(verify(b, 8, sign(a, 8, self.private), self.public))


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_page(self):
        with urlopen(self.url + "/") as response:
            self.assertEqual(response.status, 200)

    def test_binary_upload(self):
        input_data = make_file("png")
        request = Request(self.url + "/api/hash", data=input_data,
                          headers={"Content-Type": "application/octet-stream"})
        with urlopen(request) as response:
            answer = json.load(response)
        self.assertEqual(answer["bytes"], len(input_data))
        self.assertEqual(answer["digests"], {str(n): digest(input_data, n) for n in BITS})

    def test_reject_invalid_content_type(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(self.url + "/api/hash", data=b"test"))
        self.assertEqual(error.exception.code, 400)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
