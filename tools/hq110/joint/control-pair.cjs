'use strict';
// node control-pair.cjs ROOT [--baseline]. Two controls in separate groups,
// without window or declared links. No ordinary address is reused by a control.
const a=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2]||'.','tools/hq110/joint/bridge.cjs'));
const result={tables:0,reversed:0,noRuleLost:0,noRuleAdded:0,explainChanged:0,conflictChanged:0,heldChanged:0};
const labels=['k','m','other'],targets=[undefined,0,1,2],baseline=process.argv[3]==='--baseline';
function run(rows){
 const t={schema:'hq110.residual.input/2',observations:[],groups:[],variants:[{id:'a'},{id:'b'}],answers:{a:{},b:{}}},book=[];
 for(const [id,situation,origin,question,value,control=false] of rows){
  t.groups.push({id,seen:false});
  t.observations.push({id,group:id,control,situation,...(value===undefined?{}:{value})});
  book.push({id,origin:origin.repeat(64),question,offset:7});
  t.answers.a[id]=0;t.answers.b[id]=1;
 }
 const r=inspect(t,undefined,book);
 a.ok(r.report);a.equal(r.execution,false);a.equal(r.accepted,false);
 a.deepEqual(r.physicalDiagnostics.copies,[]);
 const {noRule,explainAll}=r.report.unexplained.variants;
 return {noRule,explainAll,conflicts:r.report.repeats.conflicts,
  held:r.withheldTargets.filter(id=>!id.startsWith('c')).join(',')};
}
for(const ordinary of [
 [['u','k','a',1,0],['v','m','b',1,1]],
 [['u','k','a',1,0],['v','k','b',1,1],['w','m','a',1,0]],
 [['u','k','a',1,0],['v','k','b',2,1],['w','m','a',1,0]],
 [['u','k','a',1,0],['v','m','b',2,1]]]){
 const before=run(ordinary);
 for(const x of labels)for(const y of labels)for(const q of [1,2])for(const p of [1,2])
 for(const origin of ['c','d'])for(const f of targets)for(const g of targets){
  const rows=[...ordinary,['c1',x,'c',q,f,true],['c2',y,origin,p,g,true]];
  const after=run(rows);result.tables++;
  a.deepEqual(run(rows.slice().reverse()),after);result.reversed++;
  if(before.noRule&&!after.noRule)result.noRuleLost++;
  if(!before.noRule&&after.noRule)result.noRuleAdded++;
  if(before.explainAll!==after.explainAll)result.explainChanged++;
  if(before.conflicts!==after.conflicts)result.conflictChanged++;
  if(before.held!==after.held)result.heldChanged++;
 }
}
console.log(JSON.stringify(result));a.equal(result.tables,4608);
a.equal(result.reversed,result.tables);
if(!baseline)for(const k of ['noRuleLost','noRuleAdded','explainChanged','conflictChanged','heldChanged'])a.equal(result[k],0,k);
