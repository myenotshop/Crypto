'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {open,restore}=require('./learner.cjs'),{run}=require('./demo.cjs');
const sample=(i,w=i,t=w)=>({kind:'observe',id:'s'+i,at:i*2,available:i*2-1,family:'f'+i,skill:'color',split:'learn',x:{width:w,tone:t}});
const fb=(i,y)=>({kind:'feedback',id:'s'+i,at:i*2+1,y,source:'judge'});
function prepared(){
 const a=open(['width','tone']);
 for(let i=1;i<=4;i++){a.append(sample(i));a.append(fb(i,+(i>2)))}
 return a;
}
test('Jointly consistent causes can disagree on a fresh example',()=>{
 const m=prepared(),r=m.append(sample(5,1,5)).answer;
 assert.equal(r.reason,'disagree');assert.equal(r.choices.length,2);
 m.append(fb(5,0));assert.equal(m.append(sample(6,1,5)).answer.value,0);
 assert.deepEqual(m.append(sample(7,null,5)).answer.ask,['width']);
 assert.equal(m.append(sample(8,2.5,1)).answer.reason,'unresolved_interval');
 m.append(fb(8,0));m.append(sample(9,1,1));m.append(fb(9,1));
 assert.equal(m.append(sample(10)).answer.reason,'outside_or_noise');
});
test('Probe labels never train. A hypothesis can still be confidently wrong',()=>{
 const m=prepared(),q=sample(5);q.split='probe';
 assert.equal(m.append(q).answer.value,1);m.append(fb(5,0));
 assert.deepEqual(m.append(sample(6)).answer.counts,[2,2]);
});
test('Reuse, future information and invalid feedback are atomic failures',()=>{
 const m=prepared(),prior=m.save(),q=sample(5);
 for(const bad of [{...q,label:1},{...q,available:11},{...q,id:'s1'},{...q,family:'f4'},
  {...q,x:{width:1,tone:2,y:1}},{...q,x:{width:Infinity,tone:2}},fb(5,1),{...fb(3,0),at:10}]){
  assert.throws(()=>m.append(bad));assert.equal(m.save(),prior);
 }
});
test('Restore after delayed labels, reject changed evidence, fork older version',()=>{
 const a=prepared(),before=a.head(),q=sample(5,1,5),r=a.append(q);
 q.x.width=53;r.answer.reason='x';
 const b=restore(a.save(),a.head());
 assert.deepEqual(a.append(fb(5,0)),b.append(fb(5,0)));
 const old=restore(a.save(),a.head(),before);
 assert.equal(old.append(sample(5,1,5)).answer.reason,'disagree');
 assert.throws(()=>restore(a.save(),before));assert.throws(()=>restore(a.save().replace('disagree','yes'),a.head()));
 assert.throws(()=>restore(a.save().replace('"y":0','"y":1'),a.head()));
 assert.equal(a.append(sample(6,1,5)).answer.value,0);
});
test('No feedback, shuffled groups, held-out groups, second skill and retention',()=>{
 const out=require('./demo.json');
 for(const x of out.runs)assert.deepEqual(run(x.mode),x);
 for(const mode of ['none','permuted'])assert.equal(run(mode).a.abstain,8);
 const {a,b,retained}=run('delayed');assert.deepEqual([a.correct,b.correct,retained.correct],[6,4,4]);
});
test('A missing training coordinate must not create agreement',()=>{
 const m=prepared();
 m.append(sample(5,1,null));m.append(fb(5,0));
 const r=m.append(sample(6,1,5)).answer;
 assert.equal(r.reason,'disagree');assert.equal(r.value,null);
 const n=open(['width','tone']);
 for(let i=1;i<=4;i++){n.append(sample(i,i,i===1?null:i));n.append(fb(i,+(i>2)))}
 const g=n.append(sample(5,1,5)).answer;
 assert.equal(g.reason,'training_gap');assert.deepEqual(g.ask,['tone']);
 // The fifth label independently rules out a cut on tone.
 n.append(fb(5,0));assert.equal(n.append(sample(6,1,6)).answer.value,0);
});
test('Partner example. A truthful incomplete observation must not turn uncertainty into a wrong answer',()=>{
 const m=open(['width','tone']);
 for(const [j,[x,y,z]] of [[1,3,0],[2,1,0],[8,7,1],[9,9,1]].entries()){
  m.append(sample(j+1,x,y));m.append(fb(j+1,z));
 }
 {
  const q={...sample(5,9,2),split:'probe'};
  assert.equal(m.append(q).answer.reason,'disagree');
 }
 m.append(sample(6,null,2));m.append(fb(6,0));
 assert.equal(m.append({...sample(7,9,2),split:'probe'}).answer.reason,'disagree');
});
test('Answer a measurement request once before feedback and replay the unchanged earlier answer',()=>{
 const m=prepared(),q=sample(5,null,1);
 const first=m.append(q);assert.deepEqual(first.answer.ask,['width']);
 const event={kind:'measure',id:q.id,field:'width',value:1,source:'observer',at:11,available:11};
 for(const bad of [{...event,available:12},{...event,field:'tone'},{...event,id:'none'}])assert.throws(()=>m.append(bad));
 const r=m.append(event);
 assert.equal(r.answer.value,0);assert.equal(r.answer.followUp,true);
 assert.throws(()=>m.append({...event,at:12}));
 m.append({...fb(5,0),at:13});
 assert.deepEqual(JSON.parse(m.save()).ledger.at(-3).answer,first.answer);
 assert.equal(JSON.parse(m.save()).ledger.at(-3).e.x.width,null);
 const copy=restore(m.save(),m.head());
 assert.deepEqual(copy.append(sample(8,2,1)).answer.counts,[3,2]);
 assert.throws(()=>copy.append({...event,at:17}));
});
test('Restricted research supports a frozen list of features and training sources',()=>{
 for(const name of ['y','label2','verdict','correct','target_1'])assert.throws(()=>open(['width',name]));
 const policy={features:['width','tone'],sources:['judge']};
 assert.throws(()=>open(['width','renamed'],policy));
 const m=open(policy.features,policy);m.append(sample(1));
 policy.sources.push('other');
 assert.throws(()=>m.append({...fb(1,0),source:'other'}));
 m.append(fb(1,0));assert.equal(restore(m.save(),m.head()).head(),m.head());
});
