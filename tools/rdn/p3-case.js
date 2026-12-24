'use strict';
// Offline fixtures for the strict first-send boundary.
const {sample}=require('./auto-case'),L=require('./ledger');
function registered(db,opts={}){
  const x=sample(opts);
  db.enroll(x.binding,x.plan);
  if(!db.observe(x.plan.permit,0,x.log,x.scope,x.packets))throw Error('observe failed');
  return x;
}
function current(x,a){
  return x.request.recheck.map(p=>({...structuredClone(p),manual:false,cancelRequests:[],conditional:[],
    asOf:a.at+1,received:a.at+2,version:'final-first'}));
}
function send(db,x,a){
  return db.dispatchFirst(x.plan.permit,x.log,current(x,a),a.at+3);
}
function stages(x){
  let s=L.create(x.plan);
  const logs={};
  for(const e of x.state.journal.slice(0,5)){
    s=L.step(s,e).state;
    if([1,3,5].includes(e.t))logs[e.t]=L.dump(s);
  }
  return {entry:logs[1],protect:logs[3],protected:logs[5]};
}
module.exports={registered,current,send,stages};
