'use strict';
// Protocol f51b2efd. External argument: the original learner.cjs from fb136983.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto');
const {setup}=require('./transfer.cjs');
const load=(file,digest)=>{
 const abspath=path.resolve(file);
 assert.equal(crypto.createHash('sha256').update(fs.readFileSync(abspath)).digest('hex'),digest);
 return require(abspath).open;
};
const baseline=load(process.argv[2],'59d9a7e522a7240d07d6c5cdb2d53ec4a06ea6ec4888025de487d952fb98e92a');
const current=load(require.resolve('./learner.cjs'),'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d');
const names=['one','two','three'];
const versions={v3:()=>baseline(names),v4:()=>current(names),restricted:()=>current(names,{features:names,sources:['synthetic']})};
const result=[];
function predict(m,train,ys,probe,drop){
 let time=0;
 function see(v,i,split){
  const id='s'+i;
  const x=Object.fromEntries(names.map((n,j)=>[n,split==='learn'&&drop&&i===4*j+3?null:v[j]]));
  return m.append({id,kind:'observe',family:id,split,x,skill:'first',at:++time,available:time}).answer.value;
 }
 train.forEach((v,i)=>see(v,i,'learn'));
 ys.forEach((y,i)=>m.append({kind:'feedback',id:'s'+i,source:'synthetic',at:++time,y}));
 return probe.map((v,i)=>see(v,i+train.length,'probe'));
}
for(const task of ['threshold','band','reversed'])for(const drop of [false,true]){
 const counts=Object.fromEntries(Object.keys(versions).map(k=>[k,{correct:0,wrong:0,abstain:0}]));
 const changes={fromV3:[0,0,0,0],fromV4:[0,0,0,0]};
 for(let seed=65;seed<=128;seed++){
  const {axis,sign,threshold,train,probe}=setup(seed);
  const label=v=>task==='band'?+(Math.abs(v[axis]-threshold)<=10):Number(v[axis]>=threshold)^sign;
  const ys=train.map(label);
  const outputs=Object.fromEntries(Object.entries(versions).map(([k,make])=>[k,predict(make(),train,ys,probe,drop)]));
  const reference=probe.map(v=>label(v)^Number(task==='reversed'));
  function diff(dst,a,b,y){
   if(a===b)return;
   if(b===null)dst[a===y?0:1]++;
   else dst[a===null?2:3]++;
  }
  for(const [i,y] of reference.entries()){
   for(const [k,a] of Object.entries(outputs))counts[k][a[i]===null?'abstain':a[i]===y?'correct':'wrong']++;
   diff(changes.fromV3,outputs.v3[i],outputs.v4[i],y);
   diff(changes.fromV4,outputs.v4[i],outputs.restricted[i],y);
  }
 }
 for(const count of Object.values(counts))assert.equal(Object.values(count).reduce((n,x)=>n+x),2048);
 result.push({task,drop,counts,changes});
}
console.log(JSON.stringify({legend:'v3 -> v4 -> restricted. Each transition shows correct to abstain, wrong to abstain, new answer, switched answer.',result},null,2));
