'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {mkdtempSync,rmSync}=require('node:fs'),{tmpdir}=require('node:os'),{join}=require('node:path');
const {once}=require('node:events'),{fork}=require('node:child_process');
const L=require('./ledger'),{open,current}=require('./auto-a'),{sample,settlement}=require('./auto-case');
function setup(x,file=':memory:'){
  const db=open(file);
  db.enroll(x.binding,x.plan);
  assert.ok(db.observe(x.plan.permit,0,x.log,x.scope,x.packets));
  return db;
}
function expectHold(x){
  const db=setup(x);
  try{const a=db.claim(x.request);assert.equal(a.decision,'hold');assert.ok(a.alert&&a.blockNew);}
  finally{db.close();}
}
for(const side of [1,-1]){
  test('A/offline only, fixed binding and irreversible local reservation '+side,()=>{
    const x=sample({side}),db=setup(x);
    try{
      assert.throws(()=>db.enroll({...x.binding,instrument:'other'},{...x.plan,instrument:'other'}));
      for(const policy of [null,{...current,simulation:false},{...current,mode:'B'},{...current,maxAge:1e9}])
        assert.equal(db.claim(x.request,policy).decision,'hold');
      for(const key of ['instrument','account','permit','incident','cycle','version','generation','now'])
        assert.equal(db.claim({...x.request,[key]:'other'}).decision,'hold');
      const a=db.claim(x.request);
      assert.deepEqual([a.qty,a.side,a.reduceOnly,a.decision],[50,-side,true,'simulate_once']);
      assert.equal(db.claim(x.request).decision,'hold');
      assert.equal(db.observe(x.plan.permit,1,x.log,x.scope,x.packets),false);
    }finally{db.close();}
  });
  test('wrong scope even with consistent packets, invalid receipts, partial data '+side,()=>{
    for(const change of [
      x=>{for(const o of [x.request,x.scope,...x.packets])o.instrument='other';},
      x=>{for(const o of [x.request,x.scope,...x.packets])o.account='other';},
      x=>x.packets[0].data[3].price++,
      x=>x.packets[1].data[0].instrument='other',
      x=>x.packets[0].data[0].account='other',
      x=>x.packets[2].instrumentWide=false,
      x=>x.packets[2].exclusive=false,
      x=>x.packets[1].foreignActivity=true,
      x=>x.request.recheck[0].version='v1',
      x=>x.request.recheck[1].foreignActivity=true,
      x=>x.request.recheck[2].data=0,
      x=>x.request.recheck=undefined,
      x=>x.packets[0].data[1].kind='exit',
      x=>x.packets[1].data.pop(),
      x=>x.packets[2].data=0,
      x=>x.packets[2].data=side*60,
      x=>x.packets[2].asOf--,
      x=>x.scope.outboundPending=1,
      x=>x.scope.maxAge=1e9,
      x=>x.request.now=60351,
      x=>x.log=x.log.slice(0,-1),
      x=>x.log=sample({side,entry:1000001}).log,
      x=>x.log=sample({side,late:0}).log,
      x=>x.request.generation=0
    ]){const x=sample({side});change(x);expectHold(x);}
    for(const repair of ['silent','accepted','unknown'])expectHold(sample({side,repair}));
    expectHold(sample({side,late:60}));
  });
  test('a newer cut wins, stale generation and rollback cannot re-arm '+side,()=>{
    for(const stale of [false,true]){
      const x=sample({side}),db=setup(x);
      const packets=x.packets.map(p=>({...p,asOf:p.asOf+(stale?0:5),version:'v2'}));
      assert.ok(db.observe(x.plan.permit,1,x.log,x.scope,packets));
      assert.equal(db.claim(x.request).decision,'hold');
      const a=db.claim({...x.request,generation:2,version:'v2',
        recheck:x.request.recheck.map(p=>({...p,asOf:60148,version:'v3'}))});
      assert.equal(a.decision,stale?'hold':'simulate_once');db.close();
    }
  });
  test('failed emergency exit, silent transport and manual mismatch force review '+side,()=>{
    for(const outcome of ['silent','partial','canceled','rejected','full']){
      const x=sample({side}),db=setup(x),a=db.claim(x.request);
      let s=x.state;
      function event(type,data){s=L.step(s,{id:'step'+s.t,t:type==='sent'?a.at:s.t+10,type,...data}).state;}
      event('sent',{command:a.id});
      if(['partial','canceled','full'].includes(outcome))event('fill',{order:a.id,qty:outcome==='full'?50:20,tradeId:'new',price:1000000});
      if(outcome==='canceled')event('order',{order:a.id,status:'canceled',filled:20});
      if(outcome==='rejected')event('order',{order:a.id,status:'rejected'});
      const remote=settlement(x,a,1000000,s.t,'new');
      const check=(r,now=s.t+10)=>db.reconcile(a.permit,L.dump(s),r,now).status;
      assert.equal(check(remote),outcome==='full'?'flat':'review');
      for(const patch of [{position:side},{version:a.version},{account:'other'},{instrument:'other'},
        {finalOrder:null},{fills:remote.fills.slice(1)},{outboundPending:1},{live:['entry']},
        {asOf:s.t-1},{complete:false}])assert.equal(check({...remote,...patch}),'review');
      assert.equal(check(remote,s.t+251),'review');
      assert.equal(check(null),'review');
      assert.equal(db.claim(x.request).decision,'hold');db.close();
    }
  });
}
test('concurrent processes and crash between commit and simulation leave one intent',async t=>{
  const dir=mkdtempSync(join(tmpdir(),'enot-')),file=join(dir,'local.sqlite');
  const workers=[];
  t.after(()=>{for(const w of workers)if(w.exitCode===null)w.kill();rmSync(dir,{recursive:true,force:true});});
  const x=sample();setup(x,file).close();
  const ready=Array.from({length:8},()=>{
    const w=fork(join(__dirname,'claim-child.js'),[file]);workers.push(w);
    return once(w,'message');
  });
  await Promise.all(ready);
  const replies=workers.map(w=>once(w,'message').then(([a])=>a));
  for(const w of workers)w.send(x.request);
  const results=await Promise.all(replies);
  assert.equal(results.filter(r=>r.decision==='simulate_once').length,1);
  assert.equal(results.filter(r=>r.reason==='already_reserved').length,7);
  const restarted=open(file);
  assert.equal(restarted.claim(x.request).reason,'already_reserved');restarted.close();
});
