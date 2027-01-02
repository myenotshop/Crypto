'use strict';
// This adapter runs inside the receipt custodian's server transaction.
// One unfinished question per run. Trusted local clock and dedicated database.
const {preflight}=require('./preflight.cjs');
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
function policy(cfg,timing){
 if(timing===undefined)return 'off';
 need(timing&&Object.keys(timing).sort().join(',')==='budget,policy,source','timing fields');
 const {policy:mode,budget,source}=timing;
 need((mode==='drain'&&cfg.backlog==='drain')||(mode==='watch4'&&!Object.hasOwn(cfg,'backlog')),'explicit policy');
 need(Number.isSafeInteger(budget)&&budget>0&&source!==cfg.judge&&
      JSON.parse(cfg.text).schema.policy.sources.includes(source),'window settings');
 return JSON.stringify([mode,budget,source]);
}
function init(db,key){
 db.exec("CREATE TABLE timing (slot INTEGER PRIMARY KEY CHECK(slot=1), policy TEXT NOT NULL, last INTEGER NOT NULL) STRICT");
 db.prepare('INSERT INTO timing VALUES (1,?,-1)').run(key);
 if(key!=='off')db.exec(`
  CREATE TABLE request(id TEXT PRIMARY KEY, family TEXT NOT NULL UNIQUE, question TEXT NOT NULL,
   prev TEXT NOT NULL, deadline INTEGER NOT NULL, stage TEXT NOT NULL, finished INTEGER, result TEXT, measurement TEXT) STRICT;
  CREATE UNIQUE INDEX one_pending ON request(stage) WHERE stage='waiting';
 `);
}
function check(db,key){
 const row=db.prepare('SELECT * FROM timing WHERE slot=1').get();
 need(row&&row.policy===key,'timing mismatch');
 return row.last;
}
function timed({root,config,timing,clock,locked,write}){
 const key=policy(config,timing);
 if(key==='off')return {direct:()=>{},dispatch:()=>{},methods:{}};
 need(typeof clock==='function','clock');
 function take(db){
  const before=check(db,key),now=clock();
  need(Number.isSafeInteger(now)&&now>=0&&!Object.is(now,-0)&&now>=before,'clock');
  db.prepare('UPDATE timing SET last=? WHERE slot=1').run(now);
  return now;
 }
 const pending=db=>db.prepare("SELECT * FROM request WHERE stage='waiting'").get();
 const unused=(db,q)=>need(!db.prepare('SELECT 1 FROM request WHERE id=? OR family=?').get(q.id,q.family),'reuse');
 function direct(db,e){
  const waiting=pending(db);
  need(!waiting||e.kind==='feedback','reserved');
  need(take(db)===e.at,'original time');
  if(e.kind==='observe'){
   unused(db,e);
   need(!Object.values(e.x).includes(null),'reserve first');
  }
  if(waiting)return receipt=>{
   // No measurement may be submitted under an out-of-date decision.
   const stmt=db.prepare("UPDATE request SET stage='interrupted',finished=?,result=? WHERE id=? AND stage='waiting'");
   need(stmt.run(e.at,receipt,waiting.id).changes===1,'interruption');
  };
 }
 function open(g,read){
  return preflight(root,{cfg:config,log:g.save(),receipt:g.head(),...timing},read);
 }
 function reserve(input){
  const q=structuredClone(input);
  return locked(({db,g})=>{
   need(!pending(db),'reserved');
   const t=take(db),info=open(g,()=>t).start(q);
   unused(db,q);
   db.prepare("INSERT INTO request VALUES(?,?,?,?,?,'waiting',NULL,NULL,NULL)")
    .run(q.id,q.family,JSON.stringify(q),g.head(),info.deadline);
   return info;
  });
 }
 function finish(kind,input,cut){
  const measurement=structuredClone(input);
  return locked(({db,g})=>{
   const ticket=pending(db);
   need(ticket&&ticket.prev===g.head(),'no open request or stale history');
   const t=take(db),q=JSON.parse(ticket.question);
   let local=q.at;
   const p=open(g,()=>local),info=p.start(q);
   need(info.id===ticket.id&&info.family===ticket.family&&info.deadline===ticket.deadline,'request mismatch');
   local=t;
   let r;
   try{r=kind==='expire'?p.expire():p.complete(measurement)}
   catch(error){
    // A structural input error is retryable. A rejection by the monitor consumes the slot.
    if(p.inspect().audit[0].stage!=='rejected')throw error;
    r={stage:'rejected'};
   }
   const snapshot=p.inspect();
   let queued=false;
   if(r.stage==='submitted'){
    const e=JSON.parse(snapshot.log).events.at(-1);
    need(e.id===q.id&&e.family===q.family&&e.at===t,'observation mismatch');
    queued=write(db,g.head(),snapshot.log,snapshot.receipt,e,r.response);
   }else need(snapshot.receipt===ticket.prev,'unexpected change');
   const update=db.prepare("UPDATE request SET stage=?,finished=?,result=?,measurement=? WHERE id=? AND stage='waiting'");
   const m=snapshot.audit[0].measurement;
   need(update.run(r.stage,t,snapshot.receipt,m?JSON.stringify(m):null,q.id).changes===1,'request write');
   if(cut)cut();
   return {id:q.id,stage:r.stage,opened:q.at,finished:t,deadline:ticket.deadline,queued,execution:false};
  });
 }
 function dispatch(db,id,now){
  need(take(db)===now,'dispatch clock');
  const entry=db.prepare('SELECT stage,deadline FROM request WHERE id=?').get(id);
  if(entry)need(entry.stage==='submitted'&&now<=entry.deadline,'dispatch deadline');
 }
 return {direct,dispatch,methods:{reserve,complete:(m,cut)=>finish('complete',m,cut),expire:()=>finish('expire')}};
}
module.exports={policy,init,check,timed};
