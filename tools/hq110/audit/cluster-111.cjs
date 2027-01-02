'use strict';
// node cluster-111.cjs ROOT. Offline counterfactual on synthetic inputs only.
// Never use the copy with controls removed to grant support, admission or a score.
const a=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
const ids=['u','v','p','q'],totals={};
function observe(mode,x,y,z,target,reverse,controls){
 const keys=['k','m','k','m'],rows=controls?ids:ids.slice(0,2);
 const t={schema:'hq110.residual.input/2',variants:[{id:'zero'},{id:'one'}],
  groups:ids.map(id=>({id,seen:false})),observations:[],answers:{zero:{},one:{}}};
 if(mode==='declared')t.groups[0].dependsOn=['v'];
 if(mode==='declaredViaGroups'){t.groups[0].dependsOn=['p'];t.groups[1].dependsOn=['p']}
 const inventory=[];
 rows.forEach((id,i)=>{
  const value=i===0?x:i===1?y:target;
  const ordinary=i<2;
  t.observations.push({id,group:id,situation:keys[i],control:!ordinary,...(value===undefined?{}:{value})});
  t.answers.zero[id]=0;t.answers.one[id]=1;
  inventory.push({id,origin:(mode==='separate'?'abcd':'abcc')[i].repeat(64),offset:7,
    question:i===3?z:1});
 });
 const windows=mode==='overlap'?ids.map((id,i)=>({id,asset:i<2?'X':id,start:1,end:5})):undefined;
 if(mode==='leak'&&controls)inventory[2].origin=inventory[0].origin;
 if(reverse){t.groups.reverse();t.observations.reverse();inventory.reverse();windows?.reverse()}
 const r=inspect(t,windows,inventory);
 a.equal(r.accepted,false);a.equal(r.execution,false);
 if(mode==='leak'&&controls){
  a.equal(r.report,null);a.ok(r.conflicts.some(c=>c.leakage));
  return {blocked:true};
 }
 a.ok(r.report);
 const verdict=r.report.unexplained.variants;
 const warnings=r.report.gaps.filter(g=>g.kind==='no-rule-cluster').map(g=>g.address.cluster);
 const clusters=r.report.clusters.filter(c=>warnings.includes(c.id)).map(c=>c.groups.filter(id=>['u','v'].includes(id)).sort());
 a.equal(verdict.noRule,x!==y);
 if(controls)a.equal(r.report.repeats.fresh.confirmed,0);
 return {verdict,clusters};
}
for(const mode of ['contact','separate','declared','declaredViaGroups','overlap','leak']){
 const n=totals[mode]={tables:0,baseline:0,withControl:0,added:0,blocked:0};
 for(const x of [0,1])for(const y of [0,1])for(const z of [1,2])for(const target of [0,1,2,undefined]){
  const read=(reverse,controls)=>observe(mode,x,y,z,target,reverse,controls);
  const before=read(false,false),after=read(false,true);n.tables++;
  a.deepEqual(before,read(true,false));a.deepEqual(after,read(true,true));
  if(after.blocked){n.blocked++;continue}
  a.deepEqual(after.verdict,before.verdict);
  if(before.clusters.length)n.baseline++;
  if(after.clusters.length)n.withControl++;
  if(after.clusters.length&&!before.clusters.length)n.added++;
  const together=['declared','declaredViaGroups','overlap'].includes(mode);
  a.deepEqual(before.clusters,together&&x!==y?[['u','v']]:[]);
  a.deepEqual(after.clusters,(together||mode==='contact')&&x!==y?[['u','v']]:[]);
 }
}
console.log(JSON.stringify(totals));
