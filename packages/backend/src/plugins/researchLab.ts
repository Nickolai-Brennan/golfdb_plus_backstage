import {coreServices,createBackendPlugin} from '@backstage/backend-plugin-api';
import express,{Request,Response,NextFunction} from 'express';
// Server-to-server bridge. Never put the FastAPI operator key in frontend config.
export default createBackendPlugin({
 pluginId:'research-lab',
 register(env){
  env.registerInit({deps:{router:coreServices.httpRouter,httpAuth:coreServices.httpAuth},
   async init({router,httpAuth}){
    const base=process.env.GOLFDB_RESEARCH_LAB_URL?.replace(/\/$/,'');
    const operatorKey=process.env.GOLFDB_OPERATOR_KEY;
    const allow=new Set((process.env.GOLFDB_ARCHIVE_OPERATORS||'').split(',').map(s=>s.trim()).filter(Boolean));
    const app=express.Router();
    const authenticated=async(req:Request,res:Response,next:NextFunction)=>{try{await httpAuth.credentials(req,{allow:['user']});next()}catch{res.status(401).json({error:'Backstage user authentication required'})}};
    const operator=async(req:Request,res:Response,next:NextFunction)=>{try{const credentials=await httpAuth.credentials(req,{allow:['user']});const principal=credentials.principal;
      if(principal.type!=='user'||!allow.has(principal.userEntityRef)){res.status(403).json({error:'Archive operator permission required'});return}
      if(!operatorKey){res.status(503).json({error:'Archive service not configured'});return}next()
    }catch{res.status(401).json({error:'Backstage user authentication required'})}};
    async function proxy(res:Response,path:string,init:RequestInit={}){if(!base){res.status(503).json({error:'Research Lab URL not configured'});return}try{const r=await fetch(base+path,{...init,signal:AbortSignal.timeout(30000)});res.status(r.status).type('application/json').send(await r.text())}catch{res.status(502).json({error:'Research Lab unavailable'})}}
    app.get('/stack',authenticated,(_req,res)=>proxy(res,'/api/v1/catalog/stack?limit=250'));
    app.get('/archive',operator,(_req,res)=>proxy(res,'/api/v1/archive',{headers:{'X-Research-Operator-Key':operatorKey!}}));
    app.get('/archive/status',operator,(_req,res)=>proxy(res,'/api/v1/archive/status',{headers:{'X-Research-Operator-Key':operatorKey!}}));
    app.post('/archive',operator,express.raw({type:'application/octet-stream',limit:'25mb'}),(req,res)=>{
      if(!Buffer.isBuffer(req.body)||typeof req.query.filename!=='string'){res.status(400).json({error:'Original bytes and filename required'});return}
      return proxy(res,'/api/v1/archive?filename='+encodeURIComponent(req.query.filename),{method:'POST',headers:{'X-Research-Operator-Key':operatorKey!,'Content-Type':'application/octet-stream'},body:new Uint8Array(req.body)});
    });
    router.use(app);
   }
  });
 }
});
