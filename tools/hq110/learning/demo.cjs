'use strict';
// Invented objects only. Labels are not part of an observation.
const {open,restore}=require('./learner.cjs');
const dimensions=['width','tone'];
const train=[[2,4],[3,9],[7,3],[8,8],[1,8],[9,3]];
const probe=[[1,2],[9,1],[2,7],[8,6],[3,3],[7,5],[5,9],[null,6]];
const oracle=(task,[w,t])=>task==='a'?Number(w>=6):Number(t<6);
const tasks={a:probe,b:[[5,1],[4,2],[8,9],[2,10],[6,5],[1,null]],retained:[[0,7],[11,8],[2,0],[10,1]]};
// The generator knows the hidden value. The observer receives null.
const reveal=(task,[w,t])=>oracle(task,[w??8,t??9]);
function fixedZero(){
 return Object.fromEntries(Object.entries(tasks).map(([key,data])=>{
  const wrong=data.filter(x=>reveal(key==='b'?'b':'a',x)===1).length;
  return [key,{n:data.length,correct:data.length-wrong,wrong,abstain:0}];
 }));
}
function run(mode){
 let lab=open(dimensions),at=0,seq=0;
 const observe=(task,[width,tone],split)=>{
  const id='o'+(++seq);
  const {answer}=lab.append({kind:'observe',id,at:++at,available:at,family:'fam'+seq,skill:task,split,x:{width,tone}});
  return {id,answer};
 };
 function teach(task){
  const pending=train.map(x=>observe(task,x,'learn'));
  if(mode==='none')return;
  for(let i=0;i<train.length;i++){
   const j=mode==='permuted'?[1,2,3,4,5,0][i]:i;
   lab.append({kind:'feedback',at:++at,id:pending[i].id,source:'synthetic',y:oracle(task,train[j])});
  }
  lab=restore(lab.save(),lab.head());
 }
 function evaluate(task,data){
  const frozen=data.map(x=>observe(task,x,'probe'));
  const out={n:data.length,correct:0,wrong:0,abstain:0,reasons:{}};
  for(const [i,{answer,id}] of frozen.entries()){
   const y=reveal(task,data[i]);
   out[answer.value===null?'abstain':answer.value===y?'correct':'wrong']++;
   out.reasons[answer.reason]=(out.reasons[answer.reason]||0)+1;
   lab.append({kind:'feedback',id,at:++at,y,source:'heldout'});
  }
  return out;
 }
 teach('a');const a=evaluate('a',probe);
 teach('b');const b=evaluate('b',tasks.b);
 const retained=evaluate('a',tasks.retained);
 return {mode,a,b,retained,head:lab.head()};
}
if(require.main===module)console.log(JSON.stringify({fixedZero:fixedZero(),runs:['none','permuted','delayed'].map(run)},null,2));
module.exports={run};
