'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const ctx={SCR:{DEFAULT_CFG:{version:'0.1'}},Workspace:{validSymbol:s=>/^[A-Z]+USDT$/.test(s)},historyData:{}};
vm.runInNewContext(['plan-engine.js','scenario.js'].map(s=>fs.readFileSync(s,'utf8')).join('\n')+';this.S=Scenario',ctx);
const S=ctx.S,T=1798020000000,M=60000;
const rows=Array.from({length:65},(_,i)=>[T+(i-65)*M,100,101,99,100,i>=60?1e5:1e4]);
const x={id:'ETHUSDT-'+(T+45000)+'-1',detectedAt:T+45000,T,symbol:'ETHUSDT',priceTick:.1,rulesVersion:'0.1',frame:{asset:rows.map(b=>b.slice(1))}};
const src=S.make(x,true),p=S.choose(src,1,T+M),short=S.choose(src,-1,T+M);
assert.deepEqual([p.low,p.high,p.stop,p.t1,p.t2],[100.5,101,98.9,105.2,107.3]);
assert.deepEqual([short.low,short.high,short.stop,short.t1,short.t2],[99,99.5,101.1,94.8,92.7]);
assert.equal(S.guard(p,[[T,99,100,98.9]]),true);
assert.equal(S.guard(short,[[T,100,101.1,99]]),true);
assert.equal(S.guard(short,rows),false);
src.fixed=T+50000;src.compiled=T+49000;
S.validate(src,p,x.symbol);
for(const bad of [{T:T-M},{tick:0},{rows:rows.slice(1)},{rows:[rows[1],...rows.slice(1)]},{rows:[...rows,rows[0]]},{tick:.3}]){
  assert.throws(()=>S.inspect({...src,...bad}));
}
for(const bad of [{compiled:T},{fixed:T+300000},{rules:'2'},{market:false},{venue:'Other'},{id:'other'}]){
  assert.throws(()=>S.validate({...src,...bad},p,x.symbol));
}
assert.throws(()=>S.validate(src,{...p,t1:111},x.symbol));
assert.throws(()=>S.validate(src,p,'BTCUSDT'));
ctx.historyData.ETHUSDT={'1m':rows.slice()};
const event={...x,detectedAt:T};
const original=S.make(event,false);
ctx.historyData.ETHUSDT['1m'].push([T,1,100000,1,1,1]);
assert.deepEqual(S.make(event,false),original);
console.log('Scenario symmetry, version, origin, tick, future isolation, guard and refusal checks OK');
