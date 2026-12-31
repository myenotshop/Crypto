'use strict';
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const {createBridge}=require('./bridge_client.cjs');
const T=1800000000000,S='STRKUSDT',html=fs.readFileSync(__dirname+'/Enot-Radar.html','utf8');
function harness(){
 let t=T+300,drift=0,ws;const el={},frames=[],calls=[],acks=[];
 class Clock extends Date{static now(){return t+drift}}
 class Socket{constructor(){ws=this}send(){}close(){}}
 const observer=createBridge((kind,payload)=>{
   calls.push({kind,payload});
   if(kind==='select')return new Promise(resolve=>acks.push(()=>resolve({selection:'server-'+payload.localId})));
   return Promise.resolve({});
 },()=>({origin:T,mono:t-T}),()=>crypto.randomUUID());
 const c=vm.createContext({observer,crypto,document:{hidden:false,addEventListener(){},createElement:()=>({click(){}}),
  getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},
   getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}},Date:Clock,WebSocket:Socket,Blob,URL,
  performance:{now:()=>t-T,timeOrigin:T},requestAnimationFrame:f=>frames.push(f),setInterval(){},setTimeout(){},clearTimeout(){},AbortController});
 for(const [,src] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(src.replace('?installFocus():null',"?installFocus('fixture',observer):null"),c);
 let sym;function pick(s=S){sym=s;const row={T,c:Array(42).fill(100).concat(Array(8).fill(99))};
 c.input={T,now:t,local:t+drift,res:[[S,row],['SOLUSDT',row]]};vm.runInContext('snap=input;running=true',c);el.rows.onclick({target:{dataset:{focus:s}}});ws.onopen()}
 function send(ms,p){t=T+ms;ws.onmessage({data:JSON.stringify({e:'kline',E:t-1,s:sym,k:{t:T,T:T+59999,i:'1m',s:sym,x:false,c:String(p)}})})}
 function decide(ms){t=T+ms;return observer.decision(vm.runInContext('focusM1.binding()',c),{action:'pass'})}
 return {pick,send,decide,acks,calls,drift:x=>drift=x,at:x=>t=T+x,frame(){t+=16;for(const f of frames.splice(0))f()}};
}
const flush=()=>new Promise(r=>setImmediate(r));
test('selection before first event, decision without waiting for ack, original stamp frozen',async()=>{
 const h=harness();h.pick();A.equal(h.calls[0].kind,'select');A.equal(h.calls[0].payload.binding.through,0);
 h.send(500,112);h.frame();h.frame();
 await h.decide(700);A.deepEqual(h.calls.map(x=>x.kind),['select','decide']);
 const d=h.calls[1].payload;A.equal(d.transport,'pending');A.equal(d.selection,null);A.equal(d.mono,700);A.equal(d.through,1);
 h.acks[0]();await flush();A.equal(h.calls[2].kind,'observe');
 const e=h.calls[2].payload.event;A.equal(e.tick.received,500);A.equal(e.tick.frame,undefined);
 A.equal(h.calls[2].payload.localId,d.localId);
});
test('late acknowledgement never binds a different selected stream',async()=>{
 const h=harness();h.pick();h.send(500,112);h.at(700);h.pick('SOLUSDT');h.send(800,112);
 h.acks[1]();await flush();await h.decide(900);h.acks[0]();await flush();
 const [,s2]=h.calls.filter(x=>x.kind==='select'),d=h.calls.find(x=>x.kind==='decide').payload;
 A.equal(d.localId,s2.payload.localId);A.equal(d.binding.symbol,'SOLUSDT');
 const old=h.calls.filter(x=>x.kind==='observe'&&x.payload.event.symbol===S);
 A.equal(old.length,2);A.ok(old.every(x=>x.payload.localId!==d.localId));
});
test('wall clock change does not rewrite browser decision monotonic value',async()=>{
 const h=harness();h.pick();h.acks[0]();await flush();h.send(500,112);h.drift(-10000);
 await h.decide(700);A.equal(h.calls.find(x=>x.kind==='decide').payload.mono,700);
});
test('failed selection acknowledgement cannot become eligible evidence',async()=>{
 const calls=[];let reject;
 const mark={binding:{source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0},origin:T,mono:1};
 const b=createBridge((kind,payload)=>{calls.push({kind,payload});if(kind==='select')return new Promise((_,r)=>reject=r);return {}},()=>({origin:T,mono:10}),()=>crypto.randomUUID());
 b.select(mark);b.event({...mark.binding,seq:1});reject(Error('lost'));await flush();
 b.event({...mark.binding,seq:2});await b.decision({...mark.binding,through:2},{action:'pass'});
 A.deepEqual(calls.map(x=>x.kind),['select','decide']);A.equal(calls[1].payload.transport,'failed');A.equal(calls[1].payload.selection,null);
});
test('overflow keeps first 500 and moves only the cursor, late ack still delivers them',async()=>{
 const calls=[];let ack;const mark={binding:{source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0},origin:T,mono:1};
 const b=createBridge((kind,payload)=>{calls.push({kind,payload});if(kind==='select')return new Promise(r=>ack=r);return {}},()=>({origin:T,mono:10}),()=>crypto.randomUUID());
 b.select(mark);
 for(let i=1;i<=500;i++)b.event({...mark.binding,seq:i});
 for(let i=501;i<=5000;i++)b.event({...mark.binding,seq:i});
 ack({selection:'late'});await flush();await b.decision({...mark.binding,through:1},{action:'pass'});
 const seqs=calls.filter(x=>x.kind==='observe').map(x=>x.payload.event.seq),d=calls.at(-1).payload;
 A.equal(seqs.length,500);A.equal(seqs.at(-1),500);A.equal(d.selection,'late');A.equal(d.through,5000);
});
test('click contains only receipts already returned, never an ack received while HTTP decision waits',async()=>{
 const calls=[],acks=[];const mark={binding:{source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0},origin:T,mono:1};
 const b=createBridge((kind,payload)=>{calls.push({kind,payload});if(kind==='select')return {selection:'s'};if(kind==='observe')return new Promise(r=>acks.push(()=>r({seq:payload.event.seq,token:String(payload.event.seq).repeat(64)})));return {}},()=>({origin:T,mono:10}),()=>crypto.randomUUID());
 b.select(mark);await flush();b.event({...mark.binding,seq:1});b.event({...mark.binding,seq:2});
 acks[0]();await flush();await b.decision({...mark.binding,through:2},{action:'pass'});
 acks[1]();await flush();await b.decision({...mark.binding,through:2},{action:'pass'});
 const [first,second]=calls.filter(c=>c.kind==='decide');
 A.deepEqual(first.payload.client_acks,{'1':'1'.repeat(64)});
 A.deepEqual(second.payload.client_acks,{'1':'1'.repeat(64),'2':'2'.repeat(64)});
});
