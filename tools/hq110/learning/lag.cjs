'use strict';
const {open}=require('./learner.cjs');
const {watch,resume}=require('./sentinel.cjs');
const assert=require('node:assert/strict');
function episode(batch,flip,mislead=false,replay=false){
 let at=0,seq=0;
 const next=(size,split='probe')=>{
  const id='seq'+(++seq);
  return {id,kind:'observe',at:++at,available:at,skill:'one',family:id,split,x:{size}};
 };
 const answer=(q,y,source='critic')=>({kind:'feedback',id:q.id,at:++at,y,source});
 const features=['size'],m=open(features,{features,sources:['teacher']});
 for(const n of [10,20,30,40]){
  const q=next(n,'learn');m.append(q);m.append(answer(q,+(n>25),'teacher'));
 }
 const c={text:m.save(),receipt:m.head(),skill:'one',judge:'critic',expires:1000};
 let g=watch(c);
 for(const n of [11,39]){
  const q=next(n);assert.equal(g.ask(q).value,null);g.verify(answer(q,+(n>25)));
 }
 assert.equal(g.state(),'observing');
 const out={batch,flip,mislead,correct:0,wrong:0,abstain:0,waiting:0};
 let buffer=[];
 for(let i=0;i<16;i++){
  const size=(i%2?31:12)+Math.floor(i/2);
  const q=next(size),r=g.ask(q);
  if(replay)g=resume(c,g.save(),g.head());
  const truth=Number(size>25)^Number(flip);
  out[r.value===null?'abstain':r.value===truth?'correct':'wrong']++;
  if(r.reason==='awaiting_verdict')out.waiting++;
  buffer.push([q,mislead?Number(size>25):truth]);
  if(batch&&buffer.length===batch){
   for(const [pending,y] of buffer)g.verify(answer(pending,y));
   buffer=[];
  }
 }
 assert.equal(out.correct+out.wrong+out.abstain,16);
 return {...out,state:g.state()};
}
function compare(replay=false){
 const output=[];
 for(const [flip,mislead] of [[false,false],[true,false],[true,true]]){
  for(const batch of [1,4,16,0])output.push(episode(batch,flip,mislead,replay));
 }
 return output;
}
module.exports={compare};
if(require.main===module)console.log(JSON.stringify(compare(),null,2));
