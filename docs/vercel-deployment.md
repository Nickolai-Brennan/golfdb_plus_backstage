# GolfDB+ Backstage deployment

## 1. Vercel frontend

- Team: `golfdbplus`; project: `golfdb-plus-backstage`.
- Git repository: `Nickolai-Brennan/golfdb_plus_backstage`; production branch: `main`.
- Root directory: repository root; framework: Other; Node: 24.x.
- Install: `corepack yarn@4.13.0 install --immutable`; build: `NODE_OPTIONS=--max-old-space-size=6144 corepack yarn@4.13.0 build:frontend`; output: `packages/app/dist`.
- `vercel.json` installs an SPA fallback so deep links work.
- `BACKSTAGE_FRONTEND_URL`: optional explicit production origin, otherwise Vercel system project URL.
- `BACKSTAGE_BACKEND_URL`: actual HTTPS origin of the container backend. Set it before real sign-in; redeploy after updating it. The build deliberately uses an unresolvable `.invalid` address in Vercel if no backend is configured. This only produces a static sign-in shell, not a live dashboard.
- Never put PostgreSQL, GitHub OAuth client secrets or GitHub tokens in Vercel frontend variables or browser configs. Production and preview frontends must be treated independently. Preview URLs do not automatically receive authorization in the production backend; use a separate preview backend or explicitly reviewed allowed origin before enabling sign-in there.
- Automatic production deployments on `main`; preview builds on other branches through Vercel Git integration.

## 2. Persistent backend containers

Choose a container host (Railway/Render or own Docker host), preferably in a US region close to Neon. No hosting account or paid service has been provisioned here.

Build from the repository root after lockfile validation:

```bash
docker build -f packages/backend/Dockerfile -t golfdb-backstage:1.58.0 .
```

For the Backstage container, set the variables in `infrastructure/.env.example` in the host secret manager. Use the dedicated Neon `backstage` database with the **direct** hostname, TLS verification and schema-per-plugin isolation. Bind port 7007; use an HTTPS ingress. Configure `/.backstage/health/v1/readiness`, continuous monitoring where supported, restart on process failure, and one replica initially. Check database authentication and catalog ingestion separately; a successful HTTP readiness probe is not a restore test.

Use the FastAPI Dockerfile under `services/fastapi` with private networking, port 8000, and `/health`. Configure independent resource limits and restart policy. The starter has no data or authenticated business endpoints; keep it private. Its liveness endpoint does not test database access.

For local Compose, use a verified image in `BACKSTAGE_IMAGE` and secure `.env` in `infrastructure`, then:

```bash
docker compose -f infrastructure/docker-compose.yml -f infrastructure/docker-compose.backstage.yml up -d
docker compose -f infrastructure/docker-compose.yml -f infrastructure/docker-compose.backstage.yml ps
```

## 3. Authentication and permissions

Register a GitHub OAuth App in your own GitHub settings: homepage = Vercel production frontend origin; callback = `https://YOUR-BACKEND/api/auth/github/handler/frame`. Set `AUTH_GITHUB_CLIENT_ID`, `AUTH_GITHUB_CLIENT_SECRET` on backend only. Install a least-privilege GitHub token for catalog reads as `GITHUB_TOKEN` on the backend only. GitHub ID `94417625` is annotated on the owner User entity; the configured immutable-ID resolver only resolves catalog users with matching annotations. No guest provider is loaded. The upgraded portal applies a sole-owner permission policy, read-only catalog and disables executable scaffolder/MCP/Kubernetes backends. Review the proxy and all permission boundaries before adding users. Test an unauthorized GitHub account is denied. If frontend and backend are cross-site, test browser cookie restrictions and use same-site custom subdomains if needed.

## 4. Centralized observability

Both backend containers log to stdout/stderr; use the platform's centralized service-log view, with time, service, deployment and severity fields. Docker fallback aggregates both services via `docker compose ... logs --timestamps` and rotates locally (10 MB × 3 per service). Keep credentials and request payloads out of logs. Vercel retains build and request logs in its dashboard; the verified team plan is Hobby, which does not support external log drains. No external drain is configured. A single cross-platform log store requires a selected protected ingestion destination, compatible Vercel plan, and host-side forwarder. Configure a Vercel log drain and a backend log forwarder to that same destination, validate delivery on each service and restrict dashboard access. Do not send secrets or private catalog contents to a public log endpoint.

## 5. Neon backup and recovery

Dedicated project `polished-bread-71884153`, main branch `br-little-haze-bnvnt170`, PostgreSQL 17. On 2026-12-21 the project was on Free with six-hour instant restore and no scheduled backups. A manual pre-deployment snapshot was created: `snap-sweet-thunder-bn087fhg`. Neon Free supports one manual snapshot; native scheduled backups require a paid plan. Do not delete the snapshot or upgrade without review. Once scheduled backups are supported, configure daily snapshots retained for seven days and verify them in Neon; run a restore exercise into a separate branch before production data is relied upon. Optional independent encrypted pg_dump backups require private storage and a job runner; do not commit backups.

## 6. Acceptance gates

- Immutable install, TypeScript check, frontend build, backend build, container startup and health.
- Vercel Git integration verifies production build and SPA route refresh; actual frontend/ backend URLs match production settings.
- Authorized GitHub login, rejected unregistered login, successful catalog reads and API contract display; database restart persistence.
- Both services' log streams and health alerts visible; backup verified and separate-branch restore tested.
- Never announce an operational portal until these runtime gates pass.

References: https://backstage.io/docs/deployment/docker/ ; https://backstage.io/docs/auth/github/provider/ ; https://vercel.com/docs/git ; https://neon.com/docs/introduction/plans
