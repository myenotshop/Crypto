'use strict';
// One local research custodian, one preselected file, one candidate.
// Only the custodian may create it, hold config or submit an adjudication.
// No value is published on failure, including lock failure or interrupted commit.
const fs=require('node:fs');
const {DatabaseSync}=require('node:sqlite');
const {watch,resume}=require('./sentinel.cjs');
function connection(path){
 const stat=fs.lstatSync(path);
 if(!stat.isFile()||stat.nlink!==1)throw Error('dedicated local file required');
 const db=new DatabaseSync(path);
 try{db.exec('PRAGMA busy_timeout=4000; PRAGMA synchronous=FULL; PRAGMA trusted_schema=OFF;');return db}
 catch(error){db.close();throw error}
}
function enroll(path,config){
 const g=watch(config);
 // Never silently replace, recreate or truncate a pre-existing enrollment.
 fs.closeSync(fs.openSync(path,'wx',0o600));
 const db=connection(path);
 try{
  db.exec('BEGIN IMMEDIATE; CREATE TABLE checkpoint (slot INTEGER PRIMARY KEY CHECK(slot=1), log TEXT NOT NULL, head TEXT NOT NULL) STRICT;');
  db.prepare('INSERT INTO checkpoint VALUES (1,?,?)').run(g.save(),g.head());
  db.exec('COMMIT');
 }finally{db.close()}
 return g.head();
}
function attach(path,config){
 const fixed=structuredClone(config);
 function apply(action,event){
  const db=connection(path);
  let result;
  try{
   db.exec('BEGIN IMMEDIATE');
   const row=db.prepare('SELECT log,head FROM checkpoint WHERE slot=1').get();
   if(!row)throw Error('missing checkpoint');
   const g=resume(fixed,row.log,row.head);
   if(action==='status')result={state:g.state(),receipt:g.head()};
   else{
    result=action==='ask'?g.ask(event):g.verify(event);
    const update=db.prepare('UPDATE checkpoint SET log=?,head=? WHERE slot=1 AND head=?').run(g.save(),g.head(),row.head);
    if(update.changes!==1)throw Error('lost checkpoint');
   }
   db.exec('COMMIT');
  }finally{db.close()}
  return result;
 }
 apply('status');
 // Do not send this privileged object to a student. Publish only the ask result.
 return Object.freeze({ask:e=>apply('ask',e),verify:e=>apply('verify',e),status:()=>apply('status')});
}
module.exports={enroll,attach};
