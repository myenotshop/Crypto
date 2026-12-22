'use strict';
const assert=require('node:assert/strict'),model=require('./model'),start=require('./feed');
const symbol='ETHUSDT',now=Date.now();
let socket,requests=0;
const state=model.session(symbol);
state.calibrate(now,now-20,now+20);
const io={WebSocket:class{constructor(){this.readyState=0;socket=this}close(){this.readyState=2}},
 fetch:(url,opts)=>{
   if(url.includes('aggTrades')){requests++;return Promise.resolve({ok:true,json:async()=>[{a:3,p:'3',q:'5',T:now,m:false}]})}
   return new Promise(()=>{});
 }};
(async()=>{
 const client=start(symbol,io,{session:()=>state});
 const frame=()=>client.frame(now+50);
 const trade=a=>socket.onmessage({data:JSON.stringify({e:'aggTrade',s:symbol,E:now,T:now,p:'3',q:'5',a,m:false})});
 try{
  assert.equal(frame().channel,'connecting');
  socket.readyState=1;
  state.trade({e:'aggTrade',s:symbol,E:now-61000,T:now-61000,p:1,q:1,a:1,m:false},now-61000);
  trade(2);assert(frame().complete);
  assert(!client.frame(now+11000).complete);
  socket.close();
  assert.equal(frame().channel,'closing');assert(!frame().complete&&frame().stale);
  assert(!client.frame(now+2300).complete);
  socket.readyState=3;socket.onclose();socket.onerror();
  await new Promise(r=>setImmediate(r));
  assert.equal(requests,1);assert.equal(frame().channel,'rest');
  assert.equal(frame().latest.id,3);assert(!frame().complete);
  trade(4);assert.equal(frame().latest.id,3);
 }finally{client.close()}
 assert.equal(frame().channel,'stopped');assert(!frame().complete);
 console.log('PASS OPEN > CLOSING > REST > stopped, delayed close event, duplicate errors, late events');
})().catch(e=>{console.error(e);process.exitCode=1});
