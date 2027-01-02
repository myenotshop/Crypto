'use strict';
const path=require('node:path');
const base=path.resolve(process.argv[2]||'.','tools/hq110');
const {inspect}=require(path.join(base,'joint/bridge.cjs'));
const {analyze}=require(path.join(base,'residual/residual.cjs'));
function run(rows){
 const data={schema:'hq110.residual.input/2',variants:[{id:'a'},{id:'b'}],groups:[],observations:[],answers:{a:{},b:{}}},book=[];
 for(const [i,[label,x,q,v,ctrl=false,ansA=0,ansB=1]] of rows.entries()){
  const id='o'+i,group='g'+i;
  data.groups.push({id:group,seen:false,dependsOn:[]});
  data.observations.push({id,group,situation:label,...(v===undefined?{}:{value:v}),...(ctrl?{control:true}:{})});
  data.answers.a[id]=ansA;data.answers.b[id]=ansB;
  book.push({id,origin:x.repeat(64),offset:1,question:q});
 }
 const result=inspect(data,undefined,book);
 function summary(r){return r===null?{blocked:true}:{fresh:r.repeats.fresh.confirmed,byFresh:r.distinguish.pairs.byFresh,noRule:r.unexplained.variants.noRule,explainAll:r.unexplained.variants.explainAll,contradicted:r.unexplained.variants.contradicted,valued:r.counts.valued}}
 return {raw:summary(analyze(data)),strict:summary(result.report),held:result.withheldTargets,contacts:result.controlContacts,links:result.links};
}
// Inputs: [label, source, question, target, control?, answerA?, answerB?].
// Every control has its own source and group. No dependencies or windows.
// The first case measures a possible intentional safety hold separately from verdict changes.
const assert=require('node:assert/strict');
const cases={
 single:[['k','a',1,0,false,0,1]],
 disagreement:[['k','a',1,0,false,1,2],['k','b',1,1,false,1,2]],
 alias:[['k','a',1,0,false,1,2],['k','b',1,1,false,1,2],['m','a',1,0,false,1,2]],
};
const report={};
for(const [name,rows] of Object.entries(cases)){
 const before=run(rows),control=['k','c',2,undefined,true,rows[0][5],rows[0][6]];
 const counts={cases:0,fresh:0,noRule:0,explainAll:0,valued:0,heldOrdinary:0,blocked:0};
 const delta=run([...rows,control]);
 for(const key of ['k','x'])for(const q of [1,2])for(const value of [undefined,0,1])
 for(const reverse of [false,true]){
  const items=[...rows,[key,'c',q,value,...control.slice(4)]];
  if(reverse)items.reverse();
  const after=run(items),ordinaryIds=items.flatMap((r,i)=>r[4]?[]:['o'+i]);
  counts.heldOrdinary+=Number(after.held.some(id=>ordinaryIds.includes(id)));
  assert.deepEqual(after.raw,before.raw);
  if(key==='x')assert.deepEqual(after.strict,before.strict);
  if(key==='k'&&q===1&&name!=='single')assert.deepEqual(after.strict,before.strict);
  assert.deepEqual(after.strict,run([...items].reverse()).strict);
  ++counts.cases;
  for(const k of ['fresh','noRule','explainAll','valued','blocked'])counts[k]+=Number(before.strict[k]!==after.strict[k]);
 }
 report[name]={before:before.strict,after:delta.strict,withheld:delta.held,counts};
}
console.log(JSON.stringify(report,null,2));

// Usage: node control.cjs ROOT [--baseline]. The latter checks the c31e0fd2 reproduction.
const baseline=process.argv[3]==='--baseline';
for(const [name,r] of Object.entries(report)){
 const alias=baseline&&name==='alias',held=baseline&&name!=='single';
 assert.equal(r.counts.blocked,0);
 assert.equal(r.counts.noRule,alias?6:0);
 assert.equal(r.counts.explainAll,alias?6:0);
 assert.equal(r.counts.heldOrdinary,held?6:0);
 assert.equal(r.counts.valued,held?6:0);
}
