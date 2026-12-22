import React,{useEffect,useState} from 'react';
import {useApi,discoveryApiRef,fetchApiRef} from '@backstage/core-plugin-api';
type Component={id:string,title:string,category:string,status:string,role:string,links:string[]};
export function FrameworkMapPage(){
 const discovery=useApi(discoveryApiRef),request=useApi(fetchApiRef);
 const [nodes,setNodes]=useState<Component[]>([]),[picked,setPicked]=useState('fastapi'),[error,setError]=useState(''),[loading,setLoading]=useState(true);
 useEffect(()=>{const controller=new AbortController();(async()=>{try{const base=await discovery.getBaseUrl('research-lab');const r=await request.fetch(base+'/stack',{signal:controller.signal});if(!r.ok)throw Error('Registry unavailable: '+r.status);const x=await r.json();setNodes(x.items);}catch(e){if(!controller.signal.aborted)setError(String(e));}finally{if(!controller.signal.aborted)setLoading(false)}})();return()=>controller.abort()},[discovery,request]);
 const selected=nodes.find(x=>x.id===picked);
 return <main style={{padding:24,maxWidth:1200}}><h1>GolfDB+ | Framework Map</h1><p>Internal technology registry and dependency connections.</p>{loading&&<p role="status">Loading registry…</p>}{error&&<p role="alert">{error}</p>}
 <div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(240px,1fr))',gap:16}}>{[...new Set(nodes.map(x=>x.category))].map(category=><section key={category}><h2>{category}</h2>{nodes.filter(x=>x.category===category).map(x=><button key={x.id} onClick={()=>setPicked(x.id)} aria-pressed={x.id===picked} style={{display:'block',width:'100%',padding:12,margin:'8px 0',textAlign:'left',border:'1px solid #a4b7a3',borderRadius:5,background:x.id===picked?'#dcebd9':undefined}}><strong>{x.title}</strong><br/>{x.status}</button>)}</section>)}</div>
 {selected&&<section><h2>{selected.title}</h2><p>{selected.role}</p><h3>Connections</h3>{selected.links.map(id=><button key={id} onClick={()=>setPicked(id)} style={{margin:4,padding:8}}>{nodes.find(x=>x.id===id)?.title||id}</button>)}</section>}</main>
}
