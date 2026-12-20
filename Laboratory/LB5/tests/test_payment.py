import unittest
import base64
import hashlib
from payment import Gateway, encode, verify, sign, signed, legacy_sign

class PaymentTests(unittest.TestCase):
    def test_sha3_official_vector(self):
        data="eyJwdWJsaWNfa2V5IjoiaTAwMDAwMDAwIiwidmVyc2lvbiI6NywiYWN0aW9uIjoicGF5IiwiYW1vdW50IjoiMyIsImN1cnJlbmN5IjoiVUFIIiwiZGVzY3JpcHRpb24iOiJ0ZXN0Iiwib3JkZXJfaWQiOiIwMDAwMDEifQ=="
        self.assertEqual(sign(data,"a4825234f4bae72a0be04eafe9e8e2bada209255"),"0adgJ8F2Ds5HCVkcz4AlmdLMRoIJf7IxsL3QmeFRz/s=")
    def test_roundtrip_utf8(self):
        fields=signed({"description":"Онлайн-конференція"}, "key")
        self.assertEqual(verify(**fields,key="key")["description"],"Онлайн-конференція")
    def test_modified_data(self):
        fields=signed({"amount":450},"key")
        with self.assertRaises(ValueError):verify(encode({"amount":1}),fields["signature"],"key")
    def test_invalid_signature(self):
        with self.assertRaises(ValueError):verify("abc","wrong","key")
    def test_wrong_key(self):
        fields=signed({"amount":450},"key")
        with self.assertRaises(ValueError):verify(**fields,key="other")
    def test_legacy_sha1_formula(self):
        payload={"amount":"5","currency":"UAH","public_key":"test","order_id":"123","type":"buy","description":"abc"}
        expected=base64.b64encode(hashlib.sha1(b"key5UAHtest123buyabc").digest()).decode()
        self.assertEqual(legacy_sign(payload,"key"),expected)
    def test_live_keys_rejected(self):
        with self.assertRaises(ValueError):Gateway("sandbox","live","private")
    def test_sandbox_checkout(self):
        g=Gateway("sandbox","sandbox_public","sandbox_private")
        fields=g.checkout({"amount_cents":45000,"currency":"UAH","title":"Cyber Forum","id":"id1"})
        p=verify(**fields,key="sandbox_private")
        self.assertEqual((p["version"],p["action"],p["amount"],p["public_key"]),(7,"pay","450.00","sandbox_public"))
        self.assertNotIn("sandbox_private",str(fields))

if __name__=="__main__":unittest.main()
