'use strict';
// All six training objects and both initial probes from demo.cjs. No market data.
// Permute the feedback assignments, NOT the observation order. Retention is a
// separate question in the demo and is not mixed into either initial probe.
const assert=require('node:assert/strict'),path=require('node:path');
const {open,restore}=require(process.argv[2]?path.resolve(process.argv[2]):'./learner.cjs');
const train=[[2,4],[3,9],[7,3],[8,8],[1,8],[9,3]];
const tests={
 a:[[1,2],[9,1],[2,7],[8,6],[3,3],[7,5],[5,9],[null,6]],
 b:[[5,1],[4,2],[8,9],[2,10],[6,5],[1,null]]
};
const label=(skill,[w,t])=>skill==='a'?Number((w??8)>=6):Number((t??9)<6);
function* orders(left){
 if(!left.length){yield [];return}
 for(const i of left)for(const rest of orders(left.filter(j=>j!==i)))yield [i,...rest];
}
function run(order){
 let lab=open(['width','tone']),at=0,seq=0;
 const out={};
 for(const [skill,probe] of Object.entries(tests)){
  function observe([width,tone],split){
   const id='o'+(++seq);
   const {answer}=lab.append({kind:'observe',id,at:++at,available:at,family:'fam'+seq,skill,split,x:{width,tone}});
   return {id,value:answer.value};
  }
  const pending=train.map(x=>observe(x,'learn'));
  const labels=order.map(i=>label(skill,train[i]));
  pending.forEach(({id},i)=>lab.append({kind:'feedback',at:++at,id,source:'synthetic',y:labels[i]}));
  lab=restore(lab.save(),lab.head());
  const frozen=probe.map(x=>observe(x,'probe'));
  const verdicts=frozen.map(({id,value},i)=>{
   const y=label(skill,probe[i]);
   lab.append({kind:'feedback',id,at:++at,y,source:'heldout'});
   return value===null?'-':value===y?'C':'W';
  });
  out[skill]={vector:labels.join(''),verdicts:verdicts.join('')};
 }
 return out;
}
const percent=(n,d)=>d?100*n/d:null;
function summarize(skill,rows,completeOnly){
 const original=train.map(x=>label(skill,x)).join('');
 const changed=rows.filter(r=>r.vector!==original);
 const indices=tests[skill].flatMap((x,i)=>completeOnly&&x.includes(null)?[]:[i]);
 const byVector=new Map(),speakers=new Set();
 let speaking=0,answers=0,wrong=0;
 for(const {vector,verdicts} of rows){
  if(!byVector.has(vector))byVector.set(vector,{n:0,verdicts});
  const bin=byVector.get(vector);
  assert.equal(bin.verdicts,verdicts,'Different decisions for identical feedback');
  bin.n++;
  if(vector===original)continue;
  const issued=indices.map(i=>verdicts[i]).filter(v=>v!=='-');
  if(issued.length){speaking++;speakers.add(vector)}
  answers+=issued.length;
  wrong+=issued.filter(v=>v==='W').length;
 }
 assert.equal(rows.length,720);assert.equal(byVector.size,20);assert.equal(changed.length,684);
 for(const bin of byVector.values())assert.equal(bin.n,36);
 return {original,permutations:rows.length,unchanged:rows.length-changed.length,changed:changed.length,
  distinctVectors:byVector.size,distinctChangedVectors:byVector.size-1,ordersPerVector:36,
  speaking,speakingPercent:percent(speaking,changed.length),distinctSpeakingVectors:speakers.size,
  probesPerOrder:indices.length,answers,wrong,wrongPercent:percent(wrong,answers),
  abstained:changed.length*indices.length-answers,
  speakingVectors:[...speakers].sort().map(vector=>({vector,
   verdicts:indices.map(i=>byVector.get(vector).verdicts[i]).join('')}))};
}
const permutations=[...orders(train.map((_,i)=>i))];
assert.equal(new Set(permutations.map(p=>p.join(''))).size,720);
const results=permutations.map(run);
const report={engine:JSON.parse(open(['width','tone']).save()).schema.format,
 legend:'C=correct, W=wrong, -=abstain. Only changed labels in speaking/answers/wrong.',
 distinctJointVectors:new Set(results.map(({a,b})=>a.vector+'/'+b.vector)).size};
for(const skill of Object.keys(tests)){
 const rows=results.map(r=>r[skill]);
 report[skill]={fullDemo:summarize(skill,rows,false),completeInputsOnly:summarize(skill,rows,true)};
}
console.log(JSON.stringify(report,null,2));
