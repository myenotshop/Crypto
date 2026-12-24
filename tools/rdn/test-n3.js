'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {once}=require('node:events'),{fork}=require('node:child_process');
const {mkdtempSync,rmSync}=require('node:fs'),{join}=require('node:path'),{tmpdir}=require('node:os');
const {open}=require('./auto-a'),{setup,request,complete}=require('./retry-case');
const connect=(file=':memory:')=>open(file,{simulatedRetry:'A1'});
const hold=a=>assert.deepEqual([a.decision,a.alert,a.blockNew],['hold',true,true]);
const fresh=r=>({...structuredClone(r.secondCut),asOf:r.now+1,received:r.now+2});
const ask=(z,n,cause='technical',delay=0)=>request(z,{n,cause,status:'canceled',delay});
function one(side,n,fn){
  const db=connect();
  try{const z=setup(db,{side});fn(db,z,ask(z,n));}finally{db.close();}
}
function fileDB(t){
  const dir=mkdtempSync(join(tmpdir(),'enot-n3-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  return join(dir,'db');
}
for(const side of [1,-1])for(const n of [0,20]){
  const k=' '+side+'/'+n;
  test('unexplained cancellation waits, late cause needs fresh cuts'+k,()=>{
    one(side,n,(db,z,r)=>{
      const missing=ask(z,n,null);
      hold(db.retry(missing,'A1'));
      const delayed=ask(z,n,'technical',1000);
      const stale=structuredClone(delayed);
      stale.firstCut.asOf=121004;
      hold(db.retry(stale,'A1'));
      for(const c of [delayed.firstCut,delayed.secondCut]){c.asOf+=110;c.received+=110;c.version+='-new';}
      delayed.now+=110;
      const a=db.retry(delayed,'A1');assert.equal(a.qty,z.a.qty-n);
      assert.equal(db.preflight(r.permit,fresh(delayed),a.at+3,delayed.log).decision,'simulate_dispatch');
      hold(db.preflight(r.permit,fresh(delayed),a.at+4,delayed.log));hold(db.retry(delayed,'A1'));
    });
  });
  test('manual, unidentified and conflicting sources cannot be overwritten'+k,()=>{
    for(const change of [r=>r.manual=true,r=>r.firstCut.cancelRequests.push({by:'bot'}),
      r=>r.secondCut.cancelRequests.push({by:'user'}),r=>r.firstCut.manual=true,
      ...[{by:'user'},{by:'bot'},{order:'other'},{account:'other'},{instrument:'other'},
          {at:0},{at:150000},{code:'UNKNOWN'},{code:'MATCHING_RESTART'},{extra:1}].map(p=>
        r=>Object.assign(r.secondCut.orders.at(-1).cancel,p))]){
      one(side,n,(db,z,r)=>{
        change(r);hold(db.retry(r,'A1'));
        const next=ask(z,n);for(const c of [next.firstCut,next.secondCut]){c.asOf+=150;c.received+=150;}
        next.now+=150;assert.equal(db.retry(next,'A1').reason,'review_required');
      });
    }
  });
  test('no inference from absent code, pending requests or status alone'+k,()=>{
    for(const change of [r=>delete r.firstCut.orders.at(-1).cancel,r=>delete r.secondCut.cancelRequests,
        r=>r.firstCut.orders.at(-1).filled++,r=>r.secondCut.position=0,r=>r.secondCut.live.push('exit'),
        r=>r.firstCut.fills.pop(),r=>r.secondCut.foreignActivity=true,r=>r.firstCut.exclusive=false])
      one(side,n,(db,z,r)=>{change(r);hold(db.retry(r,'A1'));});
    one(side,n,(db,z,r)=>{r.log=ask(z,n,null).log;hold(db.retry(r,'A1'));});
  });
  test('change after reservation prevents simulated dispatch and false flat'+k,()=>{
    for(const change of [c=>c.manual=true,c=>c.version+='-reopened',c=>c.position=0,c=>c.position*=-1,
      c=>c.foreignActivity=true,c=>c.cancelRequests.push('local'),c=>c.position-=side,
      c=>c.orders.at(-1).cancel.by='user',c=>c.fills.pop(),c=>c.received+=250,c=>c.exclusive=false])
      one(side,n,(db,z,r)=>{
        const a=db.retry(r,'A1'),c=fresh(r);change(c);
        hold(db.preflight(r.permit,c,r.now+3,r.log));hold(db.preflight(r.permit,fresh(r),r.now+5,r.log));
        const f=complete(z.x,r,a,1000000);
        assert.equal(db.settleRetry(r.permit,f.events,f.snapshot,f.now).status,'review');
        hold(db.retry(r,'A1'));
      });
  });
  test('local takeover survives restart on either side of reservation'+k,t=>{
    for(const before of [true,false]){
      const file=fileDB(t),db=connect(file),z=setup(db,{side}),r=ask(z,n);
      if(!before)assert.equal(db.retry(r,'A1').qty,50-n);
      hold(db.pauseRetry(r.permit));db.close();
      const next=connect(file);
      hold(next.retry(r,'A1'));hold(next.preflight(r.permit,fresh(r),r.now+3,r.log));next.close();
    }
  });
}
test('eight concurrent zero-fill technical retries, single simulated dispatch across restart',async t=>{
  const file=fileDB(t),workers=[];
  t.after(()=>{for(const w of workers)if(w.exitCode===null)w.kill();});
  const db=connect(file),z=setup(db),r=ask(z,0);db.close();
  await Promise.all(Array.from({length:8},()=>{
    const w=fork(join(__dirname,'child-a1.js'),[file]);workers.push(w);return once(w,'message');
  }));
  const replies=workers.map(w=>once(w,'message').then(([a])=>a));
  for(const w of workers)w.send(r);
  const got=await Promise.all(replies);
  assert.equal(got.filter(a=>a.decision==='simulate_retry').length,1);
  assert.equal(got.filter(a=>a.reason==='retry_spent').length,7);
  const next=connect(file);assert.equal(next.preflight(r.permit,fresh(r),r.now+3,r.log).decision,'simulate_dispatch');next.close();
  const last=connect(file);hold(last.preflight(r.permit,fresh(r),r.now+4,r.log));last.close();
});
test('N3 settlement requires preflight and the actual dispatch time, no retroactive receipt',()=>{
  one(1,0,(db,z,r)=>{
    const b=db.retry(r,'A1');
    const settle=a=>{
      const f=complete(z.x,r,a,1000000);
      return db.settleRetry(r.permit,f.events,f.snapshot,f.now);
    };
    assert.equal(settle(b).reason,'missing_preflight');
    const sent=db.preflight(r.permit,fresh(r),b.at+3,r.log);
    assert.equal(sent.at,b.at+3);
    assert.equal(settle(b).reason,'no_receipt');
    assert.equal(settle(sent).status,'flat');
    db.pauseRetry(r.permit);
    assert.equal(settle(sent).status,'review');
  });
});
