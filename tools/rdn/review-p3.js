'use strict';
// Deliberately has NO way to return control. Read-only thought experiment
// with an independent expected list of instruments and trade IDs.
// "review" means ask the owner, never grant access. No broker adapter here.
const assert=require('node:assert/strict');
const {isDeepStrictEqual:same}=require('node:util');
const {open,current}=require('./auto-a'),{registered}=require('./p3-case');
const empty=a=>Array.isArray(a)&&a.length===0;
function check(s,expected,v,now){
  if(s.mode!=='takeover'||!s.blockNew||!s.blockAutomatic||s.pending||
     v.account!==s.account||v.revision!==s.revision||v.cut!==expected.cut||
     !Number.isSafeInteger(v.at)||v.at<=expected.handOff||v.at>now||now-v.at>current.maxAge||
     v.accountWide!==true||v.unresolvedAlerts!==0||!empty(v.pendingCommands)||
     !empty(v.live)||!empty(v.conditional)||!empty(v.cancellations)||
     !same(v.trades,expected.trades)||!Array.isArray(v.positions)||
     !same(v.positions.map(p=>p.symbol).sort(),expected.symbols)||
     v.positions.some(p=>p.qty!==0))return 'hold';
  return 'review';
}
const runs={};
for(const side of [1,-1]){
  const db=open(':memory:',{simulatedRetry:'A1',verifyFirst:true});
  const {plan}=registered(db,{side,symbol:'BTCUSDT'});
  registered(db,{side:-side,symbol:'ETHUSDT',permit:'two'});
  const account=plan.account;
  assert.equal(db.control(account,'takeover').saved,true);
  const s=db.controlState(account);
  // Fictional future observations, including the acknowledgement state.
  // No actual alerts, permits, controls or orders are updated here.
  const ref={symbols:['BTCUSDT','ETHUSDT'],handOff:1000,cut:'latest',trades:['a','b']};
  const clean={account,revision:s.revision,at:1950,cut:'latest',accountWide:true,
    unresolvedAlerts:0,pendingCommands:[],live:[],conditional:[],cancellations:[],
    trades:['a','b'],positions:ref.symbols.map(symbol=>({symbol,qty:0}))};
  const book=(a,b)=>[{symbol:'BTCUSDT',qty:a},{symbol:'ETHUSDT',qty:b}];
  for(const [name,delta] of Object.entries({
    clean:{},wrongAccount:{account:'else'},stale:{at:1749},future:{at:2001},
    priorMode:{revision:0},differentCut:{cut:'old'},partial:{accountWide:false},
    alert:{unresolvedAlerts:1},queued:{pendingCommands:['old-entry']},
    order:{live:['limit']},stop:{conditional:['stop']},cancelling:{cancellations:['x']},
    unknownStops:{conditional:null},missingTrade:{trades:['a']},duplicate:{trades:['a','a']},
    open:{positions:book(side,0)},hedged:{positions:book(side,-side)},
    anotherPosition:{positions:book(0,-side)},unknown:{positions:book(null,0)},
    missingSymbol:{positions:book(0,0).slice(1)}
  })){
    const result=check(s,ref,{...clean,...delta},2000);
    assert.equal(result,name==='clean'?'review':'hold');
    assert.deepEqual(db.controlState(account),s);
    (runs[name]??=[]).push(result);
  }
  db.close();
}
console.log(JSON.stringify({runs,simulatedInputs:true,readOnly:true,resumed:0},null,2));
