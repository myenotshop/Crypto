'use strict';
// Offline, single custodian. The monitor is restored once and never exposed.
// "clock" is a trusted, monotone time source, independent of the measurement.
const {resolve}=require('node:path'),fs=require('node:fs');
const {createHash}=require('node:crypto');
function need(ok,msg){if(!ok)throw Error(msg)}
const validTime=t=>Number.isSafeInteger(t)&&t>=0&&!Object.is(t,-0);
const number=v=>Number.isFinite(v)&&!Object.is(v,-0);
const ident=s=>typeof s==='string'&&/^[a-z][a-z0-9_]{0,47}$/.test(s)&&
 !['constructor','prototype','answer','label','future','target','truth','result','outcome'].includes(s);
function fields(obj,keys){
 need(obj&&Object.getPrototypeOf(obj)===Object.prototype&&Object.keys(obj).length===keys.length&&
   keys.every(k=>Object.hasOwn(obj,k)),'fields');
}
function modules(root){
 const dir=resolve(root,'tools/hq110/learning');
 for(const [name,expected] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097'
 })){
  const bytes=fs.readFileSync(resolve(dir,name+'.cjs'));
  need(createHash('sha256').update(bytes).digest('hex')===expected,'module version');
 }
 return {open:require(resolve(dir,'learner.cjs')).open,...require(resolve(dir,'sentinel.cjs'))};
}
function preflight(root,settings,clock){
 const s=structuredClone(settings);
 fields(s,['cfg','log','receipt','policy','source','budget']);
 const {cfg,log,receipt,policy,source,budget}=s;
 need((policy==='watch4'&&!Object.hasOwn(cfg,'backlog'))||
   (policy==='drain'&&cfg.backlog==='drain'),'explicit policy');
 need(validTime(budget)&&budget>0&&typeof clock==='function','deadline');
 const monitor=modules(root).resume(cfg,log,receipt);
 const {schema,ledger}=JSON.parse(cfg.text),{names}=schema;
 need(source!==cfg.judge&&schema.policy.sources.includes(source),'source');
 const ids=new Set(),families=new Set(),audit=[];
 let current=null,last=-1;
 for(const e of [...ledger.map(r=>r.e),...JSON.parse(log).events]){
  last=e.at;
  if(e.kind==='observe'){ids.add(e.id);families.add(e.family)}
 }
 let preceding=last;
 function now(){
  const t=clock();need(validTime(t)&&t>=last,'clock');last=t;return t;
 }
 function start(input){
  need(!current,'already waiting');
  const q=structuredClone(input),t=now(),deadline=t+budget;
  fields(q,['kind','split','skill','at','available','id','family','x']);
  need(q.kind==='observe'&&q.split==='probe'&&q.skill===cfg.skill,'probe');
  need(t>preceding&&q.at===t&&q.available===t&&validTime(q.at)&&validTime(q.available),'original time');
  need(t<cfg.expires&&Number.isSafeInteger(deadline),'scope');
  need(ident(q.id)&&ident(q.family)&&!ids.has(q.id)&&!families.has(q.family),'reuse');
  fields(q.x,names);
  const missing=names.filter(k=>q.x[k]===null);
  need(missing.length===1&&names.every(k=>q.x[k]===null||number(q.x[k])),'missing field');
  const field=missing[0];
  ids.add(q.id);families.add(q.family);
  current={q,field,source,policy,deadline,before:monitor.head(),stage:'waiting'};
  audit.push(current);
  return {id:q.id,family:q.family,field,opened:t,deadline,source,policy};
 }
 function end(stage,t){
  const r=current;
  current=null;preceding=t;r.stage=stage;r.finished=t;r.after=monitor.head();
  return {id:r.q.id,opened:r.q.at,deadline:r.deadline,finished:t,policy,stage,execution:false};
 }
 function expire(){
  need(current,'no open request');
  const t=now();
  need(t>current.deadline||t>=cfg.expires,'still within deadline');
  return end('expired',t);
 }
 function complete(measurement){
  need(current,'no open request');
  const m=structuredClone(measurement),t=now(),{q,field,deadline}=current;
  if(t>deadline||t>=cfg.expires)return end('expired',t);
  fields(m,['kind','id','family','field','source','available','value']);
  need(m.kind==='measure'&&m.id===q.id&&m.family===q.family&&m.field===field&&m.source===source,'address');
  need(validTime(m.available)&&q.at<m.available&&m.available<=t&&number(m.value),'measurement');
  const e={...q,x:{...q.x,[field]:m.value},at:t,available:m.available};
  current.measurement=m;
  let response;
  try{response=monitor.ask(e)}
  catch(error){end('rejected',t);throw error} // A rejected submission is also a final attempt.
  return {...end('submitted',t),response};
 }
 // Custodian only. An audit is not a receipt authorizing a restart.
 const inspect=()=>structuredClone({audit,log:monitor.save(),receipt:monitor.head()});
 return Object.freeze({start,complete,expire,inspect});
}
module.exports={preflight,modules};
