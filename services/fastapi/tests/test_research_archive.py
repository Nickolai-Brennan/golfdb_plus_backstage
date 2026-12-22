"""Offline contract checks; live S3 verification is a separate explicit pilot."""
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.research_archive import MAX_BYTES, validate_filename, fingerprint

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.auth = {'X-Research-Operator-Key':'test-only'}

    @patch.dict(os.environ, {'GOLFDB_OPERATOR_KEY':'test-only'})
    def test_operator_gate(self):
        self.assertEqual(self.client.get('/api/v1/archive').status_code,403)
        self.assertEqual(self.client.get('/api/v1/archive/discovery').status_code,403)
        self.assertEqual(self.client.post('/api/v1/archive?filename=x',content=b'x',headers=self.auth).status_code,400)
        self.assertEqual(self.client.post('/api/v1/archive?filename=../x&approved=true',content=b'x',headers=self.auth).status_code,400)
        self.assertEqual(self.client.post('/api/v1/archive?filename=x&approved=true',content=b'x',headers={**self.auth,'Content-Length':str(MAX_BYTES+1)}).status_code,413)

    @patch.dict(os.environ, {'GOLFDB_OPERATOR_KEY':'test-only'})
    @patch('app.research_archive.CloudArchive')
    def test_catalog_and_archive(self, storage):
        storage.return_value.list_records.return_value=[{'id':'synthetic'}]
        self.assertEqual(self.client.get('/api/v1/archive/discovery',headers=self.auth).json(),[{'id':'synthetic'}])
        storage.return_value.archive.return_value=({'id':'synthetic'},True)
        self.assertEqual(self.client.post('/api/v1/archive?filename=fixture.csv&approved=true',content=b'x',headers=self.auth).status_code,201)
        storage.return_value.archive.return_value=({'id':'synthetic'},False)
        self.assertEqual(self.client.post('/api/v1/archive?filename=fixture.csv&approved=true',content=b'x',headers=self.auth).status_code,200)

    def test_fingerprint_and_filename(self):
        self.assertEqual(fingerprint({'b':1,'a':2}),fingerprint({'a':2,'b':1}))
        self.assertNotEqual(fingerprint({'b':1}),fingerprint({'b':2}))
        with self.assertRaises(ValueError): validate_filename('../evil')

if __name__=='__main__': unittest.main()
