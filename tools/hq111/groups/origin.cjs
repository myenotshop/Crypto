'use strict';
// Experimental diagnostic only. Never return either report, grades or support.
// The comparator removes control observations (not groups, links or windows).
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function partition(report,observations){
 const byGroup=new Map(),byId=new Map(),components=[];
 const warnings=new Set(report.gaps.filter(g=>g.kind==='no-rule-cluster').map(g=>g.address.cluster));
 for(const {id,groups} of report.clusters){
  const part={ids:[],warning:warnings.has(id)};
  for(const group of groups)byGroup.set(group,part);
  components.push(part);
 }
 for(const o of observations)if(o.control!==true){
  const part=byGroup.get(o.group);part.ids.push(o.id);byId.set(o.id,part);
 }
 for(const part of components)part.ids.sort();
 return {byId,components:components.filter(p=>p.ids.length)};
}
function trace(inspect,input,windows,inventory){
 const stop=status=>({status,findings:[],accepted:false,execution:false});
 const first=inspect(input,windows,inventory);
 if(!first.report)return stop('blocked');
 if(first.unverified.length)return stop('incomplete');
 const ordinary=structuredClone(input);
 const controls=new Set(ordinary.observations.filter(o=>o.control===true).map(o=>o.id));
 ordinary.observations=ordinary.observations.filter(o=>!controls.has(o.id));
 if(!ordinary.observations.length)return stop('empty');
 for(const row of Object.values(ordinary.answers??{}))for(const id of controls)delete row[id];
 const base=controls.size?inspect(ordinary,windows,inventory.filter(r=>!controls.has(r.id))):first;
 if(!base.report||base.unverified.length||!same(first.withheldTargets,base.withheldTargets)||
    !same(first.report.unexplained.variants,base.report.unexplained.variants))return stop('incomparable');
 const all=partition(first.report,input.observations),before=partition(base.report,ordinary.observations);
 const findings=[];
 for(const part of all.components){
  const previous=[...new Set(part.ids.map(id=>before.byId.get(id)))];
  if(previous.some(c=>!c)||!same(previous.flatMap(c=>c.ids).sort(),part.ids))return stop('incomparable');
  const retained=previous.filter(c=>c.warning).map(c=>c.ids);
  if(!part.warning){
   if(retained.length)return stop('incomparable');
   continue;
  }
  const reason=previous.length===1?'unchanged':retained.length?'expanded':'contact-only';
  if(reason==='unchanged'&&!retained.length)return stop('incomparable');
  findings.push({reason,members:part.ids,retained,other:previous.filter(c=>!c.warning).map(c=>c.ids)});
 }
 findings.sort((x,y)=>x.members[0]<y.members[0]?-1:1);
 return {...stop('compared'),findings};
}
module.exports={trace};
