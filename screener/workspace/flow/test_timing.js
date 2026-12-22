'use strict';
const assert=require('node:assert/strict'), Tape=require('./model'), start=require('./feed');
const now=1797972250123, symbol='ETHUSDT';
const s=Tape.session(symbol);
const tick=(a,t,lag=300)=>({s:symbol,e:'aggTrade',a,T:t-10,E:t,p:'4',q:'3',m:false});
function put(a,received,lag=300){return s.trade(tick(a,received-lag),received)}
assert.equal(s.calibrate(now,now,now-1),false);
s.calibrate(now+1500,now,now+3000);
put(1,now);put(2,now+10);put(2,now+10);put(3,now+20,500);
let v=s.frame(now+3000);assert(!v.timing.reliable);assert.equal(v.timing.median,null);assert.equal(v.timing.samples,3);
s.calibrate(now+50,now,now+300);
v=s.frame(now+3100);
assert.deepEqual([v.timing.median,v.timing.p95,v.timing.uncertainty],[200,400,150]);
put(5,now+4000);
assert(s.frame(now+4001).disrupted);
put(6,now+63000);assert(!s.frame(now+63000).complete);
put(7,now+64200);v=s.frame(now+64200);
assert(v.complete&&!v.disrupted&&v.gaps===1);
assert(!s.frame(now+76000).complete);
s.reject(now+76000);put(8,now+76001);assert(!s.frame(now+76001).complete);
assert(!s.frame(now+121000).timing.reliable);
const w=Tape.session(symbol);
for(let i=0;i<3;i++)w.trade(tick(100+i,now-60000+9+i),now-59800);
assert.equal(w.frame(now).count,1);assert.equal(w.frame(now).delta,12);
const rest=Tape.session(symbol);
rest.trade({...tick(0,now),rest:true},now);
assert.equal(rest.frame(now).timing.samples,0);
const pending=[];let socket;
const client=start(symbol,{WebSocket:class{constructor(){socket=this}close(){}},
 fetch:(url,opts)=>{pending.push(opts.signal);return new Promise(()=>{})}},Tape);
try{
 socket.onmessage({data:'?'});
 socket.onmessage({data:JSON.stringify(tick(10,Date.now()))});
 const view=client.frame();assert(view.disrupted&&view.invalid===1&&!view.tapeError);
 assert.equal(pending.length,2);
}finally{client.close()}
assert(pending.every(s=>s.aborted));
console.log('OK · clock uncertainty and expiry, quantiles, REST exclusion, gap recovery, stale data, 60s boundary, shutdown');
