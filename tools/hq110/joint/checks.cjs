'use strict';
const {contract}=require('./fixtures.cjs'),{oracle}=require('./oracle.cjs');
const assert=require('node:assert/strict');
function cases(){
 const tests=[];
 const keys=['conf','day','tick'];
 for(let word=0;word<64;word++){
  const c=contract();
  for(let i=0;i<3;i++){
   const key=keys[i],t=(word>>2*i)&3;
   if(t===1)c.answers.v1[key]=c.answers.v0[key]+'d';
   if(t===2)c.answers.v1[key]=null;
   if(t===3)delete c.answers.v1[key];
  }
  tests.push(c);
  const split=structuredClone(c);
  split.groups[1].dependsOn=[];
  tests.push(split);
 }
 return tests;
}
function self(){
 const all=cases(),tally={hard:0,soft:0,unknown:0,same:0};
 for(const [i,input] of all.entries()){
  const row=oracle(input).pairs.find(p=>p.left==='v0'&&p.right==='v1');
  const n=oracle(input).components;
  assert.equal(n,i%2===0?1:2);
  if(i%2===0)for(const key of Object.keys(tally))tally[key]+=row[key];
 }
 assert.deepEqual(tally,{hard:37,soft:19,unknown:19,same:1});
 return tally;
}
module.exports={cases,self};
if(require.main===module)console.log(self());
