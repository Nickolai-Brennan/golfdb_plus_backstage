# GolfDB+ Research Lab: private cloud archive

Two authenticated Backstage pages use PageBlueprint with lazy page imports:
- `/framework-map` reads the generic technology registry.
- `/cloud-storage` lists discovered metadata separately from actually archived source revisions.

## Deployment contract

The archive API is now part of the existing `services/fastapi` Developer API. The Backstage backend forwards only configured routes over HTTPS. The public HTTPS service still requires a high-entropy operator key; users also need a verified Backstage identity in the archive operator allowlist. No bucket key or operator secret enters the browser. No public raw download route is added, and raw archival never activates ingestion or redistribution.

Set backend environment variables: `GOLFDB_RESEARCH_LAB_URL` (trusted Developer API origin), `GOLFDB_OPERATOR_KEY` (shared server-side secret), `GOLFDB_ARCHIVE_OPERATORS` (comma-separated canonical user refs; empty denies). Set Developer API variables: `GOLFDB_OPERATOR_KEY`, `GOLFDB_S3_BUCKET`, `GOLFDB_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`. Use private object storage and path-style SigV4. Use the provider secret manager for values; retain Render Dashboard/secret configuration as source of truth, never commit values. Save-only configuration becomes active only on deployment. Credential expiry/rotation must be managed. Neon credentials scope to a branch, not a single bucket; keep them server-side.

## Data and transfer contract

- Discovery revisions: `research-lab/discovery/<revision>.json`; no bytes or archive reference.
- Archive original bytes: `research-lab/raw/sha256/<digest>`; SHA-256 full byte readback before receipt.
- Durable receipts: `research-lab/receipts/<revision>.json`; conditional immutable write. Same filename + digest returns existing receipt and re-verifies object. Different bytes create a new revision. Content address is an application integrity convention, not provider-enforced WORM retention.
- Manifest and revision fingerprint records: separate prefixes. Never publish private contents.
- Source intake stays disabled pending explicit approval for each original file. Synthetic pilot objects are isolated under a test prefix.
- HTTP request body streamed by Backstage, bounded by FastAPI; spooled to disk; 100 MiB maximum per request, 8 MiB multipart threshold/part size, two concurrent cloud transfers, retry budget and limited timeout. No browser-side credentials or across-reload resume. Failed readback creates no receipt; investigate orphan object before retry. Durable browse uses private S3 receipt listing; future database indexing is recommended for large catalogs.

## Validation and rollout

Full host `tsc --noEmit` and `yarn build:all` passed with generated frontend assets, backend bundle and skeleton. Fresh immutable dependency installation was killed at native build step after linking; clean-container install and authenticated running-host smoke test remain required. Developer API: 17 unittest cases passed including OpenAPI snapshot, auth, explicit upload approval, size rejection and idempotency contracts. Live synthetic small and 9+ MiB multipart transfer and full SHA-256 readback passed via private storage; 25 metadata-only source discoveries and their manifest were recorded, no attached source bytes uploaded. No credentials or private catalog records in this repository. CI/merge/deploy are separate; do not deploy this draft without reviewing the remaining runtime checks.

Test locally: `cd services/fastapi && python -m unittest discover -s tests -v`; root: `corepack yarn@4.13.0 install --immutable`, `corepack yarn@4.13.0 tsc --noEmit`, `corepack yarn@4.13.0 build:all`. Validate authenticated page, discovery listing, no-store responses, unauthorized/forbidden requests and retry of a synthetic file after deploying the reviewed revision. Do not expose bucket credentials in UI or logs.
