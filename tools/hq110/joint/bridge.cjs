'use strict';
const {analyze}=require('../residual/residual.cjs');
const {families}=require('../matching/match.cjs');
// Merge dependencies before evaluating effective support. No value or answer is added.
// Optional windows use a verified asset ID. Unknown identity never certifies fresh support.
// The custodian fixes the sample identity, position and question before comparison.
// Never infer a position or identity from a display label.
function identities(observations,inventory){
 const rows=new Map(),ids=new Set(observations.map(o=>o.id));
 if(!Array.isArray(inventory))throw Error('inventory');
 for(const r of inventory){
  if(!r||Object.keys(r).sort().join(',')!=='id,offset,origin,question'||
    !ids.has(r.id)||rows.has(r.id)||typeof r.origin!=='string'||!/^[0-9a-f]{64}$/.test(r.origin)||
    ![r.offset,r.question].every(n=>Number.isSafeInteger(n)&&n>=0&&!Object.is(n,-0)))throw Error('inventory');
  rows.set(r.id,r);
 }
 return rows;
}
function inspect(input,windows,inventory=[]){
 const data=structuredClone(input),groups=new Map(),links=[],situations=new Map();
 for(const g of data.groups){
  if(groups.has(g.id))throw Error('duplicate group');
  groups.set(g.id,g);
  if(g.dependsOn===undefined)g.dependsOn=[];
  if(!Array.isArray(g.dependsOn))throw Error('dependencies');
 }
 function join(a,b,reason){
  if(!groups.has(a)||!groups.has(b))throw Error('group');
  if(a===b)return;
  if(a>b)[a,b]=[b,a];
  if(groups.get(a).dependsOn.includes(b)||groups.get(b).dependsOn.includes(a))return;
  groups.get(a).dependsOn.push(b);links.push({a,b,reason});
 }
 const rows=identities(data.observations,inventory);
 const unverified=data.observations.filter(o=>!rows.has(o.id)).map(o=>o.id).sort();
 // An unidentified seen example might be the same point as a fresh one.
 if(unverified.length)for(const g of groups.values())if(g.seen===false)delete g.seen;
 const repeats=new Map(),positions=new Map();
 for(const o of data.observations){
  if(!groups.has(o.group))throw Error('observation group');
  const proof=rows.get(o.id);
  if(proof){
   const pos=proof.origin+':'+proof.offset;
   o.situation='point:'+pos+':'+proof.question;
   if(!positions.has(pos))positions.set(pos,new Set());
   positions.get(pos).add(o.group);
  }
  if(o.situation!==undefined){
   if(typeof o.situation!=='string'||!o.situation.trim())throw Error('situation');
   const key=proof?o.situation:("label:"+o.situation.normalize('NFC').trim());
   o.situation=key;
   if(!repeats.has(key))repeats.set(key,[]);
   repeats.get(key).push(o);
   if(!situations.has(key))situations.set(key,new Set());
   situations.get(key).add(o.group);
  }
 }
 for(const [map,reason] of [[situations,'same-situation'],[positions,'same-point']]){
  for(const k of [...map.keys()].sort()){
   const [first,...others]=[...map.get(k)].sort();
   for(const other of others)join(first,other,reason);
  }
 }
 if(windows!==undefined){
  const sets=families(windows);
  if(windows.length!==groups.size||windows.some(w=>!groups.has(w.id)))throw Error('window coverage');
  for(const {ids} of sets)for(const id of ids.slice(1))join(ids[0],id,'overlap');
 }
 // Missing evidence cannot be promoted to "fresh" by the bridge.
 const report=analyze(data);
 // Separate physical dependence from agreement of the disclosed target.
 // Validate the whole table even on hold. Never publish support from a disputed table.
 const conflicts=[];
 for(const [situation,rows] of repeats){
  const tagged=rows.filter(o=>o.value!==undefined);
  const disagree=new Set(tagged.map(o=>o.value)).size>1;
  const leakage=new Set(rows.map(o=>o.control===true)).size>1;
  const divergent=[];
  if(rows.length>1)for(const {id} of data.variants){
   const row=data.answers?.[id],defined=rows.filter(o=>row&&Object.hasOwn(row,o.id)).map(o=>row[o.id]);
   if(new Set(defined).size>1)divergent.push(id);
  }
  if(disagree||leakage||divergent.length)conflicts.push({situation,ids:rows.map(o=>o.id).sort(),disagree,leakage,divergent:divergent.sort()});
 }
 conflicts.sort((a,b)=>a.situation<b.situation?-1:a.situation>b.situation?1:0);
 return {links,unverified,report:conflicts.length?null:report,conflicts,execution:false,accepted:false};
}
module.exports={inspect};
