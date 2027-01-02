'use strict';
// Local research only. The custodian controls BOTH paths and assigns one route
// per candidate run. No external send, receiver authentication or trading API.
const booking=require('./booking.cjs');
const fs=require('node:fs'), {DatabaseSync}=require('node:sqlite');
const {resolve,join}=require('node:path'), {createHash,randomUUID}=require('node:crypto');
const requireThat=(ok,message)=>{if(!ok)throw Error(message)};
const token=x=>typeof x==='string'&&/^[a-z][a-z_0-9]{0,47}$/.test(x);
const tick=x=>Number.isSafeInteger(x)&&x>=0&&!Object.is(x,-0);
const encode=JSON.stringify;
function load(root){
 const dir=join(resolve(root),'tools/hq110/learning');
 for(const [name,hash] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097',
  custodian:'76874558fded38d5d8e937f44c1d7f7de9dbdf2de2798858c22217843a31b425'
 })){
  const bytes=fs.readFileSync(join(dir,name+'.cjs'));
  requireThat(createHash('sha256').update(bytes).digest('hex')===hash,'unexpected module '+name);
 }
 return {root:resolve(root),open:require(join(dir,'learner.cjs')).open,watch:require(join(dir,'sentinel.cjs')).watch,
         enroll:require(join(dir,'custodian.cjs')).enroll,attach:require(join(dir,'custodian.cjs')).attach};
}
function tx(path,fn){
 const stat=fs.lstatSync(path);
 requireThat(stat.isFile()&&stat.nlink===1,'dedicated file');
 const db=new DatabaseSync(path);
 try{
  db.exec('PRAGMA busy_timeout=4000; PRAGMA synchronous=FULL; PRAGMA trusted_schema=OFF; BEGIN IMMEDIATE');
  const result=fn(db);
  db.exec('COMMIT');
  return result;
 }finally{db.close()}
}
function route(run,destination){
 requireThat(token(run)&&token(destination),'route');
 return encode([run,destination]);
}
function create(lib,{server,client,run,destination,config,timing}){
 const mode=booking.policy(config,timing);
 const identity=route(run,destination),registration=randomUUID();
 lib.enroll(server,config);
 fs.closeSync(fs.openSync(client,'wx',0o600));
 for(const path of [server,client])tx(path,db=>{
  db.exec('CREATE TABLE route (slot INTEGER PRIMARY KEY CHECK(slot=1), address TEXT NOT NULL, registration TEXT NOT NULL) STRICT');
  db.prepare('INSERT INTO route VALUES(1,?,?)').run(identity,registration);
  if(path===server)booking.init(db,mode);
  db.exec(path===server?
   'CREATE TABLE outbox (id TEXT PRIMARY KEY, receipt TEXT NOT NULL UNIQUE, packet TEXT NOT NULL, sent INTEGER, ack INTEGER) STRICT':
   'CREATE TABLE inbox (id TEXT PRIMARY KEY, packet TEXT NOT NULL, received INTEGER NOT NULL) STRICT');
 });
}
function link(lib,settings,clock){
 const {server,client,run,destination,config,timing}=structuredClone(settings);
 const mode=booking.policy(config,timing);
 const identity=route(run,destination);
 const getRegistration=db=>{
  const r=db.prepare('SELECT * FROM route WHERE slot=1').get();
  requireThat(r?.address===identity&&/^[0-9a-f-]{36}$/.test(r.registration),'route mismatch');
  return r.registration;
 };
 const registration=tx(server,db=>{booking.check(db,mode);return getRegistration(db)});
 const checkRoute=db=>requireThat(getRegistration(db)===registration,'registration mismatch');
 tx(client,checkRoute);
 // Replay permits a missing envelope, wrong class, stale address or extra
 // envelope to be detected before processing a retry. No hidden class is sent.
 const packet=(response,at,receipt)=>encode({registration,run,destination,at,receipt,response});
 function locked(operation){
  return tx(server,db=>{
   checkRoute(db);booking.check(db,mode);
   const row=db.prepare('SELECT log,head FROM checkpoint WHERE slot=1').get();
   requireThat(row,'checkpoint');
   const g=lib.watch(config), settled=new Set();
   const out=new Map(db.prepare('SELECT * FROM outbox ORDER BY id').all().map(e=>[e.id,e]));
   let count=0;
   const events=JSON.parse(row.log).events;
   for(const e of events){
    if(e.kind==='feedback'){g.verify(e);settled.add(e.id);continue}
    const response=g.ask(e);
    if(response.value===null)continue;
    const item=out.get(e.id);
    requireThat(item&&item.receipt===g.head()&&item.packet===packet(response,e.at,g.head()),'outbox mismatch');
    requireThat(item.ack===null||(tick(item.ack)&&item.ack>=e.at&&item.ack<config.expires),'ack time');
    if(item.sent!==null||item.ack!==null){
     const stamp=item.sent??item.ack;
     const witness=evidence(item,stamp,false);
     requireThat(witness.received===stamp&&(item.ack===null||item.ack===stamp),'ack mismatch');
    }
    count++;
   }
   requireThat(g.head()===row.head&&g.save()===row.log&&out.size===count,'ledger mismatch');
   return operation({db,g,out,settled,last:events.at(-1)?.at??0});
  });
 }
 // This method has custody of the transaction. A test-only hook may terminate
 // its own child process before COMMIT. No packet leaves this method.
 function write(db,prev,log,receipt,e,response){
   const queued=response!==null&&response.value!==null;
   requireThat(db.prepare('UPDATE checkpoint SET log=?,head=? WHERE slot=1 AND head=?').run(log,receipt,prev).changes===1,'checkpoint write');
   if(queued){
    const body=packet(response,e.at,receipt);
    requireThat(db.prepare('INSERT INTO outbox VALUES(?,?,?,NULL,NULL)').run(e.id,receipt,body).changes===1,'outbox write');
    requireThat(db.prepare('SELECT packet FROM outbox WHERE id=?').get(e.id)?.packet===body,'outbox readback');
   }
   return queued;
 }
 const timingGate=booking.timed({root:lib.root,config,timing,clock,locked,write});
 function post(event,beforeCommit){
  const e=structuredClone(event);
  return locked(({db,g})=>{
   const interrupt=timingGate.direct(db,e);
   const prev=g.head();
   const response=e.kind==='observe'?g.ask(e):(g.verify(e),null);
   const receipt=g.head(),queued=write(db,prev,g.save(),receipt,e,response);
   if(interrupt)interrupt(receipt);
   if(beforeCommit)beforeCommit();
   return {id:e.id,registration,receipt,queued,state:g.state()};
  });
 }
 function evidence(item,now,insert){
  requireThat(item&&tick(now),'address or time');
  const {at}=JSON.parse(item.packet);
  requireThat(now>=at,'too early');
  return tx(client,db=>{
   checkRoute(db);
   let row=db.prepare('SELECT * FROM inbox WHERE id=?').get(item.id);
   const duplicate=!!row;
   if(!row&&insert){
    db.prepare('INSERT INTO inbox VALUES(?,?,?)').run(item.id,item.packet,now);
    row=db.prepare('SELECT * FROM inbox WHERE id=?').get(item.id);
   }
   requireThat(row&&row.packet===item.packet&&tick(row.received)&&at<=row.received&&row.received<=now&&row.received<config.expires,'receiver evidence');
   return {id:item.id,registration,run,destination,receipt:item.receipt,received:row.received,duplicate};
  });
 }
 function deliver(id,now,afterInbox){
  return locked(({db,g,out,settled,last})=>{
   const item=out.get(id);
   requireThat(item&&item.ack===null&&!settled.has(id)&&g.state()==='observing'&&
               tick(now)&&now>=last&&now<config.expires,'not dispatchable');
   timingGate.dispatch(db,id,now);
   const reply=evidence(item,now,item.sent===null);
   if(afterInbox)afterInbox();
   if(item.sent===null)requireThat(db.prepare('UPDATE outbox SET sent=? WHERE id=? AND sent IS NULL').run(reply.received,id).changes===1,'dispatch write');
   return reply;
  });
 }
 // Querying a durable receipt never attempts to send the class again.
 function recover(id,now){
  return locked(({out,last})=>{
   requireThat(tick(now)&&now>=last,'stale cutoff');
   return evidence(out.get(id),now,false);
  });
 }
 function confirm(ack,now){
  const a=structuredClone(ack);
  return locked(({db,out,last})=>{
   requireThat(tick(now)&&now>=last,'stale cutoff');
   requireThat(a&&a.registration===registration&&a.run===run&&a.destination===destination&&token(a.id),'wrong route');
   const item=out.get(a.id);
   requireThat(item&&a.receipt===item.receipt&&tick(a.received)&&tick(now)&&a.received<=now,'wrong receipt');
   const trusted=evidence(item,now,false);
   requireThat(a.received===trusted.received,'wrong arrival time');
   if(item.ack!==null){
    requireThat(item.ack===a.received,'inconsistent ack');
    return 'duplicate';
   }
   requireThat(db.prepare('UPDATE outbox SET ack=? WHERE id=? AND receipt=? AND ack IS NULL').run(a.received,item.id,item.receipt).changes===1,'ack write');
   return 'confirmed';
  });
 }
 function summary(){
  return locked(({g,out})=>{
   const confirmed=[...out.values()].filter(x=>x.ack!==null).length;
   return {recorded:out.size,confirmed,unknown:out.size-confirmed,state:g.state(),head:g.head(),
           humanViewed:null,execution:false,accepted:false};
  });
 }
 return Object.freeze({post,deliver,recover,confirm,summary,...timingGate.methods});
}
module.exports={load,create,link};
