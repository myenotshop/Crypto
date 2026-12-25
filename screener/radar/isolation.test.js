'use strict';
const {test}=require('node:test'),A=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const crypto=require('node:crypto'),{spawn}=require('node:child_process');
async function fixture(t){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-page-'));
 const proc=spawn('python3',['-B',path.resolve(__dirname,'../../tools/brain02/integration_app.py'),
    path.join(dir,'events.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
 t.after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
 const url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('error',no);proc.once('exit',no)});
 A.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
 const response=await fetch(url),html=await response.text(),scripts=[];
 for(const [,src,body] of html.matchAll(/<script(?: src="\/([\w.]+)")?>([\s\S]*?)<\/script>/g)){
   const code=src?await (await fetch(url+'/'+src)).text():body;
   scripts.push({src,code});
 }
 return {html,scripts,url};
}
function loadPage(scripts,omit=[],extra={}){
 const els={},listeners={},reads=[],writes=[],calls=[],errors=[],external=[],files=[];
 const get=id=>els[id]??={id,hidden:false,style:{},children:[],value:'',classList:{toggle(){},add(){},remove(){}},
   replaceChildren(){this.children=[]},addEventListener(){},append(b){this.children.push(b)},prepend(b){this.children.unshift(b)},
   checkValidity:()=>true,getContext:()=>new Proxy({},{get:()=>()=>{}})};
 get('fixtureRoot').hidden=get('fixtureRoot').inert=true;
 get('testCard').elements=Object.fromEntries('action style reason needs side trigger cancel target minutes'.split(' ').map(n=>[n,get(n)]));
 const data=new Map([['enot-radar-watch-v1','["MARKWATCHUSDT"]'],['enot-paper-v1','{"v":1,"last":0,"log":[]}']]);
 const localStorage={get length(){return data.size},key:i=>[...data.keys()][i]??null,
   getItem:k=>{reads.push(k);return data.get(k)??null},setItem(k,v){writes.push([k,v]);data.set(k,v)},removeItem(k){writes.push([k,null]);data.delete(k)}};
 const ctx=vm.createContext({crypto,localStorage,performance,AbortSignal,AbortController,Blob,
   addEventListener(n,f){listeners[n]=f},setInterval(){},setTimeout(){},clearTimeout(){},requestAnimationFrame:fn=>fn(),
   WebSocket:class{constructor(url){external.push(url);throw Error('external socket')}},
   URL:{createObjectURL(blob){files.push(blob);return 'local'},revokeObjectURL(){}},
   document:{hidden:false,body:get('body'),addEventListener(){},getElementById:get,querySelectorAll:()=>[],
     createElement:tag=>({style:{},click(){files.push(this.download)}})},
   fetch:async (url,opts={})=>{
     if(!url.startsWith('/api/bridge/')){external.push(url);throw Error('external fetch')}
     calls.push([url,opts.method||'GET']);
     return {ok:true,json:async()=>({selection:'test',rows:[],skipped:0,total:0})};
   },...extra});
 ctx.window=ctx;
 for(const {src,code} of scripts){
   if(omit.includes(src))continue;
   try{vm.runInContext(code,ctx)}catch(e){errors.push(String(e))}
 }
 const before=get('fixtureRoot').hidden;
 try{listeners.DOMContentLoaded?.()}catch(e){errors.push(String(e))}
 return {get,els,reads,writes,calls,errors,before,external,files,ctx};
}

test('only the labelled closed fixture is delivered, with no market controls or stores',async t=>{
 const {html,scripts}=await fixture(t),first=html.split('<script')[0];
 A.match(first,/<title>[^<]*синтетика/);A.match(first,/Активная пара · M1 · синтетика/);
 A.match(first,/<main id="fixtureRoot" hidden inert>/);
 A.doesNotMatch(html,/enot-radar-|enot-paper-|Запустить радар|Binance Futures|id="edit"|id="paperFile"|digash.live/);
 const names=scripts.map(x=>x.src).filter(Boolean);
 A.deepEqual(names,['bridge_client.cjs','transport.cjs','outbox.cjs','bridge_form.js']);
 for(let mask=1;mask<16;mask++){
   const p=loadPage(scripts,names.filter((_,i)=>mask&(1<<i)));
   A.deepEqual(p.errors,[]);
   A.ok(p.before&&p.get('fixtureRoot').hidden&&p.get('fixtureRoot').inert);
   A.equal(p.get('testCard').onsubmit,undefined);
   A.deepEqual([p.reads,p.writes,p.calls,p.external],[[],[],[],[]]);
 }
});
test('missing inline module or failure while attaching controls never opens the form',async t=>{
 const {scripts}=await fixture(t);
 const absent=loadPage(scripts,[undefined]);
 A.ok(absent.get('fixtureRoot').hidden&&absent.get('fixtureRoot').inert);
 A.deepEqual(absent.calls,[]);
 const broken=loadPage(scripts.map(s=>s.src==='bridge_form.js'?
   {...s,code:s.code.replace('form.onsubmit=e=>',"throw Error('test init failure');form.onsubmit=e=>")}:s));
 A.match(broken.errors[0],/test init failure/);
 A.ok(broken.get('fixtureRoot').hidden&&broken.get('fixtureRoot').inert);
 A.deepEqual([broken.writes,broken.calls,broken.external],[[],[],[]]);
});
test('real local page, synthetic feed, labelled export, card and paper plan share no market storage',async t=>{
 const {url,scripts}=await fixture(t);
 const tasks=[],requests=[];
 const local=(u,o={})=>{
   A.match(u,/^\/api\/bridge\//);
   requests.push([u,o.method||'GET']);
   const req=fetch(url+u,{...o,redirect:'error'});tasks.push(req);return req;
 };
 const p=loadPage(scripts,[],{fetch:local,navigator:{locks:{request:(_,fn)=>fn()}}});
 A.deepEqual(p.errors,[]);A.ok(p.before);A.equal(p.get('fixtureRoot').hidden,false);
 A.equal(p.get('fixtureRoot').inert,false);A.equal(typeof p.get('testCard').onsubmit,'function');
 A.deepEqual(p.reads,[]);A.deepEqual(p.writes,[]);
 p.get('testA').onclick();p.get('testTick').onclick();
 A.match(p.get('focusText').textContent,/STRKUSDT.*112/);
 p.get('focusExport').onclick();
 A.equal(p.files[1],'enot-fixture-m1-events.json');
 const doc=JSON.parse(await p.files[0].text());
 A.equal(doc.mode,'fixture');A.equal(doc.synthetic,true);A.equal(doc.training_eligible,false);
 A.ok(doc.events.length&&doc.events.every(e=>e.mode==='fixture'));
 p.get('action').value='pass';p.get('style').value='scalp';p.get('reason').value='fixture';
 let prevented=false;p.get('testCard').onsubmit({preventDefault(){prevented=true}});
 A.ok(prevented);
 for(let i=0;i<100&&!p.get('testResult').textContent?.includes('"id"');i++)await new Promise(r=>setTimeout(r,20));
 A.match(p.get('testResult').textContent,/"id"/);
 await p.get('fixtureLong').onclick();
 A.match(p.get('fixturePaperReport').textContent,/План сохранён/);
 await Promise.all(tasks);
 const history=await (await local('/api/bridge/history')).json();
 A.equal(history.length,1);A.equal(history[0].binding.mode,'fixture');
 A.equal(requests.filter(([u])=>u.endsWith('/decide')).length,1);
 A.ok(p.writes.length&&p.writes.every(([k])=>k.startsWith('enot.fixture.')));
 A.ok(p.reads.every(k=>k.startsWith('enot.fixture.')));
 A.deepEqual(p.external,[]);
});
