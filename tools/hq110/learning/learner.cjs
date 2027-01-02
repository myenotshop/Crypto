'use strict';
// Research only. The observation and its delayed verdict are different events.
// A family is the independent sampling unit, supplied by the data custodian.
const {createHash}=require('node:crypto');
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const need=(v,msg)=>{ if(!v) throw Error(msg) };
const exact=(obj,fields)=>need(obj && Object.getPrototypeOf(obj)===Object.prototype &&
 Object.keys(obj).sort().join('|')===fields.split(' ').sort().join('|') &&
 Object.keys(obj).length===fields.split(' ').length,'schema');
const ident=x=>need(typeof x==='string' && /^[a-z][a-z0-9_]{0,47}$/.test(x) &&
 !['constructor','prototype','answer','label','future','target','truth','result','outcome'].includes(x),'identifier');
const time=t=>need(Number.isSafeInteger(t)&&t>=0&&!Object.is(t,-0),'timestamp');
const clone=x=>structuredClone(x);
// A challenger can only veto. Allow up to two changes of class along a
// coordinate. Sorted, distinct observed values admit a cut in every open gap.
// Omit unknown training values conservatively, without treating them as evidence.
function canOppose(history,name,z,other){
 const rows=history.filter(r=>r.x[name]!==null).map(r=>[r.x[name],r.y]);
 if(z!==null)rows.push([z,other]);
 rows.sort((a,b)=>a[0]-b[0]);
 let turns=0;
 for(let i=1;i<rows.length;i++){
  if(rows[i-1][1]===rows[i][1])continue;
  if(rows[i-1][0]===rows[i][0]||++turns>2)return false;
 }
 return true;
}
function decide(features,history,x,policy){
 const choices=[],counts=[0,0],incomplete=[];
 for(const v of history)counts[v.y]++;
 const reply=(reason,value=null,ask=[])=>({reason,value,ask,counts,choices});
 if(Math.min(...counts)<2)return reply('insufficient');
 // All strictly separating one-dimensional cuts. No midpoint chosen by hand.
 // In the gap between observations a continuum of thresholds is still possible.
 for(const name of features){
  const support=[0,0];
  const lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];
  for(const v of history){
   if(v.x[name]===null)continue;
   support[v.y]++;
   lo[v.y]=Math.min(lo[v.y],v.x[name]);
   hi[v.y]=Math.max(hi[v.y],v.x[name]);
  }
  // Unknown training coordinates are not counterexamples. If a separation is
  // possible, an undersupported explanation prevents a claim of unanimity.
  if(hi[0]>=lo[1]&&hi[1]>=lo[0])continue;
  if(Math.min(...support)<2){incomplete.push(name);continue}
  for(const low of [0,1])if(hi[low]<lo[1-low]){
   const a=hi[low],b=lo[1-low],z=x[name];
   choices.push({name,a,b,low,measured:[...support],missing:counts.map((n,i)=>n-support[i]),vote:z===null?null:z<=a?low:z>=b?1-low:null});
  }
 }
 if(incomplete.length)return reply('training_gap',null,incomplete);
 if(!choices.length)return reply('outside_or_noise');
 const missing=choices.filter(c=>x[c.name]===null).map(c=>c.name);
 if(missing.length)return reply('missing',null,missing);
 if(choices.some(c=>c.vote===null))return reply('unresolved_interval');
 if(new Set(choices.map(c=>c.vote)).size!==1)return reply('disagree');
 // A plausible split on selected, measured rows might be false on every
 // unmeasured row. Do not turn missing support into votes for that split.
 const partial=choices.filter(c=>c.missing.some(Boolean)).map(c=>c.name);
 if(partial.length)return reply('training_gap',null,partial);
 if(policy){
  const objections=features.filter(n=>canOppose(history,n,x[n],1-choices[0].vote));
  if(objections.length)return reply('alternative_fit',null,objections);
 }
 return reply('consensus',choices[0].vote);
}
function open(names,policy=null){
 if(policy!==null){
  exact(policy,'sources features');
  need(Array.isArray(policy.sources)&&policy.sources.length>0,'sources');
  policy=clone(policy);for(const id of policy.sources)ident(id);
  need(Array.isArray(policy.features)&&JSON.stringify(policy.features)===JSON.stringify(names),'feature manifest');
 }
 need(Array.isArray(names)&&names.length>0&&names.length<=32&&new Set(names).size===names.length,'features');
 names=Array.from(names);for(const n of names){
  ident(n);need(!/^(?:y|verdict|correct|label|target|truth|answer|result|outcome|future)[_0-9]*$/.test(n),'outcome field');
 }
 const schema={format:'enot-research-cut-v4',names,policy},ledger=[],seen=new Map(),families=new Set(),learned=new Map();
 let head=hash(schema),last=-1;
 function append(input){
  const e=clone(input);
  need(e&&typeof e==='object','event');time(e.at);need(e.at>last,'order');ident(e.id);
  let answer=null,commit;
  if(e.kind==='observe'){
   exact(e,'kind id at available family skill x split');
   time(e.available);need(e.available<=e.at,'future');ident(e.skill);ident(e.family);
   need(!seen.has(e.id)&&!families.has(e.family),'reuse');
   need(e.split==='learn'||e.split==='probe','split');
   exact(e.x,names.join(' '));
   for(const n of names)need(e.x[n]===null||(Number.isFinite(e.x[n])&&!Object.is(e.x[n],-0)),'value');
   const rows=learned.get(e.skill)||[];
   answer={version:head,...decide(names,rows,e.x,policy)};
   commit=()=>{seen.set(e.id,{e:clone(e),answered:false});families.add(e.family)};
  }else if(e.kind==='measure'){
   exact(e,'kind id at available field value source');ident(e.source);time(e.available);
   const prior=seen.get(e.id);
   need(prior&&!prior.answered&&e.available>=prior.e.at&&e.available<=e.at,'measurement time');
   need(names.includes(e.field)&&prior.e.x[e.field]===null&&Number.isFinite(e.value)&&!Object.is(e.value,-0),'measurement');
   if(policy)need(policy.sources.includes(e.source),'source');
   const x={...prior.e.x,[e.field]:e.value};
   // A follow-up, never a second family or a retroactive edit to the first answer.
   answer={version:head,followUp:true,...decide(names,learned.get(prior.e.skill)||[],x,policy)};
   commit=()=>{prior.e.x=x};
  }else{
   exact(e,'kind id at y source');ident(e.source);
   need(e.kind==='feedback'&&(e.y===0||e.y===1)&&!Object.is(e.y,-0),'feedback');
   const prior=seen.get(e.id);need(prior&&!prior.answered,'orphan or duplicate');
   if(policy&&prior.e.split==='learn')need(policy.sources.includes(e.source),'source');
   const {skill,x,split}=prior.e;
   commit=()=>{
    prior.answered=true;
    if(split==='learn'){
     if(!learned.has(skill))learned.set(skill,[]);
     learned.get(skill).push({id:e.id,x,y:e.y,source:e.source,at:e.at});
    }
   };
  }
  const next=hash([head,e,answer]);
  commit();last=e.at;head=next;ledger.push({e,answer,head});
  return clone({head,answer});
 }
 function save(){return JSON.stringify({schema,ledger,head})}
 return {append,save,head:()=>head};
}
// The reference must come from the caller's prior receipt, separately from the file.
// A fork at a former receipt never mutates the original run.
function restore(text,receipt,forkAt=receipt){
 const doc=JSON.parse(text);exact(doc,'schema ledger head');exact(doc.schema,'format names policy');
 need(doc.schema.format==='enot-research-cut-v4' && Array.isArray(doc.ledger),'version');
 need(doc.head===receipt,'receipt');
 const replay=open(doc.schema.names,doc.schema.policy);let cut=replay.head()===forkAt?0:-1;
 for(const [i,row] of doc.ledger.entries()){
  exact(row,'e answer head');
  const {answer,head}=replay.append(row.e);
  need(head===row.head&&JSON.stringify(answer)===JSON.stringify(row.answer),'replay mismatch');
  if(head===forkAt)cut=i+1;
 }
 need(replay.head()===receipt&&cut>=0,'history');
 if(forkAt===receipt)return replay;
 const fork=open(doc.schema.names,doc.schema.policy);
 for(const {e} of doc.ledger.slice(0,cut))fork.append(e);
 return fork;
}
module.exports={open,restore};
