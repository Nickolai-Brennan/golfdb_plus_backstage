# Backstage reset runbook

## Baseline

The failed bootstrap and CI definitions were removed from the default branch.
The prior runs and Git history are retained. The generated official app did
not reach a successful backend build or source commit. The Python starter is
separate and does not depend on Backstage's CLI.

## Stage 1 — validate FastAPI

Run the README commands and confirm the health, documentation and OpenAPI
contract tests. Docker runtime validation is a separate step.

## Stage 2 — generate the genuine portal on a development machine

Follow https://backstage.io/docs/getting-started/ and use Node.js 24 and the
official generator in an interactive terminal outside this repository. Record
the generator version and use a supported version with its matching dependency
release. Do not add unsupported command flags.

```bash
npm install --global corepack
corepack enable
npx @backstage/create-app@<verified-version>
# When prompted, enter golfdb-plus-backstage.
cd golfdb-plus-backstage
yarn install
yarn install --immutable
yarn backstage-cli versions:check
yarn tsc
yarn build:backend
yarn test --watch=false
```

Replace the version placeholder before running. The previously used 0.9.4
generator did create files, but its resolved CLI crashed during compilation;
do not treat that version or dependency graph as validated. Investigate exact
package versions if the CLI repeats its command-registration failure.
Commit the scaffold and lockfile only after the gates pass. Use a review branch
and preserve this repo's catalog, Python service, env ignore rules, docs and
production configuration. Do not copy node_modules, local auth files or build
caches.

## Stage 3 — local portal and catalog

Run yarn start in the generated project. Import catalog-info.yaml and confirm
the Component provides the API and the OpenAPI contract appears in the portal.
Guest sign-in is only for local development. Use a dedicated authenticated
production configuration with explicit allowed identities/authorization and
disable guest access before deployment.

## Stage 4 — production

Keep the dedicated existing Neon database for Backstage only. Configure
POSTGRES_HOST, POSTGRES_USER, POSTGRES_PASSWORD and GITHUB_TOKEN via secure
runtime environment settings; never commit a .env file. Verify SSL, migrations,
permissions and base URLs. The existing app-config.production.yaml is a
template, not a validated production configuration; merge it with the generated
settings, remove sample catalog entities, configure real authentication and
review all access policies.

Follow https://backstage.io/docs/deployment/docker/ to build the official
image with a matching Node version and verified lockfile. On a persistent
container host set BACKSTAGE_IMAGE to a verified tag, not an unbuilt image.
After configuring infrastructure/.env and authentication:

```bash
docker compose --env-file infrastructure/.env \
  -f infrastructure/docker-compose.yml \
  -f infrastructure/docker-compose.backstage.yml up --build -d
```

Both services bind to loopback on the host by default. Configure a secured
HTTPS reverse proxy only after checking authentication and access policies.
Do not use the FastAPI starter as a replacement for the Node.js plugin backend.

## CI/CD reintroduction

No workflows are installed in this reset. Only after clean local build and
runtime checks should new CI run non-interactive tests against the committed
lockfile, build the two independent containers and publish approved images.
