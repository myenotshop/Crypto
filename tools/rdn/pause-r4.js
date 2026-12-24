'use strict';
// P3: explicit manual takeover before the FIRST emergency action. Compare
// with pre-R4 behavior on matched marks, without issuing market orders.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {sample}=require('./auto-case'),{open}=require('./auto-a');
const [base,out]=process.argv.slice(2),before=require(path.resolve(base,'auto-a.js')).open;
const hold=b=>assert.deepEqual([b.decision,b.blockNew,b.alert],['hold',true,true]);
const old=before(':memory:',{simulatedRetry:'A1'}),db=open(':memory:',{simulatedRetry:'A1'});
const rows=[];
for(const sym of ['BTC','ETH']){
  const data=fs.readFileSync(path.join(out,sym+'.csv'),'utf8').trim().split('\n').slice(1);
  for(const line of data){
    const [hour,side,price,a,b,c]=line.split(',').map(Number);
    if(!price)continue;
    const id=[sym,hour,side].join('_');
    const x=sample({side,symbol:sym+'USDT',entry:price,partial:price,account:id,permit:id,late:0});
    for(const d of [old,db]){
      d.enroll(x.binding,x.plan);
      assert.ok(d.observe(id,0,x.log,x.scope,x.packets));
      const pause=d.pauseRetry(id);hold(pause);
      if(d===db)assert.equal(pause.pauseSaved,true);
      const intent=d.claim(x.request);
      if(d===old)assert.deepEqual([intent.decision,intent.qty,intent.reduceOnly],['simulate_once',60,true]);
      else{
        hold(intent);
        const notice=db.alertStatus(id);
        assert.equal(notice.reason,'review_required');
        assert.ok(db.alertReceipt(notice,'channel')&&db.alertReceipt(notice,'owner'));
        hold(db.claim(x.request));
      }
    }
    rows.push({sym,hour,side,price,adverse:[a,b,c]});
  }
}
old.close();db.close();
function summary(sample){
  return {paired:sample.length,originalWouldReserve:sample.length,pausedReservations:0,
    blockedAfterRead:sample.length,adverseIfStillOpen:[5,15,30].map((minutes,k)=>({minutes,
      count1pct:sample.filter(r=>r.adverse[k]*100>=r.price).length,
      count2pct:sample.filter(r=>r.adverse[k]*50>=r.price).length}))};
}
assert.equal(rows.length,2972);
console.log(JSON.stringify({kind:'Same windows as R4. Synthetic stop loss and takeover. Reservation does not imply a fill.',
  all:summary(rows),symbols:['BTC','ETH'].map(sym=>({sym,...summary(rows.filter(r=>r.sym===sym))}))},null,2));
