'use strict';
// Additional synthetic cross-store snapshot matrix; no native/browser/network claim.
const A=require('node:assert/strict'),S=require('./transport-admission1250.js'),R=require('./transport-admission1245.js');
const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
const start=S.initial('epoch',1000);
const row=(seq,kind,durationMs=0,reason=kind)=>({...start,seq,kind,durationMs,reason});
const snapshots=[['ready0',start],['pending1',row(1,'pending')],['hold2',row(2,'hold',40000)],['ready3',row(3,'ready')],['pending4',row(4,'pending')],['unknown5',row(5,'unknown')],['missing',undefined],['corrupt',{v:2}]];
const good=new Set(['ready0','pending1','hold2','ready3','pending4','unknown5']);
function world(rec,marker){
 let dbRow=copy(rec),w=marker,m=0,hits=0,chain=Promise.resolve();
 const locks={request(name,opts,task){const p=chain.then(()=>task({name}));chain=p.catch(()=>{});return p}};
 const db={close(){},createObjectStore(){return {add(v){dbRow=copy(v)}}},transaction(store,mode,opts){
  let op,aborted=false;
  const t={durability:opts?.durability,abort(){aborted=true;t.onabort?.()},objectStore(){return {get(){op={read:true};return op},put(v){op={value:copy(v)};return op}}}};
  queueMicrotask(()=>{if(aborted)return;if(op.read)op.result=copy(dbRow);else dbRow=copy(op.value);t.oncomplete?.()});return t
 }};
 const idb={open(){const q={result:db};queueMicrotask(()=>q.onsuccess?.());return q}};
 const witness={getItem:()=>w,setItem:(k,v)=>{w=v}};
 const cli=(api=S)=>api.createBrowser({locks,idb,witness,mono:()=>m,wall:()=>1000+m,uuid:()=> 'new'});
 const send=()=>{hits++;return {status:200,type:'cors',headers:{get:()=>null}}};
 return {cli,send,get hits(){return hits},replace(r,v){dbRow=copy(r);w=v},get record(){return dbRow},get marker(){return w}};
}
const marker=r=>r===undefined?null:JSON.stringify(r);
const outcome=async p=>{try{await p;return 'allowed'}catch(e){return e.reason||'error'}};
(async()=>{
 let pass=0,total=0,dispatch=0;
 for(const [an,a] of snapshots)for(const [bn,b] of snapshots){
  const x=world(a,marker(b)),cli=x.cli();const z=await outcome(cli.run({send:x.send}));total++;
  const expected=an===bn&&good.has(an)&&an.startsWith('ready');
  A.equal(x.hits,expected?1:0,an+'/'+bn+' '+z);A.equal(z==='allowed',expected);pass++;dispatch+=x.hits;
  console.log(an+'/'+bn,z,x.hits);
 }
 A.equal(total,64);A.equal(dispatch,2);
 console.log('pair matrix '+pass+'/'+total+' (2 matching-ready allowed, 62 no dispatch)');
 // A correlated rollback to an older matching-ready pair is unobservable to a fresh
 // client. The same live client detects the reversal. Do not claim anti-rollback.
 const known=row(2,'hold',40000);
 const x=world(known,marker(known)),live=x.cli();
 A.equal(await outcome(live.run({send:x.send})),'hold');
 x.replace(start,marker(start));
 A.equal(await outcome(live.run({send:x.send})),'state-rollback-or-replacement');
 A.equal(x.hits,0);
 A.equal(await outcome(x.cli().run({send:x.send})),'allowed');A.equal(x.hits,1);
 console.log('LIMITATION: matching two-store rollback fresh client grants; live client refuses (witness, not fix)');
 // An old R implementation does not consult the v2 witness. It must not participate.
 const legacy=R.initial('legacy',1000),y=world(legacy,marker(known));
 A.equal(await outcome(y.cli().run({send:y.send})),'state-or-witness-missing-or-corrupt');
 A.equal(await outcome(y.cli(R).run({send:y.send})),'allowed');A.equal(y.hits,1);
 console.log('LIMITATION: legacy R ignores witness and can dispatch; mixed versions excluded');
 // Missing row plus marker remains blocked; fully erased state also blocked by default.
 const z=world(undefined,null),fresh=z.cli();A.equal((await fresh.inspect()).kind,'blocked');
 A.equal(await outcome(fresh.run({send:z.send})),'not-provisioned');A.equal(z.hits,0);
 console.log('PASS no auto permission even after both absent; no network');
})().catch(e=>{console.error(e);process.exitCode=1});
