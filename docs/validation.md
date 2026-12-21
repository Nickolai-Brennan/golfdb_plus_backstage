# Build validation — 2026-12-21

Scaffold generator: `@backstage/create-app@0.9.5`; Backstage 1.58.0; Node v24.24.0; Yarn 4.13.0.

| Check | Local status |
| --- | --- |
| Initial complete install | PASS (warnings, exit 0) |
| Immutable reinstall | PASS (warnings, exit 0) |
| `yarn tsc` | PASS (exit 0) |
| `yarn build:backend` | PASS (exit 0, backend bundle and skeleton archives produced) |
| `yarn build:frontend` | PASS (exit 0, static index and assets produced) |
| Python FastAPI unit tests | PASS (4 tests) |
| YAML and deployment JSON syntax | PASS |
| Docker container build/start | NOT RUN (Docker unavailable in validator) |
| Authenticated portal and Neon live access | NOT RUN (backend host and OAuth credentials missing) |

The generated scaffold's direct Backstage versions are pinned and the full lockfile is committed. Yarn reports nonblocking peer-dependency warnings (including Material UI, React and test dependencies); review upstream dependency updates before upgrading. The initial Vercel deployment invoked global Yarn 1.22.19 despite Corepack activation. The subsequent configuration explicitly invokes Corepack Yarn 4.13.0 for install and build to avoid this conflict. Remote successful deployment must still be confirmed.
