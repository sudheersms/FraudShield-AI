import tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
from fraudshield.api import create_app


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.client = TestClient(create_app(Path(cls.temp.name) / "test.db", demo=True))
        cls.client.__enter__()
        cls.headers = {}
        for role, pw in [
            ("admin", "AdminDemo@123"),
            ("analyst", "AnalystDemo@123"),
            ("customer", "CustomerDemo@123"),
            ("priya", "CustomerDemo@123"),
        ]:
            r = cls.client.post("/auth/login", json={"username": role, "password": pw})
            assert r.status_code == 200, r.text
            cls.headers[role] = {"Authorization": "Bearer " + r.json()["token"]}

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.temp.cleanup()

    def get(self, path, role="admin", **kw):
        return self.client.get(path, headers=self.headers[role], **kw)

    def post(self, path, body, role="admin"):
        return self.client.post(path, json=body, headers=self.headers[role])

    def test_health_and_auth(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/dashboard").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/auth/login", json={"username": "admin", "password": "wrong"}
            ).status_code,
            401,
        )
        self.assertEqual(self.get("/audit", "analyst").status_code, 403)
        self.assertEqual(self.get("/customers", "customer").status_code, 403)
        self.assertEqual(
            self.post("/simulate", {"count": 1}, "customer").status_code, 403
        )

    def test_customer_payment_and_isolation(self):
        before = self.get("/me", "customer").json()["balance"]
        r = self.post(
            "/transactions",
            {"merchant": "Cafe", "amount": 100, "location": "Home"},
            "customer",
        )
        self.assertEqual(r.status_code, 201, r.text)
        t = r.json()
        self.assertEqual(t["status"], "approved")
        self.assertEqual(self.get("/me", "customer").json()["balance"], before - 100)
        self.assertNotIn(
            t["id"], [x["id"] for x in self.get("/transactions", "priya").json()]
        )
        self.assertEqual(len(t["explanation"]), 7)

    def test_high_risk_and_review(self):
        before = self.get("/me", "customer").json()["balance"]
        r = self.post(
            "/transactions",
            {
                "merchant": "Remote",
                "amount": 20000,
                "location": "Unknown",
                "new_device": True,
                "new_location": True,
                "attempts": 15,
                "night": True,
                "international": True,
            },
            "customer",
        )
        t = r.json()
        self.assertEqual(t["status"], "held")
        self.assertEqual(self.get("/me", "customer").json()["balance"], before)
        path = "/transactions/" + t["id"] + "/review"
        self.assertEqual(
            self.post(
                path, {"decision": "approved", "note": "test approval"}, "customer"
            ).status_code,
            403,
        )
        self.assertEqual(
            self.post(
                path, {"decision": "approved", "note": "test approval"}, "analyst"
            ).status_code,
            200,
        )
        self.assertEqual(self.get("/me", "customer").json()["balance"], before - 20000)
        self.assertEqual(
            self.post(
                path, {"decision": "approved", "note": "duplicate approval"}
            ).status_code,
            409,
        )

    def test_simulation_metrics_export(self):
        r = self.post("/simulate", {"count": 4, "scenario": "high_risk"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["created"], 4)
        self.assertTrue(all(t["status"] == "held" for t in r.json()["transactions"]))
        self.assertGreaterEqual(self.get("/dashboard").json()["pending"], 4)
        self.assertEqual(len(self.get("/model").json()["metrics"]), 3)
        self.assertIn("risk_score", self.get("/export").text)
        self.assertGreater(len(self.get("/audit").json()), 0)

    def test_validation(self):
        self.assertEqual(
            self.post(
                "/transactions",
                {"merchant": "Bad", "amount": -1, "location": "X"},
                "customer",
            ).status_code,
            422,
        )
        self.assertEqual(self.post("/simulate", {"count": 101}).status_code, 422)

    def test_register_logout(self):
        payload = {
            "name": "Test User",
            "username": "testuser",
            "password": "LongPassword123",
        }
        self.assertEqual(
            self.client.post("/auth/register", json=payload).status_code, 201
        )
        self.assertEqual(
            self.client.post("/auth/register", json=payload).status_code, 409
        )
        token = self.client.post(
            "/auth/login", json={"username": "testuser", "password": "LongPassword123"}
        ).json()["token"]
        headers = {"Authorization": "Bearer " + token}
        self.assertEqual(
            self.client.post("/auth/logout", headers=headers).status_code, 200
        )
        self.assertEqual(self.client.get("/me", headers=headers).status_code, 401)

    def test_decline_does_not_debit(self):
        before = self.get("/me", "customer").json()["balance"]
        t = self.post(
            "/transactions",
            {
                "merchant": "Remote",
                "amount": 50000,
                "location": "Unknown",
                "new_device": True,
                "new_location": True,
                "attempts": 10,
                "night": True,
            },
            "customer",
        ).json()
        self.assertIn(t["status"], ("held", "review"))
        self.assertEqual(
            self.post(
                "/transactions/" + t["id"] + "/review",
                {"decision": "declined", "note": "Suspicious activity"},
            ).status_code,
            200,
        )
        self.assertEqual(self.get("/me", "customer").json()["balance"], before)


if __name__ == "__main__":
    unittest.main()
