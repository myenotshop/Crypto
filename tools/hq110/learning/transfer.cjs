'use strict';
// Preregistered synthetic audit. No imports from the trading engine.
const {open,restore}=require('./learner.cjs');
const assert=require('node:assert/strict');
const names=['one','two','three'];
function setup(seed){
 let u=seed;
 const rand=n=>{u=(1664525*u+1013904223)>>>0;return Math.floor(u*n/4294967296)};
 // Warm up the generator so adjacent seeds don't pick the same first coordinate.
 for(let i=0;i<11;i++)rand(100);
 const axis=rand(3),sign=rand(2),threshold=30+rand(41);
 const rows=[],vectors=new Set();
 while(rows.length<44){
  const v=names.map(()=>rand(100));
  if(vectors.has(v.join()))continue;
  vectors.add(v.join());rows.push(v);
 }
 return {axis,sign,threshold,train:rows.slice(0,12),probe:rows.slice(12)};
}
function observe(m,skill,split,x,at){
 const id=skill+at;
 return m.append({kind:'observe',id,skill,family:'f'+id,split,x:Object.fromEntries(names.map((n,i)=>[n,x[i]])),at,available:at}).answer;
}
function fit(m,skill,x,y,offset=0){
 const id=i=>offset+i+1;
 x.forEach((v,i)=>observe(m,skill,'learn',v,id(i)));
 y.forEach((v,i)=>m.append({kind:'feedback',id:skill+id(i),at:id(i)+x.length,source:'synthetic',y:v}));
}
function score(expected,answers){
 const t={correct:0,wrong:0,abstain:0};
 assert.equal(answers.length,expected.length);
 for(const [i,v] of answers.entries())t[v===null?'abstain':v===expected[i]?'correct':'wrong']++;
 return t;
}
const distance=(x,y)=>x.reduce((s,v,i)=>s+(y[i]-v)**2,0);
function world(seed){
 const {axis,sign,threshold,train,probe}=setup(seed);
 const oracle=x=>Number(x[axis]>=threshold)^sign;
 const answers={},labels=train.map(oracle),modes={none:[],shift:[...labels.slice(1),labels[0]],inverted:labels.map(v=>1-v),regular:labels};
 const test=m=>probe.map((x,i)=>observe(m,'first','probe',x,100+i));
 for(const [key,feedback] of Object.entries(modes)){
  const m=open(names);fit(m,'first',train,feedback);
  const run=restore(m.save(),m.head()),frozen=test(run);
  answers[key]=frozen.map(r=>r.value);
  if(key==='regular'){
   const follow=restore(m.save(),m.head());
   fit(follow,'second',train,labels.map(v=>1-v),30);
   const strip=({version,...r})=>r;
   assert.deepEqual(test(follow).map(strip),frozen.map(strip));
  }
 }
 const m=open(names),corners=[[0,0,0],[0,99,0],[99,0,0],[99,99,0]];
 fit(m,'first',corners,[0,1,1,0]);
 answers.xor=test(m).map(r=>r.value);
 answers.zero=probe.map(()=>0);
 answers.nearest=probe.map(x=>labels[train.reduce((best,v,i)=>distance(x,v)<distance(x,train[best])?i:best,0)]);
 answers.drift=answers.regular;
 const result={};
 for(const [key,a] of Object.entries(answers)){
  const truth=probe.map(x=>key==='xor'?(Number(x[0]>=50)^Number(x[1]>=50)):oracle(x)^Number(key==='drift'));
  result[key]=score(truth,a);
 }
 return {seed,axis,sign,threshold,result};
}
function study(){
 const worlds=Array.from({length:64},(_,i)=>world(i+1)),totals={};
 for(const {result} of worlds)for(const [mode,score] of Object.entries(result)){
  const t=totals[mode]??={correct:0,wrong:0,abstain:0,worldsWithErrors:0};
  for(const k of Object.keys(score))t[k]+=score[k];
  t.worldsWithErrors+=Number(score.wrong>0);
 }
 for(const t of Object.values(totals)){
  t.n=t.correct+t.wrong+t.abstain;t.coverage=(t.correct+t.wrong)/t.n;
  t.errorOnAnswers=t.abstain===t.n?null:t.wrong/(t.n-t.abstain);
 }
 return {totals,worlds};
}
if(require.main===module){
 const run=study();
 console.log('{"totals":'+JSON.stringify(run.totals,null,2)+',"worlds":[\n'+run.worlds.map(w=>JSON.stringify(w)).join(',\n')+'\n]}');
}
module.exports={study,setup};
