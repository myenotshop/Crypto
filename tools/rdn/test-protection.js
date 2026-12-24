'use strict';
// Fault injection in the offline ledger. No network, orders or wall clock.
const assert = require('node:assert/strict');
const test = require('node:test');
const L = require('./ledger');
const E='P:entry', A='P:protect:1', B='P:protect:2';
function trial(side) {
  const plan={permit:'P',side,qty:100,entry:100,stop:100-side*2,
    feePpm:1000,protectMs:100,priceScale:1,qtyScale:1};
  let s=L.create(plan);
  const emit=(type,fields={})=>{
    const e={type,id:String(s.t+1),t:s.t+1,...fields};
    s=L.step(s,e).state;
    const restart=L.restore(L.dump(s),plan);
    assert.deepEqual(restart,s);
    assert.deepEqual(L.step(restart,e),{state:s,commands:[]});
    s=restart;
  };
  const fill=(order,qty)=>emit('fill',{order,qty,price:order===E?100:plan.stop});
  const order=(order,status,params={})=>emit('order',{order,status,...params});
  const sent=command=>emit('sent',{command});
  const check=(pos,protectedQty)=>{
    const r=L.report(s);
    assert.deepEqual([Math.abs(r.position),r.protected],[pos,protectedQty]);
    if(pos) assert.equal(r.net,null);
  };
  emit('confirmed'); sent(E); fill(E,40); sent(A);
  return {fill,order,sent,check,emit,pending:()=>L.pending(s),report:()=>L.report(s)};
}
for (const side of [1,-1]){
  test('lost initial reply, no resend '+side,()=>{
    const x=trial(side);
    x.check(40,0);
    x.order(A,'unknown'); x.check(40,0);
    assert.deepEqual(x.pending(),{send:[],query:[A]});
    x.emit('time',{t:106});
    assert.ok(x.report().alarms.some(a=>a.code==='unprotected'));
  });
  test('late acceptance after replacement was canceled '+side,()=>{
    const x=trial(side);
    x.fill(E,60); x.sent(B); x.order(B,'accepted'); x.check(100,100);
    x.order(B,'canceled',{filled:0}); x.check(100,0);
    x.order(A,'accepted'); x.check(100,0);
    x.fill(A,10); x.check(90,0);
    assert.equal(x.pending().send.filter(c=>c.kind==='exit').length,1);
  });
  test('accepted then unknown, late messages and reconciliation '+side,()=>{
    const x=trial(side);
    x.order(A,'accepted'); x.check(40,40);
    x.order(A,'unknown'); x.check(40,0);
    assert.deepEqual(x.pending(),{send:[],query:[A]});
    x.order(A,'accepted'); x.check(40,0);
    x.fill(A,10); x.check(30,0);
    assert.ok(x.pending().query.includes(A));
    x.order(A,'accepted',{reconciled:true,remaining:30}); x.check(30,30);
    assert.ok(!x.pending().query.includes(A));
    x.fill(A,30); x.order(E,'canceled',{filled:40});
    assert.equal(x.report().status,'closed');
  });
  test('partial coverage, replacement and old cancellation '+side,()=>{
    const x=trial(side);
    x.order(A,'accepted'); x.fill(E,60); x.sent(B); x.check(100,40);
    x.order(B,'accepted'); x.order(A,'canceled',{filled:0}); x.check(100,100);
    x.fill(B,20); x.check(80,80);
    x.order(B,'canceled',{filled:20}); x.check(80,0);
    x.order(A,'accepted'); x.check(80,0);
  });
}
for (const side of [1,-1]){
  test('cancellation reaches us before replacement ack '+side,()=>{
    const x=trial(side);
    x.order(A,'accepted'); x.fill(E,60); x.sent(B);
    x.order(B,'canceled',{filled:0}); x.check(100,0);
    x.order(B,'accepted'); x.order(A,'accepted'); x.check(100,0);
  });
  test('inconsistent snapshot cannot restore protection '+side,()=>{
    const x=trial(side);
    x.order(A,'accepted'); x.order(A,'unknown');
    x.order(A,'accepted',{reconciled:true,remaining:39});
    x.check(40,0);
    assert.equal(x.report().status,'unreconciled');
  });
  test('disconnect during partial stop, late fills and no reversal '+side,()=>{
    const x=trial(side);
    x.order(A,'accepted'); x.fill(A,10); x.check(30,30);
    x.order(A,'unknown'); x.check(30,0);
    x.order(E,'canceled',{filled:40});
    assert.deepEqual(x.pending(),{send:[],query:[A]});
    x.fill(A,30); x.check(0,0);
    assert.equal(x.report().status,'closed');
    assert.deepEqual(x.pending(),{send:[],query:[]});
    x.fill(A,1); x.check(0,0);
    assert.equal(x.report().status,'unreconciled');
  });
}
