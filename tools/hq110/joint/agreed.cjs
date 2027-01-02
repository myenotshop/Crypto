'use strict';
// node agreed.cjs ROOT [--baseline]. No control rows, no real data.
// All three rows assert one key. Every disclosed target is the number 0.
// Each address pair is [offset,question] within one source. Four inventories:
// same question, distinct questions, mixed, exact repeat + distinct question.
const a=require('node:assert/strict'),path=require('node:path');
const base=path.resolve(process.argv[2],'tools/hq110');
const {inspect}=require(path.join(base,'joint/bridge.cjs'));
const {analyze}=require(path.join(base,'residual/residual.cjs'));
const ids=['a','b','c'],all=['k','k','k'],choices=[undefined,null,0,1];
const tables=[[[0,1],[1,1],[2,1]],[[0,1],[0,2],[0,3]],[[0,1],[1,1],[2,2]],[[0,1],[0,1],[1,2]]];
const totals={cases:0,blocked:0,reports:0,overAll:0,bothNoRule:0,lostNoRule:0,falseNoRule:0,unassessed:0};
const examples={};
// Independent score. At a repeated point two different defined replies,
// including abstention, invalidate the reply. Missing is never a reply.
function expected(rows,keys,mask){
 const votes=rows.map(row=>ids.map((id,i)=>{
  const given=row.filter((x,j)=>x!==undefined&&keys[i]===keys[j]);
  if(given.some(v=>v!==given[0]))return 'unstable';
  return row[i];
 }));
 const visible=v=>v.filter((_,i)=>mask&(1<<i));
 return {explainAll:votes.filter(v=>visible(v).every(x=>x===0)).length,
  noRule:votes.every(v=>visible(v).includes(1)),divergent:votes.some(v=>v.includes('unstable'))};
}
for(const coords of tables)for(const mask of [1,5,7]){
 const book=ids.map((id,i)=>({id,origin:'a'.repeat(64),offset:coords[i][0],question:coords[i][1]}));
 const keys=coords.map(pair=>pair.join('/'));
 for(let n=0;n<4096;n++){
  const rows=[0,1].map(j=>ids.map((_,i)=>choices[(n>>(2*(i+3*j)))&3]));
  const c={schema:'hq110.residual.input/2',variants:[{id:'v0'},{id:'v1'}],
   groups:ids.map(id=>({id,seen:false})),observations:ids.map((id,i)=>({
    id,group:id,situation:'k',...(mask&(1<<i)?{value:0}:{})})),answers:{}};
  rows.forEach((row,j)=>c.answers['v'+j]=Object.fromEntries(ids.flatMap((id,i)=>row[i]===undefined?[]:[[id,row[i]]])));
  const physical=expected(rows,keys,mask),raw=expected(rows,all,mask);
  const r=inspect(c,undefined,book);
  totals.cases++;
  a.equal(r.accepted,false);a.equal(r.execution,false);
  a.equal(r.report===null,physical.divergent);
  if(!r.report){totals.blocked++;continue}
  totals.reports++;
  for(const [labels,want] of [[all,raw],[keys,physical]]){
   const direct=analyze({...c,observations:c.observations.map((o,i)=>({...o,situation:labels[i]}))}).unexplained.variants;
   a.equal(direct.explainAll,want.explainAll);a.equal(direct.noRule,want.noRule);
  }
  const {explainAll,noRule}=r.report.unexplained.variants;
  if(!r.report.counts.valued)totals.unassessed++;
  if(raw.noRule&&physical.noRule)totals.bothNoRule++;
  function error(kind){
   totals[kind]++;
   examples[kind]??={keys,mask,rows:rows.map(v=>v.map(x=>x===undefined?'missing':x)),raw,physical,explainAll,noRule};
  }
  if(explainAll>Math.max(raw.explainAll,physical.explainAll))error('overAll');
  if(!noRule&&raw.noRule&&physical.noRule)error('lostNoRule');
  if(noRule&&!raw.noRule&&!physical.noRule)error('falseNoRule');
 }
}
console.log(JSON.stringify({totals,examples}));
a.equal(totals.cases,49152);
if(process.argv[3]!=='--baseline'&&(totals.overAll||totals.lostNoRule||totals.falseNoRule))process.exitCode=1;
