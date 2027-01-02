'use strict';
// An extra *research* check on an immutable candidate, not an execution interface.
// The caller supplies independent, trusted source identities and a separate receipt.
const {createHash}=require('node:crypto');
const {restore}=require('./learner.cjs');
const need=(test,msg)=>{if(!test)throw Error(msg)};
const id=s=>typeof s==='string'&&/^[a-z][a-z0-9_]{0,47}$/.test(s);
function fields(obj,names){
 need(obj&&Object.getPrototypeOf(obj)===Object.prototype&&
  JSON.stringify(Object.keys(obj).sort())===JSON.stringify(names.split(' ').sort()),'fields');
}
function watch(config){
 const drain=Object.hasOwn(config,'backlog');
 fields(config,'text receipt skill judge expires'+(drain?' backlog':''));
 need(!drain||config.backlog==='drain','backlog policy');
 const format=drain?'watch5-drain':'watch4';
 const {text,receipt,skill,judge,expires}=structuredClone(config);
 const m=restore(text,receipt),{ledger,schema}=JSON.parse(text);
 need(schema.policy!==null&&!schema.policy.sources.includes(judge),'source policy and independent judge required');
 const history=[];
 need(id(skill)&&id(judge)&&Number.isSafeInteger(expires)&&expires>(ledger.at(-1)?.e.at??-1),'scope');
 const sources=new Set(),vectors=new Set(),pending=new Map(),checked=new Set();
 const key=x=>JSON.stringify(schema.names.map(n=>x[n]));
 const training=new Set(),inputs=new Map(),probes=new Set();
 for(const {e} of ledger){
  if(e.kind==='feedback'){sources.add(e.source);training.delete(e.id);probes.delete(e.id)}
  else if(e.kind==='measure'){sources.add(e.source);inputs.get(e.id).x[e.field]=e.value}
  else{
   if(e.split==='learn')training.add(e.id);else probes.add(e.id);
   inputs.set(e.id,e);
  }
 }
 // The frozen prefix cannot accept later feedback via this monitor.
 need(!drain||!probes.size,'pending prefix probe');
 need(sources.size&&!sources.has(judge)&&!training.size,'independent source and complete training required');
 const range=new Map(schema.names.map(n=>[n,[Infinity,-Infinity]]));
 for(const e of inputs.values()){
  vectors.add(key(e.x));
  if(e.skill!==skill||e.split!=='learn')continue;
  for(const [name,bounds] of range){
   const value=e.x[name];if(value===null)continue;
   bounds[0]=Math.min(bounds[0],value);bounds[1]=Math.max(bounds[1],value);
  }
 }
 let stopped=false,inFlight=null;
 const state=()=>stopped?'quarantine':checked.size===2?'observing':'uncorroborated';
 function ask(input){
  const e=structuredClone(input);
  need(e.kind==='observe'&&e.skill===skill&&e.split==='probe'&&e.at<expires,'scope');
  const vector=key(e.x);
  need(!vectors.has(vector),'repeated vector');
  const before=state();
  const {answer}=m.append(e);
  vectors.add(vector);
  history.push(e);
  const outside=[...range].some(([n,[lo,hi]])=>e.x[n]!==null&&(e.x[n]<lo||e.x[n]>hi));
  // Demand a verdict even on an earlier hidden, uncertain or out-of-range
  // question. The public reason must not disclose the current private class.
  const backlog=drain&&pending.size>0&&before==='observing';
  pending.set(e.id,outside?null:answer.value);
  // Do not expose the candidate class until both polarities have independent support.
  // Only a displayed, unresolved class consumes the single open slot.
  const waiting=before==='observing'&&inFlight!==null&&!outside&&answer.value!==null;
  const available=before==='observing'&&!outside&&!waiting&&!backlog;
  if(available&&answer.value!==null)inFlight=e.id;
  return {state:before,id:e.id,value:available?answer.value:null,reason:drain&&before!=='observing'?before:backlog?'pending_reviews':outside?'outside_range':waiting?'awaiting_verdict':available?answer.reason:before,
   candidate:receipt,execution:false};
 }
 function verify(input){
  const e=structuredClone(input);
  need(e.kind==='feedback'&&pending.has(e.id)&&e.at<expires&&e.source===judge,'not the appointed verifier or stale');
  m.append(e);
  history.push(e);
  const guess=pending.get(e.id);
  pending.delete(e.id);
  if(inFlight===e.id)inFlight=null;
  if(guess!==null){
   if(guess!==e.y)stopped=true;
   else checked.add(guess);
  }
  return state();
 }
 // Freeze the policy in the external receipt as well as the complete event history.
 const head=()=>createHash('sha256').update(JSON.stringify([format,receipt,skill,judge,expires,m.head()])).digest('hex');
 // Custodian only. Recompute the hidden classes on replay instead of serializing
 // model answers or a copy of the underlying training set.
 const save=()=>JSON.stringify({format,events:history});
 return {ask,verify,state,head,save};
}
// Resume only with a prior receipt for the WHOLE monitoring history.
// Neither the candidate's old prefix nor a user-supplied "passed" flag is a restart.
function resume(config,log,receipt){
 const doc=JSON.parse(log);
 fields(doc,'format events');
 const expected=Object.hasOwn(config,'backlog')?'watch5-drain':'watch4';
 need(doc.format===expected&&Array.isArray(doc.events),'version');
 const out=watch(config);
 for(const e of doc.events)e.kind==='observe'?out.ask(e):out.verify(e);
 need(out.head()===receipt,'receipt mismatch');
 return out;
}
module.exports={watch,resume};
