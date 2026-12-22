# GolfDB+ coordinated environment workflow

The repositories remain independent Git checkouts, with their own histories,
dependencies, CI pipelines and deployment targets. Backstage owns only the
coordination workflow; do not copy the Python backend into Backstage to run
locally.

## Connection matrix

| Component | Local address | Runtime | Hosted destination | Startup / smoke |
|---|---|---|---|---|
| Independent FastAPI | 127.0.0.1:8000 | Python 3.12, isolated venv | golfdb-plus-backend.onrender.com | JSON GET /health; anonymous protected request denied |
| Customer frontend | 127.0.0.1:5173 | Node 24.15+, npm ci | golfdb-plus-frontend.vercel.app | HTML root; exact JSON GET /api/health forwarded to local API |
| Backstage backend | localhost:7007 | Node 24.15+, Yarn 4.13.0 | golfdb-plus-backstage-backend-7vak.onrender.com | /.backstage/health/v1/readiness; anonymous proxy request denied |
| Backstage portal | localhost:3000 | same Yarn workspace | golfdb-plus-backstage.vercel.app | HTML root; browser sign-in page; link from customer frontend |
| Data store | optional local read-only DSN | PostgreSQL / Neon | existing private data database | authenticated /api/v1/data-ops/readiness; no data writes |
| Backstage DB | embedded PostgreSQL (local); isolated PostgreSQL 17 (CI) | separate plugin database | existing Backstage Neon | Backstage readiness; never use app DB for plugin migrations |
| Legacy FastAPI | not launched locally | existing service | golfdb-plus-fastapi-7vak.onrender.com | retained for hosted routing pending cutover |

Credentials:

- `DATA_OPS_API_TOKEN`: server-to-server, local value >=32 characters. Used by local Backstage proxy and FastAPI, never a browser variable.
- `DATA_OPS_DATABASE_URL`: optional developer-only read-only DSN; leave unset for liveness-only smoke. TLS verification remains enforced.
- `DATA_OPS_REGISTER_JSON`: optional private draft mapping register, not needed by startup.
- `GITHUB_TOKEN`: local Backstage read-only catalog credential.
- `AUTH_GITHUB_CLIENT_ID` and `AUTH_GITHUB_CLIENT_SECRET`: developer OAuth app; use the local callback URL `http://localhost:7007/api/auth/github/handler/frame`. Never reuse test placeholders in production.
- Public origins `GOLFDB_API_ORIGIN` and `VITE_BACKSTAGE_URL` are injected by the launcher. Production URLs are still controlled by deployment configuration.

## Local launch (Linux, macOS or WSL)

Create three sibling repositories under a common parent, not nested within one another:

```bash
mkdir -p ~/golfdb-workspace && cd ~/golfdb-workspace
git clone https://github.com/Nickolai-Brennan/golfdb_plus_backend.git
git clone https://github.com/Nickolai-Brennan/golfdb_plus_frontend.git
git clone https://github.com/Nickolai-Brennan/golfdb_plus_backstage.git
# Python 3.12, Node 24.15+ (24.x), npm and Corepack must be on PATH.
# Install native compiler tooling for Backstage dependencies.
corepack enable
python3.12 golfdb_plus_backstage/tools/stack/stack.py prepare
python3.12 golfdb_plus_backstage/tools/stack/stack.py test
```

Export the developer credentials from your trusted secret manager/environment
(not a committed .env file). Then start all four processes:

```bash
python3.12 golfdb_plus_backstage/tools/stack/stack.py up
```

The launcher checks the repos, prints each commit SHA, refuses occupied ports,
starts the API first, waits for the Backstage backend, starts Vite, then starts
the portal. It uses bounded checks and stops only its own process groups on
failure or Ctrl+C. Private logs live in the temporary folder printed at startup.
A missing developer token or OAuth configuration fails preflight. Actual
GitHub sign-in requires that the developer OAuth application is configured.

## GitHub Actions

- **GolfDB+ integrated stack** (`.github/workflows/stack-ci.yml`): central
  push/PR and manual runs; reusable by the two independent caller repositories.
  Checks out three independent refs, records resolved commit SHAs, installs
  locked dependencies, runs unit tests, checks generated OpenAPI and compares it with the Backstage catalog snapshot, builds the customer
  frontend and Backstage workspaces, and launches all four services.
  A disposable PostgreSQL container holds Backstage plugin data, and CI
  uses synthetic credentials; it does not connect to Neon or real OAuth.
  Chromium checks the real frontend link and same-origin public health
  request, the GitHub sign-in screen and absence of guest entry. No real
  user sign-in or live database test is implied by success.
- **GolfDB+ hosted connection gate** (`.github/workflows/stack-live.yml`):
  manually verifies the current live hosts and public API proxy; strict mode
  also verifies both protected backend readiness endpoints. Supply secrets
  named `GOLFDB_LEGACY_DATA_OPS_API_TOKEN` and
  `GOLFDB_INDEPENDENT_DATA_OPS_API_TOKEN` in Backstage repository Actions
  secrets. Without them, strict mode fails rather than reporting readiness.
  Optional non-strict mode checks only public liveness/denial. This workflow
  does not deploy, change credentials, run ingestion, or modify Neon.

## Hosted release order and cutover gate

1. Run the integrated stack against the proposed commit set; record the SHAs.
2. Deploy the separate FastAPI service from the reviewed backend commit and
   verify its health, OpenAPI contract, anonymous denial, authenticated
   read-only readiness and returned-data parity.
3. Only after independently confirming parity, update hosted Backstage proxy
   and frontend Vercel rewrite together in separate reviewed PRs. Redeploy
   the Backstage backend and then the portal and customer frontend.
4. Run the hosted connection gate; confirm OAuth sign-in and catalog access
   manually against production. Retain the prior deploy and legacy endpoint
   for rollback until the cutover passes.

If an API contract changes, include the updated Backstage catalog snapshot in the coordinated commit set. Use the central manual workflow with explicit backend/frontend refs to validate coordinated changes before release.

The current Vercel Git integrations still build from their own repositories.
Render services are manually deployed; this is a verification workflow, not
an automatic production promotion. The current production routing remains
pointed at the legacy API until the cutover gate passes. A green integration
run cannot prove cloud credentials, live data parity or OAuth access.
