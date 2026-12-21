# Backend-only cloud deployment — Railway (candidate, not yet provisioned)

The frontend is now designated for Vercel. Follow [Vercel and backend deployment](vercel-deployment.md) for current configuration.

## Project setup
Create a private Railway project named golfdb-plus-developer-platform in a US region, preferably near the existing Neon region if available. Connect the GitHub repository Nickolai-Brennan/golfdb_plus_backstage. Review workspace billing and set usage alerts or limits before enabling always-on services. Keep production credentials in the platform's secret variables; do not commit them.

### Service 1 — FastAPI
- Name: fastapi
- Source: GitHub main branch; root directory /services/fastapi
- Builder: existing Dockerfile; no custom start command is needed
- Environment variable PORT=8000 matches the Dockerfile
- HTTP healthcheck: /health; timeout: 120 seconds
- Continuous healthchecks: enabled where supported
- Restart policy: on failure, bounded retries (10 initially)
- Replicas: 1; disable serverless sleeping for an always-on service
- Initial resource planning: up to 1 vCPU/512 MiB RAM, subject to observation and plan limits.
- Leave public networking disabled initially. The starter exposes documentation and a non-sensitive liveness endpoint only. It is not an authenticated production business API.

The existing Dockerfile binds IPv4 on 0.0.0.0. Before calling it from other Railway services, verify private networking reachability; if the provisioned environment is IPv6-only, configure Uvicorn to bind the appropriate interface and retest. Use the platform's internal DNS only after verification.

### Service 2 — Backstage
Do not deploy this service until the official app compiles, the image exists, and real authorization is configured.
- Name: backstage; deploy a verified immutable image tag, not an assumed latest tag
- PORT=7007; backend listen port 7007
- HTTP healthcheck: /.backstage/health/v1/readiness (new backend system)
- Healthcheck timeout: 300 seconds
- Restart policy: on failure (10 initially); one replica; serverless sleeping disabled
- Initial runtime planning: up to 2 vCPU/2 GiB RAM, adjust from measurements; build separately with sufficient memory
- Keep the Neon project dedicated to Backstage. Set POSTGRES_HOST, POSTGRES_USER, POSTGRES_PASSWORD, BACKSTAGE_FRONTEND_URL, BACKSTAGE_BACKEND_URL and GITHUB_TOKEN using the existing production template and validated generated configuration. Set provider authentication variables only after choosing and configuring an actual auth provider.
- Do not expose the portal or enable guest access as a production workaround. Verify the authenticated HTTPS route, allowed identities, plugin authorization and catalog ingestion before announcing a live URL.

## Monitoring and maintenance
Railway should collect stdout/stderr logs, CPU/RAM metrics and per-service deployment history. Health checks and restart settings must be configured on the actual services after provisioning. Set spend alerts before deploying. Review repeated health failures; do not equate process liveness with database readiness.

For a Docker Compose fallback, both containers bind to loopback, have independent restart policies and health checks, and rotate logs with the local logging driver (three 10 MB files per container before compression/overhead). Docker restart policies handle exited containers, not merely unhealthy status; use monitoring and an explicit recovery procedure for sustained unhealthy states.

Run from the repo root on a Docker-enabled host:

```bash
docker compose -f infrastructure/docker-compose.yml up --build -d
docker compose -f infrastructure/docker-compose.yml ps
docker compose -f infrastructure/docker-compose.yml logs --tail=100 fastapi
curl --fail http://127.0.0.1:8000/health
```

Alternatively, run directly with Python 3.12 on an isolated dev machine:

```bash
python -m venv .venv
source .venv/bin/activate
cd services/fastapi
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Do not store credentials in any tracked file or add CI workflows until the native Backstage build passes. No host or public URL has been created by this configuration.
