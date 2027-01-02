'use strict';
// Timing experiment only. No fake second family and no retroactive answer.
const path=require('node:path'),a=require('node:assert/strict');
const root=process.argv[2],dir=path.resolve(root,'tools/hq110/learning');
const {sample}=require('./prefix-check.cjs'),{watch,resume}=require(path.join(dir,'sentinel.cjs'));
const {restore}=require(path.join(dir,'learner.cjs'));
function prepare(drain){
 const {cfg,ask,fb}=sample({old:'none',drain}),g=watch(cfg);
 g.ask(ask('first',15));g.verify(fb('first',0));
 g.ask(ask('second',41));g.verify(fb('second',1));
 const q=ask('original',null);
 const fork=()=>resume(cfg,g.save(),g.head());
 return {cfg,q,fork};
}
const totals={trials:0,learnerFollowUp:0,lateRejections:0,priorToAsk:0,priorWithinDeadline:0,missed:0,withheld:0};
for(const drain of [false,true])for(const value of [12,25,35])for(const delay of [1,2,4,6]){
 const {cfg,q,fork}=prepare(drain),frozen=structuredClone(q);
 const at=q.at+delay,deadline=q.at+3;
 const update={kind:'measure',at,available:at,id:q.id,field:'size',source:'teacher',value};
 const standalone=restore(cfg.text,cfg.receipt);
 a.equal(standalone.append(q).answer.reason,'missing');
 const follow=standalone.append(update).answer;
 a.equal(follow.followUp,true);
 const expected=value===25?null:Number(value>25);
 a.equal(follow.value,expected);
 if(follow.value!==null)totals.learnerFollowUp++;
 // First path: the original unmeasured question has already occupied a place.
 const g=fork(),out=g.ask(q);
 a.equal(out.value,null);
 const receipt=g.head();
 for(const action of [()=>g.ask(update),()=>g.verify(update),()=>g.ask({...q,at,available:at,x:{size:value}}),
   ()=>g.ask({...q,id:'different',at,available:at,x:{size:value}})]){
  a.throws(action);a.equal(g.head(),receipt);totals.lateRejections++;
 }
 // Different path: acquire the measurement before the first submission,
 // retain actual arrival time and the original deadline outside the monitor.
 const next=fork(),before=next.head();
 if(at>deadline){
  totals.missed++;a.equal(next.head(),before);
 }else{
  const completed={...q,x:{size:value},available:at,at};
  const response=next.ask(completed);
  a.equal(response.value,expected);a.equal(response.execution,false);
  a.equal(response.id,q.id);a.equal(completed.family,q.family);
  a.equal(JSON.parse(next.save()).events.filter(e=>e.id===q.id).length,1);
  totals.priorWithinDeadline++;
  if(response.value!==null)totals.priorToAsk++;else totals.withheld++;
 }
 a.deepEqual(q,frozen);totals.trials++;
}
a.deepEqual(totals,{trials:24,learnerFollowUp:16,lateRejections:96,priorToAsk:8,priorWithinDeadline:12,missed:12,withheld:4});
console.log(totals);
