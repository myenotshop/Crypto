'use strict';
const path=require('node:path'),a=require('node:assert/strict');
const {readPrior}=require('./prior.cjs');
const root=process.argv[2],{open}=require(path.resolve(root,'tools/hq110/learning/learner.cjs'));
let total=0;
for(const when of ['before','between','beforeFeedback','after'])for(const same of [true,false])
 for(const changeY of [false,true])for(const reverse of [false,true]){
  let at=0;
  const m=open(['size'],{features:['size'],sources:['teacher']});
  const observe=(id,size,skill='box',split='learn')=>{
   const t=++at;
   return m.append({id,family:id,x:{size},skill,kind:'observe',at:t,available:t,split}).answer.value;
  };
  const check=(id,y,source='teacher')=>m.append({kind:'feedback',id,y:y^Number(reverse),at:++at,source});
  for(const x of [0,20,30,50]){observe('t'+x,x);check('t'+x,Number(x>25))}
  const add=stage=>{
   if(when!==stage)return;
   observe('new',16,same?'box':'other');check('new',0);
  };
  add('before');
  a.equal(observe('p',null,'box','probe'),null);
  add('between');
  const t=++at;
  a.equal(m.append({kind:'measure',id:'p',field:'size',value:14,at:t,available:t,source:'teacher'}).answer.value,Number(reverse));
  add('beforeFeedback');
  check('p',Number(changeY),'prior');
  add('after');
  const before=m.head(),z=readPrior(root,{text:m.save(),receipt:before,skill:'box'});
  const older=same&&['beforeFeedback','after'].includes(when);
  a.deepEqual(z.review,changeY?['p']:[]);
  a.equal(z.hold,changeY);a.equal(z.receipt,before);a.equal(z.comparisons.length,1);
  a.deepEqual(z.comparisons[0].disputedAt,changeY?[t]:[]);
  a.equal(z.comparisons[0].changedSinceLast,older);
  a.equal(z.comparisons[0].result,!changeY?'matched':older?'historical':'conflict');
  total++;
 }
console.log(total,'ordered histories');
// A third observation must never hide that the first assessment predated learning.
let updates=0;
for(const same of [true,false])for(const inside of [0,1])for(const reverse of [false,true]){
 const names=['size','x1','x2'],m=open(names,{features:names,sources:['teacher']});
 let at=0;
 function observe(id,size,skill='box',split='learn'){
  const t=++at;
  return m.append({id,family:id,kind:'observe',skill,split,available:t,at:t,
    x:{size,x1:split==='learn'?2:null,x2:split==='learn'?3:null}}).answer.value;
 }
 const verify=(id,y,source='teacher')=>m.append({kind:'feedback',id,y:y^Number(reverse),at:++at,source});
 for(const x of [0,20,30,50]){observe('t'+x,x);verify('t'+x,Number(x>25))}
 a.equal(observe('p',12,'box','probe'),Number(reverse));
 observe('extra',18,same?'box':'other');verify('extra',inside);
 for(const [field,value] of [['x1',2],['x2',3]]){
  const t=++at;
  const guess=m.append({id:'p',kind:'measure',at:t,available:t,field,value,source:'teacher'}).answer.value;
  a.equal(guess,same&&inside?null:Number(reverse));
 }
 verify('p',1,'prior');
 const z=readPrior(root,{text:m.save(),receipt:m.head(),skill:'box'}),c=z.comparisons[0];
 a.deepEqual(z.review,['p']);a.equal(c.assessments,3);
 a.deepEqual(c.historicalAt,same?[9]:[]);
 a.deepEqual(c.currentAt,same?(inside?[]:[12,13]):[9,12,13]);
 a.equal(c.changedSinceFirst,same);a.equal(c.changedSinceLast,false);
 a.equal(c.result,same&&inside?'historical':'conflict');updates++;
}
console.log(updates,'mixed revisions');
