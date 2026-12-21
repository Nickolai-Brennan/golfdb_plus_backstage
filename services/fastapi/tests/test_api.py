"""Test the live ASGI API contract without connecting to any production system."""
import json
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
from app.main import app


class ApiContractTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "ok", "service": "golfdb-developer-api"
        })

    def test_openapi_matches_catalog(self):
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        root = Path(__file__).resolve().parents[3]
        snapshot = json.loads((root / "catalog/fastapi-openapi.json").read_text())
        self.assertEqual(response.json(), snapshot)
        self.assertIn("get", snapshot["paths"]["/health"])

    def test_docs(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_unknown_and_unsupported_routes(self):
        self.assertEqual(self.client.get("/missing").status_code, 404)
        self.assertEqual(self.client.post("/health").status_code, 405)


if __name__ == "__main__":
    unittest.main()
