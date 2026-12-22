# GolfDB+ Data Operations — phase 1

This is an offline, read-only schema map and source mapping review tool. It makes no database calls, sends no data to servers, and cannot modify production or schedule jobs.

## Usage

1. Open `index.html` locally in a browser.
2. Select your **private** data-operations register JSON.
3. Search tables or columns and select relationships to explore the database. Review source routes, target gaps and proposed schedules in the other tabs.

Validate a draft register:

```bash
python3 validate_register.py /secure/path/data-operations-register.json
```

The register is deliberately kept private because this repository is public. Do not commit credentials, raw payloads, live row counts, source files, or private database snapshots.

## Register contract

- `schema.tables[]`: qualified table name, schema, row count, columns (name/type/nullability) and constraints (type/name/definition).
- `mappings[]`: source, source_file, grain, job, status, targets, blockers, field_candidates, enabled and fallback.
- `schedules[]`: job, mode, local_time, interval_minutes, timezone, prerequisites and enabled.

Proposed mapping statuses: candidate, partial, payload-blocked, target-gap, raw-only. These are assessment categories, not authorization to ingest.

## Production integration plan

- Use a dedicated read-only metadata role against the GolfDB+ data database; keep the Backstage plugin PostgreSQL database separate.
- Expose a protected backend metadata endpoint using service-to-service authentication and an explicit allowlist. Do not publish live snapshots in a static bundle.
- Add a Backstage frontend plugin for database maps, source mapping review and schedules; add authenticated operations only after access policies are reviewed.
- Build source-level payload contract tests, master ID crosswalk and quarantine rules, dry-run reconciliation and transactional upserts before permitting scheduled ingestion.
- Archive original response with checksum, timestamp, source/request identity and parser version without storing secrets in payload metadata.
- Implement scheduler outside the free web service; persist execution status and checkpoints. All proposed update jobs initially remain disabled.
- Use separate reviewed database migrations for absent normalized targets.

No ingestion, database migrations, authentication, deployment or scheduler settings change in this phase.
