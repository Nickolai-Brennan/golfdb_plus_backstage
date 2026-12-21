# GolfDB+ Backstage production operations — 2026-12-21

## Observed production status

- Vercel project `golfdb-plus-backstage`, team `golfdbplus`, production branch `main`.
- Commit `2090eb07c992304313f73acfc2998e21580d7cda`, deployment `dpl_BWUoNtcnZvLQxzxM6A35UYkDoxo9`, status READY.
- HTTPS production URL: https://golfdb-plus-backstage.vercel.app ; HTTP 200 verified, browser rendered the GitHub sign-in page.
- The deployed frontend config includes the explicit placeholder `https://backend-not-configured.invalid`. Authentication and catalog access are therefore NOT validated.
- Dedicated Neon project `polished-bread-71884153`, main branch `br-little-haze-bnvnt170`, database `backstage`, role `backstage_owner`, PostgreSQL 17. Verified one direct read/write compute and the database. Free plan: six-hour recovery window and one existing manual snapshot `snap-sweet-thunder-bn087fhg`; no automatic schedule.

## Service deployment configuration (requires a connected persistent container host)

| Setting | backstage | fastapi |
| --- | --- | --- |
| Git source | This repository, main | This repository, main |
| Build context | Repository root | `services/fastapi` |
| Dockerfile | `packages/backend/Dockerfile` | `services/fastapi/Dockerfile` |
| Port | 7007 | 8000 |
| Health check | `/.backstage/health/v1/readiness` | `/health` |
| Health timeout | 300 seconds | 120 seconds |
| Restart | on failure, bounded retries | on failure, bounded retries |
| Public ingress | HTTPS only; protect until login verified | None |
| Logging | stdout/stderr to host log collector | stdout/stderr to host log collector |

On Railway, set `RAILWAY_DOCKERFILE_PATH=packages/backend/Dockerfile` on the Backstage service with repo root as source. FastAPI root is `/services/fastapi`; keep it private. Set `PORT` to the container's corresponding fixed port. Use the host UI/Infrastructure-as-Code supported by the selected host version, not deprecated Railway config-as-code for newly created services. Review usage limits before persistent services start.

## OAuth sequence

1. Obtain the actual public HTTPS backend origin from the container host; do not guess or register a placeholder callback.
2. Register GitHub OAuth App `GolfDB+ Backstage` in your GitHub developer settings. Homepage is `https://golfdb-plus-backstage.vercel.app`; callback is `<actual backend HTTPS origin>/api/auth/github/handler/frame`.
3. Put the client ID and secret into backend-only `AUTH_GITHUB_CLIENT_ID` and `AUTH_GITHUB_CLIENT_SECRET`. Set `BACKSTAGE_FRONTEND_URL`, `BACKSTAGE_BACKEND_URL`, `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and scoped `GITHUB_TOKEN` on backend only. Existing resolver uses immutable GitHub user ID; guest sign-in is disabled. Never commit or expose a password or token in frontend build variables.
4. Set only the public `BACKSTAGE_BACKEND_URL` on the Vercel production environment and redeploy. Validate real HTTPS browser login, unauthorized account rejection, catalog data from Neon, and persistence after a controlled service restart.
5. Configure a restrictive permission policy before onboarding other users; the default scaffold permits authenticated users broadly.

## Backup and logging

- The independent [backup job](../infrastructure/backups/README.md) is prepared and its five offline runner tests pass. Actual encrypted backups require a private durable destination, PostgreSQL client access and an encryption recipient. Daily suggested schedule `0 7 * * *` UTC; no scheduler enabled yet. Keep the existing Neon snapshot.
- Vercel Hobby does not support external log drains. It currently provides native deployment logs. Use the container host's log collection for both backend services. A single external destination collecting all three layers needs an eligible plan and approved private ingestion endpoint. No upgrades or paid hosting have been purchased.
