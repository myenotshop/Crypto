'use strict';
// Two separate Node processes with separate connections to the same file.
// Compare stable state AFTER both commands finish. No ordering guarantee for
// commands already dispatched before control intent became observable.
const {open}=require('./auto-a'),{registered}=require('./p3-case');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {fork}=require('node:child_process'),{once}=require('node:events'),assert=require('node:assert/strict');
const connect=(file)=>open(file,{simulatedRetry:'A1',verifyFirst:true});
if(process.send){
  const db=connect(process.argv[2]);
  process.on('message',msg=>{
    if(msg==='stop'){db.close();process.disconnect();return;}
    process.send(db.control(msg.account,msg.mode));
  });
  process.send('ready');
}else (async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'p3-')),file=path.join(dir,'db'),db=connect(file),kids=[];
  const stats={pairs:0,automaticStoreRetries:0,reconfirm:0,blocked:0,wrong:0};
  try{
    for(let i=0;i<2;i++){
      const child=fork(__filename,[file]);kids.push(child);
      assert.equal((await once(child,'message'))[0],'ready');
    }
    for(let i=0;i<64;i++){
      const account='race-'+i;
      const x=registered(db,{account,permit:account});
      const replies=kids.map(k=>once(k,'message'));
      const modes=i%2?['pause','takeover']:['takeover','pause'];
      kids.forEach((k,j)=>k.send({mode:modes[j],account}));
      const result=(await Promise.all(replies)).map(([r])=>r);
      const takeover=result[modes.indexOf('takeover')],s=db.controlState(account);
      assert.ok(s.blockAutomatic&&s.blockNew);
      assert.equal(db.claim(x.request).decision,'hold');
      stats.blocked++;
      if(takeover.retriedControl)stats.automaticStoreRetries++;
      if(!takeover.saved){
        stats.reconfirm++;
        assert.equal(takeover.inhibitRecorded,true);
        assert.equal(s.pending,'takeover');
        assert.equal(db.control(account,'takeover').saved,true);
      }
      assert.equal(db.control(account,'pause').saved,false);
      assert.equal(db.controlState(account).mode,'takeover');
      stats.pairs++;
    }
    console.log(JSON.stringify(stats,null,2));
  }finally{
    db.close();
    await Promise.all(kids.map(c=>{if(c.exitCode!==null)return;const end=once(c,'exit');c.send('stop');return end;}));
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
