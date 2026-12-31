import test_api
import unittest


class Transfers(unittest.TestCase):
    setUpClass = classmethod(test_api.IntegrationTests.setUpClass.__func__)
    tearDownClass = classmethod(test_api.IntegrationTests.tearDownClass.__func__)
    get = test_api.IntegrationTests.get
    post = test_api.IntegrationTests.post

    def test_transfer(self):
        for held in (False, True):
            before = [
                self.get("/me", k).json()["balance"] for k in ("customer", "priya")
            ]
            amount = 20000 if held else 125
            t = self.post(
                "/transfers/request",
                dict(
                    amount=amount,
                    recipient="priya",
                    location="Guntur",
                    new_location=held,
                    new_device=held,
                    attempts=12 if held else 1,
                ),
                "customer",
            ).json()
            body = dict(ref=t["ref"], code=t["preview"])
            self.assertEqual(
                self.post("/transfers/confirm", body, "priya").status_code, 409
            )
            row = self.post("/transfers/confirm", body, "customer").json()
            self.assertEqual(
                self.post("/transfers/confirm", body, "customer").status_code, 409
            )
            if held:
                self.assertEqual(row["status"], "held")
                self.assertEqual(self.get("/me", "priya").json()["balance"], before[1])
                self.assertEqual(
                    self.post(
                        "/transactions/" + row["id"] + "/review",
                        dict(decision="approved", note="checked"),
                    ).status_code,
                    200,
                )
            self.assertEqual(
                self.get("/me", "customer").json()["balance"], before[0] - amount
            )
            self.assertEqual(
                self.get("/me", "priya").json()["balance"], before[1] + amount
            )
            self.assertEqual(self.get("/cases/" + row["id"]).status_code, 200)
        self.assertTrue(self.get("/report.pdf").content.startswith(b"%PDF"))
        self.assertEqual(self.get("/report.pdf", "customer").status_code, 403)
