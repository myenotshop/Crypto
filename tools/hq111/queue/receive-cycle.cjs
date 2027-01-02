'use strict';
// Custodian-only entry for a closed batch from one clock tick. There is no
// inferred order inside the batch. Only one call can modify the monitor.
// The receiver, not this function, must know the batch is complete.
function receiveCycle(h,events){
 if(!Array.isArray(events)||!events.length||events.length>2)throw Error('batch');
 const batch=structuredClone(events);
 const judge=batch.filter(e=>e?.kind==='feedback'),feature=batch.filter(e=>e?.kind==='measure');
 if(judge.length+feature.length!==batch.length||judge.length>1||feature.length>1)throw Error('events');
 if(judge.length){
  // Any accepted review invalidates the receipt reserved by the earlier probe.
  // An invalid review cannot cause an automatic fall-through to a prediction.
  const r=h.post(judge[0]);
  return {handled:'feedback',discarded:feature.length,state:r.state,execution:false};
 }
 const r=h.complete(feature[0]);
 return {handled:'measure',discarded:0,stage:r.stage,execution:false};
}
module.exports={receiveCycle};
