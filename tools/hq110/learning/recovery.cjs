'use strict';
const assert=require('node:assert/strict');
const {open,restore}=require('./learner.cjs'),{setup}=require('./transfer.cjs'),{requests}=require('./request.cjs');
const names=['one','two','three'];
const empty=()=>({correct:0,wrong:0,abstain:0});
function trial(train,ys,probe,mode){
 let m=open(names,{features:names,sources:['sensor','synthetic']}),tick=0;
 const sensor=new Map();
 function observe(v,i,split){
  const id='s'+i,x={};
  for(const [j,n] of names.entries()){
   x[n]=mode!=='full'&&split==='learn'&&i===4*j+3?null:v[j];
   if(x[n]===null)sensor.set(id+':'+n,v[j]);
  }
  return m.append({kind:'observe',id,skill:'first',family:id,x,split,at:++tick,available:tick}).answer.value;
 }
 train.forEach((v,i)=>observe(v,i,'learn'));
 const issues=requests(m.save(),m.head());
 assert.equal(issues.length,mode==='full'?0:3);
 let received=0;
 if(mode==='return')for(const {id,field} of issues){
  const value=sensor.get(id+':'+field);
  assert.ok(Number.isFinite(value));
  m.append({kind:'measure',id,field,value,at:++tick,available:tick,source:'sensor'});
  received++;
 }
 assert.equal(requests(m.save(),m.head()).length,issues.length-received);
 ys.forEach((y,i)=>m.append({kind:'feedback',id:'s'+i,y,at:++tick,source:'synthetic'}));
 assert.deepEqual(requests(m.save(),m.head()),[]);
 m=restore(m.save(),m.head());
 return {asked:issues.length,received,answers:probe.map((v,i)=>observe(v,train.length+i,'probe'))};
}
function collect(){
 const results=[];
 for(const start of [65,129]){
  const rows=['threshold','band','reversed'].map(task=>({start,task,full:empty(),absent:empty(),returned:empty(),
   requestedPerArm:0,received:0,compared:0,different:0}));
  for(let seed=start;seed<start+64;seed++){
   const {axis,sign,threshold,train,probe}=setup(seed);
   for(const r of rows){
    const label=v=>r.task==='band'?+(Math.abs(v[axis]-threshold)<=10):Number(v[axis]>=threshold)^sign;
    const ys=train.map(label);
    const full=trial(train,ys,probe,'full'),absent=trial(train,ys,probe,'absent'),returned=trial(train,ys,probe,'return');
    assert.equal(absent.asked,returned.asked);assert.equal(absent.received,0);
    r.requestedPerArm+=returned.asked;r.received+=returned.received;
    probe.forEach((v,i)=>{
     const y=label(v)^Number(r.task==='reversed');
     for(const [k,{answers:a}] of Object.entries({full,absent,returned})){
      r[k][a[i]===null?'abstain':a[i]===y?'correct':'wrong']++;
     }
     r.compared++;r.different+=Number(full.answers[i]!==returned.answers[i]);
    });
   }
  }
  results.push(...rows);
 }
 return results;
}
if(require.main===module)console.log(JSON.stringify(collect(),null,2));
module.exports={collect};
