"""Локальна навчальна система оплати участі у конференціях."""
import json
import os
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from payment import Gateway, CHECKOUT, signed, verify
from store import Store, EVENTS

ROOT=Path(__file__).parent
STATIC=ROOT/"static"

class App:
    def __init__(self,db,gateway):
        self.store=Store(db)
        self.gateway=gateway
    def public_order(self,row):
        return {k:row[k] for k in ("id","event_id","title","email","amount_cents","currency","mode","status","transaction_id","created_at")}
    def callback(self,fields):
        try:
            payload=verify(fields.get("data"),fields.get("signature"),self.gateway.private)
            order,message=self.store.apply(payload,self.gateway)
            return {"order":self.public_order(order),"message":message}
        except ValueError as exc:
            self.store.log(None,None,"Відхилено: "+str(exc))
            raise
    def api(self,path,data):
        g=self.gateway
        if path=="catalog": return {"events":EVENTS,"mode":g.mode}
        if path=="orders": return {"orders":[self.public_order(r) for r in self.store.recent(g.mode)],"audit":self.store.audit()}
        if path=="create":
            row,reused=self.store.create(data.get("event_id"),data.get("email"),data.get("request_id"),g.mode)
            if row["status"]!="pending":raise ValueError("Замовлення вже завершено.")
            return {"order":self.public_order(row),"reused":reused,"checkout":g.checkout(row),
                    "url":CHECKOUT if g.mode=="sandbox" else None}
        if path=="callback":return self.callback(data)
        if path=="status":
            row=self.store.get(data.get("order_id"))
            if row["mode"]!=g.mode:raise ValueError("Режим замовлення не відповідає поточному.")
            return {"order":self.public_order(row)}
        if path=="refresh":
            oid=data.get("order_id"); row=self.store.get(oid)
            if row["mode"]!="sandbox" or g.mode!="sandbox":raise ValueError("Оновлення доступне тільки для LiqPay Sandbox.")
            payload=g.poll(oid)
            order,message=self.store.apply(payload,g)
            return {"order":self.public_order(order),"message":message}
        if path=="simulate":
            if g.mode!="demo":raise ValueError("Симулятор вимкнено в режимі LiqPay.")
            oid=data.get("order_id")
            row=self.store.get(oid)
            if row["mode"]!="demo":raise ValueError("Це не демонстраційне замовлення.")
            scenario=data.get("scenario")
            if not isinstance(scenario,str) or scenario not in ("success","failure","tamper","wrong_amount","replay"):raise ValueError("Невідомий сценарій.")
            status="failure" if scenario=="failure" else "sandbox"
            tx=row["transaction_id"] or "DEMO-"+uuid.uuid4().hex
            payload=dict(order_id=oid,amount=str(row["amount_cents"]/100),currency=row["currency"],
                         public_key=g.public,action="pay",status=status,transaction_id=tx)
            if scenario=="wrong_amount":payload["amount"]="1.00"
            fields=signed(payload,g.private)
            if scenario=="tamper":fields["signature"]="invalid"
            result=self.callback(fields)
            if scenario=="replay": result=self.callback(fields)
            return {**result,"packet":fields}
        raise ValueError("Невідома дія.")

def make_server(app,port=8001):
    class Handler(BaseHTTPRequestHandler):
        def respond(self,status,payload,mime="application/json; charset=utf-8"):
            if isinstance(payload,dict):payload=json.dumps(payload,ensure_ascii=False).encode()
            self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(payload)))
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers()
            self.wfile.write(payload)
        def do_GET(self):
            path=urlsplit(self.path).path
            file={"/":("index.html","text/html"),"/style.css":("style.css","text/css"),"/app.js":("app.js","text/javascript")}.get(path)
            if file:self.respond(200,(STATIC/file[0]).read_bytes(),file[1]+"; charset=utf-8")
            else:self.respond(404,{"error":"Не знайдено"})
        def do_POST(self):
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=65536:raise ValueError("Некоректний розмір запиту.")
                raw=self.rfile.read(length)
                if self.headers.get("Content-Type","").startswith("application/x-www-form-urlencoded"):
                    data={k:v[0] for k,v in parse_qs(raw.decode(),keep_blank_values=True).items()}
                else:data=json.loads(raw)
                if not isinstance(data,dict):raise ValueError("Некоректний запит.")
                path=urlsplit(self.path).path
                if not path.startswith("/api/"):raise ValueError("Некоректний маршрут.")
                self.respond(200,app.api(path[5:],data))
            except (ValueError,UnicodeError) as exc:self.respond(400,{"error":str(exc)})
            except sqlite3.Error:self.respond(500,{"error":"Помилка бази даних."})
        def log_message(self,*args): pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    g=Gateway.from_env()
    port=int(os.getenv("PORT","8001"))
    with make_server(App(ROOT/"orders.sqlite3",g),port) as httpd:
        print(f"ЛР №5: http://localhost:{httpd.server_port} | Режим: {g.mode}",flush=True)
        try:httpd.serve_forever()
        except KeyboardInterrupt:print("\nСервер зупинено.")
