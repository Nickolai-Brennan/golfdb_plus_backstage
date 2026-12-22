# Build from repository root; frontend is deployed independently to Vercel.
FROM node:24-trixie-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends python3 make g++ libsqlite3-dev ca-certificates && rm -rf /var/lib/apt/lists/*
RUN corepack enable
WORKDIR /app
COPY package.json yarn.lock .yarnrc.yml backstage.json tsconfig.json ./
COPY packages/app/package.json packages/app/package.json
COPY packages/backend/package.json packages/backend/package.json
RUN yarn install --immutable
COPY packages packages
RUN yarn tsc && yarn build:backend
FROM node:24-trixie-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv make g++ libsqlite3-dev ca-certificates && rm -rf /var/lib/apt/lists/* && corepack enable
COPY techdocs-requirements.txt /tmp/techdocs-requirements.txt
RUN python3 -m venv /opt/techdocs && /opt/techdocs/bin/pip install --no-cache-dir -r /tmp/techdocs-requirements.txt
ENV PATH="/opt/techdocs/bin:${PATH}"
WORKDIR /app
RUN chown node:node /app
USER node
ENV NODE_ENV=production
COPY --from=build --chown=node:node /app/package.json /app/yarn.lock /app/.yarnrc.yml /app/backstage.json /app/packages/backend/dist/skeleton.tar.gz ./
RUN tar xzf skeleton.tar.gz && rm skeleton.tar.gz && yarn workspaces focus --all --production
COPY --from=build --chown=node:node /app/packages/backend/dist/bundle.tar.gz ./
RUN tar xzf bundle.tar.gz && rm bundle.tar.gz
COPY --chown=node:node app-config.yaml app-config.production.yaml ./
EXPOSE 7007
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 CMD node -e "fetch('http://127.0.0.1:7007/.backstage/health/v1/readiness',{signal:AbortSignal.timeout(3000)}).then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
# Preserve explicitly configured origins; use Render’s public URL only as a fallback.
# Docker executes the JSON-form command without Render parsing nested shell quotes.
CMD ["/bin/sh","-c","if [ -z \"$BACKSTAGE_BACKEND_URL\" ] && [ -n \"$RENDER_EXTERNAL_URL\" ]; then export BACKSTAGE_BACKEND_URL=\"$RENDER_EXTERNAL_URL\"; fi; exec node packages/backend --config app-config.yaml --config app-config.production.yaml"]
