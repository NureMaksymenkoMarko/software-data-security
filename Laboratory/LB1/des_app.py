"""Навчальна реалізація DES за FIPS 46-3 (не для захисту реальних даних)."""
import argparse


IP = (
    58,50,42,34,26,18,10,2,60,52,44,36,28,20,12,4,
    62,54,46,38,30,22,14,6,64,56,48,40,32,24,16,8,
    57,49,41,33,25,17,9,1,59,51,43,35,27,19,11,3,
    61,53,45,37,29,21,13,5,63,55,47,39,31,23,15,7,
)
IP_INV = (
    40,8,48,16,56,24,64,32,39,7,47,15,55,23,63,31,
    38,6,46,14,54,22,62,30,37,5,45,13,53,21,61,29,
    36,4,44,12,52,20,60,28,35,3,43,11,51,19,59,27,
    34,2,42,10,50,18,58,26,33,1,41,9,49,17,57,25,
)
E = (
    32,1,2,3,4,5,4,5,6,7,8,9,8,9,10,11,12,13,
    12,13,14,15,16,17,16,17,18,19,20,21,20,21,22,23,24,25,
    24,25,26,27,28,29,28,29,30,31,32,1,
)
P = (
    16,7,20,21,29,12,28,17,1,15,23,26,5,18,31,10,
    2,8,24,14,32,27,3,9,19,13,30,6,22,11,4,25,
)
PC1 = (
    57,49,41,33,25,17,9,1,58,50,42,34,26,18,
    10,2,59,51,43,35,27,19,11,3,60,52,44,36,
    63,55,47,39,31,23,15,7,62,54,46,38,30,22,
    14,6,61,53,45,37,29,21,13,5,28,20,12,4,
)
PC2 = (
    14,17,11,24,1,5,3,28,15,6,21,10,
    23,19,12,4,26,8,16,7,27,20,13,2,
    41,52,31,37,47,55,30,40,51,45,33,48,
    44,49,39,56,34,53,46,42,50,36,29,32,
)
SHIFTS = (1,1,2,2,2,2,2,2,1,2,2,2,2,2,2,1)
S_BOXES = (
    (
        (14,4,13,1,2,15,11,8,3,10,6,12,5,9,0,7),
        (0,15,7,4,14,2,13,1,10,6,12,11,9,5,3,8),
        (4,1,14,8,13,6,2,11,15,12,9,7,3,10,5,0),
        (15,12,8,2,4,9,1,7,5,11,3,14,10,0,6,13),
    ),
    (
        (15,1,8,14,6,11,3,4,9,7,2,13,12,0,5,10),
        (3,13,4,7,15,2,8,14,12,0,1,10,6,9,11,5),
        (0,14,7,11,10,4,13,1,5,8,12,6,9,3,2,15),
        (13,8,10,1,3,15,4,2,11,6,7,12,0,5,14,9),
    ),
    (
        (10,0,9,14,6,3,15,5,1,13,12,7,11,4,2,8),
        (13,7,0,9,3,4,6,10,2,8,5,14,12,11,15,1),
        (13,6,4,9,8,15,3,0,11,1,2,12,5,10,14,7),
        (1,10,13,0,6,9,8,7,4,15,14,3,11,5,2,12),
    ),
    (
        (7,13,14,3,0,6,9,10,1,2,8,5,11,12,4,15),
        (13,8,11,5,6,15,0,3,4,7,2,12,1,10,14,9),
        (10,6,9,0,12,11,7,13,15,1,3,14,5,2,8,4),
        (3,15,0,6,10,1,13,8,9,4,5,11,12,7,2,14),
    ),
    (
        (2,12,4,1,7,10,11,6,8,5,3,15,13,0,14,9),
        (14,11,2,12,4,7,13,1,5,0,15,10,3,9,8,6),
        (4,2,1,11,10,13,7,8,15,9,12,5,6,3,0,14),
        (11,8,12,7,1,14,2,13,6,15,0,9,10,4,5,3),
    ),
    (
        (12,1,10,15,9,2,6,8,0,13,3,4,14,7,5,11),
        (10,15,4,2,7,12,9,5,6,1,13,14,0,11,3,8),
        (9,14,15,5,2,8,12,3,7,0,4,10,1,13,11,6),
        (4,3,2,12,9,5,15,10,11,14,1,7,6,0,8,13),
    ),
    (
        (4,11,2,14,15,0,8,13,3,12,9,7,5,10,6,1),
        (13,0,11,7,4,9,1,10,14,3,5,12,2,15,8,6),
        (1,4,11,13,12,3,7,14,10,15,6,8,0,5,9,2),
        (6,11,13,8,1,4,10,7,9,5,0,15,14,2,3,12),
    ),
    (
        (13,2,8,4,6,15,11,1,10,9,3,14,5,0,12,7),
        (1,15,13,8,10,3,7,4,12,5,6,11,0,14,9,2),
        (7,11,4,1,9,12,14,2,0,6,10,13,15,3,5,8),
        (2,1,14,7,4,10,8,13,15,12,9,0,3,5,6,11),
    ),
)
WEAK_KEYS = (
    "0101010101010101", "FEFEFEFEFEFEFEFE",
    "E0E0E0E0F1F1F1F1", "1F1F1F1F0E0E0E0E",
)
SEMI_WEAK_KEYS = (
    "011F011F010E010E", "1F011F010E010E01",
    "01E001E001F101F1", "E001E001F101F101",
    "01FE01FE01FE01FE", "FE01FE01FE01FE01",
    "1FE01FE00EF10EF1", "E01FE01FF10EF10E",
    "1FFE1FFE0EFE0EFE", "FE1FFE1FFE0EFE0E",
    "E0FEE0FEF1FEF1FE", "FEE0FEE0FEF1FEF1",
)
MASK28 = (1 << 28) - 1
MASK32 = (1 << 32) - 1


