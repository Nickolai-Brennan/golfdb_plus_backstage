# GolfDB+ Backstage — clean restart

This repository contains a minimal Python developer API and a Backstage software
catalog descriptor. Backstage itself is not installed yet. All failed GitHub
Actions workflows have been removed; restore CI only after a successful local
portal build and smoke test.

## Architecture

- Backstage: React/TypeScript developer portal and Node.js plugin/catalog backend.
- FastAPI: independent Python service for future GolfDB+ APIs and model services.
- Dedicated Neon PostgreSQL: reserved for Backstage plugin/catalog persistence.
  The starter API does not access Neon or other project databases.
- Docker Compose: persistent, separate processes. Only the FastAPI service runs
  by default; the portal requires a verified image and authentication.

## Run the FastAPI starter

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
cd services/fastapi
pip install -r requirements-dev.txt
python export_openapi.py
python -m unittest discover -s tests -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://localhost:8000/docs or http://localhost:8000/openapi.json.
Alternatively, from the root with Docker Compose installed:

```bash
docker compose -f infrastructure/docker-compose.yml up --build -d
docker compose -f infrastructure/docker-compose.yml ps
curl --fail http://localhost:8000/health
```

The endpoint is a process liveness check, not a database readiness check.
It returns HTTP 200 and a typed JSON body:
`{"status":"ok","service":"golfdb-developer-api"}`.
No authentication is required for this non-sensitive endpoint. No mutation,
database or business endpoints exist yet.

## Register the API in Backstage

After installing the genuine portal, import the repository's
`catalog-info.yaml` via the catalog registration UI. It contains a team,
system, service component and API entity. The referenced OpenAPI snapshot is
generated directly from the FastAPI app. It describes a local server only;
for deployment, set the actual HTTPS API server URL, regenerate the snapshot,
and configure narrowly scoped CORS/authentication before enabling browser API
calls. Local FastAPI Swagger UI is available independently.

## Prepare Backstage separately

Follow [the reset runbook](docs/bootstrap.md). Do not reintroduce an automated
generator or use unverified Docker images. No credentials should be committed
to this public repository. Do not import private catalog data until access
controls and repository visibility are reviewed.
