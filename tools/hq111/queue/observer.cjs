'use strict';
// Read-only diagnostics on the test custodian's fixed d2e7f215 snapshot.
// These helpers are separate. They never add a request to the monitor.
const fs=require('node:fs'),path=require('node:path'),{DatabaseSync}=require('node:sqlite');
const {createHash}=require('node:crypto');
function need(ok,msg){if(!ok)throw Error(msg)}
function modules(root){
 const dir=path.resolve(root,'tools/hq110/learning');
 for(const [name,sum] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097'
 }))need(createHash('sha256').update(fs.readFileSync(path.join(dir,name+'.cjs'))).digest('hex')===sum,'wrong learner or monitor');
 return {restore:require(path.join(dir,'learner.cjs')).restore,resume:require(path.join(dir,'sentinel.cjs')).resume};
}
function snapshot(root,dbfile,config,policy){
 const c=structuredClone(config),{resume}=modules(root);
 need((policy==='drain'&&c.backlog==='drain')||
  (policy==='watch4'&&!Object.hasOwn(c,'backlog')),'explicit policy required');
 const stat=fs.lstatSync(dbfile);
 need(stat.isFile()&&stat.nlink===1,'dedicated file');
 const db=new DatabaseSync(dbfile,{readOnly:true});
 let row;
 try{
  db.exec('PRAGMA trusted_schema=OFF; PRAGMA query_only=ON;');
  row=db.prepare('SELECT log,head FROM checkpoint WHERE slot=1').get();
 }finally{db.close()}
 need(row,'checkpoint missing');
 const g=resume(c,row.log,row.head);
 const open=new Set();
 for(const e of JSON.parse(g.save()).events){
  if(e.kind==='observe')open.add(e.id);
  else if(e.kind==='feedback')open.delete(e.id);
  else throw Error('unexpected monitor event');
 }
 // A snapshot, never a promise that another request will succeed.
 return {policy,pending:open.size>0,state:g.state(),receipt:row.head,execution:false};
}
function incompleteProbe(root,text,receipt){
 const m=modules(root).restore(text,receipt);
 const {ledger,schema}=JSON.parse(m.save());
 need(schema.policy,'training policy required');
 const last=ledger.at(-1);
 need(last?.e.kind==='observe'&&last.e.split==='probe','expected the original probe before feedback');
 const {answer}=last;
 const required=answer.reason==='missing';
 const blocked=required&&answer.choices.some(item=>item.missing.some(m=>m>0));
 // A new training label could change this conclusion. No conclusion for other cases.
 return {missingProbe:required,probeAloneInsufficient:blocked,execution:false};
}
module.exports={snapshot,incompleteProbe};
