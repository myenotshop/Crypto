'use strict';
const test = require('node:test'), assert = require('node:assert/strict');
const L = require('./ledger');
const E='A:entry', P='A:protect:1', Q='A:protect:2', X='A:exit:1';
function setup(side,qty=100){
  const plan={permit:'A',qty:100,side,entry:100,stop:100-side*2,priceScale:1,qtyScale:1,
    feePpm:400,protectMs:250};
  let s=L.create(plan);
  function emit(type,data={}){
    const e={type,id:String(s.t+1),t:s.t+1,...data};
    const step=L.step(s,e);
    s=step.state;
    assert.deepEqual(L.restore(L.dump(s),plan),s);
    assert.deepEqual(L.step(s,e).commands,[]);
    return step.commands;
  }
  const sent=command=>emit('sent',{command});
  const fill=(order,qty)=>emit('fill',{order,qty,price:order===E?100:plan.stop});
  const order=(order,status='accepted',extra={})=>emit('order',{order,status,...extra});
  const early=qty=>emit('early_exit',{qty});
  function covered(amount){
    const r=L.report(s);
    assert.deepEqual([Math.abs(r.position),r.protected,r.status],[amount,amount,amount?'open':'closed']);
  }
  emit('confirmed'); sent(E); fill(E,qty); sent(P);
  return {sent,fill,order,early,covered,report:()=>L.report(s),pending:()=>L.pending(s)};
}
for(const side of [1,-1]){
  test('early exit requires settled entry and accepted stop '+side,()=>{
    const a=setup(side,40);
    assert.deepEqual(a.early(40),[]);
    a.order(P);
    assert.deepEqual(a.early(40),[]);
    a.order(E,'canceled',{filled:40});
    assert.deepEqual(a.early(41),[]);
    assert.equal(a.early(40).length,1);
    const b=setup(side);
    assert.deepEqual(b.early(100),[]);
    b.order(P); b.order(P,'unknown');
    assert.deepEqual(b.early(100),[]);
  });
  test('partial exit keeps old stop until new one becomes active '+side,()=>{
    const x=setup(side); x.order(P);
    const [c]=x.early(40);
    assert.deepEqual([c.id,c.qty,c.reduceOnly,c.side],[X,40,true,-side]);
    assert.deepEqual(x.early(40),[]);
    x.sent(X); x.covered(100);
    assert.deepEqual(x.pending(),{send:[],query:[X]});
    x.order(X); x.covered(100);
    const [q]=x.fill(X,40);
    assert.deepEqual([q.id,q.qty,q.reduceOnly],[Q,60,true]);
    x.covered(60);
    x.sent(Q); x.covered(60);
    x.order(Q); x.order(P,'canceled',{filled:0}); x.covered(60);
    x.fill(Q,60); x.covered(0);
  });
  test('stop wins race against unsent or already sent exit '+side,()=>{
    for(const sent of [true,false]){
      const x=setup(side); x.order(P); x.early(100);
      if(sent)x.sent(X);
      x.fill(P,100);
      assert.deepEqual(x.pending().send,[]);
      if(sent)x.order(X,'canceled',{filled:0});
      x.covered(0);
      x.fill(X,1);
      assert.equal(x.report().status,'unreconciled');
      assert.equal(x.report().position===0,true);
    }
  });
  test('partial stop invalidates stale intent, new exit uses only remaining size '+side,()=>{
    const x=setup(side); x.order(P); x.early(100);
    x.fill(P,60); x.covered(40);
    assert.deepEqual(x.pending().send,[]);
    assert.equal(x.early(40)[0].qty,40);
  });
  test('unknown or refused early exit cannot silently drop the original stop '+side,()=>{
    const x=setup(side); x.order(P); x.early(100); x.sent(X);
    x.order(X,'unknown'); assert.deepEqual(x.pending(),{send:[],query:[X]});
    assert.deepEqual(x.early(100),[]);
    x.order(X,'rejected'); x.covered(100);
    x.fill(P,100); x.covered(0);
  });
}
for(const side of [1,-1]){
  function partial(){
    const x=setup(side);
    x.order(P); x.early(100); x.sent(X); x.order(X); x.fill(X,40);
    x.sent(Q); x.order(Q); x.order(P,'canceled',{filled:0}); x.covered(60);
    return x;
  }
  const R='A:protect:3', Y='A:exit:2';
  test('remaining exit is stalled, confirmed cancellation requires replacement '+side,()=>{
    const x=partial();
    x.order(Q,'canceled',{filled:0});
    const a=x.pending();
    assert.deepEqual(a.send.map(c=>[c.id,c.qty,c.reduceOnly]),[[R,60,true]]);
    assert.ok(a.query.includes(X)); assert.ok(a.review.includes('position'));
    assert.equal(x.report().protected,0);
    x.sent(R); assert.deepEqual(x.pending().send,[]);
    x.order(R); x.covered(60);
    x.order(X,'canceled',{filled:40});
    assert.deepEqual(x.pending().send.map(c=>[c.id,c.qty,c.reduceOnly]),[[Y,60,true]]);
    x.sent(Y); x.order(Y,'rejected'); x.covered(60);
    x.fill(R,60); x.covered(0);
  });
  test('both exits fail, no blind loop, escalation remains visible '+side,()=>{
    const x=partial();
    x.order(Q,'canceled',{filled:0}); x.sent(R); x.order(R,'rejected');
    x.order(X,'canceled',{filled:40}); x.sent(Y); x.order(Y,'rejected');
    assert.deepEqual(x.pending().send,[]);
    assert.ok(x.pending().query.length);
    assert.ok(x.report().alarms.some(a=>a.code==='manual_review'));
    assert.equal(x.report().protected,0);
  });
  test('unknown final stop size or rejected partial exit requires lookup '+side,()=>{
    const x=partial(); x.order(Q,'canceled');
    assert.ok(x.pending().query.includes(Q)); assert.ok(x.pending().query.includes(X));
    assert.deepEqual(x.pending().send,[]);
    x.order(X,'rejected');
    assert.ok(x.pending().query.includes(X));
    assert.equal(x.report().status,'unreconciled');
  });
  test('protective fill races with a partial exit, remaining size cannot flip '+side,()=>{
    const x=setup(side); x.order(P); x.early(100); x.sent(X);
    x.fill(P,60); x.covered(40);
    x.fill(X,40); x.order(X,'canceled',{filled:40}); x.covered(0);
    assert.deepEqual(x.pending().send,[]);
  });
}
for (const side of [1,-1]){
  test('same loss and unknown exit in either order, proposal never certifies size '+side,()=>{
    const outcomes=[];
    for(const reverse of [true,false]){
      const x=setup(side); x.order(P); x.early(100); x.sent(X); x.order(X); x.fill(X,40);
      x.sent(Q); x.order(Q); x.order(P,'canceled',{filled:0});
      const actions=[()=>x.order(X,'unknown'),()=>x.order(Q,'canceled',{filled:0})];
      for(const f of reverse?actions.reverse():actions) f();
      const p=x.pending(); outcomes.push(p);
      assert.deepEqual(p.send.map(c=>[c.kind,c.qty,c.reduceOnly]),[['protect',60,true]]);
      assert.ok(p.query.includes(X));
      assert.equal(x.report().protected,0);
      const id=p.send[0].id; x.sent(id); x.order(id);
      assert.equal(x.report().protected,0);
      assert.deepEqual(x.pending().send,[]);
      x.order(X,'accepted',{reconciled:true,remaining:60}); x.covered(60);
      x.fill(X,20); x.covered(40);
      x.fill(id,40); x.order(X,'canceled',{filled:60}); x.covered(0);
    }
    assert.deepEqual(outcomes[0],outcomes[1]);
  });
  test('unknown protection is queried, no blind duplicate '+side,()=>{
    const x=setup(side); x.order(P); x.early(100); x.sent(X); x.order(X);
    x.order(P,'unknown'); x.order(X,'unknown');
    assert.deepEqual(x.pending().send,[]);
    assert.ok(x.pending().query.includes(P));
    assert.equal(x.report().protected,0);
    x.order(P,'canceled',{filled:0});
    assert.equal(x.pending().send.length,1);
    x.sent(Q); x.order(Q,'unknown');
    assert.deepEqual(x.pending().send,[]);
    assert.ok(x.pending().query.includes(Q));
  });
}
