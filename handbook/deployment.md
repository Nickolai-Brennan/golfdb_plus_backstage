# Deployment workflow

All three repos are versioned and deployed independently. Review the catalog change when a service is added or its responsibility changes. Keep existing environment values and live URLs unchanged until verified.

## Backstage change

1. Checkout a branch; run the immutable Yarn install, type check, focused tests, frontend build and backend build.
2. Validate the YAML catalog and handbook; open a pull request.
3. Merge only after validation. Vercel builds the portal from main; Render Backstage backend auto-deploy is off and requires explicit deployment of the reviewed commit.
4. Verify Render readiness, signed-in catalog and Operations, TechDocs, and denial for an unregistered GitHub account. Confirm that unauthenticated proxy requests are rejected.
5. Keep the prior Render and Vercel deployment available; roll back both if the new version cannot authenticate or serves invalid contracts.

## Independent API cutover (separate release)

Validate independent /health, authenticated readiness, OpenAPI contract and representative read-only routes against the legacy deployment. Record compared commits, timestamp and results; then update client URLs in reviewed PRs. Do not infer parity from process liveness. Never change a database URL by copying it into a repository.

## Technical documentation cache

The container has MkDocs and TechDocs Core in a dedicated Python virtual environment. The only TechDocs annotation points to this reviewed repository. Local publishing is a regenerable cache suitable for a single preview replica. For multi-replica production, generate in CI and publish to approved persistent object storage; no new cloud resources are provisioned here.
