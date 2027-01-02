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
// Diagnostic controls are not held-out evaluation data. Their contact with an
// ordinary observation is relevant to support, even across different questions.
function markContacts(groups,observations,protection){
 const graph=new Map([...groups.keys()].map(id=>[id,new Set()]));
 for(const g of groups.values())for(const peer of g.dependsOn){
  if(!graph.has(peer))throw Error('unknown dependency');
  graph.get(peer).add(g.id);graph.get(g.id).add(peer);
 }
 // Control-only links apply to protection, never to ordinary attribution.
 for(const {a,b} of protection){
  graph.get(a).add(b);graph.get(b).add(a);
 }
 const owner=new Map(),parts=[];
 for(const id of [...groups.keys()].sort()){
  if(owner.has(id))continue;
  const stack=[id],part={controls:[],ordinary:[],ids:[]};
  parts.push(part);owner.set(id,part);
  while(stack.length){
   const current=stack.pop();part.ids.push(current);
   for(const next of graph.get(current))if(!owner.has(next)){
    owner.set(next,part);stack.push(next);
   }
  }
 }
 for(const o of observations)owner.get(o.group)[o.control===true?'controls':'ordinary'].push(o.id);
 const contacts=[];
 for(const {controls,ordinary,ids} of parts)if(controls.length&&ordinary.length){
  for(const id of ids)if(groups.get(id).seen===false)delete groups.get(id).seen;
  contacts.push({controls:controls.sort(),ordinary:ordinary.sort()});
 }
 return contacts;
}
const address=r=>'point:'+r.origin+':'+r.offset+':'+r.question;
// Preserve objections from the original keys even when the strict report is
// withheld. Never expose an alternative score or verdict on a blocked input.
function diagnostics({issues,gaps,repeats,controls}){
 const {declared,known,unkeyed}=repeats.fresh;
 return {issues,gaps:gaps.filter(g=>!g.kind.startsWith('no-rule')),
  control:repeats.control,copies:controls.copies,links:repeats.links,
  claims:{declared,known,unkeyed}};
}
// Only verified addresses are evidence here. In particular, "label:point:..."
// from a row without proof cannot turn into an address by resembling one.
function physicalEvidence({repeats,gaps}){
 const point=k=>typeof k==='string'&&k.startsWith('point:');
 const control=repeats.control.filter(r=>point(r.situation));
 return {control,copies:control.flatMap(r=>r.copies).sort(),
  list:repeats.list.filter(r=>point(r.situation)),
  gaps:gaps.filter(g=>point(g.address.situation))};
}
// A v2 key asserts identity. A conflicting inventory cannot silently revoke
// this assertion. Keep physical checks separate from the provisional grouping.
function quarantine(splits,groups,observations,connect){
 const byId=new Map(observations.map(o=>[o.id,o])),parents=new Map(),held=new Set();
 const diagnostic=new Map();
 function root(k){
  let r=k;
  while(parents.has(r))r=parents.get(r);
  if(k!==r)parents.set(k,r);
  return r;
 }
 for(const {addresses} of splits){
  const questions=new Map(),targets=new Set();
  connect(addresses.map(r=>byId.get(r.id)),'disputed-key');
  for(const row of addresses){
   const o=byId.get(row.id),g=groups.get(o.group);
   if(g.seen===false)delete g.seen;
   // A control can cost freshness, but cannot add a question, withdraw
   // an ordinary target or connect two ordinary addresses through a proxy.
   if(o.control===true)continue;
   if(o.value!==undefined)targets.add(o.value);
   const k=address(row);
   if(!questions.has(row.question))questions.set(row.question,k);
   const a=root(k),b=root(questions.get(row.question));
   if(a!==b)parents.set(a>b?a:b,a>b?b:a);
  }
  // The identity dispute always costs freshness. It must not erase a
  // counterexample on which the declared key and numbered questions agree.
  // No synthetic control, missing target or answer can create a target dispute.
  // Hold only the disputed declarations. Another key for the same physical
  // point may still carry an agreed target. It cannot supply a fresh vote.
  const disputed=questions.size>1&&targets.size>1;
  for(const {id,question} of addresses){
   if(byId.get(id).control===true){
    // A diagnostic can refer to an ordinary question, never the reverse.
    // The control's verified physical address stays in physicalDiagnostics.
    if(questions.has(question))diagnostic.set(id,questions.get(question));
   }else if(disputed)held.add(id);
  }
 }
 const withheldTargets=[];
 for(const o of observations){
  if(o.situation===undefined)continue;
  o.situation=root(diagnostic.get(o.id)??o.situation);
  if(held.has(o.id)&&o.value!==undefined){
   withheldTargets.push(o.id);delete o.value;
  }
 }
 return withheldTargets.sort();
}
function inspect(input,windows,inventory=[]){
 const data=structuredClone(input),groups=new Map(),links=[];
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
 // First connect only groups that have ordinary observations in this
 // particular set. A group can contain both kinds of observations.
 // Attach the remaining groups only to the support protection graph.
 const protection=new Map();
 function connect(members,reason){
  const regular=new Set(),synthetic=new Set();
  for(const o of members)(o.control===true?synthetic:regular).add(o.group);
  const primary=[...regular].sort(),extra=[...synthetic].filter(g=>!regular.has(g)).sort();
  const pivot=primary[0]??extra[0];
  for(const g of primary.slice(1))join(pivot,g,reason);
  for(const g of extra)if(g!==pivot){
   const [a,b]=pivot<g?[pivot,g]:[g,pivot],key=JSON.stringify([a,b]);
   if(!protection.has(key))protection.set(key,{a,b,reason,scope:'freshness'});
  }
 }
 const rows=identities(data.observations,inventory);
 // Do not overwrite a malformed input key or lose the reason for a hold.
 const claimedFreshGroups=data.groups.filter(g=>g.seen===false).map(g=>g.id).sort();
 const aliases=new Map(),unresolved=[],keySplits=[];
 for(const o of data.observations)if(o.situation!==undefined){
  if(typeof o.situation!=='string'||!o.situation.trim())throw Error('situation');
  const label=o.situation.normalize('NFC').trim();
  if(!aliases.has(label))aliases.set(label,{label,verified:[],unverified:[]});
  aliases.get(label)[rows.has(o.id)?'verified':'unverified'].push(o.id);
 }
 const inputDiagnostics=diagnostics(analyze(input));
 for(const label of [...aliases.keys()].sort()){
  const item=aliases.get(label);
  const addresses=item.verified.sort().map(id=>({...rows.get(id)}));
  if(new Set(addresses.map(address)).size>1)keySplits.push({label,addresses});
  if(item.verified.length&&item.unverified.length){
   item.verified.sort();item.unverified.sort();unresolved.push(item);
  }
 }
 const unverified=data.observations.filter(o=>!rows.has(o.id)).map(o=>o.id).sort();
 // An unidentified seen example might be the same point as a fresh one.
 if(unverified.length)for(const g of groups.values())if(g.seen===false)delete g.seen;
 const repeats=new Map(),positions=new Map();
 for(const o of data.observations){
  if(!groups.has(o.group))throw Error('observation group');
  const proof=rows.get(o.id);
  if(proof){
   const pos=proof.origin+':'+proof.offset;
   o.situation=address(proof);
   if(!positions.has(pos))positions.set(pos,[]);
   positions.get(pos).push(o);
  }
  if(o.situation!==undefined){
   const key=proof?o.situation:("label:"+o.situation.normalize('NFC').trim());
   o.situation=key;
   if(!repeats.has(key))repeats.set(key,[]);
   repeats.get(key).push(o);
  }
 }
 for(const [map,reason] of [[repeats,'same-situation'],[positions,'same-point']]){
  for(const k of [...map.keys()].sort())connect(map.get(k),reason);
 }
 if(windows!==undefined){
  const sets=families(windows);
  if(windows.length!==groups.size||windows.some(w=>!groups.has(w.id)))throw Error('window coverage');
  for(const {ids} of sets)for(const id of ids.slice(1))join(ids[0],id,'overlap');
 }
 // Separate physical dependence from agreement of the disclosed target.
 // Validate the whole table even on hold. Never publish support from a disputed table.
 const conflicts=[];
 for(const [situation,rows] of repeats){
  const ordinary=rows.filter(o=>o.control!==true);
  const tagged=ordinary.filter(o=>o.value!==undefined);
  const disagree=new Set(tagged.map(o=>o.value)).size>1;
  const leakage=new Set(rows.map(o=>o.control===true)).size>1;
  const divergent=[];
  if(ordinary.length>1)for(const {id} of data.variants){
   const row=data.answers?.[id],defined=ordinary.filter(o=>row&&Object.hasOwn(row,o.id)).map(o=>row[o.id]);
   if(new Set(defined).size>1)divergent.push(id);
  }
  if(disagree||leakage||divergent.length)conflicts.push({situation,ids:rows.map(o=>o.id).sort(),disagree,leakage,divergent:divergent.sort()});
 }
 conflicts.sort((a,b)=>a.situation<b.situation?-1:a.situation>b.situation?1:0);
 // A control may have a different name from its physical counterpart. In a
 // split, neither the input names nor the provisional grouping can recover
 // this evidence after targets are withheld. Keep it before either change.
 const repeatedAddress=[...repeats].some(([key,list])=>key.startsWith('point:')&&list.length>1);
 const originalPoints=keySplits.length&&repeatedAddress?physicalEvidence(analyze(data)):null;
 const withheldTargets=quarantine(keySplits,groups,data.observations,connect);
 // A declared dependency, an ordinary match or an overlapping window has
 // priority over a parallel link used only to prevent independent credit.
 const guarded=[...protection.values()].filter(({a,b})=>
  !groups.get(a).dependsOn.includes(b)&&!groups.get(b).dependsOn.includes(a));
 const controlContacts=markContacts(groups,data.observations,guarded);
 for(const edge of guarded)links.push(edge);
 const report=analyze(data),blocked=conflicts.length>0||unresolved.length>0;
 const physicalDiagnostics=originalPoints??(keySplits.length?
  {control:[],copies:[],list:[],gaps:[]}:physicalEvidence(report));
 return {links,unverified,claimedFreshGroups,controlContacts,unresolved,keySplits,withheldTargets,
  inputDiagnostics,physicalDiagnostics,blockedDiagnostics:blocked?diagnostics(report):null,
  report:blocked?null:report,conflicts,execution:false,accepted:false};
}
module.exports={inspect};
