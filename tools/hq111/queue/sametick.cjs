'use strict';
const fs=require('node:fs'),a=require('node:assert/strict'),{tmpdir}=require('node:os'),{join}=require('node:path');
const {load,create,link}=require('./receipt.cjs'),{sample}=require('./prefix-check.cjs');
const lib=load(process.argv[2]),{receiveCycle}=require('./receive-cycle.cjs');
for(const grouped of [false,true])for(const policy of ['watch4','drain'])for(const y of [0,1])for(const first of ['feedback','measure']){
 const dir=fs.mkdtempSync(join(tmpdir(),'enot-cycle-'));
 try{
  const {ask,fb,cfg}=sample({old:'none',drain:policy==='drain'});
  const s={server:join(dir,'a'),client:join(dir,'b'),config:cfg,run:'test',destination:'local',timing:{policy,budget:3,source:'teacher'}};
  create(lib,s);let t=9;
  const h=link(lib,s,()=>t);
  for(const e of [ask('left',15),fb('left',0),ask('right',41),fb('right',1),ask('prior',12)]){t=e.at;h.post(e)}
  t=14;h.reserve(ask('next',null));t=15;
  const v=fb('prior',y),m={kind:'measure',id:'next',family:'next',field:'size',source:'teacher',available:t,value:35};
  if(grouped){
   const before=h.summary();
   for(const invalid of [[],[m,m],[v,v],[m,{...v,source:'bad'}],[{...v,id:'missing'},m],[{},m],[v,m,m]]){
    a.throws(()=>receiveCycle(h,invalid));a.deepEqual(h.summary(),before);
   }
   const r=receiveCycle(h,first==='measure'?[m,v]:[v,m]);
   a.deepEqual(r,{handled:'feedback',discarded:1,state:y?'quarantine':'observing',execution:false});
   const reloaded=link(lib,s,()=>t);
   a.throws(()=>reloaded.complete(m),/no open/);
   a.throws(()=>reloaded.deliver('prior',15),/not dispatchable/);
   a.equal(reloaded.summary().state,r.state);a.equal(reloaded.summary().confirmed,0);
   a.equal(reloaded.summary().recorded,1);
  }else{
   // Negative control. Two separate writes can reject a valid simultaneous objection.
   const f=()=>h.post(v),q=()=>h.complete(m);
   if(first==='feedback'){f();a.throws(q,/no open/)}else{q();a.throws(f,/order/)}
   if(first==='measure')a.equal(h.deliver('prior',15).received,15);
   else a.throws(()=>h.deliver('prior',15),/not dispatchable/);
   a.equal(h.summary().state,first==='feedback'&&y?'quarantine':'observing');
  }
  console.log(grouped?'batch':'separate',policy,y,first,h.summary().state);
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
}
