import { coreServices, createBackendPlugin } from '@backstage/backend-plugin-api';
import express, { Request, Response, NextFunction } from 'express';
import { Readable } from 'node:stream';

const MAX_BYTES = 100 * 1024 * 1024;
// Authenticated server-to-server bridge. The browser never sees the operator/S3 keys.
export default createBackendPlugin({
  pluginId: 'research-lab',
  register(env) {
    env.registerInit({
      deps: { router: coreServices.httpRouter, httpAuth: coreServices.httpAuth },
      async init({ router, httpAuth }) {
        const base = process.env.GOLFDB_RESEARCH_LAB_URL?.replace(/\/$/, '');
        const key = process.env.GOLFDB_OPERATOR_KEY;
        const allow = new Set((process.env.GOLFDB_ARCHIVE_OPERATORS || '').split(',').map(s => s.trim()).filter(Boolean));
        const app = express.Router();
        const authenticated = async (req: Request, res: Response, next: NextFunction) => {
          try { await httpAuth.credentials(req, { allow: ['user'] }); next(); }
          catch { res.status(401).json({ error: 'Backstage user authentication required' }); }
        };
        const operator = async (req: Request, res: Response, next: NextFunction) => {
          try {
            const principal = (await httpAuth.credentials(req, { allow: ['user'] })).principal;
            if (principal.type !== 'user' || !allow.has(principal.userEntityRef)) {
              res.status(403).json({ error: 'Archive operator permission required' }); return;
            }
            next();
          } catch { res.status(401).json({ error: 'Backstage user authentication required' }); }
        };
        async function proxy(res: Response, path: string, init: RequestInit = {}, timeout = 30_000) {
          if (!base || !key) { res.status(503).json({ error: 'Research Lab service not configured' }); return; }
          try {
            const r = await fetch(base + path, { ...init, headers: { ...init.headers, 'X-Research-Operator-Key': key }, signal: AbortSignal.timeout(timeout) });
            res.setHeader('Cache-Control', 'private, no-store');
            res.status(r.status).type('application/json').send(await r.text());
          } catch { res.status(502).json({ error: 'Research Lab unavailable; inspect receipts before retry' }); }
        }
        app.get('/stack', authenticated, (_req, res) => proxy(res, '/api/v1/catalog/stack?limit=250'));
        app.get('/archive/status', operator, (_req, res) => proxy(res, '/api/v1/archive/status'));
        app.get('/archive', operator, (_req, res) => proxy(res, '/api/v1/archive?limit=250'));
        app.get('/archive/discovery', operator, (_req, res) => proxy(res, '/api/v1/archive/discovery?limit=250'));
        app.post('/archive', operator, (req, res) => {
          if (typeof req.query.filename !== 'string' || req.query.approved !== 'true' || !req.is('application/octet-stream')) {
            res.status(400).json({ error: 'Original bytes, filename and explicit archival approval required' }); return;
          }
          if (Number(req.headers['content-length']) > MAX_BYTES) { res.status(413).json({ error: 'File exceeds 100 MiB' }); return; }
          // Stream to the FastAPI spool; the API independently checks actual bytes and size.
          const init = { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' },
            body: Readable.toWeb(req) as unknown as BodyInit, duplex: 'half' } as RequestInit;
          return proxy(res, '/api/v1/archive?approved=true&filename=' + encodeURIComponent(req.query.filename), init, 180_000);
        });
        router.use(app);
      },
    });
  },
});
