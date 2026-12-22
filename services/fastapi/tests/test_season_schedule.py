"""Season schedule endpoint validation: authentication, bounds, SQL filter, source fields."""
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app

TOKEN = "s" * 48

class ScheduleAPITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.env = patch.dict(os.environ, {"DATA_OPS_API_TOKEN":TOKEN})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_fails_closed_without_token(self):
        self.assertEqual(self.client.get("/api/v1/schedule?season=2027").status_code, 401)

    def test_rejects_invalid_pagination(self):
        headers = {"Authorization":f"Bearer {TOKEN}"}
        for path in ["/api/v1/schedule?season=1999", "/api/v1/schedule?limit=201", "/api/v1/schedule?offset=-1"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path,headers=headers).status_code,422)

    @patch("app.season_schedule.query")
    def test_2027_query(self, query):
        query.return_value = []
        response = self.client.get("/api/v1/schedule?season=2027&limit=42&offset=0",
                                   headers={"Authorization":f"Bearer {TOKEN}"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json(),[])
        self.assertEqual(query.call_args.args[1], (2027,42,0))
        self.assertIn("ORDER BY week_start",query.call_args.args[0])

    def test_openapi_requires_authorization(self):
        spec=self.client.get("/openapi.json").json()
        self.assertTrue(spec["paths"]["/api/v1/schedule"]["get"]["security"])

if __name__ == "__main__":
    unittest.main()
