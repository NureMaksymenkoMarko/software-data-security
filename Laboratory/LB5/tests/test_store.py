import tempfile
import unittest
from pathlib import Path
from payment import Gateway,signed
from server import App

class OrderTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/"test.sqlite3",Gateway())
        self.store=self.app.store
        self.req={"event_id":"security","email":"test@example.com","request_id":"request-1234567890"}
        self.order=self.app.api("create",self.req)["order"]
        self.oid=self.order["id"]
    def tearDown(self):self.tmp.cleanup()
    def simulate(self,scenario):
        return self.app.api("simulate",{"order_id":self.oid,"scenario":scenario})
    def test_server_price(self):
        self.assertEqual(self.order["amount_cents"],45000)
        r=self.app.api("create",{**self.req,"event_id":"ai","email":"new@example.com","request_id":"request-2222222222","amount":1})
        self.assertEqual(r["order"]["amount_cents"],59000)
    def test_pending_initial(self):self.assertEqual(self.order["status"],"pending")
    def test_success(self):self.assertEqual(self.simulate("success")["order"]["status"],"paid")
    def test_failure(self):self.assertEqual(self.simulate("failure")["order"]["status"],"failed")
    def test_tamper(self):
        with self.assertRaises(ValueError):self.simulate("tamper")
        self.assertEqual(self.store.get(self.oid)["status"],"pending")
    def test_wrong_amount(self):
        with self.assertRaises(ValueError):self.simulate("wrong_amount")
        self.assertEqual(self.store.get(self.oid)["status"],"pending")
    def test_idempotency(self):
        self.assertEqual(self.app.api("create",self.req)["order"]["id"],self.oid)
    def test_pending_duplicate(self):
        r=self.app.api("create",{**self.req,"request_id":"request-9876543210"})
        self.assertEqual(r["order"]["id"],self.oid)
    def test_paid_duplicate(self):
        self.simulate("success")
        with self.assertRaises(ValueError):self.app.api("create",{**self.req,"request_id":"request-9999999999"})
    def test_retry_after_failure(self):
        self.simulate("failure")
        r=self.app.api("create",{**self.req,"request_id":"request-9999999999"})
        self.assertNotEqual(r["order"]["id"],self.oid)
    def test_replay(self):
        paid=self.simulate("success")["order"]
        replay=self.simulate("replay")
        self.assertEqual(replay["order"]["transaction_id"],paid["transaction_id"])
        self.assertIn("Повторне",replay["message"])
    def test_no_status_downgrade(self):
        self.simulate("success")
        with self.assertRaises(ValueError):self.simulate("failure")
        self.assertEqual(self.store.get(self.oid)["status"],"paid")
    def test_wrong_currency(self):
        payload=dict(order_id=self.oid,amount="450",currency="USD",action="pay",public_key=self.app.gateway.public,status="sandbox",transaction_id="TX")
        with self.assertRaises(ValueError):self.app.callback(signed(payload,self.app.gateway.private))
    def test_wrong_merchant(self):
        payload=dict(order_id=self.oid,amount="450",currency="UAH",action="pay",public_key="different",status="sandbox",transaction_id="TX")
        with self.assertRaises(ValueError):self.app.callback(signed(payload,self.app.gateway.private))
    def test_persistence(self):
        from store import Store
        self.simulate("success")
        self.assertEqual(Store(self.store.path).get(self.oid)["status"],"paid")
    def test_bad_email(self):
        with self.assertRaises(ValueError):self.app.api("create",{**self.req,"email":"wrong"})
    def test_sandbox_disables_local(self):
        app=App(self.store.path,Gateway("sandbox","sandbox_pub","sandbox_priv"))
        with self.assertRaises(ValueError):app.api("simulate",{"order_id":self.oid,"scenario":"success"})
if __name__=="__main__":unittest.main()
