from otp_crypto import encrypt_message, decrypt_message
from mail_service import send_encrypted_mail, receive_encrypted_mail

original = "Привіт! Перевірка захищеної електронної пошти."

result = encrypt_message(original)

print("Original:", original)
print("Encrypted:", result.ciphertext)

send_encrypted_mail(result.ciphertext)
print("SMTP: OK")

received = receive_encrypted_mail()
print("POP3: OK")
print("Received:", received)

restored = decrypt_message(received, result.key)
print("Decrypted:", restored)

assert received == result.ciphertext
assert restored == original

print("RESULT: PASS")
