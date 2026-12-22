import copy
import json
from pathlib import Path
import tempfile
import unittest

from app_sync import apply_bundle, sha, validate
from dispatch import dispatch_bundle

def sample():
    return {"app": "golfdb-plus-backstage", "change_id": "test-change-001", "public": True,
            "files": [{"path":"docs/app-generated/example.md", "content":"# Public test\n", "expected_sha256":None}]}

class TestSync(unittest.TestCase):
    def test_add_and_replay(self):
        b = sample()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            r = apply_bundle(b, root)
            self.assertEqual(r["status"], "staged")
            self.assertEqual((root / b["files"][0]["path"]).read_text(), "# Public test\n")
            self.assertEqual(apply_bundle(b, root)["status"], "already_applied")
            bad = copy.deepcopy(b)
            bad["files"][0]["content"] = "# Conflicting replay\n"
            with self.assertRaises(ValueError):
                apply_bundle(bad, root)
    def test_explicit_update(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            b = sample()
            apply_bundle(b, root)
            b2 = copy.deepcopy(b)
            b2["change_id"] = "new-edit"
            b2["files"][0]["content"] = "# New edition\n"
            with self.assertRaises(ValueError):
                apply_bundle(b2, root)
            b2["files"][0]["expected_sha256"] = sha(b["files"][0]["content"].encode())
            self.assertEqual(apply_bundle(b2, root)["status"], "staged")
    def test_block_paths(self):
        for path in (".github/workflows/pwn.yml", "docs/app-generated/../../evil.md",
                     "docs/app-generated/receipts/fake.json", "catalog/app-generated/.env",
                     "/docs/app-generated/x.md", "packages/app/src/x.ts"):
            b = sample()
            b["files"][0]["path"] = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate(b)
    def test_secrets_and_private(self):
        b = sample()
        b["public"] = False
        with self.assertRaises(ValueError):
            validate(b)
        b = sample()
        b["files"][0]["content"] = "-----BEGIN PRIVATE KEY-----"
        with self.assertRaises(ValueError):
            validate(b)
    def test_symlink_and_atomic_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").symlink_to(root / "unrelated")
            with self.assertRaises(ValueError):
                apply_bundle(sample(), root)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            b = sample()
            b["files"].append({"path":"catalog/app-generated/invalid.json","content":"bad json","expected_sha256":None})
            with self.assertRaises(ValueError):
                apply_bundle(b, root)
            self.assertFalse((root / b["files"][0]["path"]).exists())
    def test_sender_dry_run(self):
        self.assertEqual(dispatch_bundle(sample())["status"], "validated_only")
    def test_duplicate_case(self):
        b = sample()
        b["files"].append({"path":"docs/app-generated/EXAMPLE.md","content":"other","expected_sha256":None})
        with self.assertRaises(ValueError):
            validate(b)

if __name__ == "__main__":
    unittest.main()
