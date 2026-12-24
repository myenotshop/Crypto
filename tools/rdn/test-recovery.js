'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const L=require('./ledger'),{inspectRecovery}=require('./recovery');
for(const side of [1,-1]){
  const plan={permit:'T',side,qty:100,entry:100,stop:100-side*2,
    feePpm:1000,protectMs:100,priceScale:1,qtyScale:1};
  const scope={cut:'restart-1',account:'sim',symbol:'ABC',host:'exchange',trigger:'last'};
  const entry='T:entry',id='T:protect:1';
  const trade={order:entry,qty:100,price:100,id:'trade1'};
  const stop={id,qty:100,remaining:100,status:'active',reduceOnly:true,price:plan.stop,side:-side};
  const snap={...scope,permit:'T',complete:true,position:100*side,openOrders:[stop],fills:[trade]};
  const events=[{type:'confirmed'},{type:'sent',command:entry},{type:'fill',...trade},
    {type:'sent',command:id},{type:'order',order:id,status:'accepted'}];
  const log=es=>L.dump(es.reduce((s,e,i)=>L.step(s,{id:String(i),t:i+1,...e}).state,L.create(plan)));
  const review=(x,file=log(events))=>inspectRecovery(file,plan,scope,x);
  function held(r){
    assert.deepEqual([r.status,r.position,r.protected,r.net,r.send,r.query.length],
      ['unverified',null,0,null,[],3]);
  }
  test('recovery requires matching evidence '+side,()=>{
    assert.equal(review(snap).status,'verified_at_cut');
    held(review(null));
    for(const change of [{cut:'old'},{account:'other'},{symbol:'DEF'},{trigger:'mark'},{host:'local'},
      {permit:'other'},{complete:false},{fills:[]},{position:0},{openOrders:[]},{openOrders:[stop,stop]}])
      held(review({...snap,...change}));
    for(const change of [{id:'stale'},{remaining:40},{qty:40},{price:80},{side},{reduceOnly:false},{status:'triggered'}])
      held(review({...snap,openOrders:[{...stop,...change}]}));
    held(review(snap,log(events).slice(0,-4)));
    held(review(snap,log(events.slice(0,1))));
    held(review({...snap,position:0,fills:[],openOrders:[]},log(events.slice(0,1))));
  });
  test('unknown entry and wrong confirmations '+side,()=>{
    const r=L.restore(log([...events,{type:'order',order:entry,status:'unknown'}]),plan);
    assert.equal(L.report(r).protected,100); // fully filled entry is final
    const partial=[...events]; partial[2]={...partial[2],qty:40};
    const open=L.restore(log([...partial,{type:'order',order:entry,status:'unknown'}]),plan);
    assert.equal(L.report(open).protected,0);
    assert.ok(L.pending(open).query.includes(entry));
    for(const change of [{qty:40},{price:80},{side},{reduceOnly:false}]){
      const s=L.restore(log([...events.slice(0,4),{...events[4],...change}]),plan);
      assert.equal(L.report(s).protected,0);
      assert.equal(L.report(s).status,'unreconciled');
    }
  });
  test('lost cancellation, partial fill and duplicate under new ID '+side,()=>{
    const half={order:id,qty:50,price:plan.stop,id:'trade2'};
    const step={...half,type:'fill'};
    const reduced={...snap,position:side*50,fills:[trade,half],openOrders:[{...stop,remaining:50}]};
    const partial=log([...events,step]);
    assert.equal(review(reduced,partial).protected,50);
    held(review({...reduced,openOrders:[]},partial));
    const second={...step,id:'trade3'};
    const closed=log([...events,step,second]);
    held(review(reduced,closed));
    assert.equal(review({...snap,position:0,fills:[trade,half,second],openOrders:[]},closed).status,'flat');
  });
}
test('same trade via multiple transports, different trades with equal price and quantity',()=>{
  const plan={permit:'Y',side:1,qty:100,entry:100,stop:90,feePpm:0,protectMs:100,priceScale:1,qtyScale:1};
  let s=L.create(plan);
  function apply(e){s=L.step(s,{t:s.t+1,...e}).state;}
  apply({id:'c',type:'confirmed'});
  apply({id:'in',type:'fill',order:'Y:entry',qty:100,price:100});
  const f={type:'fill',order:'Y:protect:1',qty:50,price:90,tradeId:'trade7'};
  apply({...f,id:'ws-7'});
  s=L.restore(L.dump(s),plan);
  apply({...f,id:'rest-7'});
  assert.equal(L.report(s).position,50);
  apply({...f,id:'rest-8',tradeId:'trade8'});
  assert.equal(L.report(s).status,'closed');
});
test('fill after rejection means unknown position',()=>{
  const plan={permit:'Y',side:1,qty:100,entry:100,stop:90,feePpm:0,protectMs:100,priceScale:1,qtyScale:1};
  let s=L.create(plan);
  for (const e of [{type:'confirmed'},{type:'order',order:'Y:entry',status:'rejected'},
    {type:'fill',order:'Y:entry',qty:100,price:100}])
    s=L.step(s,{...e,id:String(s.t+1),t:s.t+1}).state;
  assert.equal(L.report(s).position,null);
  assert.equal(L.report(s).status,'unreconciled');
});
