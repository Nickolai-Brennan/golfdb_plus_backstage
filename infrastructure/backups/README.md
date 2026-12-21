# Encrypted Backstage backups (not yet scheduled)

This runner is a plan-independent alternative to Neon native scheduled backups. It is intentionally restricted to the dedicated `backstage` database on a direct Neon hostname. Neon PostgreSQL 17 and a PostgreSQL 17+ `pg_dump` client are required. A logical backup does not capture cluster-global roles or Neon project settings.

Install trusted PostgreSQL client 17+, `age`, and standard coreutils on the job runner. Provision a private persistent directory with restricted filesystem access (or have the runner transfer the encrypted files and their checksum manifests to a reviewed private backup store). Generate an age identity on a trusted machine, keep its private key offline, and configure only the public recipient on the runner. The private key must not be stored in the database, backup runner or repository. Do not place a password or real environment file in Git.

Inject these environment variables through the selected host's secret manager or a restricted env file (names only):

- `PGHOST`, `PGUSER`, `PGPASSWORD` — dedicated Neon direct connection credentials, server only.
- `BACKSTAGE_EXPECTED_PGHOST` — independently confirm the direct hostname of project `polished-bread-71884153`, branch `br-little-haze-bnvnt170`, and set this as an allowlist check. The current role is `backstage_owner`.
- `PGDATABASE=backstage`, `PGPORT=5432`.
- `BACKUP_AGE_RECIPIENT` — the age public key.
- `BACKUP_DIR` — a durable private destination, not the container's ephemeral filesystem.
- `PGSSLROOTCERT` (optional): approved CA bundle, defaults to the PostgreSQL 17 system trust store.

Invoke once and verify the resulting encrypted file and checksum before scheduling:

```bash
bash infrastructure/backups/backup.sh
```

Suggested schedule: daily at 07:00 UTC (2 AM EST / 3 AM EDT in Michigan), retaining seven days on the destination's storage lifecycle policy. Prefer scheduler-native secret injection, timeout and failure notifications, one run at a time, and a separate backup store from the database host. Example cron expression: `0 7 * * *`. On Railway use a short-lived cron job; on another host use its scheduler. Do not enable the schedule until PostgreSQL connectivity, encryption, private durable storage and a restore drill are verified. The script never prunes backups automatically.

Recover only to an isolated test database or a new recovery branch first. Use `sha256sum -c` to verify the ciphertext, securely decrypt with your offline age identity, run `pg_restore --list`, then restore the logical dump to the isolated target. Validate plugin schemas, catalog counts, user identity resolution, and service readiness. Never overwrite the production database as a test. Record backup time, latest successful restore, and last checksum verification. Keep the existing Neon manual snapshot as independent recovery coverage.

No backup schedule, paid plan, storage destination, or database credentials have been configured by adding these files.
