import base64
import unittest
from server import Room

class RoomTests(unittest.TestCase):
    def setUp(self):
        self.room=Room()
        self.a=self.room.handle("join",{"name":"Марко","public":"2"})
        self.b=self.room.handle("join",{"name":"Олена","public":"4"})
        self.c=self.room.handle("join",{"name":"Іван","public":"8"})

    def poll(self, u):
        return self.room.handle("poll",{"token":u["token"]})

    def envelope(self, u):
        return {"to":u["id"],"iv":base64.b64encode(bytes(12)).decode(),
                "ciphertext":base64.b64encode(bytes(20)).decode()}

    def test_three_users(self):
        self.assertEqual(len(self.poll(self.a)["users"]),3)

    def test_two_recipients(self):
        envelopes=[self.envelope(self.b),self.envelope(self.c)]
        result=self.room.handle("send",{"token":self.a["token"],"envelopes":envelopes})
        self.assertEqual(result["delivered"],2)
        for user in [self.b,self.c]:
            state=self.poll(user)
            self.assertEqual(len(state["messages"]),1)
            self.assertEqual(state["messages"][0]["from"],self.a["id"])
            self.assertEqual(state["messages"][0]["to"],user["id"])
            self.assertEqual(len(self.poll(user)["messages"]),0)
        self.assertEqual(len(self.poll(self.a)["messages"]),0)

    def test_duplicate_name(self):
        with self.assertRaises(ValueError):
            self.room.handle("join",{"name":"марко","public":"2"})

    def test_invalid_token(self):
        with self.assertRaises(ValueError):
            self.room.handle("poll",{"token":"invalid"})

    def test_reject_plaintext(self):
        with self.assertRaises(ValueError):
            self.room.handle("send",{"token":self.a["token"],"envelopes":[{"to":self.b["id"],"text":"plain"}]})

    def test_atomic_validation(self):
        with self.assertRaises(ValueError):
            self.room.handle("send",{"token":self.a["token"],"envelopes":[self.envelope(self.b),{"to":"x"}]})
        self.assertEqual(self.poll(self.b)["messages"],[])

    def test_leave(self):
        self.room.handle("leave",{"token":self.c["token"]})
        self.assertEqual(len(self.poll(self.a)["users"]),2)

    def test_invalid_iv(self):
        e=self.envelope(self.b); e["iv"]="AA=="
        with self.assertRaises(ValueError):
            self.room.handle("send",{"token":self.a["token"],"envelopes":[e]})

if __name__=="__main__":
    unittest.main()
