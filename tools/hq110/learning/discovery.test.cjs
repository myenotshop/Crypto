'use strict';
const test=require('node:test'),a=require('node:assert/strict');
const {open}=require('./learner.cjs'),{explore}=require('./discover.cjs');
const {universe,report,experiment}=require('./questions.cjs');
function fixture(){
 const m=open(['a','b','c','d']);let t=0;
 function show(i,split='learn'){
  const id='item'+t; m.append({kind:'observe',x:universe[i].x,at:++t,available:t,id,split,skill:'lab',family:id});
  return y=>m.append({kind:'feedback',id,y,at:++t,source:'toy'});
 }
 return {m,show,model:()=>explore(m.save(),m.head(),'lab')};
}
test('All sixteen functions, no cherry picking or hidden labels at query time',()=>{
 const {totals,runs}=report();
 a.deepEqual({totals,runs},require('./questions.json'));
 for(const summary of Object.values(totals)){
  a.equal(summary.correct,56);a.equal(summary.abstain,8);a.equal(summary.wrong,0);
  a.equal(summary.expanded,10);a.equal(summary.identified,14);
 }
 for(const r of runs){
  a.ok(r.asks.every(q=>Number(q.family.slice(1))<12));
  a.equal(r.asks[0].family,'f0');
  a.equal(new Set(r.asks.map(q=>q.family)).size,r.asks.length);
  a.equal(r.state==='ambiguous',[0,15].includes(r.code));
 }
 a.equal(experiment(6,'disagree').rule.feature,'a');
});
test('No novel claim when binary information is insufficient or contradicted',()=>{
 const m=fixture();
 for(let i=0;i<8;i++){
  const {a,b,c}=universe[i].x;
  m.show(i)(a^b^c);
 }
 a.equal(m.model().state,'language_exhausted');
 a.equal(m.model().predict(universe[10].x).value,null);
 const n=fixture();n.show(0)(1);n.show(0)(0);
 a.equal(n.model().state,'conflicting_observations');a.equal(n.model().rule,null);
});
test('No reuse, pending claims or answer fields. Probe does not teach',()=>{
 const m=fixture();
 a.throws(()=>m.model().ask([{...universe[0],y:1}]));
 a.throws(()=>m.model().ask([universe[0],{...universe[0],family:'other'}]));
 const p=m.show(0);a.equal(m.model().ask([universe[1]]),null);p(0);
 a.throws(()=>m.model().ask([universe[0]]));
 const before=m.model().possibilities;
 m.show(1,'probe')(1);
 a.equal(m.model().possibilities,before);
 a.equal(m.model().predict(universe[1].x).reason,'already_seen');
});
test('The learner asks differently after different feedback, with no probe input',()=>{
 const s=fixture(),t=fixture();
 for(const i of [0,3,5]){s.show(i)(0);t.show(i)(Number(i===5))}
 const pool=universe.slice(0,12).filter((_,i)=>![0,3,5].includes(i));
 a.notEqual(s.model().ask(pool).family,t.model().ask(pool).family);
});
test('Post-hoc order sensitivity: the first saving is not stable',()=>{
 const total=[0,0],compare=[0,0,0];
 for(let i=0;i<12;i++){
  const order=universe.slice(i,12).concat(universe.slice(0,i),universe.slice(12)),r=[0,0];
  for(const [j,mode] of ['first','disagree'].entries())for(let k=0;k<16;k++){
   const result=experiment(k,mode,order);
   a.equal(result.result.wrong,0);a.equal(result.result.abstain,[0,15].includes(k)?4:0);
   r[j]+=result.asks.length;
  }
  r.forEach((v,i)=>total[i]+=v);compare[1+Math.sign(r[1]-r[0])]++;
 }
 a.deepEqual(total,[1376,1400]);a.deepEqual(compare,[5,1,6]);
});
test('Post-hoc collapse on the query pool never collapses decisions outside it',()=>{
 const counts=[];
 for(let i=0;i<12;i++){
  const order=universe.slice(i,12).concat(universe.slice(0,i),universe.slice(12));
  let calls=0;
  for(let code=0;code<16;code++){
   const r=experiment(code,'pool',order);
   a.equal(r.result.abstain,[0,15].includes(code)?4:0);a.equal(r.result.wrong,0);
   if(code===0||code===15)a.equal(r.remaining,2);
   calls+=r.asks.length;
  }
  counts.push(calls);
 }
 a.deepEqual(counts,[116,114,114,116,112,108,114,114,114,116,114,114]);
 a.equal(counts.reduce((a,b)=>a+b),1366);
});
