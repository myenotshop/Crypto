'use strict';
const test=require('node:test'),a=require('node:assert/strict');
const {join}=require('node:path'),fs=require('node:fs'),os=require('node:os');
const {open}=require('./learner.cjs'),{watch,resume}=require('./sentinel.cjs');
const {attach,enroll}=require('./custodian.cjs');
const {run}=require('./old-verdict.cjs');
const obs=(at,size,split='probe')=>({id:'o'+at,family:'f'+at,kind:'observe',skill:'t',split,at,available:at,x:{size}});
const fb=(at,id,y,source='judge')=>({id:'o'+id,kind:'feedback',source,at,y});
function config(){
 const features=['size'],m=open(features,{features,sources:['teacher']});
 [10,20,30,40].forEach((z,i)=>{m.append(obs(2*i,z,'learn'));m.append(fb(2*i+1,2*i,Number(z>25),'teacher'))});
 return {skill:'t',judge:'judge',text:m.save(),receipt:m.head(),expires:400,backlog:'drain'};
}
function warm(g){
 g.ask(obs(8,11));g.verify(fb(9,8,0));g.ask(obs(10,39));g.verify(fb(11,10,1));
}
function temp(t){
 const dir=fs.mkdtempSync(join(os.tmpdir(),'hq111-queue-'));
 t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 return join(dir,'q.db');
}
test('Complete queue, all 6 orders, late and early contradiction, every prefix restored',t=>{
 const c=config(),orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
 for(const order of orders)for(const bad of [-1,0,1,2]){
  const path=temp(t); enroll(path,c);
  let g=watch(c);const clients=[attach(path,c),attach(path,c)];
  let n=0;
  const event=(method,e)=>{
   const result=g[method](e);
   a.deepEqual(clients[(n++)%2][method](e),result);
   g=resume(c,g.save(),g.head());
   a.deepEqual(attach(path,c).status(),{receipt:g.head(),state:g.state()});
   return result;
  };
  const call={ask:e=>event('ask',e),verify:e=>event('verify',e)};
  warm(call);
  for(let i=0;i<3;i++)a.equal(call.ask(obs(12+i,12+i)).value,i===0?0:null);
  let stopped=false;
  for(let i=0;i<3;i++){
   const j=order[i];stopped||=bad===j;
   const at=15+3*i;
   a.equal(call.verify(fb(at,12+j,+(j===bad))),stopped?'quarantine':'observing');
   const r=call.ask(obs(at+1,32+i));
   a.equal(r.value,!stopped&&i===2?1:null);
   if(i<2&&!stopped)a.equal(r.reason,'pending_reviews');
   call.verify(fb(at+2,at+1,1)); // The test query also needs its own verdict.
  }
 }
});
test('Policy fixed across files and receipts. No class or uncertainty leaked during backlog',t=>{
 const c=config(),{backlog,...legacy}=c;
 const g=watch(c),h=watch(legacy);warm(g);warm(h);
 a.notEqual(g.head(),h.head());
 a.throws(()=>watch({...c,backlog:false}),/policy/);
 a.throws(()=>resume(legacy,g.save(),g.head()),/version/);
 a.throws(()=>resume(c,h.save(),h.head()),/version/);
 a.throws(()=>resume(legacy,h.save(),g.head()),/receipt/);
 const path=temp(t);enroll(path,c);a.throws(()=>attach(path,legacy),/version/);
 g.ask(obs(12,22));
 for(const size of [15,27,31,44]){
  const probe=resume(c,g.save(),g.head());
  const out=probe.ask(obs(13,size));
  a.equal(out.value,null);a.equal(out.reason,'pending_reviews');
  a.equal(out.execution,false);
 }
 a.throws(()=>g.verify(fb(13,12,0,'teacher')));
 a.equal(g.ask(obs(14,34)).value,null);
 g.verify(fb(15,14,1));
 a.equal(g.ask(obs(16,35)).value,null);
});
test('80 histories including controls, full ledger and SQLite agree. Count every refusal',()=>{
 const old=run(),current=run(true);
 a.equal(old.length,80);a.equal(current.length,80);
 for(const [i,r] of current.entries()){
  const z=old[i];
  a.deepEqual([r.start,r.name,r.d],[z.start,z.name,z.d]);
  if(!r.d)a.deepEqual(r.watch,z.watch);
  a.deepEqual(r.watch,z.filtered);
 }
 const sum=(rows,key)=>rows.filter(x=>x.d&&x.name===key).reduce((a,x)=>
  a.map((v,i)=>v+x.watch[['correct','wrong','abstain'][i]]),[0,0,0]);
 a.deepEqual(sum(old,'flip'),[0,8,88]);a.deepEqual(sum(current,'flip'),[0,0,96]);
 a.deepEqual(sum(old,'stable'),[52,0,44]);a.deepEqual(sum(current,'stable'),[44,0,52]);
 a.deepEqual(sum(current,'shared'),[0,44,52]);
});
test('Unanswered pre-monitor probe must not disappear when the strict monitor starts',t=>{
 const base=config(),m=require('./learner.cjs').restore(base.text,base.receipt);
 m.append(obs(8,17));
 const pre={...base,text:m.save(),receipt:m.head()};
 const {backlog,...legacy}=pre;
 const old=watch(legacy);old.ask(obs(9,11));old.verify(fb(10,9,0));
 old.ask(obs(11,39));old.verify(fb(12,11,1));
 a.equal(old.ask(obs(13,15)).value,0);
 a.throws(()=>watch(pre),/pending prefix/);
 const path=temp(t);
 a.throws(()=>enroll(path,pre),/pending prefix/);
 a.equal(fs.existsSync(path),false);
 m.append(fb(9,8,0,'prior'));
 const clean=watch({...pre,text:m.save(),receipt:m.head()});
 a.equal(clean.state(),'uncorroborated');
 a.throws(()=>clean.ask(obs(10,17)),/repeated/);
});
test('Before calibration or after contradiction no range detail is exposed in drain mode',()=>{
 const g=watch(config());
 a.equal(g.ask(obs(8,44)).reason,'uncorroborated');
 g.ask(obs(9,11));g.verify(fb(10,9,1));
 a.equal(g.ask(obs(11,45)).reason,'quarantine');
});
