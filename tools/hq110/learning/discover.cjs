'use strict';
const {restore}=require('./learner.cjs');
const exact=(x,keys)=>x&&Object.getPrototypeOf(x)===Object.prototype&&
 Object.keys(x).length===keys.length&&keys.every(key=>Object.hasOwn(x,key));
const need=(v,msg)=>{if(!v)throw Error(msg)};
const bits=new Map();
// Enumerate the language before seeing any answers. Equal truth tables count once.
// At most four binary inputs. A split on the same bit twice adds no information.
function language(n){
 if(bits.has(n))return bits.get(n);
 need(n>=1&&n<=4,'size');
 const size=1<<n;
 const constant=value=>({depth:0,shape:value,table:Array(size).fill(value).join('')});
 const split=(i,a,b)=>({depth:1+Math.max(a.depth,b.depth),shape:[i,a.shape,b.shape],
  table:Array.from({length:size},(_,j)=>((j>>i)&1?b:a).table[j]).join('')});
 const unique=new Map();
 function remember(h){
  const old=unique.get(h.table);
  if(!old||old.depth>h.depth)unique.set(h.table,h);
 }
 const leaves=[constant(0),constant(1)];
 leaves.forEach(remember);
 for(let i=0;i<n;i++)for(const l of leaves)for(const r of leaves)remember(split(i,l,r));
 const simple=[...unique.values()];
 for(let i=0;i<n;i++)for(const l of simple)for(const r of simple)remember(split(i,l,r));
 const family=[...unique.values()];
 bits.set(n,family);return family;
}
function explore(text,receipt,skill){
 restore(text,receipt);
 const {schema:{names},ledger}=JSON.parse(text);
 const index=x=>{
  need(exact(x,names)&&names.every(k=>x[k]===0||x[k]===1),'binary input');
  return names.reduce((i,k,j)=>i|(x[k]<<j),0);
 };
 const observed=new Map(),families=new Set(),labels=new Map(),used=new Set();
 let contradictory=false,pending=0;
 for(const {e} of ledger){
  need(e.kind!=='measure','binary research requires complete inputs');
  if(e.kind==='observe'){
   families.add(e.family);
   if(e.skill===skill){
    const i=index(e.x);used.add(i);
    if(e.split==='learn'){observed.set(e.id,i);pending++}
   }
  }else if(observed.has(e.id)){
   pending--;
   const i=observed.get(e.id);
   if(labels.has(i)&&labels.get(i)!==e.y)contradictory=true;
   labels.set(i,e.y);
  }
 }
 const initial=language(names.length);
 const fits=contradictory?[]:initial.filter(h=>[...labels].every(([i,y])=>Number(h.table[i])===y));
 const depth=fits.length?Math.min(...fits.map(h=>h.depth)):null;
 const state=contradictory?'conflicting_observations':!fits.length?'language_exhausted':pending?'pending':
  !labels.size?'untrained':fits.length===1?'identified':'ambiguous';
 const votes=i=>fits.reduce((s,h)=>s+Number(h.table[i]),0);
 const decode=t=>typeof t==='number'?t:{feature:names[t[0]],zero:decode(t[1]),one:decode(t[2])};
 function predict(x){
  const i=index(x),yes=votes(i),n=fits.length;
  if(used.has(i))return {value:null,reason:'already_seen'};
  if(!n||pending||!labels.size)return {value:null,reason:state};
  if(yes&&yes<n)return {value:null,reason:'disagreement'};
  return {value:Number(yes>0),reason:'within_language'};
 }
 function ask(pool,mode='disagree'){
  need(['disagree','first','pool'].includes(mode)&&Array.isArray(pool),'pool');
  const seen=new Set(),vectors=new Set(),options=[];
  for(const row of pool){
   need(exact(row,['family','x'])&&typeof row.family==='string'&&/^[a-z][a-z0-9_]{0,47}$/.test(row.family),'query');
   const i=index(row.x);
   need(!seen.has(row.family)&&!families.has(row.family)&&!used.has(i)&&!vectors.has(i),'reuse');
   seen.add(row.family);vectors.add(i);
  }
  // Collapse only for selecting an available question. Prediction must still see every
  // compatible full-domain function, even those indistinguishable on the visible pool.
  const querySpace=mode==='pool'?[...new Map(fits.map(h=>[[...vectors].map(j=>h.table[j]).join(''),h])).values()]:fits;
  for(const row of pool){
   const i=index(row.x);
   const ones=querySpace.reduce((s,h)=>s+Number(h.table[i]),0),zeros=querySpace.length-ones;
   if(ones&&zeros)options.push({family:row.family,balance:Math.min(ones,zeros),zeros,ones});
  }
  if(pending||!options.length)return null;
  return mode==='first'?options[0]:options.reduce((a,b)=>a.balance>=b.balance?a:b);
 }
 return {state,receipt,possibilities:fits.length,depth,expanded:depth===2,observations:labels.size,
  rule:fits.length===1?decode(fits[0].shape):null,ask,predict,execution:false};
}
module.exports={explore};
