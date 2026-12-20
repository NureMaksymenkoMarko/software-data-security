"""Навчична інтеграція LiqPay API v7, лише тестовий режим."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import urllib.parse
import urllib.request

CHECKOUT = "https://www.liqpay.ua/api/3/checkout"
REQUEST = "https://www.liqpay.ua/api/request"

def encode(payload):
    return base64.b64encode(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()).decode()

def sign(data, key):
    return base64.b64encode(hashlib.sha3_256((key + data + key).encode()).digest()).decode()

def signed(payload, key):
    data = encode(payload)
    return {"data": data, "signature": sign(data, key)}

def verify(data, signature, key):
    if not isinstance(data, str) or not isinstance(signature, str) or not signature.isascii():
        raise ValueError("Некоректні поля підпису.")
    if not hmac.compare_digest(sign(data, key), signature):
        raise ValueError("Підпис не збігається.")
    try:
        result = json.loads(base64.b64decode(data, validate=True))
    except (ValueError, UnicodeError):
        raise ValueError("Некоректні дані платежу.") from None
    if not isinstance(result, dict):
        raise ValueError("Некоректний формат платежу.")
    return result

def legacy_sign(fields, key, callback=False):
    """Формула SHA-1 з методички (не використовується для актуального API)."""
    names = ["amount", "currency", "public_key", "order_id", "type", "description"]
    names += ["status", "transaction_id", "sender_phone"] if callback else ["result_url", "server_url"]
    raw = key + "".join(str(fields.get(n, "")) for n in names)
    return base64.b64encode(hashlib.sha1(raw.encode()).digest()).decode()

class Gateway:
    def __init__(self, mode="demo", public=None, private=None, result_url="", server_url=""):
        if mode not in ("demo","sandbox"):
            raise ValueError("Доступні лише demo і sandbox.")
        self.mode = mode
        if mode == "sandbox":
            if not (public and private and public.startswith("sandbox_") and private.startswith("sandbox_")):
                raise ValueError("Дозволено тільки тестові ключі LiqPay з префіксом sandbox_.")
        self.public = public if mode == "sandbox" else "local_demo"
        self.private = private if mode == "sandbox" else secrets.token_urlsafe(32)
        self.result_url = result_url
        self.server_url = server_url

    @classmethod
    def from_env(cls):
        return cls(os.getenv("PAYMENT_MODE","demo"), os.getenv("LIQPAY_PUBLIC_KEY"), os.getenv("LIQPAY_PRIVATE_KEY"),
                   os.getenv("LIQPAY_RESULT_URL",""),os.getenv("LIQPAY_SERVER_URL",""))

    def checkout(self, order):
        params = dict(version=7,public_key=self.public,action="pay",amount=f'{order["amount_cents"]//100}.{order["amount_cents"]%100:02d}',
                      currency=order["currency"],description=order["title"],order_id=order["id"],language="uk")
        if self.mode == "sandbox":
            if self.result_url: params["result_url"]=self.result_url
            if self.server_url: params["server_url"]=self.server_url
        return signed(params,self.private)

    def poll(self, order):
        if self.mode != "sandbox": raise ValueError("У локальній демонстрації використовуйте симулятор.")
        payload = signed(dict(version=7,action="status",public_key=self.public,order_id=order), self.private)
        request=urllib.request.Request(REQUEST, data=urllib.parse.urlencode(payload).encode(),
                                       headers={"Content-Type":"application/x-www-form-urlencoded"},method="POST")
        try:
            # Відповідь надходить безпосередньо від LiqPay через перевірений HTTPS.
            with urllib.request.urlopen(request,timeout=20) as response:
                value=json.loads(response.read(262144))
        except (OSError,ValueError) as exc:
            raise ValueError("Не вдалося отримати статус від LiqPay.") from exc
        if not isinstance(value,dict) or value.get("result")=="error":
            raise ValueError("LiqPay ще не підтвердив платіж або повернув помилку.")
        return value
