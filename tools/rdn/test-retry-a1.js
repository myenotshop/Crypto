'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {once}=require('node:events'),{fork}=require('node:child_process');
const {mkdtempSync,rmSync}=require('node:fs'),{join}=require('node:path'),{tmpdir}=require('node:os');
const {open}=require('./auto-a'),{setup,request,complete}=require('./retry-case');
const connect=(file=':memory:')=>open(file,{simulatedRetry:'A1'});
function dispatch(db,r,b){
  const cut={...structuredClone(r.secondCut),asOf:b.at+1,received:b.at+2};
  const sent=db.preflight(r.permit,cut,b.at+3,r.log);
  assert.equal(sent.decision,'simulate_dispatch');
  return sent;
}
function fixture(side,opts,fn){
  const db=connect();
  try{const z=setup(db,{side});fn(db,z,request(z,opts));}finally{db.close();}
}
const blocked=b=>assert.deepEqual([b.decision,b.alert,b.blockNew],['hold',true,true]);
for(const side of [1,-1]){
  test('A1 only once after refusal or partial cancellation, including late delivery '+side,()=>{
    for(const n of [0,1,25,49])for(const late of [true,false])fixture(side,{n,late},(db,z,r)=>{
      blocked(db.retry(r));blocked(db.retry(r,'A2'));
      const b=db.retry(r,'A1');
      assert.deepEqual([b.decision,b.qty,b.side,b.reduceOnly],['simulate_retry',50-n,-side,true]);
      assert.notEqual(b.id,z.a.id);blocked(db.retry(r,'A1'));
      blocked(db.retry({...r,incident:'new'},'A1'));
      const c=complete(z.x,r,dispatch(db,r,b),1000010);
      assert.equal(db.settleRetry(r.permit,c.events,c.snapshot,c.now).status,'flat');
      blocked(db.retry(r,'A1'));
    });
  });
  test('no retry on zero cancellation, unknown, silent, partial live or already flat '+side,()=>{
    for(const opts of [{n:0,status:'canceled'},{n:0,status:'silent'},{n:0,status:'unknown'},
      {n:25,status:'accepted'},{n:50,status:'canceled'},{n:25,status:'rejected'}])
      fixture(side,opts,(db,z,r)=>blocked(db.retry(r,'A1')));
  });
  test('account, journal, altered terms, foreign activity, missing fills, stale cut '+side,()=>{
    for(const change of [
      r=>r.account='wrong',r=>r.instrument='wrong',r=>r.incident='wrong',r=>r.first='wrong',
      r=>r.generation++,r=>r.log=r.log.slice(0,-1),r=>r.firstCut.live.push('old'),
      r=>r.firstCut.asOf=120000,
      r=>r.secondCut.version=r.firstCut.version,r=>r.secondCut.asOf=r.firstCut.received,
      r=>r.now+=251,r=>r.secondCut.outboundPending=1,r=>r.secondCut.foreignActivity=true,
      r=>r.secondCut.position=0,r=>r.firstCut.exclusive=false,r=>r.secondCut.instrumentWide=false,
      r=>r.secondCut.frozen=false,r=>r.secondCut.reduceOnlySupported=false,
      r=>r.secondCut.orders[0].status='unknown',r=>r.firstCut=null,
      r=>r.secondCut.orders.at(-1).reduceOnly=false,
      ...[c=>c.fills.pop(),c=>c.fills.push(c.fills[0]),c=>c.fills.at(-1).qty++,
        c=>c.position=-side*25,c=>c.position=0,c=>c.orders.at(-1).filled++,
        c=>c.orders.at(-1).id='wrong',c=>c.orders.at(-1).final=false,
        c=>c.fills.at(-1).account='other',c=>c.orders.pop()].map(f=>r=>[r.firstCut,r.secondCut].forEach(f))
    ])fixture(side,{},(db,z,r)=>{change(r);blocked(db.retry(r,'A1'));});
  });
  test('no stale fallback after invalid observation, no lost foreign activity '+side,()=>{
    fixture(side,{},(db,z,r)=>{
      const wrong=structuredClone(r);wrong.secondCut.position=0;
      blocked(db.retry(wrong,'A1'));blocked(db.retry(r,'A1'));
      const next=request(z,{});
      for(const c of [next.firstCut,next.secondCut]){c.asOf+=110;c.received+=110;c.version+='-fresh';}
      next.now+=110;next.firstCut.foreignActivity=true;
      blocked(db.retry(next,'A1'));
      next.firstCut.foreignActivity=false;
      for(const c of [next.firstCut,next.secondCut]){c.asOf+=110;c.received+=110;c.version+='-2';}
      next.now+=110;assert.equal(db.retry(next,'A1').reason,'review_required');
    });
  });
  test('reject partial, timeout, mismatch and changes after second intent, no third '+side,()=>{
    for(const mutate of [c=>c.events.pop(),c=>c.events[1].qty--,c=>c.events[1].price++,
      c=>c.snapshot.orders.at(-1).status='rejected',c=>c.snapshot.live=['second'],
      c=>c.snapshot.orders.at(-1).filled--,c=>c.snapshot.position=side,
      c=>c.snapshot.foreignActivity=true,c=>c.snapshot.fills.pop(),c=>c.snapshot.account='other',
      c=>c.snapshot.fills.push({...c.snapshot.fills.at(-1),tradeId:'extra'}),
      c=>c.now+=251,c=>c.snapshot.asOf=0,c=>c.events[0].t++,c=>c.events[0].id='other'])
      fixture(side,{},(db,z,r)=>{
        const b=db.retry(r,'A1'),c=complete(z.x,r,dispatch(db,r,b),1000000);mutate(c);
        const result=db.settleRetry(r.permit,c.events,c.snapshot,c.now);
        assert.equal(result.status,'review');blocked(result);blocked(db.retry(r,'A1'));
      });
  });
}
test('eight simultaneous retry processes, exit before simulated execution, reopen file',async t=>{
  const dir=mkdtempSync(join(tmpdir(),'enot-a1-')),file=join(dir,'db'),workers=[];
  t.after(()=>{for(const w of workers)if(w.exitCode===null)w.kill();rmSync(dir,{recursive:true,force:true});});
  const first=connect(file),z=setup(first),r=request(z);first.close();
  await Promise.all(Array.from({length:8},()=>{
    const w=fork(join(__dirname,'child-a1.js'),[file]);workers.push(w);return once(w,'message');
  }));
  const replies=workers.map(w=>once(w,'message').then(([a])=>a));
  for(const w of workers)w.send(r);
  const results=await Promise.all(replies);
  assert.equal(results.filter(a=>a.decision==='simulate_retry').length,1);
  assert.equal(results.filter(a=>a.reason==='retry_spent').length,7);
  const next=connect(file);assert.equal(next.retry(r,'A1').reason,'retry_spent');
  blocked(next.claim(z.x.request));next.close();
});