def permute(x, table, bits):
    """Перестановка: позиції таблиць нумеруються зліва, починаючи з 1."""
    out = 0
    for p in table:
        out = (out << 1) | ((x >> (bits - p)) & 1)
    return out


# PC-1 відкидає біти парності: відхиляємо також усі їхні варіанти.
FORBIDDEN = {
    permute(int(k, 16), PC1, 64) for k in WEAK_KEYS + SEMI_WEAK_KEYS
}


def validate_key(key):
    if not isinstance(key, bytes) or len(key) != 8:
        raise ValueError("Ключ має складатися з 8 байтів (16 HEX символів).")
    if permute(int.from_bytes(key, "big"), PC1, 64) in FORBIDDEN:
        raise ValueError("Слабкий або напівслабкий ключ DES. Оберіть інший.")
    return key


def parse_key(text):
    text = text.strip()
    if len(text) != 16 or any(c not in "0123456789abcdefABCDEF" for c in text):
        raise ValueError("Введіть рівно 16 HEX символів ключа.")
    return validate_key(bytes.fromhex(text))


def subkeys(key):
    value = permute(int.from_bytes(validate_key(key), "big"), PC1, 64)
    c, d = value >> 28, value & MASK28
    keys = []
    for shift in SHIFTS:
        c = ((c << shift) | (c >> (28 - shift))) & MASK28
        d = ((d << shift) | (d >> (28 - shift))) & MASK28
        keys.append(permute((c << 28) | d, PC2, 56))
    return keys


def feistel(right, key):
    mixed = permute(right, E, 32) ^ key
    out = 0
    for i, sbox in enumerate(S_BOXES):
        six = (mixed >> (42 - 6 * i)) & 0x3F
        row = ((six & 0x20) >> 4) | (six & 1)
        col = (six >> 1) & 0xF
        out = (out << 4) | sbox[row][col]
    return permute(out, P, 32)


def _block(data, keys):
    if len(data) != 8:
        raise ValueError("Блок DES має складатися з 8 байтів.")
    value = permute(int.from_bytes(data, "big"), IP, 64)
    left, right = value >> 32, value & MASK32
    for key in keys:
        left, right = right, left ^ feistel(right, key)
    value = permute((right << 32) | left, IP_INV, 64)
    return value.to_bytes(8, "big")


def block(data, key, decrypt=False):
    """Один блок без доповнення; підходить для контрольного вектора."""
    keys = subkeys(key)
    return _block(data, keys[::-1] if decrypt else keys)


def encrypt_text(text, key):
    keys = subkeys(key)
    data = text.encode("utf-8")
    count = 8 - len(data) % 8
    data += bytes([count]) * count
    return b"".join(_block(data[i:i+8], keys) for i in range(0, len(data), 8)).hex().upper()


def decrypt_text(ciphertext, key):
    keys = subkeys(key)[::-1]
    try:
        data = bytes.fromhex(ciphertext)
    except ValueError as exc:
        raise ValueError("Некоректний HEX-шифротекст.") from exc
    if not data or len(data) % 8:
        raise ValueError("Шифротекст має містити повні 8-байтові блоки.")
    plain = b"".join(_block(data[i:i+8], keys) for i in range(0, len(data), 8))
    count = plain[-1]
    if not 1 <= count <= 8 or plain[-count:] != bytes([count]) * count:
        raise ValueError("Некоректне доповнення PKCS#7 (можливо, неправильний ключ).")
    try:
        return plain[:-count].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Результат не є коректним UTF-8.") from exc


