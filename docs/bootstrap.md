# GolfDB+ Backstage

Status: bootstrap pending. Generate the official application with `npx @backstage/create-app@latest` in a separate directory, then copy generated files into this repository without overwriting deployment documentation.

Dedicated Neon project: `polished-bread-71884153`, PostgreSQL 17, database `backstage` (connection not yet tested).

This repository is currently public. Never commit credentials. Make it private before registering internal catalog data. Configure GitHub sign-in and authorization before exposing the portal.

Use the generated Dockerfile and lockfile. Run `yarn install --immutable`, `yarn tsc`, `yarn build:backend` and `yarn test` before publishing a container. Hosting is not yet selected.
