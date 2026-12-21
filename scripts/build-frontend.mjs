// Build the official React workspace using public URLs only. No database or OAuth secrets.
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = fileURLToPath(new URL('..', import.meta.url));
const vercelHost = process.env.VERCEL_ENV === 'production'
  ? process.env.VERCEL_PROJECT_PRODUCTION_URL || process.env.VERCEL_URL
  : process.env.VERCEL_URL;
const frontend = process.env.BACKSTAGE_FRONTEND_URL || (vercelHost ? `https://${vercelHost}` : 'http://localhost:3000');
// The static shell can be built before a container host exists. It cannot authenticate until set.
const backend = process.env.BACKSTAGE_BACKEND_URL || (vercelHost ? 'https://backend-not-configured.invalid' : 'http://localhost:7007');
for (const [name, value] of Object.entries({frontend, backend})) {
  const url = new URL(value);
  if (url.origin !== value || !['https:', 'http:'].includes(url.protocol) || (vercelHost && url.protocol !== 'https:')) {
    throw new Error(`Invalid ${name} origin: use a bare HTTP(S) origin, HTTPS on Vercel`);
  }
}
if (backend.endsWith('.invalid')) console.warn('Backstage backend is not provisioned; this is a static login shell only.');
const result = spawnSync('corepack', ['yarn@4.13.0', 'workspace', 'app', 'build', '--config', path.join(root, 'app-config.frontend.yaml')], {
  cwd: root,
  env: {...process.env, BACKSTAGE_FRONTEND_URL: frontend, BACKSTAGE_BACKEND_URL: backend},
  stdio: 'inherit',
});
if (result.error) throw result.error;
if (result.status !== 0) process.exit(result.status ?? 1);
