'use strict';
// Separate review ledger, inside the test custodian only. No changing the
// underlying observations, no amendments to a judge's original label.
const path=require('node:path'),fs=require('node:fs'),{createHash}=require('node:crypto');
function need(ok,what){if(!ok)throw Error(what)}
const hash=s=>createHash('sha256').update(s).digest('hex');
const name=x=>typeof x==='string'&&/^[a-z][a-z0-9_]{0,47}$/.test(x);
const time=x=>Number.isSafeInteger(x)&&x>=0&&!Object.is(x,-0);
function exact(v,fields){
 need(v&&Object.getPrototypeOf(v)===Object.prototype&&
  JSON.stringify(Object.keys(v).sort())===JSON.stringify(fields.split(' ').sort()),'fields');
}
function ledger(root,input,previous){
 const {cfg,monitor,receipt,reader}=structuredClone(input);
 const folder=path.resolve(root,'tools/hq110/learning');
 for(const [file,digest] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097'
 }))need(hash(fs.readFileSync(path.join(folder,file+'.cjs')))===digest,'engineering version');
 const g=require(path.join(folder,'sentinel.cjs')).resume(cfg,monitor,receipt);
 const prefix=JSON.parse(cfg.text),suffix=JSON.parse(g.save()).events;
 const sources=new Set([cfg.judge,...prefix.schema.policy.sources]);
 const observed=new Map(),labels=new Map();
 let last=-1;
 for(const [part,events] of [['prefix',prefix.ledger.map(row=>row.e)],['watch',suffix]]){
  for(const e of events){
   last=e.at;
   if(e.source)sources.add(e.source);
   if(e.kind==='observe')observed.set(e.id,{...e,part});
   if(e.kind==='feedback'){
    const o=observed.get(e.id);
    if(o.skill===cfg.skill)labels.set(e.id,{q:o,f:e,part});
   }
  }
 }
 need(name(reader)&&!sources.has(reader),'distinct reader');
 const entries=[],holds=new Map(),evidence=new Set();
 const key=JSON.stringify(['enot-appeals/1',cfg.receipt,receipt,cfg.skill,reader]);
 const head=()=>hash(JSON.stringify([key,entries]));
 function append(obj){
  const event=structuredClone(obj);
  exact(event,'part id originalAt reader evidence proposed available at');
  const {part,id,originalAt,reader:who,evidence:ref,proposed,available,at}=event;
  const pair=labels.get(id);
  need(pair&&pair.part===part&&time(originalAt)&&pair.f.at===originalAt,'original');
  need(who===reader,'reader');
  need(time(available)&&time(at)&&available>=originalAt&&at>=available&&at>last,'time');
  need(name(ref)&&!evidence.has(ref),'duplicate or missing evidence');
  need((proposed===0||proposed===1)&&!Object.is(proposed,-0)&&proposed!==pair.f.y,'not a disagreement');
  const item=holds.get(id)||{id,part,split:pair.q.split,asked:pair.q.at,originalAt,raised:[]};
  item.raised.push(at);holds.set(id,item);
  // A second filing for the same observation is not another independent case.
  evidence.add(ref);entries.push(event);last=at;
  return head();
 }
 function status(){
  return {monitorState:g.state(),verdictReview:holds.size>0,disputed:structuredClone([...holds.values()]),
    records:entries.length,accepted:false,execution:false};
 }
 const save=()=>JSON.stringify({key,entries});
 if(previous!==undefined){
  const doc=JSON.parse(previous.text);
  exact(doc,'key entries');need(doc.key===key&&Array.isArray(doc.entries),'wrong context');
  for(const e of doc.entries)append(e);
  need(previous.receipt===head(),'stale or incomplete review');
 }
 return Object.freeze({head,append,status,save});
}
// New enrollment is an explicit custodian action, never an implicit fallback.
function startReview(root,input){return ledger(root,input)}
function audit(root,input,previous){
 need(previous&&typeof previous.text==='string'&&typeof previous.receipt==='string','previous review required');
 return ledger(root,input,previous);
}
module.exports={audit,startReview};
