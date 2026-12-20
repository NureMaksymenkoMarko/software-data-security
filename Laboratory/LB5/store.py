"""SQLite: замовлення, статуси, атомарна перевірка та ідемпотентність."""
import re
import sqlite3
import uuid
from decimal import Decimal, InvalidOperation
from contextlib import contextmanager

EVENTS = [
    {"id":"security","title":"Cyber Security Forum","category":"Кібербезпека","date":"23 січня 2027","amount_cents":45000,"description":"Захист даних, криптографія та безпека вебзастосунків."},
    {"id":"ai","title":"AI & Data Summit","category":"Штучний інтелект","date":"6 лютого 2027","amount_cents":59000,"description":"Прикладне машинне навчання та інженерія даних."},
    {"id":"web","title":"Web Engineering Days","category":"Веброзробка","date":"20 лютого 2027","amount_cents":39000,"description":"Архітектура вебсистем, API та якість програмного забезпечення."}
]
CATALOG={e["id"]:e for e in EVENTS}

class Store:
    def __init__(self,path):
        self.path=str(path)
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS orders (
              id TEXT PRIMARY KEY, event_id TEXT NOT NULL, title TEXT NOT NULL,
              email TEXT NOT NULL, amount_cents INTEGER NOT NULL, currency TEXT NOT NULL,
              mode TEXT NOT NULL, status TEXT NOT NULL, request_id TEXT UNIQUE NOT NULL,
              transaction_id TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
              updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE UNIQUE INDEX IF NOT EXISTS one_active ON orders(event_id,email,mode)
              WHERE status IN ('pending','paid');
            CREATE UNIQUE INDEX IF NOT EXISTS unique_transaction ON orders(mode,transaction_id)
              WHERE transaction_id IS NOT NULL;
            CREATE TABLE IF NOT EXISTS payment_log (
              id INTEGER PRIMARY KEY, order_id TEXT, provider_status TEXT,
              result TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            """)
    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        try:
            with db: yield db
        finally: db.close()

    def create(self,event_id,email,request_id,mode):
        if not isinstance(event_id,str) or event_id not in CATALOG: raise ValueError("Оберіть конференцію.")
        if not isinstance(email,str) or len(email)>120 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email.strip()):
            raise ValueError("Введіть коректну email-адресу.")
        if not isinstance(request_id,str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,80}",request_id):
            raise ValueError("Некоректний ідентифікатор запиту.")
        email=email.strip().lower()
        event=CATALOG[event_id]
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT * FROM orders WHERE request_id=?",(request_id,)).fetchone()
            if old:
                if (old["event_id"],old["email"],old["mode"])!=(event_id,email,mode):
                    raise ValueError("Ідентифікатор запиту вже використано.")
                return dict(old),True
            active=db.execute("SELECT * FROM orders WHERE event_id=? AND email=? AND mode=? AND status IN ('pending','paid')",
                              (event_id,email,mode)).fetchone()
            if active:
                if active["status"]=="paid":
                    raise ValueError("Участь у цій конференції вже оплачено.")
                return dict(active),True
            oid="CONF-"+uuid.uuid4().hex
            db.execute("INSERT INTO orders(id,event_id,title,email,amount_cents,currency,mode,status,request_id) VALUES(?,?,?,?,?,?,?,?,?)",
                       (oid,event_id,event["title"],email,event["amount_cents"],"UAH",mode,"pending",request_id))
            return dict(db.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()),False

    def get(self,oid):
        with self.db() as db:
            row=db.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
        if not row: raise ValueError("Замовлення не знайдено.")
        return dict(row)

    def recent(self,mode):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM orders WHERE mode=? ORDER BY rowid DESC LIMIT 30",(mode,))]
    def log(self,oid,state,result):
        with self.db() as db:
            db.execute("INSERT INTO payment_log(order_id,provider_status,result) VALUES(?,?,?)",(oid,state,result))
    def audit(self):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM payment_log ORDER BY id DESC LIMIT 20")]
    def apply(self,payload,gateway):
        oid=payload.get("order_id")
        if not isinstance(oid,str): raise ValueError("Немає order_id.")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
            if not row: raise ValueError("Замовлення не знайдено.")
            try:
                amount=Decimal(str(payload.get("amount")))*100
                matches=amount.is_finite() and amount==row["amount_cents"]
            except (InvalidOperation,ValueError):
                matches=False
            if (row["mode"]!=gateway.mode or not matches or payload.get("currency")!=row["currency"]
                or payload.get("public_key")!=gateway.public or payload.get("action")!="pay"):
                raise ValueError("Параметри платежу не відповідають замовленню.")
            provider=payload.get("status")
            mapping={"sandbox":"paid","success":"paid","failure":"failed","error":"failed","wait_secure":"pending","processing":"pending","prepared":"pending","3ds_verify":"pending","otp_verify":"pending"}
            if not isinstance(provider,str) or provider not in mapping: raise ValueError("Невідомий статус платежу.")
            target=mapping[provider]
            tx=payload.get("transaction_id") or payload.get("payment_id")
            if target=="paid" and not tx: raise ValueError("Немає ID транзакції.")
            tx=str(tx) if tx else None
            if row["status"] in ("paid","failed"):
                if row["status"]==target and (row["transaction_id"]==tx or target=="failed"):
                    return dict(row), "Повторне повідомлення: статус не змінено."
                raise ValueError("Завершений платіж не можна змінити.")
            try:
                db.execute("UPDATE orders SET status=?,transaction_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                           (target,tx,oid))
            except sqlite3.IntegrityError:
                raise ValueError("ID транзакції вже використано.") from None
            db.execute("INSERT INTO payment_log(order_id,provider_status,result) VALUES(?,?,?)",
                       (oid,provider,"Платіж перевірено"))
            return dict(db.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()),"Платіж перевірено."
