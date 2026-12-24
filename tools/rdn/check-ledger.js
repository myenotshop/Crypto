'use strict';
// Independent projection of filled OHLC stops and still-open positions.
// A target exit is outside the ledger's current stop-only interface.
const L=require('./ledger');
const assert=require('node:assert/strict');
module.exports=function check(p,x,fault=null){
  if(x.state!=='open'&&!x.reason.startsWith('stop'))return false;
  const scale=1e10,price=v=>Math.round(v*scale);
  const plan={permit:'check',side:p.side,qty:1,entry:price(x.events[0].price),
    stop:price(p.stop),feePpm:1000,protectMs:1000,priceScale:scale,qtyScale:1};
  let s=L.create(plan),t=0;
  const send=(type,fields={})=>{
    const e={type,id:String(++t),t,...fields};
    s=L.step(s,e).state;
    assert.deepEqual(L.step(s,e).commands,[]);
  };
  send('confirmed');
  send('sent',{command:'check:entry'});
  send('fill',{order:'check:entry',qty:1,price:plan.entry});
  send('sent',{command:'check:protect:1'});
  send('order',{order:'check:protect:1',status:'accepted'});
  s=L.restore(L.dump(s),plan);
  assert.equal(L.report(s).protected,1);
  if(fault){
    fault.cases++;
    const order='check:protect:1';
    send('order',{order,status:'unknown'});
    s=L.restore(L.dump(s),plan);
    if(L.report(s).protected)fault.claimedAfterUnknown++;
    send('order',{order,status:'accepted'}); // late, no new evidence
    if(L.report(s).protected)fault.claimedAfterLateAck++;
    const pending=L.pending(s);
    if(!pending.query.includes(order))fault.queryMissing++;
    if(pending.send.length)fault.resends++;
    if(x.state==='open'){
      fault.stillOpen++;
      send('order',{order,status:'accepted',reconciled:true,remaining:1});
      if(L.report(s).protected===1)fault.confirmedAfterSnapshot++;
    }else fault.stops++; // only the original fill confirms a close
  }
  if(x.state==='closed')send('fill',{order:'check:protect:1',qty:1,price:price(x.events[1].price)});
  const r=L.report(s);
  assert.equal(r.status,x.state);
  assert.equal(r.entries,1);
  if(!fault)assert.deepEqual(r.alarms,[]);
  else if(r.status==='closed')fault.confirmedExit++;
  if(x.net===null)assert.equal(r.net,null);
  else assert.ok(Math.abs(x.net-r.net)<1e-9);
  return true;
};
