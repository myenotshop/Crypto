'use strict';
// One verified synthetic host and actual loopback per run, DOM modeled in VM.
// No page traffic except through the original private fixed fixture binding.
const A=require('node:assert/strict');
const {rig,poll,T,S,ALT,sha}=require('./snapshot_time1280.cjs');
const {buildChecked,bindChecked}=require('./checked_view1281.cjs');
const copy=value=>JSON.parse(JSON.stringify(value));
const control=process.argv[3]==='baseline';
const faults=[
 ['close',s=>s.rows.at(-1)[4]++],
 ['open',s=>s.rows[1][1]++],
 ['high',s=>s.rows[2][2]++],
 ['low',s=>s.rows[3][3]--],
 ['earlier close',s=>s.rows[0][4]--],
 ['previous window',s=>s.rows.shift()],
 ['valid clock offset',s=>s.serverTime++],
 ['replacement attempt',s=>s.attempt='aaaaaaaa-0000-4000-8000-aaaaaaaaaaaa'],
 ['read length',s=>s.readEvidence[1].bytes++],
 ['plausible wrong digest',s=>s.readEvidence[0].sha256='a'.repeat(64)],
 ['route',s=>s.readEvidence.forEach(r=>r.routeMode='legacy_fixture')],
 ['generation',(s,v)=>v.context.generation++]
];
let mutate,confirmHook,reply,confirmations=0;
async function intercept(f,m,call){
 if(m.op==='confirm'){
  confirmations++;
  const hook=confirmHook;confirmHook=null;
  return hook?hook(f,m,call):call();
 }
 const r=copy(await call());
 if(m.op==='refresh'){
  f.receivedCandidate=sha(f.session.view.snapshot);
  reply=r;
  if(mutate){const change=mutate;mutate=null;change(r.view.snapshot,r.view)}
 }
 return r;
}
async function exercise(f){
 const e=f.e;
 const refresh=async(sym=S)=>{
  const hits=f.wire.length,before=f.rec();
  await e.Refresh.onclick();
  A.deepEqual(f.wire.slice(hits),[T,sym]);
  const after=f.rec();
  A.deepEqual(after.slice(0,before.length),before);
  A.equal(after.length,before.length+6);
  A.equal(after.at(-1).event,'validated_candidate');
  A.equal(after.at(-1).detail,f.receivedCandidate);
 };
 const reject=()=>{A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Ack.disabled,true);A.equal(e.Refresh.disabled,false)};
 await refresh();f.rendered('SYNUSDT',103);
 for(const [kind,change] of faults){
  const count=confirmations;mutate=change;
  await refresh();
  A.equal(f.session.view.snapshot.rows.at(-1)[4],103);
  if(control){A.equal(f.state(),'current_synthetic');if(kind==='close')f.rendered('SYNUSDT',104)}
  else{reject();A.equal(confirmations,count+1)}
  console.log(control?'REPRO AG':'PASS refused',kind);
 }
 if(control)return;
 let spent;
 confirmHook=async(f,m,call)=>{spent=copy(m);return call()};
 await refresh();f.rendered('SYNUSDT',103);
 const hits=f.wire.length,rows=f.rec();
 await A.rejects(f.binding(f.source,spent),/candidate-mismatch/);
 A.equal(f.wire.length,hits);A.deepEqual(f.rec(),rows);
 confirmHook=async(f,m,call)=>{
  const ok=await call();reply.view.snapshot.rows.at(-1)[4]++;return ok;
 };
 await refresh();f.rendered('SYNUSDT',103);
 console.log('PASS one use and detached view');
 confirmHook=async(f,m,call)=>{
  const other={...f.source,frame:{url:f.source.frame.url}};
  await A.rejects(f.binding(other,copy(m)),/candidate-mismatch/);
  await A.rejects(f.binding(f.source,{...m,rev:m.rev+1}),/candidate-mismatch/);
  return call();
 };
 await refresh();f.rendered('SYNUSDT',103);
 console.log('PASS wrong frame or revision cannot claim a pending confirmation');
 for(const field of ['attempt','doc','rev']){
  confirmHook=async(f,m,call)=>({...await call(),[field]:'wrong'});
  await refresh();reject();
 }
 confirmHook=async(f,m,call)=>{m.value+=' ';await A.rejects(call(),/candidate-mismatch/);m.value=m.value.trim();return call()};
 await refresh();reject();
 console.log('PASS wrong receipt and rejected retry');
 let release;
 confirmHook=async(f,m,call)=>{const ok=await call();return new Promise(resolve=>{release=()=>resolve(ok)})};
 const stale=refresh();
 await poll(()=>release);
 await f.choose('ALTUSDT');f.empty();
 release();await stale; f.empty();A.equal(f.session.view.snapshot,null);
 await refresh(ALT); f.rendered('ALTUSDT',123);
 console.log('PASS selection supersedes an outstanding confirmation');
 confirmHook=async(f,m,call)=>{const ok=await call();return new Promise(resolve=>{release=()=>resolve(ok)})};
 await refresh(ALT);A.equal(f.state(),'bridge_timeout');f.empty();
 release();await new Promise(resolve=>setImmediate(resolve));
 A.equal(f.state(),'bridge_timeout');f.empty();
 await refresh(ALT);f.rendered('ALTUSDT',123);
 console.log('PASS deadline covers confirmation, no automatic retry, explicit refresh restores');
 let deliver;
 confirmHook=async(f,m,call)=>{await new Promise(resolve=>{deliver=resolve});return call()};
 const prior=refresh(ALT);await poll(()=>deliver);
 await f.choose('SYNUSDT');f.empty();deliver();await prior;f.empty();
 A.equal(f.session.view.snapshot,null);
 await refresh();f.rendered('SYNUSDT',103);
 console.log('PASS a selection before confirmation reaches host cancels the pending view');
}
rig(exercise,control?{intercept}:{build:buildChecked,bind:bindChecked,intercept})
.catch(e=>{console.error(e);process.exitCode=1});
