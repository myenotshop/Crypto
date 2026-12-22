'use strict';
// Only a local simulated clock. Keep the socket OPEN and stop sending messages.
const {test}=require('node:test'),assert=require('node:assert/strict');
const model=require('./model'),start=require('./feed');
test('silent OPEN stream: stale at >10 s, REST at 25 s and shutdown',async t=>{
 const epoch=1797973200000,symbol='ETHUSDT';
 t.mock.timers.enable({apis:['Date','setInterval','setTimeout'],now:epoch});
 let socket,asks=0,seq=0;
 const state=model.session(symbol);
 const io={WebSocket:class{constructor(){socket=this;this.readyState=1}close(){this.readyState=2}},
   fetch:async url=>{
     const now=Date.now();
     if(url.includes('aggTrades'))asks++;
     const data=url.includes('aggTrades')?[{a:++seq,p:3,q:5,T:now,m:false}]:
       url.includes('openInterest')?{symbol,time:now,openInterest:20}:{serverTime:now};
     return {ok:true,json:async()=>data};
   }};
 const f=start(symbol,io,{session:()=>state});
 const wait=async ms=>{t.mock.timers.tick(ms);await new Promise(r=>setImmediate(r))};
 const send=()=>socket.onmessage({data:JSON.stringify({e:'aggTrade',s:symbol,a:++seq,T:Date.now(),E:Date.now(),q:5,p:3,m:false})});
 try{
   await wait(0);send();
   for(let i=0;i<61;i++){await wait(1000);send()}
   assert(f.frame().complete);assert(!f.frame().stale);
   await wait(10000);assert(f.frame().complete);
   await wait(1);assert.equal(f.frame().channel,'open');assert(f.frame().stale&&!f.frame().complete);
   await wait(14998);assert.equal(asks,0);
   await wait(1);assert.equal(asks,1);assert.equal(f.frame().channel,'rest');
   assert(!f.frame().complete&&!f.frame().stale);assert.equal(socket.readyState,2);
   await wait(10000);assert.equal(asks,2);assert(!f.frame().complete);
 }finally{f.close()}
 await wait(20000);assert.equal(asks,2);assert.equal(f.frame().channel,'stopped');
});
