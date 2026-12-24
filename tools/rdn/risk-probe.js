'use strict';
// Pure classroom simulation, integer currency units. No account settings.
// closed is daily gross realised P&L. Peak is equity after removing external
// deposits/withdrawals, not a raw cash balance. All inputs share one day.
const assert=require('node:assert/strict');
function assess(x){
  const {start,peak,limit,closed,paid,side,entry,mark,remaining,protection}=x;
  if (![start,peak,limit,closed,paid,side,entry,remaining].every(Number.isSafeInteger) ||
       start<=0 || peak<start || limit<=0 || paid<0 || remaining<0 || entry<=0 ||
       ![1,-1].includes(side))throw Error('invalid simulated idea');
  const fresh=!remaining || (x.fresh===true && Number.isSafeInteger(mark) && mark>0);
  const independent=remaining===0 || (protection?.confirmed===true &&
    ['broker','exchange'].includes(protection.host) && protection.reduceOnly===true &&
    protection.side===-side && Number.isSafeInteger(protection.qty) &&
    protection.qty===remaining && protection.status==='active');
  const open=fresh?(remaining?side*(mark-entry)*remaining:0):null;
  const equity=fresh?start+closed-paid+open:null;
  if(fresh && ![open,equity,start-equity,peak-equity].every(Number.isSafeInteger))
    throw Error('unsafe size');
  return {open,equity,closedHit:paid-closed>=limit,
    startHit:fresh?start-equity>=limit:null,peakHit:fresh?peak-equity>=limit:null,
    independent,alarms:[...(!fresh?['stale_quote']:[]),...(!independent?['unverified_stop']:[])]};
}
function run(){
  const stop={host:'exchange',qty:5,confirmed:true,status:'active',side:-1,reduceOnly:true};
  const base={start:1000,peak:1000,limit:30,closed:0,paid:0,side:1,entry:100,mark:93,
    remaining:5,fresh:true,protection:stop};
  const cases={openLoss:base,shortLoss:{...base,side:-1,mark:107,protection:{...stop,side:1}},
    peakChange:{...base,peak:1050,mark:103},tabOnly:{...base,protection:{...stop,host:'tab'}},
    pending:{...base,protection:{...stop,confirmed:false}},
    stale:{...base,fresh:false},partial:{...base,remaining:3,closed:-14,protection:{...stop,qty:3}},
    wrongResidual:{...base,remaining:3,closed:-14,protection:{...stop,qty:2}},
    exactLimit:{...base,mark:95,paid:5},flat:{...base,remaining:0,closed:-35,fresh:false,protection:null}};
  const results=Object.fromEntries(Object.entries(cases).map(([key,input])=>[key,{input,result:assess(input)}]));
  const r=key=>results[key].result;
  for (const name of ['openLoss','shortLoss','partial']) {
    assert.deepEqual([r(name).closedHit,r(name).startHit,r(name).equity],[false,true,965]);
  }
  assert.deepEqual([r('peakChange').startHit,r('peakChange').peakHit],[false,true]);
  assert.equal(r('stale').startHit,null);
  assert.ok(r('exactLimit').startHit && r('flat').closedHit);
  for(const k of ['tabOnly','pending','wrongResidual'])assert.equal(r(k).independent,false);
  assert.ok(r('partial').independent);
  // Equal net depth change is consistent with different matching histories.
  // Only in these toy histories is the cancel amount explicitly known.
  const books=[{traded:70,canceled:0},{traded:10,canceled:60}].map(e=>({
    ...e,before:100,after:100-e.traded-e.canceled,matched70:e.traded>=70}));
  assert.deepEqual(books.map(b=>b.after),[30,30]);
  assert.deepEqual(books.map(b=>b.matched70),[true,false]);
  return {results,books};
}
module.exports={assess,run};
if(require.main===module)console.log(JSON.stringify(run(),null,2));
