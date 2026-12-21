"""Offline runner tests. Stub commands exercise failure handling, not real encryption or DB connectivity."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("backup.sh").resolve()


class BackupRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.out = root / "private"
        self.out.mkdir()
        bin_dir = root / "bin"
        bin_dir.mkdir()
        for name, source in {
            "pg_dump": '''#!/usr/bin/env bash
[[ "$PGSSLMODE" == verify-full && "$PGDATABASE" == backstage ]] || exit 3
printf 'test archive'
[[ "${FAIL_DUMP:-0}" != 1 ]]
''',
            "age": '''#!/usr/bin/env bash
printf 'stub-ciphertext:'
cat
[[ "${FAIL_AGE:-0}" != 1 ]]
''',
        }.items():
            command = bin_dir / name
            command.write_text(source)
            command.chmod(0o700)
        self.env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "PGHOST": "placeholder.aws.neon.tech",
            "BACKSTAGE_EXPECTED_PGHOST": "placeholder.aws.neon.tech",
            "PGUSER": "fake-test-role",
            "PGPASSWORD": "fake-test-only",
            "PGDATABASE": "backstage",
            "BACKUP_AGE_RECIPIENT": "fake-test-recipient",
            "BACKUP_DIR": str(self.out),
        }

    def run_backup(self, **changes):
        return subprocess.run(["bash", str(SCRIPT)], env={**self.env, **changes},
                              capture_output=True, text=True, check=False)

    def test_success(self):
        result = self.run_backup()
        self.assertEqual(result.returncode, 0, result.stderr)
        backups = list(self.out.glob("*.dump.age"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].read_bytes().startswith(b"stub-ciphertext:"))
        check = subprocess.run(["sha256sum", "-c", backups[0].name + ".sha256"],
                               cwd=self.out, capture_output=True)
        self.assertEqual(check.returncode, 0)

    def test_failed_dump_is_not_published(self):
        self.assertNotEqual(self.run_backup(FAIL_DUMP="1").returncode, 0)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_failed_encryption_is_not_published(self):
        self.assertNotEqual(self.run_backup(FAIL_AGE="1").returncode, 0)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_other_database_rejected(self):
        self.assertNotEqual(self.run_backup(PGDATABASE="golfdb").returncode, 0)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_other_host_rejected(self):
        self.assertNotEqual(self.run_backup(PGHOST="unrelated.aws.neon.tech").returncode, 0)
        self.assertEqual(list(self.out.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
