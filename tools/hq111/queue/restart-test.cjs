'use strict';
// Negative control only. Success means that the old in-memory guard forgot the deadline.
// Run with node restart-test.cjs ENGINEERING_ROOT. No files, service or market data.
const a=require('node:assert/strict'),{spawnSync}=require('node:child_process');
const {modules,preflight}=require('./preflight.cjs'),root=process.argv[2],phase=process.argv[3];
if(!root)throw Error('node restart-test.cjs ENGINEERING_ROOT');
const {open,watch}=modules(root);
const obs=(id,at,size=null,split='probe')=>({id,family:'f'+id,kind:'observe',split,at,available:at,skill:'box',x:{size}});
const fb=(id,at,y,source='judge')=>({kind:'feedback',id,at,y,source});
function setup(policy){
 const features=['size'],m=open(features,{features,sources:['teacher']});
 for(const [i,v] of [0,20,30,50].entries()){
  const id='t'+v;
  m.append(obs(id,2*i+1,v,'learn'));m.append(fb(id,2*i+2,Number(v>25),'teacher'));
 }
 const cfg={text:m.save(),receipt:m.head(),judge:'judge',skill:'box',expires:100,...(policy==='drain'?{backlog:'drain'}:{})};
 const g=watch(cfg);
 g.ask(obs('first',9,15));g.verify(fb('first',10,0));
 g.ask(obs('second',11,41));g.verify(fb('second',12,1));
 return {cfg,policy,log:g.save(),receipt:g.head(),source:'teacher',budget:3};
}
function child(name,settings){
 const worker=spawnSync(process.execPath,[__filename,root,name],{input:JSON.stringify(settings),encoding:'utf8'});
 a.equal(worker.status,0,worker.stderr);
 return JSON.parse(worker.stdout);
}
if(!phase){
 for(const policy of ['watch4','drain']){
  const settings=setup(policy);
  const before=child('timeout',settings);
  a.equal(before.log,settings.log);a.equal(before.receipt,settings.receipt);
  // Restart with exactly the log and receipt retained after expiry. No rollback.
  const after=child('restart',{...settings,log:before.log,receipt:before.receipt});
  a.equal(after.id,before.id);a.equal(after.family,before.family);
  a.ok(after.finished>before.deadline);
  console.log(JSON.stringify({policy,id:after.id,family:after.family,originalDeadline:before.deadline,
   timeout:before.timeout,sameProcess:'reuse',newDeadline:after.deadline,submitted:after.finished,value:after.value}));
 }
}else{
 const s=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
 let clock=phase==='timeout'?13:18;
 const w=preflight(root,s,()=>clock);
 const {id,family,deadline}=w.start(obs('original',clock));
 if(phase==='timeout'){
  a.equal(deadline,16);
  clock=17;a.equal(w.expire().stage,'expired');
  clock=18;a.throws(()=>w.start(obs(id,clock)),/reuse/);
  const {log,receipt}=w.inspect();
  console.log(JSON.stringify({id,family,deadline,timeout:17,log,receipt}));
 }else{
  a.equal(phase,'restart');a.equal(deadline,21);
  clock=19;
  const r=w.complete({kind:'measure',id,family,field:'size',value:12,source:'teacher',available:clock});
  a.equal(r.stage,'submitted');a.equal(r.response.value,0);a.equal(r.response.execution,false);
  a.deepEqual(JSON.parse(w.inspect().log).events.at(-1),obs(id,19,12));
  console.log(JSON.stringify({id,family,deadline,finished:r.finished,value:r.response.value}));
 }
}
