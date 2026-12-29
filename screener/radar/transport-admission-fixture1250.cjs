'use strict';
// Build a single-file, loopback-only browser QA page. Never market data.
// Usage: node transport-admission-fixture1245.cjs /new/path/Enot-REST-QA.html
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const src=fs.readFileSync(path.join(__dirname,'transport-admission1250.js'),'utf8');
if(/<\/script/i.test(src))throw Error('Unsafe inline module');
const html='<!doctype html><html lang="ru"><meta charset="utf-8"><title>Енот · СИНТЕТИКА · REST QA</title><body><h1>СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК</h1><p>Только локальный loopback, ручного запуска рынка нет.</p><pre id="result"></pre><script>'+src+'</script><script>'+String.raw`
'use strict';
const intents=new Map(),log=[];let gate=null,bootError=null;
try{gate=EnotTransportAdmission.createBrowser({syntheticProvision:true})}catch(e){bootError=e.reason||'unsupported'}
const record=x=>{log.push(x);document.getElementById('result').textContent=JSON.stringify(x);return x};
window.enotQA=Object.freeze({
 async provision(){
  if(!gate)return record({refused:bootError});
  try{const r=await gate.provisionSynthetic();gate=EnotTransportAdmission.createBrowser({syntheticProvision:true});return record(r)}
  catch(e){return record({refused:e.reason||'provision-failed'})}
 },
 async inspect(){return gate?gate.inspect():{kind:'blocked',reason:bootError}},
 async ask(id,port,params={}){
  if(!gate)return record({id,refused:bootError});
  if(typeof id!=='string'||!id||intents.has(id)||!Number.isInteger(port)||port<1||port>65535)return record({id,refused:'invalid-intent'});
  const url=new URL('http://127.0.0.1:'+port+'/api');
  const allowed=['run','st','ra','hold'];
  url.searchParams.set('id',id);
  for(const k of allowed)if(Object.hasOwn(params,k))url.searchParams.set(k,String(params[k]));
  const c=new AbortController();intents.set(id,c);
  try{
   const r=await gate.run({signal:c.signal,send:signal=>{
    log.push({id,event:'dispatch',t:performance.now()});
    return fetch(url.href,{cache:'no-store',credentials:'omit',redirect:'error',signal})
   }});
   try{await r.body?.cancel()}catch{}
   return record({id,status:r.status,cancelled:c.signal.aborted,t:performance.now()});
  }catch(e){return record({id,refused:e.reason||'unclassified',remainingMs:e.remainingMs||0,t:performance.now()})}
  finally{intents.delete(id)}
 },
 cancel(id){intents.get(id)?.abort()},
 history(){return structuredClone(log)}
});
`+'</script></body></html>';
fs.writeFileSync(process.argv[2],html,{flag:'wx'});
console.log('Synthetic loopback-only SHA256 '+crypto.createHash('sha256').update(html).digest('hex'));
