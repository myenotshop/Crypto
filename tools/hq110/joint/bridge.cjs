'use strict';
const {analyze}=require('../residual/residual.cjs');
const {families}=require('../matching/match.cjs');
// Merge dependencies before evaluating effective support. No value or answer is added.
// Optional windows use a verified asset ID. Unknown identity never certifies fresh support.
function inspect(input,windows){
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
 for(const o of data.observations){
  if(!groups.has(o.group))throw Error('observation group');
  if(o.situation!==undefined){
   if(typeof o.situation!=='string'||!o.situation.trim())throw Error('situation');
   const key=o.situation.normalize('NFC').trim();
   o.situation=key;
   if(situations.has(key))join(situations.get(key),o.group,'same-situation');
   else situations.set(key,o.group);
  }
 }
 if(windows!==undefined){
  const sets=families(windows);
  if(windows.length!==groups.size||windows.some(w=>!groups.has(w.id)))throw Error('window coverage');
  for(const {ids} of sets)for(const id of ids.slice(1))join(ids[0],id,'overlap');
 }
 // Missing evidence cannot be promoted to "fresh" by the bridge.
 const report=analyze(data);
 return {links,report,execution:false,accepted:false};
}
module.exports={inspect};