def demo():
    key = parse_key("133457799BBCDFF1")
    data = bytes.fromhex("0123456789ABCDEF")
    cipher = block(data, key)
    restored = block(cipher, key, decrypt=True)
    print("Key:       ", key.hex().upper())
    print("Plaintext: ", data.hex().upper())
    print("Ciphertext:", cipher.hex().upper())
    print("Expected:   85E813540F0AB405")
    print("Decrypted: ", restored.hex().upper())
    if cipher.hex().upper() != "85E813540F0AB405" or restored != data:
        raise RuntimeError("DES vector failed")
    text = "Привіт, DES!"
    encrypted = encrypt_text(text, key)
    print("UTF-8 original:", text)
    print("UTF-8 HEX:     ", encrypted)
    print("UTF-8 restored:", decrypt_text(encrypted, key))
    if decrypt_text(encrypted, key) != text:
        raise RuntimeError("UTF-8 roundtrip failed")
    try:
        parse_key("0101010101010101")
    except ValueError as exc:
        print("Weak key rejected:", exc)
    else:
        raise RuntimeError("Weak key accepted")
    print("RESULT: PASS")


def run_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox

    root = tk.Tk()
    root.title("DES — Лабораторна робота №1")
    root.geometry("900x680")
    root.minsize(650, 520)
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(3, weight=1)
    frame.rowconfigure(6, weight=1)
    ttk.Label(frame, text="DES", font=("Segoe UI", 24, "bold")).grid(row=0, sticky="w")
    keys = ttk.Frame(frame)
    keys.grid(row=1, sticky="ew", pady=(8, 12))
    keys.columnconfigure(1, weight=1)
    ttk.Label(keys, text="Ключ (16 HEX): ").grid(row=0, column=0)
    key = tk.StringVar(value="133457799BBCDFF1")
    ttk.Entry(keys, textvariable=key, font=("Consolas", 12)).grid(row=0, column=1, sticky="ew")
    ttk.Label(frame, text="Вхідний текст / HEX-шифротекст").grid(row=2, sticky="w")
    source = tk.Text(frame, height=6, wrap="word", font=("Consolas", 12))
    source.grid(row=3, sticky="nsew", pady=(3, 10))
    actions = ttk.Frame(frame)
    actions.grid(row=4, sticky="ew", pady=5)
    ttk.Label(frame, text="Результат").grid(row=5, sticky="w")
    result = tk.Text(frame, height=6, wrap="word", font=("Consolas", 12))
    result.grid(row=6, sticky="nsew", pady=(3, 10))
    status = tk.StringVar(value="Введіть повідомлення та ключ.")
    ttk.Label(frame, textvariable=status, wraplength=780).grid(row=7, sticky="w")
    ttk.Label(frame, text="Навчальна реалізація DES/ECB. Не для реальних конфіденційних даних.").grid(row=8, sticky="w", pady=(8, 0))

    def replace(widget, text):
        widget.delete("1.0", "end")
        widget.insert("1.0", text)

    def process(decrypt=False):
        try:
            action = decrypt_text if decrypt else encrypt_text
            value = action(source.get("1.0", "end-1c"), parse_key(key.get()))
            replace(result, value)
            status.set("Розшифровано." if decrypt else "Зашифровано. Результат у HEX.")
        except ValueError as exc:
            replace(result, "")
            status.set(str(exc))
            messagebox.showerror("Помилка", str(exc), parent=root)

    def copy_result():
        root.clipboard_clear()
        root.clipboard_append(result.get("1.0", "end-1c"))
        status.set("Результат скопійовано.")

    def paste_input():
        try:
            source.insert("insert", root.clipboard_get())
        except tk.TclError:
            status.set("Буфер обміну не містить тексту.")

    def clear():
        replace(source, "")
        replace(result, "")
        status.set("Поля очищено.")

    ttk.Button(actions, text="Зашифрувати", command=process).pack(side="left", padx=(0, 5))
    ttk.Button(actions, text="Розшифрувати", command=lambda: process(True)).pack(side="left", padx=5)
    ttk.Button(actions, text="Результат → ввід", command=lambda: replace(source, result.get("1.0", "end-1c"))).pack(side="left", padx=5)
    ttk.Button(actions, text="Копіювати", command=copy_result).pack(side="left", padx=5)
    ttk.Button(actions, text="Вставити", command=paste_input).pack(side="left", padx=5)
    ttk.Button(actions, text="Очистити", command=clear).pack(side="left", padx=5)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Навчальна реалізація DES")
    parser.add_argument("--demo", action="store_true", help="Перевірити контрольний вектор")
    args = parser.parse_args()
    if args.demo:
        demo()
    else:
        run_gui()
