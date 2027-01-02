'use strict';
const {open}=require('./candidate/learner.cjs');
const {watch,resume}=require('./candidate/sentinel.cjs');
const assert=require('node:assert/strict');
const obs=(at,v,w=v,split='probe')=>({kind:'observe',at,available:at-1,skill:'toy',family:'f'+at,id:'o'+at,x:{v,w},split});
const fb=(at,t,y,source='judge')=>({kind:'feedback',id:'o'+t,at,y,source});
function setup(prefix=false){
 const m=open(['v','w'],{features:['v','w'],sources:['teacher']});
 [0,9,20,30].forEach((u,i)=>{m.append(obs(2*i+1,u,u,'learn'));m.append(fb(2*i+2,2*i+1,+(i>=2),'teacher'));});
 if(prefix)assert.equal(m.append(obs(9,5)).answer.value,0);
 return {skill:'toy',text:m.save(),receipt:m.head(),expires:90,judge:'judge',backlog:'drain'};
}
function warm(g){g.ask(obs(10,4));g.verify(fb(11,10,0));g.ask(obs(12,24));assert.equal(g.verify(fb(13,12,1)),'observing');}
if(require.main===module){
 let c=setup(true),g=watch(c);
 warm(g);
 g=resume(c,g.save(),g.head());
 let earlier;
 try {earlier=g.verify(fb(14,9,1))}catch(e){earlier=e.message}
 console.log('unresolved probe in frozen candidate, not monitor',earlier,g.ask(obs(15,3)));
 c=setup();g=watch(c);
 g.ask(obs(10,4));
 for(const op of ['uncorroborated','quarantine','observing']){
  if(op==='quarantine')g.verify(fb(11,10,1));
  if(op==='observing'){g=watch(c);warm(g);g.ask(obs(14,6))}
  const clone=()=>resume(c,g.save(),g.head());
  console.log(op,'same prior state, outputs from separate restored branches',[[1,1],[21,21],[3,25],[null,null],[40,40]].map(x=>clone().ask(obs(15,...x)).reason));
 }
}
module.exports={obs,fb,setup,warm};
