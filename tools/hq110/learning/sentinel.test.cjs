'use strict';
const {test}=require('node:test'),a=require('node:assert/strict');
const {open}=require('./learner.cjs'),{watch,resume}=require('./sentinel.cjs');
const obs=(i,size,split='probe')=>({id:'i'+i,family:'f'+i,kind:'observe',skill:'box',split,available:i*2,at:i*2,x:{size}});
const fb=(i,y,source='critic')=>({id:'i'+i,kind:'feedback',source,at:i*2+1,y});
function config(flip=0){
 const m=open(['size'],{features:['size'],sources:['teacher']});
 for(let i=1;i<=4;i++){m.append(obs(i,10*i,'learn'));m.append(fb(i,(i>2)^flip,'teacher'))}
 return {text:m.save(),receipt:m.head(),judge:'critic',skill:'box',expires:100};
}
test('Inversion in teaching remains invisible to consensus, visible to independent reference',()=>{
 const g=watch(config(1));
 a.equal(g.ask(obs(5,11)).value,null);
 a.equal(g.verify(fb(5,0)),'quarantine');
 a.equal(g.ask(obs(6,41)).value,null);
});
test('Stale checks, source reuse, scope mismatch, duplicate examples, independent signals on both sides',()=>{
 const c=config(),g=watch(c);
 a.throws(()=>watch({...c,judge:'teacher'}));
 for(const q of [obs(5,10),obs(5,8,'learn'),obs(50,7),{...obs(5,7),skill:'other'}])a.throws(()=>g.ask(q));
 a.equal(g.ask(obs(5,19)).state,'uncorroborated');
 a.throws(()=>g.verify(fb(5,0,'teacher')));
 a.equal(g.verify(fb(5,0)),'uncorroborated');
 a.equal(g.ask(obs(6,31)).value,null);a.equal(g.verify(fb(6,1)),'observing');
 a.equal(g.ask(obs(7,32)).value,1);
 a.equal(g.ask(obs(8,24)).reason,'unresolved_interval');
});
test('First confirmed reversal latches quarantine even across a complete replay',()=>{
 const c=config();let g=watch(c);
 g.ask(obs(5,11));g.verify(fb(5,0));g.ask(obs(6,38));g.verify(fb(6,1));
 const previous=g.save();
 a.equal(g.ask(obs(7,39)).value,1);
 a.equal(g.verify(fb(7,0)),'quarantine');
 a.throws(()=>resume(c,previous,g.head()));
 g=resume(c,g.save(),g.head());
 a.equal(g.ask(obs(8,4)).value,null);a.equal(g.verify(fb(8,0)),'quarantine');
});
test('A false critic in agreement with a false teacher remains an explicit counterexample',()=>{
 const c=config(1),g=watch(c);
 g.ask(obs(5,11));g.verify(fb(5,1));g.ask(obs(6,38));g.verify(fb(6,0));
 a.equal(g.ask(obs(7,39)).value,0);
});
test('Repeat all 64 synthetic worlds including the failed controls',()=>{
 a.deepEqual(require('./transfer.cjs').study(),require('./transfer.json'));
});
test('Monitoring receipt also fixes expiry, skill, judge and candidate prefix',()=>{
 const c=config(),g=watch(c);
 for(const change of [{judge:'other'},{skill:'shape'},{expires:101}])
  a.throws(()=>resume({...c,...change},g.save(),g.head()),/receipt/);
 g.ask(obs(5,11));g.verify(fb(5,0));g.ask(obs(6,38));g.verify(fb(6,1));
 a.throws(()=>g.ask(obs(50,39)));
 a.throws(()=>resume({...c,expires:1001},g.save(),g.head()),/receipt/);
 a.equal(resume(c,g.save(),g.head()).state(),'observing');
});
test('Late reply cannot complete the second control after an attempted extension',()=>{
 const c={...config(),expires:20},g=watch(c);
 g.ask(obs(5,19));g.verify(fb(5,0));g.ask(obs(6,31));
 const log=g.save(),h=g.head(),late={...fb(6,1),at:21};
 a.throws(()=>resume({...c,expires:40},log,h),/receipt/);
 const active=resume(c,log,h);
 a.throws(()=>active.verify(late),/stale/);
 a.equal(active.state(),'uncorroborated');
});
test('Restricted monitor rejects extrapolation, validates a separate judge and restores measurements',()=>{
 const m=open(['size'],{features:['size'],sources:['teacher']});
 for(let i=1;i<=4;i++){
  m.append(obs(2*i,i===1?null:i*10,'learn'));
  if(i===1)m.append({id:'i2',kind:'measure',field:'size',value:10,available:5,at:5,source:'teacher'});
  m.append({...fb(i*2,+(i>2),'teacher'),at:4*i+2});
 }
 const c={text:m.save(),receipt:m.head(),skill:'box',judge:'critic',expires:100};
 const g=watch(c);
 g.ask(obs(10,12));g.verify(fb(10,0));g.ask(obs(11,35));g.verify(fb(11,1));
 const h=resume(c,g.save(),g.head());a.equal(h.state(),'observing');
 a.equal(h.ask(obs(12,39)).value,1);a.equal(h.ask(obs(13,4000)).reason,'outside_range');
});

