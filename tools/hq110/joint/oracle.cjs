'use strict';
// Independent oracle for small, fully known synthetic matrices. Missing is not an abstention.
// A tiny reference for review only. No scores, ranking, or inference about an instructor.
function oracle({groups,variants,answers,observations}){
 const component=new Map();
 for(const g of groups)component.set(g.id,new Set([g.id]));
 let change=true;
 while(change){
  change=false;
  for(const {id,dependsOn=[]} of groups)for(const to of dependsOn){
   const u=component.get(id),v=component.get(to);
   if(!u||!v)throw Error('unknown group');
   if(u===v)continue;
   const union=new Set([...u,...v]);
   for(const k of union)component.set(k,union);
   change=true;
  }
 }
 const components=[...new Set(component.values())],pairs=[];
 for(const a of variants)for(const b of variants)if(a.id<b.id){
  let hard=0,soft=0,unknown=0,same=0;
  for(const c of components){
   const states=observations.filter(o=>c.has(o.group)).map(o=>{
    const x=answers[a.id]?.[o.id],y=answers[b.id]?.[o.id];
    if(x===undefined||y===undefined)return 'unknown';
    if(x===y)return 'same';
    if(x===null||y===null)return 'soft';
    return 'hard';
   });
   if(!states.length)continue;
   if(states.includes('hard'))hard++;
   else{
    // Independent flags in schema v1. A cluster may contain both, in distinct observations.
    if(states.includes('soft'))soft++;
    if(states.includes('unknown'))unknown++;
    if(states.every(s=>s==='same'))same++;
   }
  }
  pairs.push({left:a.id,right:b.id,hard,soft,unknown,same});
 }
 return {components:components.length,pairs};
}
module.exports={oracle};
