# Platform operations release validation — 2026-12-22

Backstage 1.58.0, Node 24.24.0, Yarn lock with existing resolved dependency versions.

| Check | Result |
| --- | --- |
| Catalog: Backstage schema parsing, unique refs, owner and dependency edges, OpenAPI contract | PASS — 11 entities |
| TypeScript no-emit check | PASS |
| Frontend tests | PASS — 9 tests in 3 suites (including allowed/denied mock API journeys) |
| Backend policy tests | PASS — 2 tests (owner allowed, unknown/missing identities denied) |
| Frontend production build | PASS — static bundle generated |
| Backend production build | PASS — bundle and skeleton archives generated |
| Merged production configuration schema check | PASS — dummy environment values only |
| TechDocs Core 1.7.1 / strict MkDocs build | PASS — five handbook pages |
| Immutable Yarn resolution | PASS — completed without lockfile changes |
| Full fresh immutable install | NOT VERIFIED — offline fetch failed due to absent package archives. Builds used existing exact-lock dependency cache; CI must verify a fresh installation. |
| Container build/start, real GitHub sign-in, real proxy denial/readiness and TechDocs rendering | NOT VERIFIED — release acceptance checks |
| Independent API parity / traffic change | NOT performed, intentionally |

Existing React/Material UI and testing-library peer dependency warnings remain. No dependency versions were upgraded. The root dev packages and backend module use already-locked versions; the new MkDocs dependency is pinned separately. No service credentials were accessed, altered or committed.

This change does not authorize ingestion, archive operations, repository auto-writes, database migrations, billing changes or service cutover.