test('No silent monitor fallback, even for approved sources that did not yet teach',()=>{
 const m=open(['size']),c=config();
 for(let i=1;i<=4;i++){m.append(obs(i,10*i,'learn'));m.append(fb(i,+(i>2),'teacher'))}
 a.throws(()=>watch({...c,text:m.save(),receipt:m.head()}),/policy/);
 a.throws(()=>watch({...c,extension:true}),/fields/);
 const n=open(['size'],{features:['size'],sources:['teacher','critic']});
 for(const {e} of JSON.parse(m.save()).ledger)n.append(e);
 a.throws(()=>watch({...c,text:n.save(),receipt:n.head()}),/judge/);
});
test('Recovery record contains inputs only. It cannot count an outlier as confirmation',()=>{
 const c=config(),g=watch(c),first=obs(5,11);
 a.equal(g.ask(first).value,null);
 const snapshot=g.save();first.x.size=37;
 a.deepEqual(JSON.parse(snapshot),{format:'watch4',events:[obs(5,11)]});
 a.equal(g.save(),snapshot);
 const r=resume(c,snapshot,g.head());
 a.equal(r.verify(fb(5,0)),'uncorroborated');
 a.equal(r.ask(obs(6,999)).reason,'outside_range');
 a.equal(r.verify(fb(6,1)),'uncorroborated');
 const h=resume(c,r.save(),r.head());
 a.equal(h.ask(obs(7,39)).value,null);a.equal(h.verify(fb(7,1)),'observing');
 a.equal(h.ask(obs(8,123)).value,null);
 a.equal(h.ask(obs(9,37)).value,1);
 const doc=JSON.parse(h.save());
 a.equal(doc.events.length,8);
 a.ok(doc.events.every(e=>!('answer' in e)&&!('choices' in e)));
 a.throws(()=>resume(c,c.text,h.head()));
 a.throws(()=>resume(c,JSON.stringify({...doc,accepted:true}),h.head()));
 doc.events[0].x.size=15;a.throws(()=>resume(c,JSON.stringify(doc),h.head()),/receipt/);
});

test('A hidden reply does not free a different outstanding answer, even after restart',()=>{
 const c=config(),g=watch(c);
 g.ask(obs(5,11));g.verify(fb(5,0));g.ask(obs(6,38));g.verify(fb(6,1));
 a.equal(g.ask(obs(7,39)).value,1);
 const h=resume(c,g.save(),g.head());
 a.equal(h.ask(obs(8,12)).reason,'awaiting_verdict');
 h.verify(fb(8,0));
 a.equal(h.ask(obs(9,13)).value,null);
 a.throws(()=>h.verify({...fb(7,1,'teacher'),at:19}));
 a.equal(h.ask(obs(10,14)).value,null);
 h.verify({...fb(7,1),at:21});
 a.equal(h.ask(obs(11,15)).value,0);
});
test('Stable and inverted rule. Correct or misleading judge. With or without restart on every example',()=>{
 const {compare}=require('./lag.cjs'),result=compare();
 a.deepEqual(compare(true),result);a.deepEqual(result,require('./lag.json'));
 for(const r of result){
  const capacity=r.batch?16/r.batch:1;
  a.equal(r.correct,r.flip?0:capacity);
  a.equal(r.wrong,!r.flip?0:r.mislead?capacity:1);
  a.equal(r.state,r.flip&&!r.mislead&&r.batch?'quarantine':'observing');
 }
});
