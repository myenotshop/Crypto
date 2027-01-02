'use strict';
// Synthetic diagnostics. No labels from teaching material or withheld exercises.
const assert=require('node:assert/strict');
const {inspect}=require('./bridge.cjs');
const {analyze,SCHEMA}=require('../residual/residual.cjs');
const indices=[0,1,2],edges=[[0,1],[1,2],[0,2]];
function make(keys,seen,links){
 const c={schema:SCHEMA.input,variants:[{id:'zero'},{id:'one'}],
  groups:indices.map(i=>({id:'g'+i,...(seen[i]===null?{}:{seen:seen[i]}),dependsOn:[]})),
  observations:keys.map((k,i)=>({id:'o'+i,group:'g'+i,...(k?{situation:k}:{})})),
  answers:{zero:{o0:0,o1:0,o2:0},one:{o0:1,o1:1,o2:1}}};
 edges.forEach(([i,j],bit)=>{if(links&(1<<bit))c.groups[i].dependsOn.push(c.groups[j].id)});
 return c;
}
// Count connected components by checking every pair via the third point.
// A keyless observation cannot supply fresh evidence.
function expected(keys,seen,links,strict,version2=false){
 if(strict&&keys.includes(null))return 0;
 const adjacent=(i,j)=>i===j||!!(keys[i]&&keys[i]===keys[j])||
   edges.some(([a,b],k)=>!!(links&(1<<k))&&a+b===i+j);
 const connected=(i,j)=>indices.some(k=>adjacent(i,k)&&adjacent(k,j));
 const parts=new Set(indices.map(i=>indices.filter(j=>connected(i,j)).join('')));
 // Retain the initial criterion separately. v2 also guards against known aliases
 // in another component and unkeyed members within the component itself.
 if(version2){
  const records=[...parts].map(ids=>({new:[...ids].every(i=>seen[i]===false),
                                    keyed:[...ids].every(i=>keys[i]!==null)}));
  if(records.some(q=>!q.new&&!q.keyed))return 0;
  return records.filter(q=>q.new&&q.keyed).length;
 }
 return [...parts].filter(ids=>[...ids].every(i=>seen[i]===false)&&[...ids].some(i=>keys[i])).length;
}
function bookFor(keys){
 return keys.flatMap((k,i)=>k?[{id:'o'+i,origin:'a'.repeat(64),offset:k==='x'?1:2,question:5}]:[]);
}
function check(){
 const totals={direct:0,strict:0,wrongDirect:0,wrongStrict:0,differentRequirements:0,conflicts:0,belowInitial:0,original:0,oneToZero:0,twoToZero:0,strictOriginal:0};
 const examples={};
 for(let k=0;k<27;k++)for(let m=0;m<27;m++)for(let l=0;l<8;l++){
  const keys=indices.map(i=>[null,'x','y'][Math.floor(k/3**i)%3]);
  const seen=indices.map(i=>[null,true,false][Math.floor(m/3**i)%3]);
  const c=make(keys,seen,l),before=structuredClone(c),book=bookFor(keys);
  const a=expected(keys,seen,l,false),b=expected(keys,seen,l,true);
  if(a!==b)totals.differentRequirements++;
  const v2=expected(keys,seen,l,false,true),raw=analyze(c);
  const direct=raw.distinguish.pairs.byFresh;
  if(direct[a]!==1){
   totals.belowInitial++;
   assert.ok(Object.keys(direct).length===1&&Number(Object.keys(direct)[0])<a);
  }
  if(l===0&&!seen.includes(null)){
   totals.original++;
   const initial=['x','y'].filter(x=>keys.includes(x)&&!keys.some((v,j)=>v===x&&seen[j])).length;
   assert.equal(initial,a);
   const known=indices.filter(i=>keys[i]===null&&seen[i]).map(i=>'o'+i);
   assert.deepEqual(raw.repeats.fresh.known,known);
   if(direct[initial]!==1){
    assert.ok(known.length>0&&initial>0);
    assert.deepEqual(direct,{0:1});
    assert.ok(raw.gaps.some(g=>g.kind==='fresh-unconfirmed'));
    totals[initial===1?'oneToZero':'twoToZero']++;
   }
  }
  totals.direct++;
  if(direct[v2]!==1){totals.wrongDirect++;examples.direct??={keys,seen,l,a,v2,direct}}
  // Different labels for the same physical object. Labels are not a registry.
  const alias=structuredClone(c);
  alias.observations.forEach((o,i)=>o.situation='display-'+i);
  const r=inspect(alias,undefined,book);
  assert.equal(r.accepted,false);assert.equal(r.execution,false);
  assert.equal(r.unverified.length,3-book.length);
  const strict=r.report.distinguish.pairs.byFresh;
  if(l===0&&!seen.includes(null)){
   totals.strictOriginal++;
   assert.deepEqual(strict,{[keys.includes(null)?0:a]:1});
  }
  totals.strict++;
  if(strict[b]!==1){totals.wrongStrict++;examples.strict??={keys,seen,l,b,strict}}
  assert.deepEqual(c,before);
 }
 for(let bits=1;bits<8;bits++){
  const keys=['x','x','y'],c=make(keys,[false,false,false],0);
  const [a,b]=c.observations;
  if(bits&1){a.value=0;b.value=false}
  if(bits&2)c.answers.zero.o1=null;
  if(bits&4)b.control=true;
  const r=inspect(c,undefined,bookFor(keys));
  assert.equal(r.report,null);
  assert.equal(r.conflicts.length,1);
  const d=r.conflicts[0];
  assert.deepEqual(d.ids,['o0','o1']);
  assert.equal(d.disagree,!!(bits&1)&&!(bits&4));assert.equal(d.leakage,!!(bits&4));
  assert.deepEqual(d.divergent,(bits&2)&&!(bits&4)?['zero']:[]);
  totals.conflicts++;
 }
 return {totals,examples};
}
if(require.main===module){
 const result=check();console.log(JSON.stringify(result));
 if(result.totals.wrongDirect||result.totals.wrongStrict)process.exitCode=1;
}
module.exports={check,make,bookFor};
