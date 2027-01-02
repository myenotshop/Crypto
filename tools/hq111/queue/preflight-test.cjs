'use strict';
// Run with Node 24 and a checkout of 5754202f (same learning files in d2e7f215).
const a=require('node:assert/strict'),{modules,preflight}=require('./preflight.cjs');
const root=process.argv[2];
if(!root)throw Error('node preflight-test.cjs ENGINEERING_ROOT');
const {open,watch,resume}=modules(root);
const q=(id,at,size=null,split='probe')=>({id,family:'f'+id,kind:'observe',skill:'box',split,at,available:at,x:{size}});
const label=(id,at,y,source='judge')=>({id,at,y,source,kind:'feedback'});
function setup(policy,wait=false,expires=100,multi=false){
 const features=multi?['size','width']:['size'],m=open(features,{features,sources:['teacher']});
 function obs(...args){
  const e=q(...args);if(multi)e.x.width=e.x.size;return e;
 }
 for(const [i,x] of [0,20,30,50].entries()){
  const id='t'+x;
  m.append(obs(id,2*i+1,x,'learn'));m.append(label(id,2*i+2,Number(x>25),'teacher'));
 }
 const cfg={text:m.save(),receipt:m.head(),judge:'judge',skill:'box',expires,...(policy==='drain'?{backlog:'drain'}:{})};
 const g=watch(cfg);
 g.ask(obs('first',9,15));g.verify(label('first',10,0));
 g.ask(obs('second',11,41));g.verify(label('second',12,1));
 if(wait)a.equal(g.ask(obs('pending',13,26)).value,null);
 return {cfg,policy,log:g.save(),receipt:g.head(),source:'teacher',budget:3};
}
const counts={pairs:0,onTime:0,resolved:0,uncertain:0,expired:0,blocked:0};
function run(s,opened=13){
 let time=opened;
 const w=preflight(root,s,()=>time);
 const initial=q('original',opened);
 const measure=(value,dt)=>({kind:'measure',source:'teacher',id:initial.id,family:initial.family,
   field:'size',value,available:opened+dt});
 return {w,initial,measure,tick:t=>time=opened+t};
}
function fails(fn,pattern){a.throws(fn,pattern);counts.blocked++}
for(const policy of ['watch4','drain']){
 const s=setup(policy);
 // Same 24 schedules as probe-order, plus the inclusive deadline and delayed transport below.
 for(const value of [12,25,35])for(const delay of [1,2,4,6]){
  const {w,initial,measure,tick}=run(s);
  const request=w.start(initial);counts.pairs++;
  a.deepEqual(request,{opened:13,deadline:16,policy,source:'teacher',id:'original',family:'foriginal',field:'size'});
  tick(delay);
  const r=w.complete(measure(value,delay)),snap=w.inspect();
  a.deepEqual(snap.audit[0].q,initial);a.equal(r.finished,13+delay);a.equal(r.execution,false);
  if(delay>3){
   a.equal(r.stage,'expired');a.ok(!('response' in r));counts.expired++;
   a.equal(snap.receipt,s.receipt);a.equal(snap.log,s.log);
  }else{
   counts.onTime++;a.equal(r.stage,'submitted');a.equal(r.response.execution,false);
   const expected=value===25?null:Number(value>25);
   a.equal(r.response.value,expected);
   if(expected===null){counts.uncertain++;a.equal(r.response.reason,'unresolved_interval')}
   else counts.resolved++;
   const direct=resume(s.cfg,s.log,s.receipt);
   a.deepEqual(r.response,direct.ask(q('original',13+delay,value)));
   a.equal(direct.head(),snap.receipt);a.equal(direct.save(),snap.log);
   a.equal(JSON.parse(snap.log).events.filter(e=>e.id==='original').length,1);
   a.equal(resume(s.cfg,snap.log,snap.receipt).head(),snap.receipt);
  }
  tick(delay+1);
  fails(()=>w.complete(measure(35,delay+1)),/no open/);
  fails(()=>w.start(q('original',14+delay)),/reuse/);
  fails(()=>w.start({...q('different',14+delay),family:initial.family}),/reuse/);
  a.deepEqual(w.inspect(),snap);
 }
 for(const bad of [undefined,'implicit',policy==='watch4'?'drain':'watch4'])
  fails(()=>run({...s,policy:bad}),/explicit policy/);
 for(const source of ['judge','other'])fails(()=>run({...s,source}),/source/);
 fails(()=>run({...s,receipt:'0'.repeat(64)}),/receipt/);
 fails(()=>run({...s,budget:undefined}),/deadline/);
 {
  const {w,initial,measure,tick}=run(s);
  for(const edit of [{at:14},{available:12},{available:14},{split:'learn'},{skill:'other'},{id:'first'},
   {family:'ft0'},{x:{}},{x:{size:0}},{x:{size:null,unused:null}},{y:1}])
   fails(()=>w.start({...initial,...edit}),/original time|probe|reuse|field/);
  w.start(initial);const good=measure(12,1);
  fails(()=>w.start(q('other',13)),/already waiting/);
  tick(1);
  for(const edit of [{id:'other'},{family:'another'},{source:'judge'},{source:'other'},{field:'other'},{kind:'feedback'},
   {available:13},{available:15},{available:undefined},{value:null},{value:NaN},{value:-0},{value:Infinity},
   {at:14},{deadline:100},{policy:'watch4'},{answer:1},{x:{size:12}}])
   fails(()=>w.complete({...good,...edit}),/address|measurement|fields/);
  a.equal(w.inspect().receipt,s.receipt);
  // Tampering with the caller's original, returned history or snapshot cannot reset this slot.
  initial.id='new';initial.x.size=35;w.inspect().audit[0].deadline=50;
  tick(3);fails(()=>w.expire(),/still within/);
  tick(2);fails(()=>w.complete(good),/clock/);
  tick(3);const r=w.complete(good);a.equal(r.response.value,0);a.equal(r.finished,16);
  const snap=w.inspect(),e=JSON.parse(snap.log).events.at(-1);
  a.deepEqual(e,{...q('original',16,12),available:14});a.equal(snap.audit[0].q.x.size,null);
  a.equal(snap.audit[0].deadline,16);
 }
 {
  const {w,initial,measure,tick}=run(s);
  w.start(initial);tick(4);a.equal(w.complete(measure(12,1)).stage,'expired'); // available in time, arrived late
  a.equal(w.inspect().receipt,s.receipt);
 }
 {
  const {w,initial,tick}=run(s);
  w.start(initial);tick(4);a.equal(w.expire().stage,'expired');a.equal(w.inspect().receipt,s.receipt);
 }
 {
  const {w,initial,tick,measure}=run(setup(policy,false,15));
  w.start(initial);tick(2);a.equal(w.complete(measure(12,2)).stage,'expired');
 }
 {
  const {w,initial,tick,measure}=run(s);
  w.start(initial);tick(1);fails(()=>w.complete(measure(15,1)),/repeated vector/);
  a.equal(w.inspect().receipt,s.receipt);a.equal(w.inspect().audit[0].stage,'rejected');
  tick(2);fails(()=>w.complete(measure(12,2)),/no open/);
 }
 {
  const multi=setup(policy,false,100,true),{w,initial,tick,measure}=run(multi);
  initial.x.width=null;
  fails(()=>w.start(initial),/missing field/);
  initial.x.width=17;
  w.start(initial);initial.x.width=45;
  tick(1);
  fails(()=>w.complete({...measure(12,1),field:'width'}),/address/);
  const r=w.complete(measure(12,1));
  a.equal(r.response.value,0);
  a.deepEqual(JSON.parse(w.inspect().log).events.at(-1).x,{size:12,width:17});
 }
 {
  const pending=setup(policy,true),{w,initial,tick,measure}=run(pending,14);
  w.start(initial);tick(1);
  const r=w.complete(measure(12,1));
  a.equal(r.response.value,policy==='drain'?null:0);
  if(policy==='drain')a.equal(r.response.reason,'pending_reviews');
 }
}
a.deepEqual([counts.pairs,counts.onTime,counts.resolved,counts.uncertain,counts.expired],[24,12,8,4,12]);
console.log(JSON.stringify(counts));
