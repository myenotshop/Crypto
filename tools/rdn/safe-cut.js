'use strict';
// Offline single-writer experiment. The caller keeps the most recent receipt
// separately. A digest detects accidental corruption, not a malicious writer.
// No exchange I/O, no permission to act. Every answer is scoped to a past cut.
const fs = require('node:fs');
const path = require('node:path');
const {createHash,randomUUID}=require('node:crypto');
const L=require('./ledger');
const {inspectRecovery}=require('./recovery');
const parts=['position','orders','trades'];
const context=['account','symbol','host','trigger','cut'];
const text=x=>typeof x==='string' && x.trim().length>0;
const integer=x=>Number.isSafeInteger(x)&&x>=0;
const digest=data=>createHash('sha256').update(data).digest('hex');
const hold=reason=>({status:'unverified',position:null,protected:0,net:null,
  reason,send:[],query:[...parts]});

function seal(state,epoch) {
  if(!text(epoch))throw Error('missing epoch');
  const log=L.dump(state);
  if(L.dump(L.restore(log,state.plan))!==log) throw Error('noncanonical journal');
  return {log,receipt:{epoch,events:state.journal.length,sha256:digest(epoch+'\n'+log)}};
}
// For the local Linux harness only. Unique, immutable file per committed checkpoint.
// Do not pick the last file by name, and never silently fall back to an older receipt.
function save(dir,state) {
  const epoch=randomUUID();
  const {log,receipt}=seal(state,epoch);
  const file=path.join(dir,epoch+'.jsonl');
  const fd=fs.openSync(file,'wx',0o600);
  try { fs.writeFileSync(fd,log); fs.fsyncSync(fd); } finally {fs.closeSync(fd);}
  const d=fs.openSync(dir,'r');
  try {fs.fsyncSync(d);} finally {fs.closeSync(d);}
  return {file,receipt};
}
function read(file,receipt,plan){
  const log=fs.readFileSync(file,'utf8');
  if(!receipt || !text(receipt.epoch)||path.basename(file)!==receipt.epoch+'.jsonl'||receipt.sha256!==digest(receipt.epoch+'\n'+log))
    throw Error('checkpoint mismatch');
  const state=L.restore(log,plan);
  if(receipt.events!==state.journal.length || L.dump(state)!==log)
    throw Error('journal differs from replay');
  return log;
}
// All times here use the same simulation clock. A shared upstream version is
// mandatory. Equal local request IDs alone cannot make three reads atomic.
function inspectParts(log,plan,scope,packets,now) {
  if(!scope || !integer(scope.start) || !integer(scope.maxAge) || !integer(now) ||
     !context.every(k=>text(scope[k])) || !Array.isArray(packets) || packets.length!==3)
    return hold('incomplete');
  const map=new Map();
  for(const p of packets){
    if(!p || !parts.includes(p.kind) || map.has(p.kind) || p.complete!==true ||
      p.permit!==plan.permit || context.some(k=>scope[k]!==p[k]) ||
      !text(p.version) || !integer(p.asOf) || !integer(p.received) ||
      p.asOf<scope.start || p.received<p.asOf || p.received>now ||
      now-p.asOf>scope.maxAge) return hold('invalid_part');
    map.set(p.kind,p);
  }
  const pos=map.get('position');
  if(packets.some(p=>p.version!==pos.version || p.asOf!==pos.asOf))
    return hold('mixed_versions');
  const snapshot={...scope,complete:true,permit:plan.permit,position:pos.data,
    fills:map.get('trades').data,openOrders:map.get('orders').data};
  const r=inspectRecovery(log,plan,scope,snapshot);
  return {...r,asOf:pos.asOf,age:now-pos.asOf,version:pos.version};
}
function restart(file,receipt,plan,scope,packets,now){
  // from the caller's independent latest-commit store, never from the file
  if(!text(scope?.latestEpoch) || !receipt || receipt.epoch!==scope.latestEpoch)
    return hold('unconfirmed_generation');
  let log;
  try {log=read(file,receipt,plan);} catch {return hold('journal_not_verified');}
  return inspectParts(log,plan,scope,packets,now);
}
module.exports={seal,save,read,inspectParts,restart};
