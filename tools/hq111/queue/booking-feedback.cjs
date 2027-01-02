'use strict';
// A judge can disprove the previous prediction while a new question awaits a measurement.
const fs=require('node:fs'),{join}=require('node:path'),a=require('node:assert/strict');
const {tmpdir}=require('node:os'),{DatabaseSync}=require('node:sqlite');
const {load,create,link}=require('./receipt.cjs'),{sample}=require('./prefix-check.cjs');
const lib=load(process.argv[2]);
for(const policy of ['watch4','drain'])for(const y of [0,1]){
 const dir=fs.mkdtempSync(join(tmpdir(),'enot-prior-'));
 try{
  const {ask,fb,cfg}=sample({old:'none',drain:policy==='drain'});
  const s={server:join(dir,'a'),client:join(dir,'b'),config:cfg,run:'run',destination:'local',
   timing:{policy,budget:3,source:'teacher'}};
  create(lib,s);let now=9;
  const h=link(lib,s,()=>now);
  for(const e of [ask('first',15),fb('first',0),ask('second',41),fb('second',1),ask('prior',12)]){
   now=e.at;h.post(e);
  }
  now=14;h.reserve(ask('next',null));
  const before=h.summary();a.equal(before.recorded,1);a.equal(before.state,'observing');
  now=15;const event=fb('prior',y);
  a.throws(()=>h.post({...event,source:'other'}));
  a.throws(()=>h.post({...event,id:'unknown'}));
  a.deepEqual(before,h.summary());
  a.equal(h.post(event).state,y?'quarantine':'observing');
  const again=link(lib,s,()=>now);
  a.equal(again.summary().state,y?'quarantine':'observing');
  a.throws(()=>again.deliver('prior',now),/not dispatchable/);
  now=16;
  a.throws(()=>again.complete({kind:'measure',id:'next',family:'next',field:'size',source:'teacher',available:16,value:35}),/no open/);
  a.throws(()=>again.reserve(ask('next',null)),/reuse/);
  const db=new DatabaseSync(s.server,{readOnly:true});
  try{
   const row=db.prepare('SELECT * FROM request WHERE id=?').get('next');
   a.equal(row.stage,'interrupted');a.equal(row.finished,15);a.equal(row.result,again.summary().head);
  }finally{db.close()}
  a.equal(again.summary().recorded,1);
  console.log(policy,y,again.summary().state,'prior recorded, pending withdrawn');
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
}
