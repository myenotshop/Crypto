'use strict';
// node aliases.cjs ROOT [--baseline]. A and B assert one key but disagree.
// M has a distinct key and A's full address. Never fill its missing reply from A.
const a=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
const ids=['a','b','m'],reply=[undefined,null,0,1];
const totals={tables:0,reversed:0,blocked:0,reports:0,missing:0,abstain:0,lostTarget:0,
 overAll:0,underAll:0,wrongUnknown:0,wrongVerdictCounts:0,expectedNoRule:0,lostNoRule:0,falseNoRule:0};
for(const offset of [1,2])for(let bits=0;bits<4096;bits++){
 const rows=[0,1].map(j=>ids.map((_,i)=>reply[(bits>>(2*(i+3*j)))&3]));
 const c={schema:'hq110.residual.input/2',variants:[{id:'v0'},{id:'v1'}],
  groups:ids.map(id=>({id,seen:false})),observations:ids.map((id,i)=>({
   id,group:id,situation:id==='m'?'m':'k',value:i===1?1:0})),answers:{}};
 rows.forEach((row,j)=>c.answers['v'+j]=Object.fromEntries(ids.flatMap((id,i)=>row[i]===undefined?[]:[[id,row[i]]])));
 const book=ids.map(id=>({id,origin:'a'.repeat(64),offset:id==='b'?offset:1,question:id==='b'?2:1}));
 const reverse=structuredClone(c);
 for(const key of ['observations','groups','variants'])reverse[key].reverse();
 const r=inspect(c,undefined,book),back=inspect(reverse,undefined,book.slice().reverse());
 totals.tables++;totals.reversed++;
 a.deepEqual(back,r);
 a.equal(r.execution,false);a.equal(r.accepted,false);
 // For one physical point missing replies are unknown, explicit abstention
 // is a defined choice. Two different defined replies must freeze the report.
 const divergent=rows.flatMap(([x,,z],j)=>x!==undefined&&z!==undefined&&x!==z?['v'+j]:[]);
 a.equal(r.report===null,divergent.length>0);
 if(divergent.length){
  totals.blocked++;a.equal(r.conflicts.length,1);
  a.deepEqual(r.conflicts[0].ids,['a','m']);a.deepEqual(r.conflicts[0].divergent,divergent);
  continue;
 }
 totals.reports++;a.deepEqual(r.conflicts,[]);
 const {counts,unexplained,repeats,clusters}=r.report;
 a.equal(repeats.fresh.confirmed,0);a.ok(clusters.every(g=>!g.fresh));
 a.equal(counts.missingAnswers,rows.flat().filter(v=>v===undefined).length);
 const m=rows.map(row=>row[2]),tally=v=>m.filter(y=>y===v).length;
 const correct=tally(0),bad=tally(1),unknown=tally(undefined),pass=tally(null);
 if(unknown)totals.missing++;if(pass)totals.abstain++;
 if(r.withheldTargets.join()!=='a,b'||counts.valued!==1||
  unexplained.byGroup.find(g=>g.group==='m').valued!==1)totals.lostTarget++;
 const v=unexplained.variants;
 if(v.explainAll>correct)totals.overAll++;
 if(v.explainAll<correct)totals.underAll++;
 if(v.unknown!==unknown)totals.wrongUnknown++;
 if(v.contradicted!==bad||v.neverContradicted!==pass+correct)totals.wrongVerdictCounts++;
 if(bad===2)totals.expectedNoRule++;
 if(!v.noRule&&bad===2)totals.lostNoRule++;
 if(v.noRule&&bad!==2)totals.falseNoRule++;
}
console.log(JSON.stringify(totals));
a.equal(totals.tables,8192);a.equal(totals.reports,3200);a.equal(totals.expectedNoRule,128);
if(process.argv[3]!=='--baseline')for(const k of ['lostTarget','overAll','underAll','wrongUnknown',
 'wrongVerdictCounts','lostNoRule','falseNoRule'])a.equal(totals[k],0,k);
