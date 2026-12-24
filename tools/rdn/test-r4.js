'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {DatabaseSync}=require('node:sqlite');
const {open}=require('./auto-a'),{setup,request,complete}=require('./retry-case');
const connect=(file=':memory:')=>open(file,{simulatedRetry:'A1'});
const hold=b=>assert.deepEqual([b.decision,b.blockNew,b.alert],['hold',true,true]);
function withDb(t,side=1){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'r4-')),file=path.join(dir,'data');
  const g={db:connect(file),file,restart(){g.db.close();g.db=connect(file);return g.db;}};
  g.z=setup(g.db,{side,late:0});
  t.after(()=>{g.db.close();fs.rmSync(dir,{recursive:true,force:true});});
  return g;
}
const current=r=>({...structuredClone(r.secondCut),asOf:r.now+1,received:r.now+2});
const check=(db,r)=>db.preflight(r.permit,current(r),r.now+3,r.log);
const missing=z=>request(z,{n:40,cause:null});
for(const side of [1,-1]){
  test('R4 interruption before delivery, after receipt and after manual takeover '+side,t=>{
    const g=withDb(t,side),r=missing(g.z);
    hold(g.db.retry(r,'A1'));
    let db=g.restart();
    const [a]=db.pendingAlerts();
    assert.equal(a.reason,'cause_missing');assert.equal(a.remaining,null);
    assert.equal(db.alertReceipt(a,'owner'),false);
    assert.ok(db.alertReceipt(a,'channel'));
    db=g.restart();
    assert.ok(db.pendingAlerts()[0].delivered);
    assert.ok(db.alertReceipt(a,'owner'));
    assert.equal(db.alertReceipt(a,'owner'),false);
    db=g.restart();
    hold(db.retry(r,'A1'));hold(check(db,r));
    assert.equal(db.pendingAlerts().length,0);
    assert.ok(db.alertStatus(r.permit).blockNew);
    hold(db.pauseRetry(r.permit));db=g.restart();
    const [v]=db.pendingAlerts();
    assert.equal(v.reason,'review_required');assert.equal(v.revision,a.revision+1);
    assert.equal(db.alertReceipt(a,'channel'),false);
    hold(db.retry(request(g.z,{n:40,delay:500}),'A1'));
    assert.equal(db.pendingAlerts().length,1);
  });
  test('R4 delayed cause, two fresh polls and final dispatch survive interruption '+side,t=>{
    const g=withDb(t,side),r=missing(g.z);
    hold(g.db.retry(r,'A1'));
    const t1=request(g.z,{n:40,delay:2000});
    assert.equal(g.restart().retry(t1,'A1').qty,20);
    const sent=check(g.restart(),t1);
    assert.equal(sent.decision,'simulate_dispatch');
    const db=g.restart();hold(check(db,t1));hold(db.retry(t1,'A1'));
    const f=complete(g.z.x,t1,sent,1234000);
    assert.equal(db.settleRetry(r.permit,f.events,f.snapshot,f.now).status,'flat');
    const [a]=g.restart().pendingAlerts();
    assert.equal(a.reason,'flat_confirmed');assert.equal(a.remaining,0);assert.equal(a.blockNew,true);
  });
  for(const [n,status] of [[0,'rejected'],[0,'canceled'],[40,'canceled']]){
    test('R4 no direct receipt without dispatch '+[side,n,status],t=>{
      const g=withDb(t,side),r=request(g.z,{n,status,cause:'technical'});
      const b=g.db.retry(r,'A1');assert.equal(b.qty,60-n);
      const f=complete(g.z.x,r,b,1000000);
      const db=g.restart();
      const c=db.settleRetry(r.permit,f.events,f.snapshot,f.now);
      assert.equal(c.reason,'missing_preflight');assert.equal(c.remaining,null);
      hold(db.retry(r,'A1'));
    });
  }
}
test('R4 latest conflicting position invalidates earlier matching cut',t=>{
  const g=withDb(t),r=request(g.z,{n:40});
  assert.equal(g.db.retry(r,'A1').qty,20);
  const x=structuredClone(r);x.now++;x.secondCut.position=0;
  hold(g.db.retry(x,'A1'));hold(check(g.restart(),r));
});
test('R4 silence and two empty price bars do not settle or authorize a retry',t=>{
  const g=withDb(t),r=missing(g.z);hold(g.db.retry(r,'A1'));
  for(const i of [1,2]){
    const db=g.restart();
    hold(db.retry({...r,now:r.now+i*300000,firstCut:null,secondCut:null},'A1'));
    hold(check(db,r));assert.equal(db.pendingAlerts().length,1);
    assert.equal(db.alertStatus(r.permit).remaining,null);
  }
});
test('R4 outbox transaction failure cannot leave a reservation without alert',t=>{
  const g=withDb(t),r=request(g.z,{n:40});
  const fault=new DatabaseSync(g.file);
  fault.exec("CREATE TRIGGER fail BEFORE INSERT ON r4_outbox BEGIN SELECT RAISE(ABORT,'test failure'); END");
  hold(g.db.retry(r,'A1'));assert.equal(g.db.pendingAlerts().length,0);
  assert.equal(fault.prepare('SELECT count(*) AS n FROM retry_a1').get().n,0);
  fault.exec('DROP TRIGGER fail');fault.close();
  assert.equal(g.restart().retry(r,'A1').qty,20);
  assert.equal(g.db.pendingAlerts().length,1);
});
test('R4 two readers cannot acknowledge a different revision or a different permit',t=>{
  const g=withDb(t),r=missing(g.z);hold(g.db.retry(r,'A1'));
  const other=connect(g.file);
  try{
    const [x]=other.pendingAlerts();
    assert.equal(other.alertReceipt({...x,permit:'unknown'},'channel'),false);
    assert.ok(g.db.alertReceipt(x,'channel'));assert.equal(other.alertReceipt(x,'channel'),false);
    assert.ok(other.alertReceipt(x,'owner'));assert.equal(g.db.alertReceipt(x,'owner'),false);
    hold(other.pauseRetry(r.permit));assert.equal(g.db.alertReceipt(x,'owner'),false);
    assert.equal(g.db.pendingAlerts().length,1);
  }finally{other.close();}
});
test('R4 account stop persists across restart, acknowledgment, new symbol and mode change',t=>{
  const g=withDb(t),r=missing(g.z);hold(g.db.retry(r,'A1'));
  const [a]=g.db.pendingAlerts();
  assert.ok(g.db.alertReceipt(a,'channel')&&g.db.alertReceipt(a,'owner'));
  const other=open(g.file);
  try{
    const {sample}=require('./auto-case');
    for(const symbol of ['TEST','BTCUSDT']){
      const x=sample({symbol,permit:'second'});
      assert.throws(()=>other.enroll(x.binding,x.plan),/entry_blocked/);
    }
    const y=sample({account:'another',permit:'separate'});
    other.enroll(y.binding,y.plan);
  }finally{other.close();}
});
test('R4 latest journal must be supplied even if all remote fields match',t=>{
  const g=withDb(t),r=request(g.z,{n:40});assert.equal(g.db.retry(r,'A1').qty,20);
  hold(g.db.preflight(r.permit,current(r),r.now+3));
  hold(check(g.restart(),r));
});
test('R4 pause before the first claim is persistent and does not acknowledge an unknown permit',t=>{
  const g=withDb(t);
  const x=require('./auto-case').sample({permit:'pending',account:'separate'});
  g.db.enroll(x.binding,x.plan);g.db.observe(x.plan.permit,0,x.log,x.scope,x.packets);
  assert.equal(g.db.pauseRetry('pending ').pauseSaved,false);
  assert.equal(g.db.pauseRetry('pending').pauseSaved,true);
  hold(g.restart().claim(x.request));
  assert.equal(g.db.alertStatus('pending').reason,'review_required');
});
