'use strict';
// This test needs no secret examples or saved user data.
const a=require('node:assert/strict'),path=require('node:path');
const root=path.resolve(process.argv[2],'tools/hq110/learning');
const {open}=require(path.join(root,'learner.cjs'));
const {watch,resume}=require(path.join(root,'sentinel.cjs'));
function sample({size=12,old='opposite',other=false,later=false,measure=false,drain=true}={}){
 const m=open(['size'],{features:['size'],sources:['teacher']});
 let at=0;
 function ask(id,size,split='probe',skill='box'){
  const t=++at;
  return {kind:'observe',skill,split,id,family:id,at:t,available:t,x:{size}};
 }
 const fb=(id,y,source='judge')=>({kind:'feedback',id,y,source,at:++at});
 for(const x of [0,20,30,50]){
  const id='t'+x;
  m.append(ask(id,x,'learn'));m.append(fb(id,Number(x>25),'teacher'));
 }
 let initial=null,followUp=null;
 if(old!=='none'){
  const o=ask('p',measure?null:size,'probe',other?'another':'box');
  initial=m.append(o).answer.value;
  if(measure){
   const t=++at;
   followUp=m.append({id:'p',kind:'measure',field:'size',value:size,at:t,available:t,source:'teacher'}).answer.value;
  }
  if(old!=='pending')m.append(fb('p',Number(size>25)^Number(old==='opposite'),'prior'));
 }
 if(later){m.append(ask('later',18,'learn'));m.append(fb('later',0,'teacher'))}
 const cfg={text:m.save(),receipt:m.head(),judge:'judge',skill:'box',expires:100,...(drain?{backlog:'drain'}:{})};
 return {initial,followUp,cfg,ask,fb};
}
function direct(opts){
 const {initial,followUp,cfg,ask,fb}=sample(opts);
 let g=watch(cfg);
 for(const [id,x,y] of [['left',9,0],['right',41,1]]){
  a.equal(g.ask(ask(id,x)).value,null);g.verify(fb(id,y));
 }
 if(opts.old==='none'){
  const v=g.ask(ask('now',opts.size)).value;
  a.equal(v,Number(opts.size>25));
  a.equal(g.verify(fb('now',1-v)),'quarantine');
 }
 g=resume(cfg,g.save(),g.head());
 const out=g.ask(ask('next',11));
 a.equal(out.execution,false);
 return {initial,followUp,state:out.state,value:out.value};
}
if(require.main===module){
 for(const drain of [false,true])for(const old of ['pending','same','opposite','none']){
  const opts={drain,old,size:12};
  if(drain&&old==='pending'){
   a.throws(()=>direct(opts),/pending prefix/);console.log(drain,old,'rejected');continue;
  }
  console.log(drain,old,direct(opts));
 }
}
module.exports={sample,direct};
