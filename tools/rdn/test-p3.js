'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {open}=require('./auto-a'),{registered,send,current,stages}=require('./p3-case');
const {request,complete}=require('./retry-case'),L=require('./ledger');
const {DatabaseSync}=require('node:sqlite');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const connect=file=>open(file,{simulatedRetry:'A1',verifyFirst:true});
function fixture(t,side=1){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-p3-')),file=path.join(dir,'state');
  const g={db:connect(file),file,restart(){g.db.close();g.db=connect(file);return g.db;}};
  g.x=registered(g.db,{side});
  t.after(()=>{g.db.close();fs.rmSync(dir,{recursive:true,force:true});});
  return g;
}
const acc='sim-1';
const hold=b=>assert.deepEqual([b.decision,b.blockNew,b.alert],['hold',true,true]);
for(const side of [1,-1]){
  test('P3 pause filters queued entry, keeps stop, first exit and retry '+side,t=>{
    const g=fixture(t,side),x=g.x,p=stages(x);
    assert.equal(g.db.pendingFor('one',p.entry).send[0].kind,'entry');
    assert.ok(g.db.control(acc,'pause').saved);
    const db=g.restart();
    assert.equal(db.pendingFor('one',p.entry).send.length,0);
    assert.equal(db.pendingFor('one',p.protect).send[0].kind,'protect');
    assert.equal(db.pendingFor('one',p.protected).send.length,0);
    const a=send(db,x,db.claim(x.request));
    assert.equal(a.decision,'simulate_dispatch');
    hold(send(db,x,a));
    const r=request({x,a},{n:20});
    const b=db.retry(r,'A1');assert.equal(b.qty,30);
    const sent=db.preflight('one',{...r.secondCut,asOf:b.at+1,received:b.at+2},b.at+3,r.log);
    const c=complete(x,r,sent,1000010);
    assert.equal(db.settleRetry('one',c.events,c.snapshot,c.now).status,'flat');
    assert.ok(db.controlState(acc).blockNew);
  });
  test('P3 takeover blocks all unsent commands across symbols, keeps monitoring '+side,t=>{
    const g=fixture(t,side),x=g.x,p=stages(x);
    const y=registered(g.db,{permit:'two',symbol:'ETH',side});
    const other=registered(g.db,{permit:'three',account:'other',side});
    const peer=connect(g.file);
    assert.ok(peer.control(acc,'takeover').saved);peer.close();
    for(const log of Object.values(p))assert.deepEqual(g.db.pendingFor('one',log).send,[]);
    assert.equal(L.report(L.restore(p.protected,x.plan)).protected,100);
    assert.equal(g.db.pendingAlerts().length,2);
    assert.equal(g.db.claim(other.request).decision,'simulate_once');
    hold(g.db.claim(x.request));hold(g.restart().claim(y.request));
    assert.equal(g.db.control(acc,'pause').saved,false);
    assert.equal(g.db.controlState(acc).mode,'takeover');
    assert.throws(()=>registered(g.db,{permit:'other-plan'}),/entry_blocked/);
  });
  test('P3 late manual takeover between first reservation and dispatch '+side,t=>{
    const g=fixture(t,side),x=g.x,b=g.db.claim(x.request);
    g.db.control(acc,'takeover');hold(send(g.restart(),x,b));
    hold(g.db.retry(request({x,a:b}),'A1'));
    assert.equal(g.db.alertStatus('one').reason,'review_required');
  });
  test('P3 strict send cannot be inferred from a receipt or copied reservation '+side,t=>{
    const g=fixture(t,side),x=g.x,a=g.db.claim(x.request);
    hold(g.db.retry(request({x,a}),'A1'));
  });
  test('P3 old account view cannot downgrade takeover '+side,t=>{
    const g=fixture(t,side),peer=connect(g.file);
    try{
      assert.equal(peer.controlState(acc).mode,'active');
      assert.equal(g.db.control(acc,'pause').revision,1);
      assert.equal(peer.control(acc,'takeover').revision,2);
      assert.equal(g.db.control(acc,'pause').mode,'takeover');
      assert.equal(g.db.control(acc,'takeover').revision,2);
      assert.equal(g.db.pendingAlerts().length,1);
      assert.equal(g.db.control(acc,'active').saved,false);
      assert.equal(g.db.control(acc+' ','pause').saved,false);
      assert.equal(g.db.control('typo','takeover').saved,false);
    }finally{peer.close();}
  });
}
test('P3 failed SQLite write inhibits other handles and persists across restart',t=>{
  const g=fixture(t),fault=new DatabaseSync(g.file);
  fault.exec("CREATE TRIGGER fail BEFORE INSERT ON p3_control BEGIN SELECT RAISE(ABORT,'simulated failure'); END");
  const a=g.db.control(acc,'takeover');
  assert.equal(a.saved,false);assert.equal(a.inhibitRecorded,true);
  const peer=connect(g.file);
  try{hold(peer.claim(g.x.request));assert.equal(peer.controlState(acc).pending,'takeover');}finally{peer.close();}
  fault.exec('DROP TRIGGER fail');fault.close();
  const db=g.restart();
  assert.equal(db.control(acc,'pause').saved,false);hold(db.claim(g.x.request));
  assert.equal(db.control(acc,'takeover').saved,true);
  assert.equal(db.controlState(acc).pending,null);
});
test('P3 locked DB while owner takes control, no success on failure, later restart',t=>{
  const g=fixture(t),lock=new DatabaseSync(g.file);
  lock.exec('BEGIN IMMEDIATE');
  const res=g.db.control(acc,'takeover');lock.exec('ROLLBACK');lock.close();
  assert.ok(!res.saved&&res.inhibitRecorded);
  assert.equal(g.restart().controlState(acc).pending,'takeover');
  hold(g.db.claim(g.x.request));
});
test('P3 conflicting data cannot authorize the first simulated dispatch',t=>{
  const g=fixture(t);
  const x=g.x,b=g.db.claim(x.request),p=current(x,b);
  p[2].data=0;
  hold(g.db.dispatchFirst('one',x.log,p,b.at+3));
  hold(send(g.restart(),x,b));
});
for(const side of [1,-1])test('P3 stop trigger or zero does not settle a position with possible residual orders '+side,t=>{
  const g=fixture(t,side),x=g.x,a=send(g.db,x,g.db.claim(x.request));
  const r=request({x,a},{n:20});
  const b=g.db.retry(r,'A1');
  const sent=g.db.preflight('one',{...r.secondCut,asOf:b.at+1,received:b.at+2},b.at+3,r.log);
  const c=complete(x,r,sent,1000000);
  for(const delta of [{conditional:undefined},{conditional:['sell-4']},{live:['sell-4']},
    {position:-4*side},{position:10*side},{orders:c.snapshot.orders.map(o=>o.id===sent.id?{...o,status:'triggered'}:o)}]){
    const verdict=g.db.settleRetry('one',c.events,{...c.snapshot,...delta},c.now);
    assert.equal(verdict.status,'review');assert.equal(verdict.remaining,null);
  }
  assert.equal(g.db.settleRetry('one',c.events,c.snapshot,c.now).status,'flat');
});
test('P3 unverified conditional book blocks initial emergency dispatch',t=>{
  const g=fixture(t),x=g.x,b=g.db.claim(x.request),p=current(x,b);
  delete p[0].conditional;
  hold(g.db.dispatchFirst('one',x.log,p,b.at+3));
});
test('P3 exclusive DB lock before membership read inhibits a known account across restart',t=>{
  const g=fixture(t),lock=new DatabaseSync(g.file);
  lock.exec('BEGIN EXCLUSIVE');
  const res=g.db.control(acc,'takeover');
  lock.exec('ROLLBACK');lock.close();
  assert.equal(res.saved,false);
  assert.equal(res.inhibitRecorded,true);
  assert.equal(g.restart().controlState(acc).pending,'takeover');
  hold(g.db.claim(g.x.request));
});
for(const mode of ['takeover','pause'])test('P3 exclusive after another handle added an account '+mode,t=>{
  const g=fixture(t),peer=connect(g.file),lock=new DatabaseSync(g.file);
  const y=registered(g.db,{account:'added-later',permit:'later'});
  lock.exec('BEGIN EXCLUSIVE');
  const res=peer.control('added-later',mode);
  lock.exec('ROLLBACK');lock.close();peer.close();
  assert.equal(res.saved,false);
  assert.equal(res.inhibitRecorded,true);
  const db=g.restart(),s=db.controlState('added-later');
  assert.equal(s.pending,mode);
  assert.ok(s.blockNew);
  assert.equal(db.claim(y.request).decision,mode==='pause'?'simulate_once':'hold');
  assert.equal(db.controlState(acc).mode,'active');
});
