'use strict';
const {restore}=require('./learner.cjs');
// Run inside the custodian. Only the open measurement addresses leave this function.
// No labels, proposed classes, probe IDs or internal model votes leave with them.
function requests(text,receipt){
 restore(text,receipt);
 const {ledger,schema}=JSON.parse(text);
 if(!schema.policy)throw Error('measurement policy required');
 const pending=new Map();
 for(const {e} of ledger){
  if(e.kind==='observe'&&e.split==='learn'){
   pending.set(e.id,new Set(schema.names.filter(n=>e.x[n]===null)));
  }else if(e.kind==='feedback')pending.delete(e.id);
  else if(e.kind==='measure')pending.get(e.id)?.delete(e.field);
 }
 return [...pending].flatMap(([id,fields])=>[...fields].map(field=>({id,field})));
}
module.exports={requests};
