'use strict';
const test=require('node:test'), A=require('node:assert/strict'),{marks,tradeBars,validate,market,frames,next}=require('./structure.js');
const sample=[8,7,4,6,7,5,6,7,3,8,7,3,9,8,2,4].map((l,i)=>[i*60000,10,21-l,l,11]);
test('lows highs and delayed activation',()=>{
 const low=d=>marks(d,2).filter(m=>m.low).map(m=>m.tag);
 A.deepEqual(low(sample),['L','HL','LL','EQL']);
 A.deepEqual(marks(sample,2).filter(m=>!m.low).map(m=>m.tag),['H','LH','HH','EQH']);
 A.deepEqual(low(sample.slice(0,7)),['L']);
 A.deepEqual(low(sample.slice(0,8)),['L','HL']);
});
test('future is invisible for all widths and ties',()=>{
 for(const w of [1,2,3]){
  const rows=Array.from({length:205},(_,i)=>[i,4,(i*17%13)+6,(i*7%3)+1,5]);
  rows[5][3]=rows[6][3]=.5;
  for(let n=1;n<rows.length;n++)A.deepEqual(marks(rows.slice(0,n),w),marks(rows,w).filter(m=>m.confirm<n));
 }
});
test('no missing or incomplete candles',()=>{
 A.throws(()=>validate([sample[0],sample[2]],'1m'));
 A.throws(()=>validate([[0,1,2,3,4]],'1m'));
 A.equal(next(Date.UTC(2024,1,1),'1M'),Date.UTC(2024,2,1));
});
test('aggregate trades on real 15 and 30 second boundaries',()=>{
 const trades=[1,15000,20000,25000,30000,31000,45000,59999,60000].map((T,a)=>({a,T,p:String(10+a)}));
 A.deepEqual(tradeBars(trades,'15s',60100),[[15000,11,13,11,13],[30000,14,15,14,15],[45000,16,17,16,17]]);
 A.deepEqual(tradeBars(trades,'30s',60100),[[30000,14,17,14,17]]);
 A.throws(()=>tradeBars(trades.filter(x=>x.a!==2),'30s',60100))
});
test('11 timeframes · all closed, no crossover',async()=>{
 A.equal(Object.keys(frames).length,11);
 for(const f of Object.keys(frames)){
  let t=Date.UTC(2024,0,1),a=[];
  for(let i=0;i<62;i++){a.push([t,3,7,2,4,1,next(t,f)-1]);t=next(t,f)}
  const read=async p=>p==='time'?{serverTime:a[61][0]+1}:p.includes('aggTrades')?a.map((b,j)=>({T:b[0],p:'12',a:j})):a;
  const b=await market('BTCUSDT',f,read);
  A.equal(b.at(-1)[0],a[60][0]);A.equal(b.length,f.endsWith('s')?60:61)
 }
});
test('older page starts from exact ID, retries stop on a gap',async()=>{
 const a=Array.from({length:2000},(_,i)=>({T:i*500,a:i,p:'2'}));
 let calls=0;
 const read=async p=>p==='time'?{serverTime:1000000}:(++calls,p.includes('fromId=0')?a.slice(0,1000):a.slice(1000));
 const got=await market('BTCUSDT','15s',read);A.equal(calls,2);A.equal(got.length,65);
 await A.rejects(market('BTCUSDT','15s',async p=>p==='time'?{serverTime:1000000}:a.slice(1000)));
});
test('unconfirmed low stays separate, disappears on a lower low',()=>{
 const {waiting}=require('./structure.js');
 A.deepEqual(waiting(sample.slice(0,7),2),{i:5,p:5,have:1,need:2});
 A.equal(waiting(sample.slice(0,8),2),null);
 A.equal(waiting(sample.slice(0,7).concat([[0,5,7,1,4]]),2).i,7);
});
