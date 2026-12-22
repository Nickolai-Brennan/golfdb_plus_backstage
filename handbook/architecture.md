# Architecture

Three repositories remain independent. The customer frontend is deliberately minimal. Backstage owns developer tooling; the actual FastAPI application belongs to the independent backend.

| Repo | Runtime | Ownership |
| --- | --- | --- |
| [golfdb_plus_frontend](https://github.com/Nickolai-Brennan/golfdb_plus_frontend) | React/Vite on Vercel | Customer-facing shell |
| [golfdb_plus_backend](https://github.com/Nickolai-Brennan/golfdb_plus_backend) | Python FastAPI on Render | Versioned API, tests and data access |
| [golfdb_plus_backstage](https://github.com/Nickolai-Brennan/golfdb_plus_backstage) | React on Vercel; Node/Backstage on Render | Catalog, auth, documentation and operational visibility |

The current legacy FastAPI service remains in operation while the independent backend undergoes parity verification. The catalog explicitly distinguishes the two deployments.

Backstage PostgreSQL is separated from the golfdb_plus data database. The browser uses a Backstage session; its API proxy supplies the server-side read-only credential. No privileged token is exposed to the frontend.

The data flow remains shot → hole → round → event → season → career. The portal observes source/dataset metadata and lineage; it does not calculate or ingest golf data.
