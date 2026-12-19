import tkinter as tk
from tkinter import ttk, messagebox
import poplib
import smtplib

from otp_crypto import encrypt_message, decrypt_message
from mail_service import send_encrypted_mail, receive_encrypted_mail


class App(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("One-Time Pad — Безпека програм та даних")
        self.geometry("1000x800")
        self.minsize(800, 650)

        style = ttk.Style(self)
        style.theme_use("clam")

        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="One-Time Pad",
            font=("Segoe UI", 24, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Шифрування повідомлень методом одноразового блокнота",
        ).pack(anchor="w", pady=(0, 15))

        self.plaintext = self.create_field(
            container, "Вихідне повідомлення"
        )

        self.ciphertext = self.create_field(
            container, "Зашифроване повідомлення (Base64)"
        )

        self.key = self.create_field(
            container, "Одноразовий ключ (Base64)"
        )

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=8)

        buttons = [
            ("Зашифрувати", self.encrypt),
            ("Розшифрувати", self.decrypt),
            ("Копіювати шифротекст", lambda: self.copy(self.ciphertext)),
            ("Копіювати ключ", lambda: self.copy(self.key)),
            ("Вставити ключ", self.paste_key),
            ("Очистити", self.clear),
        ]

        for title, command in buttons:
            ttk.Button(
                actions,
                text=title,
                command=command,
            ).pack(side="left", padx=(0, 8))

        mail = ttk.LabelFrame(
            container,
            text="Електронна пошта",
            padding=10,
        )

        mail.pack(fill="x", pady=8)

        ttk.Label(
            mail,
            text="sender@example.test → receiver@example.test",
        ).pack(anchor="w", pady=(0, 8))

        mail_buttons = ttk.Frame(mail)
        mail_buttons.pack(fill="x")

        ttk.Button(
            mail_buttons,
            text="Надіслати зашифрований лист",
            command=self.send_mail,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            mail_buttons,
            text="Отримати зашифрований лист",
            command=self.receive_mail,
        ).pack(side="left")

        self.status = tk.StringVar(value="Готово до роботи.")

        ttk.Label(
            container,
            textvariable=self.status,
        ).pack(anchor="w", pady=6)

        ttk.Label(
            container,
            text="Навчальний застосунок. Не передавайте ключ разом із шифротекстом.",
            foreground="#ad5700",
        ).pack(anchor="w")

    def create_field(self, parent, title):
        frame = ttk.LabelFrame(parent, text=title, padding=6)
        frame.pack(fill="both", expand=True, pady=5)

        field = tk.Text(
            frame,
            height=4,
            wrap="word",
            font=("Consolas", 11),
        )

        field.pack(fill="both", expand=True)
        return field

    @staticmethod
    def read(field):
        return field.get("1.0", "end-1c")

    @staticmethod
    def replace(field, value):
        field.delete("1.0", "end")
        field.insert("1.0", value)

    def encrypt(self):
        try:
            result = encrypt_message(self.read(self.plaintext))

            self.replace(self.ciphertext, result.ciphertext)
            self.replace(self.key, result.key)

            self.status.set(
                "Повідомлення зашифровано. Створено новий ключ."
            )
        except ValueError as error:
            messagebox.showerror("Помилка", str(error))

    def decrypt(self):
        try:
            result = decrypt_message(
                self.read(self.ciphertext),
                self.read(self.key),
            )

            self.replace(self.plaintext, result)
            self.status.set("Повідомлення розшифровано.")
        except ValueError as error:
            messagebox.showerror("Помилка", str(error))

    def copy(self, field):
        self.clipboard_clear()
        self.clipboard_append(self.read(field))
        self.status.set("Скопійовано до буфера обміну.")

    def paste_key(self):
        try:
            self.replace(self.key, self.clipboard_get())
            self.status.set("Ключ вставлено.")
        except tk.TclError:
            messagebox.showerror("Помилка", "Буфер не містить тексту.")

    def clear(self):
        for field in (self.plaintext, self.ciphertext, self.key):
            self.replace(field, "")

        self.status.set("Поля очищено.")

    def send_mail(self):
        try:
            send_encrypted_mail(self.read(self.ciphertext))

            self.status.set(
                "Лист надіслано через SMTP. Ключ не передано."
            )

        except (ValueError, OSError, smtplib.SMTPException) as error:
            messagebox.showerror("Помилка SMTP", str(error))

    def receive_mail(self):
        try:
            ciphertext = receive_encrypted_mail()

            self.replace(self.plaintext, "")
            self.replace(self.key, "")
            self.replace(self.ciphertext, ciphertext)

            self.status.set(
                "Лист отримано через POP3. Вставте одноразовий ключ."
            )

        except (ValueError, OSError, poplib.error_proto) as error:
            messagebox.showerror("Помилка POP3", str(error))


if __name__ == "__main__":
    App().mainloop()

