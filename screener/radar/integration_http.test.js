'use strict';
const {test}=require('node:test'),A=require('node:assert/strict'),{spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const {createBridge}=require('./bridge_client.cjs'),{createTransport}=require('./transport.cjs'),{cardController}=require('./bridge_form.js');
test('generated radar row handler -> real loopback HTTP -> SQLite -> history with frozen card',async t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-http-'));
 const proc=spawn('python3',['-B',path.join(process.env.BRAIN_FIXTURE||path.join(__dirname,'../../tools/brain02'),'integration_app.py'),path.join(dir,'x.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
 t.after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
 const url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('error',no);proc.once('exit',code=>no(Error('exit '+code)))});
 const html=await(await fetch(url)).text();let now=1800000000300,ws;const T=1800000000000,S='STRKUSDT',el={},frames=[];
 const transport=createTransport((u,o)=>fetch(url+u,o),{pause:1});
 const pending=[];const observer=createBridge((kind,payload)=>{const p=transport(kind,payload);pending.push(p);return p},()=>({origin:T,mono:now-T}),()=>crypto.randomUUID());
 class Clock extends Date{static now(){return now}}
 class Socket{constructor(){ws=this}send(){}close(){}}
 const c=vm.createContext({observer,crypto,document:{hidden:false,addEventListener(){},createElement:()=>({click(){}}),getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}},Date:Clock,WebSocket:Socket,Blob,URL,performance:{timeOrigin:T,now:()=>now-T},requestAnimationFrame:f=>frames.push(f),setInterval(){},setTimeout(){},clearTimeout(){},AbortController});
 for(const [,src] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(src,c);
 c.input={T,now,local:now,res:[[S,{T,c:Array(42).fill(100).concat(Array(8).fill(99))}]]};vm.runInContext('snap=input;running=true',c);
 el.rows.onclick({target:{dataset:{focus:S}}});ws.onopen();
 await pending[0];await new Promise(r=>setImmediate(r));
 now=T+500;ws.onmessage({data:JSON.stringify({e:'kline',E:now-1,s:S,k:{t:T,T:T+59999,i:'1m',s:S,x:false,c:'112'}})});
 await pending[1];await new Promise(r=>setImmediate(r));
 now=T+700;const controller=cardController(observer,()=>vm.runInContext('focusM1.binding()',c),()=>{});
 const d=await controller.submit({action:'pass',reason:'fixture'});A.equal(d.coverage,'observed_only');A.equal(d.evidence.length,1);A.equal(d.fields.reason,'fixture');
 await controller.submit({action:'idea'});const history=await(await fetch(url+'/api/bridge/history')).json();A.deepEqual(history,[d]);
});
