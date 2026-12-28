'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const F=require('./focus.js'),T=1800000000000,S='STRKUSDT';
const base=()=>({T,c:Array(42).fill(100).concat(Array(8).fill(99))});
function msg(v,t=1000,closed=false,bar=T,s=S){
 return {e:'kline',s,E:bar+t,k:{t:bar,T:bar+59999,x:closed,s,i:'1m',c:String(v)}};
}
const make=()=>F.model(S,base());
function send(m,...args){const d=msg(...args);return m.ingest(d,d.E+24)}
const states=u=>u.events.map(e=>e.status);
test('preliminary up then cancellation at close without mutating history',()=>{
 const b=base(),m=F.model(S,b);
 assert.deepEqual(states(send(m,112)),['early']);
 for(let i=10000;i<=50000;i+=10000)assert.deepEqual(states(send(m,112,i)),[]);
 assert.deepEqual(states(send(m,98,59999,true)),['cancelled']);
 assert.equal(m.bar,T+60000);assert.deepEqual(b,base());
});
test('same close confirms only once',()=>{
 const m=make();send(m,112,53000);const end=send(m,112,60000,true);
 assert.deepEqual(states(end),['confirmed']);assert.equal(end.uncertain,true);
 assert.equal(send(m,112,60000,true),null);
 assert.deepEqual(states(send(m,112,1000,false,T+60000)),[]);
});
test('opposite direction',()=>{
 const b=base();b.c=b.c.map(x=>200-x);
 const m=F.model(S,b);assert.equal(send(m,88).events[0].dir,-1);
 assert.deepEqual(states(send(m,101,1200)),['cancelled']);
});
test('closed-only input never fabricates a preliminary event',()=>{
 const end=send(make(),112,60000,true);
 assert.deepEqual(states(end),['partial','closeOnly']);
});
test('no crossing at equality',()=>{
 const m=F.model(S,{T,c:Array(50).fill(0.1)});
 assert.deepEqual(states(send(m,0.1)),[]);
});
test('within a bar repeated crossings and duplicate updates',()=>{
 const m=make();send(m,112);assert.equal(send(m,112),null);
 assert.deepEqual(states(send(m,99,1200)),['cancelled']);
 assert.deepEqual(states(send(m,112,1300)),['early']);
 assert.deepEqual(states(send(m,113,1400)),[]);
});
test('crossed without final row, no inferred cancellation',()=>{
 const m=make();send(m,112);
 assert.deepEqual(states(send(m,98,300,false,T+60000)),['unknown']);
 assert.equal(send(m,112,60000,true),null);
});
test('out of order, conflicting or stale data gives unknown',()=>{
 for(const d of [msg(110,500),msg(99,1000),msg(112,1200,true),msg(-10,1300)]){
   const m=make();send(m,112);assert.deepEqual(states(m.ingest(d,T+2000)),['unknown']);
 }
 assert.equal(make().ingest(msg(112),T+12000).bad,true);
 const m=make();send(m,112,60000,true);
 assert.equal(send(m,99,60000,true).bad,true);
});
test('wrong market and wrong interval ignored',()=>{
 const m=make(),d=msg(112);d.k.i='5m';
 assert.equal(m.ingest(d,T),null);assert.equal(send(m,112,1000,false,T,'SOLUSDT'),null);
 assert.equal(m.pending,0);
});
test('bad base cannot start stream',()=>{
 for(const b of [{T,c:[1]},{T:T+1,c:base().c},{T,c:Array(50).fill(NaN)}])
   assert.throws(()=>F.model(S,b));
});
test('loss detected between early and close',()=>{
 const m=make();send(m,112);assert.deepEqual(states(send(m,98,60000,true)),['partial','unknown']);
});
test('nearest-rank statistics',()=>{
 const a=Array.from({length:100},(_,i)=>100-i);
 assert.equal(F.quantile(a,.95),95);assert.equal(F.quantile(a,.99),99);assert.equal(F.quantile([],.95),null);
});
test('synthetic frames, supersession, hidden tab, stop and rolling window',()=>{
 let now=0,visible=true,report;const queue=[];
 const meter=F.meter(f=>queue.push(f),()=>now,()=>visible,s=>report=s);
 const tick=()=>{const t={received:now};meter.submit(t,()=>{});return t};
 const frame=ms=>{now+=ms;for(const f of queue.splice(0))f()};
 const lost=tick(),fresh=tick();frame(8);frame(15);assert.equal(lost.frame,null);assert.equal(fresh.frameMs,23);
 const hidden=tick();frame(1);visible=false;frame(1);assert.equal(hidden.frame,null);visible=true;
 const stopped=tick();meter.cancel();frame(1);assert.equal(stopped.frame,null);
 for(let i=1;i<=500;i++){tick();frame(8);frame(i%100+1)}
 assert.deepEqual(report,{n:500,p95:103,p99:107,discarded:3});
});
function harness(){
 const elements={},connections=[],queue=[],timeouts=new Map();let id=0,now=T+2000,frames=0;
 class WS{constructor(){connections.push(this)}send(s){this.sent=JSON.parse(s)}close(){this.closed=true}}
 const doc={hidden:false,addEventListener(){},getElementById(k){
   return elements[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},
     getContext:()=>({clearRect(){frames++},beginPath(){},moveTo(){},lineTo(){},stroke(){},arc(){},fill(){}})};
 }};
 class Clock extends Date{static now(){return now}}
 const ctx=vm.createContext({crypto:require("node:crypto"),document:doc,WebSocket:WS,Date:Clock,URL,AbortController,
   requestAnimationFrame:f=>queue.push(f),performance:{now:()=>now-T,timeOrigin:T},
   setInterval(){},setTimeout(f){timeouts.set(++id,f);return id},clearTimeout(k){timeouts.delete(k)}});
 const html=fs.readFileSync(path.join(__dirname,'Enot-Radar.html'),'utf8');
 const run=s=>vm.runInContext(s,ctx);
 for(const [,src] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))run(src);
 const snapshot={T,local:T+2000,now:T+2000,res:[[S,base()],['SOLUSDT',base()]]};
 ctx.input=snapshot;run('snap=input;running=true');
 return {run,connections,elements,doc,timeouts,get frames(){return frames},
   pick:(s=S)=>elements.rows.onclick({target:{dataset:{focus:s}}}),
   frame:()=>{now+=16;for(const f of queue.splice(0))f()}};
}
test('generated app draws active pair before next scan and does not change paper journal',()=>{
 const h=harness();h.pick();const s=h.connections[0];s.onopen();
 assert.deepEqual(s.sent.params,['strkusdt@kline_1m']);
 const before=h.elements.paperRows.innerHTML;
 s.onmessage({data:JSON.stringify(msg(112))});h.frame();h.frame();
 assert.equal(h.frames,1);assert.match(h.elements.focusLog.textContent,/Предварительно/);
 assert.match(h.elements.focusSpeed.textContent,/p95 32,0/);
 assert.equal(h.elements.paperRows.innerHTML,before);
 h.run("stop('pause')");assert.ok(s.closed);assert.match(h.elements.focusLog.textContent,/неизвестен/);
});
test('pair switch detaches old callbacks and ignores old pending frame',()=>{
 const h=harness();h.pick();const s=h.connections[0],deliver=s.onmessage;
 deliver({data:JSON.stringify(msg(112))});h.pick('SOLUSDT');
 deliver({data:JSON.stringify(msg(98,1500))});h.frame();h.frame();
 assert.ok(s.closed);assert.equal(h.frames,0);assert.match(h.elements.focusText.textContent,/SOLUSDT/);
 assert.equal(h.timeouts.size,1);
});
test('timeout, bad data and disconnect stop the stream',()=>{
 for(const cause of ['timeout','bad','close']){
   const h=harness();h.pick();const s=h.connections[0];
   if(cause==='timeout')[...h.timeouts.values()][0]();
   if(cause==='bad')s.onmessage({data:'{'});
   if(cause==='close')s.onclose();
   assert.ok(s.closed);assert.equal(h.timeouts.size,0);assert.match(h.elements.focusLog.textContent,/неизвестен/);
 }
});
test('missing, stopped, stale and hidden pairs never connect',()=>{
 const h=harness();h.pick('NONEUSDT');h.run('running=false');h.pick();
 h.run('running=true');h.doc.hidden=true;h.pick();h.doc.hidden=false;h.run('snap.now+=60000');h.pick();
 assert.equal(h.connections.length,0);
});
test('boundary exchange event time may be shared by adjacent bars',()=>{
 const m=make();send(m,112,60000,true);
 const first=send(m,100,0,false,T+60000);assert.equal(first.bar,T+60000);assert.ok(!first.bad);
});
test('late selection preserves a subsequent observed cancellation',()=>{
 const m=make();assert.deepEqual(states(send(m,112,54000)),['partial','early']);
 assert.deepEqual(states(send(m,98,60000,true)),['cancelled']);
});
test('a hole between matching prices cannot prove the same signal survived',()=>{
 const m=make();send(m,112);
 assert.deepEqual(states(send(m,112,60000,true)),['partial','unknown','closeOnly']);
});
test('new tab, reload and repeated selection have separate identities',()=>{
 const a=harness(),b=harness();a.pick();b.pick();
 const active=h=>h.run('focusM1.binding()');
 const first=active(a);
 assert.equal(first.mode,'shadow');assert.equal(first.stream,1);assert.equal(first.through,0);
 assert.notEqual(active(b).tab,first.tab);
 a.connections[0].onmessage({data:JSON.stringify(msg(112))});
 assert.equal(active(a).through,1);
 a.pick();assert.equal(active(a).tab,first.tab);assert.equal(active(a).stream,2);
 assert.equal(active(a).through,2);
 a.run("focusM1.stop()");assert.equal(active(a),null);
});
