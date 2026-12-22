# Data Operations API v0.2

The independent FastAPI service exposes read-only internal operations metadata.
Its public process liveness route remains unchanged. Data Operations routes require
a high-entropy bearer credential, shared server-side with Backstage, not the browser.

- FastAPI base: `https://golfdb-plus-fastapi-7vak.onrender.com`
- OpenAPI: `/openapi.json`; interactive contract: `/docs`
- Backstage authenticated proxy: `/api/proxy/data-ops/<route>`
- Direct API prefix: `/api/v1/data-ops`

| Method | Route suffix | Response |
|---|---|---|
| GET | /readiness | Correct database + read-only transaction status |
| GET | /schema | Allowlisted tables, columns, constraints and row estimates |
| GET | /sources | Source keys, kinds, enabled state (never source config) |
| GET | /datasets | Dataset identifiers, grain and enabled state |
| GET | /runs | Run identifiers, timestamps and status (no checkpoint/error payload) |
| GET | /quality | Issues, codes, severity, timestamps (no raw details) |
| GET | /lineage | Recorded source/target asset links |
| GET | /models | Model keys and owner schema |
| GET | /mappings | Versioned private draft register |
| GET | /schedules | Disabled draft schedules in America/Detroit |

List routes document `limit` (1–200) and `offset` (0–100000) where applicable.
Failure modes: 401 for invalid/missing token; 422 for invalid parameters;
503 for unavailable or invalid configuration/database; 405 for writes.
The schema row counts are PostgreSQL estimates rather than exact table scans.

## Configuration

Use Render secret environment variables. Never commit actual values or print them.

- FastAPI: `DATA_OPS_API_TOKEN`, `DATA_OPS_DATABASE_URL`, `DATA_OPS_REGISTER_JSON`.
- Backstage backend: the matching `DATA_OPS_API_TOKEN`.
- Vercel: no new variables or API tokens.

The registry JSON includes only `version`, `status`, `mappings`, `schedules` from the private phase-1 register. The API rejects approved/active mappings or scheduled jobs. Upload a reviewed draft to Render; never the public repository.

Use the dedicated `golfdb_data_ops_reader` Neon role, with schema metadata access and explicitly granted column SELECT on ingestion/quality/model metadata; no read on player records or source credentials, no write permission. Keep the Backstage PostgreSQL database separate. All requests use explicit short read-only transactions, verified TLS, and bounded connect/query timeouts. Credentials are not logged.

## Verification / rollback

```bash
cd services/fastapi
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

After deployment verify /health, anonymous 401, authenticated readiness and route response shapes; confirm proxy rejects anonymous access. The proxy allows GET only; it accepts authenticated Backstage users/services, so enforce finer permissions before adding other users. No ingestion runs or migrations are triggered by this API. If a deployment fails, retain the previous healthy image and investigate; roll back app config/source together if needed. Revoke/rotate the dedicated role/token if decommissioning.

No PGA TOUR credential is required for these read-only operations APIs. Upstream data collection remains a separate reviewed phase.
