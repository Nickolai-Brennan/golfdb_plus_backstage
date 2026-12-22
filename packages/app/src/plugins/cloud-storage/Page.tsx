import React,{useState} from 'react';
import {useApi,discoveryApiRef,fetchApiRef} from '@backstage/core-plugin-api';
type Receipt={id:string,filename:string,sha256:string,size_bytes:number,provider:string,status:string};
export function CloudStoragePage(){
 const discovery=useApi(discoveryApiRef),request=useApi(fetchApiRef);
 const [items,setItems]=useState<Receipt[]>([]),[file,setFile]=useState<File|null>(null),[message,setMessage]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false);
 async function run(upload:boolean){
  setBusy(true);setError('');setMessage('');
  try{const base=await discovery.getBaseUrl('research-lab');
   if(upload){if(!file||file.size===0||file.size>25*1024*1024)throw Error('Select a nonempty authorized file, max 25 MiB.');const r=await request.fetch(base+'/archive?filename='+encodeURIComponent(file.name),{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file});if(!r.ok)throw Error('Archive failed: '+r.status+'; check receipts before retry.');setMessage(r.status===201?'New revision archived.':'Exact revision already archived.');setFile(null)}
   const r=await request.fetch(base+'/archive');if(!r.ok)throw Error('Archive catalog unavailable: '+r.status);setItems(await r.json());setLoaded(true)
  }catch(e){setError(String(e));}finally{setBusy(false)}
 }
 return <main style={{padding:24}}><h1>GolfDB+ | Raw Source Archive</h1><p>Authorized operators can retain original bytes and catalog source revisions. Files are pending rights review.</p><button onClick={()=>run(false)} disabled={busy}>Load private catalog</button>
 <fieldset disabled={busy||!loaded} style={{margin:'20px 0',padding:16}}><legend>Archive authorized source</legend><input aria-label="Source file" type="file" onChange={e=>setFile(e.target.files?.[0]||null)}/><button onClick={()=>run(true)} disabled={!file}>Archive file</button></fieldset>
 {message&&<p role="status">{message}</p>}{error&&<p role="alert">{error}</p>}
 <table style={{width:'100%',textAlign:'left'}}><thead><tr><th>File</th><th>Bytes</th><th>SHA-256</th><th>Provider</th><th>Review status</th></tr></thead><tbody>{items.map(r=><tr key={r.id}><td>{r.filename}</td><td>{r.size_bytes}</td><td>{r.sha256}</td><td>{r.provider}</td><td>{r.status}</td></tr>)}</tbody></table>{loaded&&!items.length&&<p>No archived sources.</p>}</main>
}
