import unittest
from fastapi.testclient import TestClient
from main import app,sessions

class IntakeTests(unittest.TestCase):
    def setUp(self):
        sessions.clear()
        self.client=TestClient(app)
        self.headers={"Origin":"http://testserver"}

    def start(self):
        return self.client.post("/start",json={"synthetic_only":True},headers=self.headers)

    def test_consent(self):
        self.assertEqual(self.client.post("/start",json={"synthetic_only":False},headers=self.headers).status_code,400)
        self.assertEqual(self.client.post("/start",json={"synthetic_only":True}).status_code,403)

    def test_privacy(self):
        self.assertEqual(self.start().status_code,200)
        other=TestClient(app)
        self.assertEqual(other.get("/brief").status_code,404)
        self.assertEqual(other.get("/logs").status_code,404)
        self.assertEqual(self.client.get("/brief").status_code,409)
        self.assertIn("HttpOnly",self.start().headers["set-cookie"])
        self.assertEqual(self.client.post("/delete",json={},headers=self.headers).status_code,200)
        self.assertEqual(self.client.get("/brief").status_code,404)

    def test_flow(self):
        self.start()
        for text in ("fictional cough","yesterday","mild","not specified","not reported"):
            r=self.client.post("/respond",json={"text":text},headers=self.headers)
            self.assertEqual(r.status_code,200)
        b=self.client.get("/brief").json()
        self.assertEqual(b["status"],"completed")
        self.assertEqual(b["chief_concern"],"fictional cough")
        self.assertIn("not assessed",b["review_note"])
        self.assertEqual(self.client.post("/respond",json={"text":"extra"},headers=self.headers).status_code,409)

    def test_stop(self):
        self.start()
        r=self.client.post("/stop",json={},headers=self.headers)
        self.assertIn("No clinician has been notified",r.json()["message"])
        self.assertEqual(self.client.get("/brief").json()["status"],"stopped")

    def test_extra_fields_and_limits(self):
        self.start()
        self.assertEqual(self.client.post("/respond",json={"text":"x"*1001},headers=self.headers).status_code,422)
        self.assertEqual(self.client.post("/respond",json={"text":"demo","session_id":"other"},headers=self.headers).status_code,422)
