'use strict';
// HQ-LINK-10-GATE-QA. Receipts come from the real Python Ledger over loopback HTTP, then are falsified.
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),{spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),crypto=require('node:crypto');
const {createOutbox,verifyReceipt}=require('./outbox.cjs'),{createBridge}=require('./bridge_client.cjs'),{createTransport}=require('./transport.cjs');
const T=1800000000000;let proc,url,dir;
before(async()=>{dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-receipt-'));proc=spawn('python3',['-B',path.join(__dirname,'../../tools/brain02/integration_app.py'),path.join(dir,'x.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
 url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('exit',c=>no(Error('exit '+c)))})});
after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
let stream=0;
async function card({n=3,lose=[],select=true,stop=false,tamper}={}){
 let now=1;const wire=createTransport((u,o)=>fetch(url+u,o),{pause:1}),all=[];
 const send=(k,p)=>{const r=k==='select'&&!select||k==='observe'&&lose.includes(p.event.seq)?Promise.reject(Error('lost')):wire(k,p);all.push(r.catch(()=>{}));return r};
 const b=createBridge(send,()=>({origin:T,mono:now}),()=>crypto.randomUUID()),binding={source:'binance-usdm-focus-m1',mode:'fixture',tab:'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',stream:++stream,symbol:'SOLUSDT',through:0};
 b.select({binding,origin:T,mono:now});await Promise.all(all);await new Promise(setImmediate);
 for(let i=1;i<=n;i++){const {through,...id}=binding;b.event({...id,seq:i,tick:{origin:T,received:++now}});if(i%200===0){await Promise.all(all);await new Promise(setImmediate)}}
 await Promise.all(all);await new Promise(setImmediate);now+=10;
 let raw=b.prepare(stop?b.lastBinding():binding,{action:'pass'});if(tamper){const p=JSON.parse(raw);tamper(p);raw=JSON.stringify(p)}
 return {raw,good:JSON.parse(JSON.stringify(await b.submit(raw)))};
}
const copy=x=>JSON.parse(JSON.stringify(x)),refuse=(raw,good,edits)=>{verifyReceipt(raw,good);for(const [k,f] of Object.entries(edits)){const r=copy(good);f(r);A.throws(()=>verifyReceipt(raw,r),undefined,k)}};
test('honest receipts of every shape are accepted',async()=>{
 const seen=[];for(const o of [{n:0},{},{lose:[2]},{select:false},{stop:true},{n:501},{n:700,select:false},{tamper:p=>{p.through--;delete p.client_acks[3]}},{tamper:p=>{delete p.client_acks[2]}},{tamper:p=>{p.client_acks[2]='0'.repeat(64)}}]){const {raw,good}=await card(o);verifyReceipt(raw,good);seen.push([good.coverage,good.evidence.length,good.flags.join('+'),[...new Set(good.missing.map(m=>m.reason))].join('+')].join(' '))}
 A.deepEqual(seen,['empty 0  ','observed_only 3  ','partial 2 transport_incomplete missing','partial 0 selection_unknown selection_unknown','partial 3 stream_stopped ','partial 500 window_overflow ','partial 0 selection_unknown+window_overflow selection_unknown','partial 2  cursor_conflict','partial 2  client_ack_unknown','partial 2  client_ack_invalid']);
});
test('false observed_only, numbers and evidence are refused',async()=>{
 const {raw,good}=await card();
 refuse(raw,good,{empty:r=>r.evidence=[],'coverage empty':r=>r.coverage='empty','coverage partial':r=>r.coverage='partial',short:r=>r.evidence.pop(),foreign:r=>r.evidence[0].seq=999,'event number':r=>r.evidence[0].event.seq=2,duplicate:r=>r.evidence[1]=r.evidence[0],
  pair:r=>r.evidence[0].event.symbol='STRKUSDT',stream:r=>r.evidence[0].event.stream=0,origin:r=>r.evidence[0].event.tick.origin++,late:r=>r.evidence[0].event.tick.received=r.evidence[0].browser_received=1e6,failed:r=>r.failed_sequences=[1],'no failed':r=>delete r.failed_sequences,string:r=>r.evidence[0].seq='1',null:r=>r.evidence[0]=null,
  flag:r=>{r.flags=['stream_stopped'];r.coverage='partial'},unknown:r=>{r.flags=['zzz'];r.coverage='partial'},overflow:r=>{r.flags=['window_overflow'];r.coverage='partial'},untracked:r=>r.untracked={from:4,to:4},
  'acked but unknown':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'client_ack_unknown'}];r.coverage='partial'},'odd reason':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'x'}];r.coverage='partial'},'conflict inside':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'cursor_conflict'}];r.coverage='partial'}});
});
test('lost packet cannot become observed_only',async()=>{
 const {raw,good}=await card({lose:[2]});A.deepEqual(good.failed_sequences,[2]);
 refuse(raw,good,{hidden:r=>{r.missing=[];r.flags=[];r.coverage='observed_only'},'hidden flag':r=>r.flags=[],numbers:r=>r.failed_sequences=[1],cleared:r=>r.failed_sequences=[],
  invented:r=>{r.evidence.splice(1,0,{...copy(r.evidence[0]),seq:2,event:{...r.evidence[0].event,seq:2}});r.missing=[]}});
});
test('unknown selection cannot gain evidence',async()=>{
 const {raw,good}=await card({select:false}),other=await card();
 refuse(raw,good,{evidence:r=>{r.evidence=other.good.evidence;r.missing=[]},flag:r=>r.flags=[],reason:r=>r.missing[0].reason='missing'});
});
test('overflow receipt must name the exact tail',async()=>{
 const {raw,good}=await card({n:900});A.deepEqual(good.untracked,{from:501,to:900});A.equal(good.evidence.length,500);
 refuse(raw,good,{complete:r=>{r.flags=[];r.coverage='observed_only';delete r.untracked},flag:r=>r.flags=[],tail:r=>delete r.untracked,to:r=>r.untracked.to=899,from:r=>r.untracked.from=502,extra:r=>r.untracked.x=1});
});
test('refused receipt keeps the exact card, honest retry clears it',async()=>{
 const {raw,good}=await card(),m=new Map(),box=createOutbox({get length(){return m.size},key:i=>[...m.keys()][i],getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)});
 await A.rejects(box.replay(raw,async()=>({...good,evidence:[]})),/противоречит/);A.equal(box.list()[0].raw,raw);
 await box.replay(raw,async()=>good);A.equal(box.list().length,0);
});
test('bridge memory and request stay bounded after a million events',()=>{
 let sent=0;const b=createBridge(()=>{sent++;return new Promise(()=>{})},()=>({origin:1,mono:9}),()=>'u'),x={source:'x',mode:'fixture',tab:'t',stream:1,symbol:'S',through:0};
 b.select({binding:x,origin:1,mono:1});for(let i=1;i<=1e6;i++)b.event({...x,seq:i});
 const raw=b.prepare(x,{action:'pass'});A.equal(JSON.parse(raw).through,1e6);A.ok(raw.length<500);A.equal(sent,1);
});

test('receipt must be consistent with browser times, epoch and window bounds',async()=>{
 const {raw,good}=await card();
 refuse(raw,good,{
  'null time':r=>r.evidence[0].event.tick.received=r.evidence[0].browser_received=null,
  'negative time':r=>r.evidence[0].event.tick.received=r.evidence[0].browser_received=-1,
  'fake restart with evidence':r=>{r.flags=['server_restart'];r.coverage='partial'},
  'out of window conflict':r=>{r.missing=[{seq:501,reason:'cursor_conflict'}];r.coverage='partial'},
  'inherited property is no flag':r=>{r.flags=['constructor'];r.coverage='partial'}
 });
});
