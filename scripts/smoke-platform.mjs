// A manually initiated, credential-free release smoke test, not API polling.
// Only fixed GolfDB+ service origins and GET requests; never print response bodies.
const probes = [
  ['Legacy API liveness', 'https://golfdb-plus-fastapi-7vak.onrender.com/health', r => r.ok, async r => {
    const d = await r.json(); return d.status === 'ok' && d.service === 'golfdb-developer-api';
  }],
  ['Independent API liveness', 'https://golfdb-plus-backend.onrender.com/health', r => r.ok, async r => {
    const d = await r.json(); return d.status === 'ok' && d.service === 'golfdb-developer-api';
  }],
  ['Backstage backend readiness', 'https://golfdb-plus-backstage-backend-7vak.onrender.com/.backstage/health/v1/readiness', r => r.ok],
  ['Backstage frontend', 'https://golfdb-plus-backstage.vercel.app/', r => r.ok],
  ['Legacy API anonymous denial', 'https://golfdb-plus-fastapi-7vak.onrender.com/api/v1/data-ops/readiness', r => [401, 403].includes(r.status)],
  ['Independent API anonymous denial', 'https://golfdb-plus-backend.onrender.com/api/v1/data-ops/readiness', r => [401, 403].includes(r.status)],
  ['Backstage proxy anonymous denial', 'https://golfdb-plus-backstage-backend-7vak.onrender.com/api/proxy/data-ops/readiness', r => [401, 403].includes(r.status)],
];

const results = await Promise.all(probes.map(async ([name, url, accept, parse]) => {
  try {
    const res = await fetch(url, { method: 'GET', redirect: 'error', signal: AbortSignal.timeout(60_000) });
    const pass = accept(res) && (!parse || await parse(res));
    return { name, pass, outcome: `HTTP ${res.status}` };
  } catch {
    return { name, pass: false, outcome: 'network, timeout, redirect or malformed response' };
  }
}));
for (const result of results) console.log(`${result.pass ? 'PASS' : 'FAIL'} ${result.name}: ${result.outcome}`);
console.log('These checks do not verify an OAuth session, authenticated parity or GolfDB+ data coverage.');
if (results.some(r => !r.pass)) process.exitCode = 1;
