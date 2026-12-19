"""Create valid DOCX, Python source and PNG files in the standard library."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import struct
import zlib
import zipfile

FORMATS = ("docx", "py", "png")

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def docx(text: str) -> bytes:
    document = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>' + escape(text) +
                '</w:t></w:r></w:p><w:sectPr/></w:body></w:document>')
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in (("[Content_Types].xml", CONTENT_TYPES),
                            ("_rels/.rels", RELS), ("word/document.xml", document)):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, value.encode("utf-8"))
    return stream.getvalue()


def chunk(kind: bytes, content: bytes) -> bytes:
    return struct.pack(">I", len(content)) + kind + content + struct.pack(
        ">I", zlib.crc32(kind + content) & 0xFFFFFFFF)


def png(nonce: int | None) -> bytes:
    width, height = 96, 64
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            color = (40, 100, 180) if nonce is None else (230, (nonce * 17) % 256, 60)
            raw.extend(color if x < 48 else (240, 240, 240))
    label = b"Comment\0" + (b"Original" if nonce is None else f"Modified {nonce}".encode())
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"tEXt", label) + chunk(b"IDAT", zlib.compress(raw)) +
            chunk(b"IEND", b""))


def make_file(extension: str, nonce: int | None = None) -> bytes:
    if extension == "docx":
        return docx("Початковий документ. ЛБ №3." if nonce is None else
                    f"Змінений документ. Варіант {nonce}. ЛБ №3.")
    if extension == "py":
        value = "Original source" if nonce is None else f"Modified source {nonce}"
        return f'print("{value}")\n'.encode("utf-8")
    if extension == "png":
        return png(nonce)
    raise ValueError("Непідтримуваний формат.")


def find_collision(extension: str, bits: int = 8, limit: int = 10000):
    from hash_core import toy_hash
    original = make_file(extension)
    target = toy_hash(original, bits)
    for attempt in range(1, limit + 1):
        candidate = make_file(extension, attempt)
        if candidate != original and toy_hash(candidate, bits) == target:
            return original, candidate, attempt
    raise RuntimeError("Колізію не знайдено в заданій кількості спроб.")


def generate_samples(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for extension in FORMATS:
        original, collision, attempts = find_collision(extension, 8)
        first = directory / f"original.{extension}"
        second = directory / f"collision.{extension}"
        first.write_bytes(original)
        second.write_bytes(collision)
        results.append((first, second, attempts))
    return results
