'use strict';
// Cross-check the 23 hand-written event sequences exported from CASES in
// myenotshop/Crypto@4f81df35f2f8334c83006df2068b204ad4c445ba tools/rdn/qa-journal/policy/policy.js.
// The simulated exchange supplies position, extra trades and live orders.
// Terminal records below are reconstructed from the input event tape, not pending().
const L=require('./ledger'),{evaluate}=require('./exit-policy');
const fixtures=require('./exit-fixtures.json'),assert=require('node:assert/strict');
function replay(side,[events,pos,live,expected,extra=[],hidden]){
  const plan={permit:'X',side,entry:1000,stop:1000-10*side,qty:100,feePpm:0,
    protectMs:1000,priceScale:1,qtyScale:1,requireTradeId:true};
  let s=L.create(plan);
  const orders=new Map(),fills=[];
  const price=id=>id==='X:entry'?plan.entry:plan.stop;
  for(const e of events){
    if(e.type==='sent'){
      const {id,qty,side,reduceOnly}=s.commands.find(c=>c.id===e.command);
      orders.set(id,{id,qty,side,reduceOnly,status:'unknown',final:false});
    }
    const rec=orders.get(e.order);
    if(e.type==='order' && rec){
      rec.status=e.status;
      rec.final=['rejected','canceled'].includes(e.status);
      rec.filled=e.status==='rejected'?0:e.filled;
    }
    if(e.type==='fill') fills.push({...e,price:price(e.order)});
    s=L.step(s,{id:'q'+(s.t+1),t:s.t+1,...e,...(e.type==='fill'?{price:price(e.order)}:{})}).state;
  }
  for(const [order,qty,tradeId] of extra)fills.push({order,qty,tradeId,price:price(order)});
  for(const r of orders.values()){
    const n=fills.filter(f=>f.order===r.id).reduce((a,f)=>a+f.qty,0);
    if(n===r.qty)Object.assign(r,{status:'filled',filled:n,final:true});
    if(!hidden && r.id in live)Object.assign(r,{status:'accepted',final:false});
  }
  const scope={account:'sim',instrument:'ABC',permit:'X',cycle:'one',incident:'loss',
    start:30,maxAge:250,modelReduceOnly:true,routeFrozen:true,outboundPending:hidden?1:0,
    reserved:false,unusedApproval:'yes'};
  const packet=(kind,data)=>({...scope,kind,data,complete:true,asOf:100,received:110,version:'v1'});
  const packets=[packet('orders',[...orders.values()]),packet('fills',fills),packet('position',pos*side)];
  const offer=L.pending(s).send.filter(c=>c.kind==='exit');
  const approval={...scope,token:'yes',confirmed:true,id:offer[0]?.id,qty:pos,side:-side,
    at:120,until:200,version:'v1'};
  const a=evaluate(s,scope,packets,130,'A'),b=evaluate(s,scope,packets,130,'B',approval);
  assert.equal(evaluate(s,scope,packets,130,'B').decision,'hold');
  assert.deepEqual(a,b);
  assert.equal(a.decision==='simulate_once',expected);
  if(expected){assert.equal(a.qty,pos);assert.equal(a.side,-side);}
  const offered=offer.reduce((t,c)=>t+c.qty,0);
  const unsafe=!!offer.length&&(!!Object.keys(live).length || offered!==pos || offer.length>1);
  if(unsafe)assert.equal(a.decision,'hold');
  return {side,pos,offered,unsafe,expected,a,b};
}
const rows=[];
for(const [name,f] of Object.entries(fixtures))for(const side of [1,-1])
  rows.push({name,...replay(side,f)});
assert.equal(rows.length,46);
assert.equal(rows.filter(r=>r.unsafe).length,22);
assert.equal(rows.filter(r=>r.a.decision==='simulate_once').length,8);
console.log(JSON.stringify(rows,null,1));
