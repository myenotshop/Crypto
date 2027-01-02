'use strict';
const fs=require('node:fs'),{join}=require('node:path'),a=require('node:assert/strict');
const {tmpdir}=require('node:os'),{spawnSync}=require('node:child_process');
const {load,create,link}=require('./receipt.cjs');
const {sample}=require('./prefix-check.cjs'),lib=load(process.argv[2]);
const field=(value,available)=>({kind:'measure',id:'once',family:'once',field:'size',source:'teacher',value,available});
if(process.argv[3]){
 const s=JSON.parse(fs.readFileSync(0,'utf8')),h=link(lib,s,()=>14);
 h.complete(field(12,14),()=>process.exit(86));
 process.exit(1);
}
for(const policy of ['watch4','drain'])for(const example of ['rollback','late','refused','deadline','unknown']){
 const dir=fs.mkdtempSync(join(tmpdir(),'enot-cut-'));
 try{
  const {ask,fb,cfg}=sample({old:'none',drain:policy==='drain'});
  const s={server:join(dir,'a'),client:join(dir,'b'),config:cfg,run:'run',destination:'local',
   timing:{policy,budget:3,source:'teacher'}};
  create(lib,s);
  let now=9;
  const reconnect=()=>link(lib,s,()=>now);
  const h=reconnect();
  for(const e of [ask('first',15),fb('first',0),ask('second',41),fb('second',1)]){
   now=e.at;h.post(e);
  }
  const before=h.summary();
  now=13;h.reserve(ask('once',null));
  now=14;a.throws(()=>h.post(ask('another',12)),/reserved/);
  if(example==='rollback'){
   const r=spawnSync(process.execPath,[__filename,process.argv[2],'cut'],{input:JSON.stringify(s)});
   a.equal(r.status,86,r.stderr.toString());a.deepEqual(reconnect().summary(),before);
   now=16;a.equal(reconnect().complete(field(12,14)).queued,true);
   const ack=h.deliver('once',now);now=19;
   a.equal(reconnect().confirm(ack,now),'confirmed');a.equal(h.summary().confirmed,1);
  }else if(example==='late'){
   now=17;a.equal(h.complete(field(12,14)).stage,'expired');
   a.deepEqual(h.summary(),before);a.throws(()=>reconnect().complete(field(12,14)));
  }else if(example==='refused'){
   a.equal(h.complete(field(15,14)).stage,'rejected');a.deepEqual(h.summary(),before);
   now=15;a.throws(()=>reconnect().complete(field(12,15)));a.throws(()=>reconnect().reserve({...ask('once',null),at:15,available:15}));
  }else if(example==='deadline'){
   a.equal(h.complete(field(12,14)).queued,true);
   now=17;a.throws(()=>reconnect().deliver('once',16),/dispatch clock/);
   a.throws(()=>reconnect().deliver('once',17),/dispatch deadline/);
   a.throws(()=>h.recover('once',17),/receiver evidence/);
   a.equal(h.summary().unknown,1);a.equal(h.summary().confirmed,0);
  }else{
   a.equal(h.complete(field(25,14)).queued,false);
   a.notEqual(h.summary().head,before.head);a.equal(h.summary().recorded,0);
   a.throws(()=>h.deliver('once',14));
  }
  console.log(policy,example,'ok');
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
}
