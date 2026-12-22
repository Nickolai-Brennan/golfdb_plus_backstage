import { useState } from 'react';
import { useApi, discoveryApiRef, fetchApiRef } from '@backstage/core-plugin-api';

type Receipt = { id: string; filename: string; sha256: string; size_bytes: number; provider: string; status: string };
type Status = { live_verified: boolean; max_bytes: number; multipart_threshold_bytes: number };
export function CloudStoragePage() {
  const discovery = useApi(discoveryApiRef), request = useApi(fetchApiRef);
  const [items, setItems] = useState<Receipt[]>([]), [pending, setPending] = useState<Receipt[]>([]);
  const [file, setFile] = useState<File | null>(null), [approved, setApproved] = useState(false);
  const [message, setMessage] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  async function run(upload: boolean) {
    setBusy(true); setError(''); setMessage('');
    try {
      const base = await discovery.getBaseUrl('research-lab');
      if (upload) {
        if (!approved || !file || file.size === 0 || !status || file.size > status.max_bytes) throw Error('Select an explicitly approved nonempty file within the displayed size limit.');
        const r = await request.fetch(base + '/archive?approved=true&filename=' + encodeURIComponent(file.name), { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
        if (!r.ok) throw Error('Archive failed: ' + r.status + '; check receipts before retry.');
        setMessage(r.status === 201 ? 'New revision archived and verified.' : 'Exact revision already archived.'); setFile(null); setApproved(false);
      }
      const [s, a, d] = await Promise.all(['/archive/status', '/archive', '/archive/discovery'].map(path => request.fetch(base + path)));
      if (!s.ok || !a.ok || !d.ok) throw Error('Private catalog unavailable. Verify permission and connector configuration.');
      setStatus(await s.json()); setItems(await a.json()); setPending(await d.json());
    } catch (e) { setError(String(e)); setStatus(null); } finally { setBusy(false); }
  }
  function table(rows: Receipt[]) {
    return <table style={{ width: '100%', textAlign: 'left' }}><thead><tr><th>File</th><th>Bytes</th><th>SHA-256</th><th>Review status</th></tr></thead><tbody>{rows.map(r => <tr key={r.id}><td>{r.filename}</td><td>{r.size_bytes.toLocaleString()}</td><td style={{ overflowWrap:'anywhere' }}>{r.sha256}</td><td>{r.status}</td></tr>)}</tbody></table>;
  }
  return <main style={{ padding: 24 }}><h1>GolfDB+ | Raw Source Archive</h1><p>Private source discovery and authorized archival. Metadata cataloging does not authorize ingestion or distribution.</p>
    <button onClick={() => run(false)} disabled={busy}>Load private catalog</button>
    {status && <p role="status">Private bucket verified · max {status.max_bytes / 1048576} MiB · multipart ≥ {status.multipart_threshold_bytes / 1048576} MiB</p>}
    <fieldset disabled={busy || !status} style={{ margin: '20px 0', padding: 16 }}><legend>Archive authorized source</legend><input aria-label="Source file" type="file" onChange={e => { setFile(e.target.files?.[0] || null); setApproved(false); }} />
      <label style={{display:'block',margin:'12px 0'}}><input type="checkbox" checked={approved} onChange={e => setApproved(e.target.checked)} /> I have approved this file for private archival only.</label>
      <button onClick={() => run(true)} disabled={!file || !approved}>Archive file</button></fieldset>
    {message && <p role="status">{message}</p>}{error && <p role="alert">{error}</p>}
    <h2>Discovered sources ({pending.length})</h2><p>Metadata only — original bytes not uploaded.</p>{table(pending)}
    <h2>Archived revisions ({items.length})</h2>{table(items)}{status && !items.length && <p>No approved raw source files archived.</p>}
  </main>;
}
