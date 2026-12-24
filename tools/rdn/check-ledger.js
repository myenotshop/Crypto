'use strict';
// Independent projection of filled OHLC stops and still-open positions.
// A target exit is outside the ledger's current stop-only interface.
const L=require('./ledger');
const assert=require('node:assert/strict');
module.exports=function check(p,x){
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
  if(x.state==='closed')send('fill',{order:'check:protect:1',qty:1,price:price(x.events[1].price)});
  const r=L.report(s);
  assert.equal(r.status,x.state);
  assert.equal(r.entries,1);
  assert.deepEqual(r.alarms,[]);
  if(x.net===null)assert.equal(r.net,null);
  else assert.ok(Math.abs(x.net-r.net)<1e-9);
  return true;
};
