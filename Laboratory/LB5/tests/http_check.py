"""Інтеграційна перевірка на автоматично обраному вільному порту."""
import json
import tempfile
import threading
import sys
import urllib.request
import urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import App,make_server
from payment import Gateway

def main():
    with tempfile.TemporaryDirectory() as tmp:
        app=App(Path(tmp)/"http.sqlite3",Gateway())
        with make_server(app,0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def api(route,data):
                req=urllib.request.Request(base+"/api/"+route,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
                with urllib.request.urlopen(req) as resp:return json.load(resp)
            try:
                for route in ["/","/style.css","/app.js"]:
                    with urllib.request.urlopen(base+route) as resp:assert resp.status==200
                assert len(api("catalog",{})["events"])==3
                print("PASS: каталог і ресурси вебінтерфейсу.")
                def create(email,rid):
                    return api("create",{"event_id":"security","email":email,"request_id":rid})["order"]
                a=create("a@example.com","request-1111111111")
                b=create("b@example.com","request-2222222222")
                assert a["status"]==b["status"]=="pending"
                print("PASS: два замовлення створено, сума з каталогу.")
                for order,scenario,status in [(a,"success","paid"),(b,"failure","failed")]:
                    assert api("simulate",{"order_id":order["id"],"scenario":scenario})["order"]["status"]==status
                print("PASS: симуляція успішної та неуспішної оплати.")
                assert api("simulate",{"order_id":a["id"],"scenario":"replay"})["order"]["status"]=="paid"
                c=create("c@example.com","request-3333333333")
                for scenario in ["tamper","wrong_amount"]:
                    try:api("simulate",{"order_id":c["id"],"scenario":scenario})
                    except urllib.error.HTTPError as e:assert e.code==400
                    else:raise AssertionError("Очікувався HTTP 400")
                assert api("status",{"order_id":c["id"]})["order"]["status"]=="pending"
                print("PASS: відхилення підробленого підпису і зміненої суми; захист від повтору.")
                rows=api("orders",{})["orders"]
                assert {o["status"] for o in rows}=={"paid","failed","pending"}
                print("PASS: статуси збережено у SQLite.")
            finally:
                server.shutdown();thread.join()
if __name__=="__main__":main()
