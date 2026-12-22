# GolfDB+ Research Lab Backstage plugins

Two authenticated developer-portal pages are installed in this source branch using the Backstage 1.58 frontend system PageBlueprint:

- /framework-map maps technologies, plugins, data systems and integration connections from the private Research Lab stack catalog.
- /cloud-storage lists and archives operator-authorized raw source revisions. All files remain pending source-rights and ingestion review.

The app features are registered in App.tsx. The existing sidebar discovers page navigation automatically. A dedicated backend plugin provides a server-side bridge. No Research Lab data or secret is bundled in this public repository.

## Configuration

Run the separate Research Lab FastAPI service inside a private network. Set environment variables on the **Backstage backend**:

- GOLFDB_RESEARCH_LAB_URL: trusted private service base URL, e.g. http://127.0.0.1:8000 for same-host development.
- GOLFDB_OPERATOR_KEY: same generated operator secret configured on the private Lab backend. Do not put it in frontend variables or a public config.
- GOLFDB_ARCHIVE_OPERATORS: comma-separated, verified canonical Backstage user entity refs. The default empty allowlist denies all archive operations.

Framework map accepts authenticated Backstage users. Raw archive reads and writes additionally require an allowlisted authenticated user; the bridge forwards the operator secret only to the trusted configured service. Missing configuration yields 503, invalid credentials 401/403. Uploads require octet-stream and are limited to 25 MiB. Identical filename/digest returns the existing receipt; raw bytes do not have a public download endpoint.

The separate Lab backend defaults to private local file storage; S3 is opt-in and requires an authorized pre-created bucket, IAM role, encryption and access policy. No cloud bucket, credentials, production database, API poller, normalized ingestion, publication job or billing has been activated here.

## Validation and rollout

The independent Lab backend has local synthetic upload/idempotency/auth tests. This Backstage host integration is a source change proposed for review. Run yarn install --immutable, yarn tsc, yarn build:frontend, yarn build:backend and authenticated browser smoke tests on the host before deployment. Verify unauthorized and non-allowlisted users receive denied requests, and validate synthetic file receipt and duplicate replay. Do not enable live collection or paid data access until separately approved.

Reference: https://backstage.io/docs/frontend-system/building-plugins/index/ and https://backstage.io/docs/backend-system/architecture/plugins/.
