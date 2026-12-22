"""Exercise the normal FastAPI entry point, not only handler functions."""
import json
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app

TOKEN = "a" * 48  # Fixture, not a deployed credential.
H = {"Authorization": f"Bearer {TOKEN}"}
BASE = "/api/v1/data-ops"
DRAFT = {"version":"test","status":"draft / disabled","mappings":[],"schedules":[]}


class DataOpsTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.cfg = patch.dict(os.environ, {"DATA_OPS_API_TOKEN": TOKEN,
                                           "DATA_OPS_REGISTER_JSON": json.dumps(DRAFT)})
        self.cfg.start()
        self.addCleanup(self.cfg.stop)
        self.mock = patch("app.data_ops.query")
        self.query = self.mock.start()
        self.addCleanup(self.mock.stop)

    def test_health_contract(self):
        self.assertEqual(self.client.get("/health").json(), {"status":"ok","service":"golfdb-developer-api"})

    def test_all_protected_routes(self):
        for path in ["readiness","schema","sources","datasets","runs","quality","lineage","models","mappings","schedules"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(f"{BASE}/{path}").status_code, 401)
                self.assertEqual(self.client.get(f"{BASE}/{path}",headers={"Authorization":"Bearer wrong"}).status_code,401)
        self.query.assert_not_called()

    def test_missing_config_fails_closed(self):
        with patch.dict(os.environ,{"DATA_OPS_API_TOKEN":""}):
            self.assertEqual(self.client.get(BASE+"/sources",headers=H).status_code,503)

    def test_sources(self):
        self.query.return_value=[{"source_key":"demo","source_kind":"API","enabled":False}]
        r=self.client.get(BASE+"/sources",headers=H)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()[0]["enabled"],False)

    def test_schema(self):
        self.query.return_value=[{"schema_name":"reference","table_name":"demo","estimated_rows":2,
                                  "columns":[{"name":"id","type":"text","nullable":False}],
                                  "constraints":[{"type":"p","name":"demo_key","definition":"PRIMARY KEY (id)"}]}]
        r=self.client.get(BASE+"/schema",headers=H)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["tables"][0]["name"],"reference.demo")
        self.assertEqual(r.json()["row_count_type"],"estimate")

    def test_readiness(self):
        self.query.return_value=[{"database":"golfdb_plus","read_only":True}]
        self.assertEqual(self.client.get(BASE+"/readiness",headers=H).status_code,200)
        self.query.return_value=[{"database":"backstage","read_only":True}]
        self.assertEqual(self.client.get(BASE+"/readiness",headers=H).status_code,503)

    def test_pagination(self):
        self.query.return_value=[]
        self.assertEqual(self.client.get(BASE+"/runs?limit=3&offset=1",headers=H).status_code,200)
        self.assertEqual(self.query.call_args.args[1],(3,1))
        self.assertEqual(self.client.get(BASE+"/runs?limit=201",headers=H).status_code,422)
        self.assertEqual(self.client.get(BASE+"/runs?offset=-1",headers=H).status_code,422)

    def test_drafts_disabled(self):
        self.assertEqual(self.client.get(BASE+"/mappings",headers=H).json()["status"],"draft / disabled")
        self.assertEqual(self.client.get(BASE+"/schedules",headers=H).status_code,200)
        bad={**DRAFT,"status":"enabled"}
        with patch.dict(os.environ,{"DATA_OPS_REGISTER_JSON":json.dumps(bad)}):
            self.assertEqual(self.client.get(BASE+"/schedules",headers=H).status_code,503)

    def test_no_mutations(self):
        for verb in ["POST","PUT","PATCH","DELETE"]:
            self.assertEqual(self.client.request(verb,BASE+"/sources",headers=H).status_code,405)
        self.query.assert_not_called()

    def test_openapi_security(self):
        spec=self.client.get("/openapi.json").json()
        protected={p: v for p,v in spec["paths"].items() if p.startswith(BASE)}
        self.assertEqual(len(protected),10)
        self.assertTrue(all(v["get"]["security"] for v in protected.values()))
        self.assertNotIn("security",spec["paths"]["/health"]["get"])


if __name__ == "__main__":
    unittest.main()
