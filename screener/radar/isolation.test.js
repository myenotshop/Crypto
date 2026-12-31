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
 return {get,els,reads,writes,calls,errors,before,external,files,ctx,listeners};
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

async function decisionScenario(t,two=false){
 const {url,scripts}=await fixture(t);
 let now=1000,acks=0,selected=0;
 const T=1800000000000,raf=[];
 const pause=()=>new Promise(r=>setTimeout(r,5));
 async function until(check){
   for(let i=0;i<400;i++){if(check())return;await pause()}
   throw Error('local fixture timeout');
 }
 class Clock extends Date{static now(){return T+now}}
 const local=async(u,o={})=>{
   A.match(u,/^\/api\/bridge\//);
   const r=await fetch(url+u,{...o,redirect:'error'});
   return {ok:r.ok,status:r.status,json:async()=>{
     const result=await r.json();
     if(r.ok&&u.endsWith('/observe'))acks++;
     if(r.ok&&u.endsWith('/select'))selected++;
     return result;
   }};
 };
 const p=loadPage(scripts,[],{fetch:local,navigator:{locks:{request:(_,fn)=>fn()}},Date:Clock,
   performance:{now:()=>now,timeOrigin:T},requestAnimationFrame:fn=>raf.push(fn)});
 A.deepEqual(p.errors,[]);
 const g=p.get,click=k=>{now+=10;g(k).onclick()};
 const paint=()=>{for(let i=0;i<2;i++){now+=10;for(const f of raf.splice(0))f()}};
 click('testA');await until(()=>selected===1);
 click('testTick');paint();click('testTick');
 await until(()=>acks===2);await pause();
 g('action').value='pass';g('style').value='scalp';g('reason').value='fixture';
 now+=10;g('testCard').onsubmit({preventDefault(){}});
 await until(()=>g('testResult').textContent?.includes('"id"'));
 const [row]=await (await local('/api/bridge/history')).json();
 A.equal(row.coverage,'observed_only');A.equal(row.through,2);A.equal(row.evidence.length,2);
 A.match(g('focusLog').textContent,/Предварительно/);
 A.doesNotMatch(g('focusLog').textContent,/Отменено/);
 paint();A.match(g('focusLog').textContent,/Отменено/);
 if(two){
   await until(()=>g('fixtureChoice').children.some(x=>x.value===row.id));
   click('focusExport');
   g('testCard').reset=()=>{};
   click('testFresh');click('testTick');paint();
   await until(()=>acks===3);await pause();
   g('reason').value='second attempt';
   now+=10;g('testCard').onsubmit({preventDefault(){}});
   await until(()=>g('fixtureChoice').children.length===3);
   const [second,first]=await (await local('/api/bridge/history')).json();
   A.equal(first.id,row.id);A.equal(second.through,3);A.equal(second.coverage,'observed_only');
   click('focusExport');
   return {first,second,p,g,local,until};
 }
 click('testB');await until(()=>selected===2);click('testTick');paint();
 await until(()=>acks===4);click('focusExport');
 const file=JSON.parse(await p.files[0].text());
 A.deepEqual(file.events.map(e=>e.status),['early','cancelled','unknown','early']);
 A.ok(file.events[1].tick.frame>row.browser_decision);
 A.equal(file.events[3].symbol,'SOLUSDT');
 A.deepEqual(file.events.filter(e=>e.stream===row.binding.stream).map(e=>e.seq),[1,2,3]);
 A.deepEqual(row.evidence.map(e=>e.seq),[1,2]);
 return {p,file,row,g,paint,click,until};
}
async function rolling(t){
 const {scripts}=await fixture(t);
 const T=1800000000000;let now=1000;
 class Clock extends Date{static now(){return T+now}}
 const p=loadPage(scripts,[],{Date:Clock,performance:{now:()=>now,timeOrigin:T}});
 // No transport needed to test the client-side rolling buffer.
 const run=s=>vm.runInContext(s,p.ctx);
 run("const probe=installFocus('fixture',null,fixtureFeed);snap={T:1800000000000,now:Date.now(),local:Date.now(),res:[['STRKUSDT',{T:1800000000000,c:Array(42).fill(100).concat(Array(8).fill(99))}]]};running=true;probe.select('STRKUSDT')");
 const out=[];
 for(let i=1;i<=502;i++){
   now+=3;
   run("fixtureSocket.onmessage({data:JSON.stringify({e:'kline',E:Date.now(),s:'STRKUSDT',k:{t:snap.T,T:snap.T+59999,i:'1m',s:'STRKUSDT',x:false,c:'"+(i%2?112:98)+"'}})})");
   if(i>=500){
     p.get('focusExport').onclick();
     const d=JSON.parse(await p.files.at(-2).text());
     A.equal(d.through,i);A.equal(d.events.length,500);A.equal(d.events[0].seq,i-499);out.push(d);
   }
 }
 return out;
}

const {matchFixtureEvents}=require('./bridge_form.js');
test('local export checks exact events before decision, not future ticks or frame delivery',async t=>{
 const {p,file,row,g,click,until}=await decisionScenario(t);
 const matched=matchFixtureEvents(file,row);
 A.deepEqual(matched.events,[{seq:1,status:'early',frame:'before'},{seq:2,status:'cancelled',frame:'not_before'}]);
 A.equal(matched.training_eligible,false);
 const guessed=structuredClone(file);guessed.events[1].tick.frame=row.browser_decision-1;
 A.equal(matchFixtureEvents(guessed,row).events[1].frame,'unknown');
 const legacy=structuredClone(file);delete legacy.firstSeq;delete legacy.evicted;
 A.deepEqual(matchFixtureEvents(legacy,row),matched);
 for(const edit of [
   f=>f.events.splice(1,1),f=>f.events.reverse(),f=>f.events[1].seq=1,f=>f.events[0].tick.origin++,
   f=>f.events[1].tick.price=101,f=>f.events[0].tick.received=row.browser_decision,
   f=>f.events[0].status='confirmed',f=>f.events[1].stream++,f=>f.events[2].symbol='SOLUSDT',
   f=>f.events[3].tab='other',f=>f.mode='shadow',f=>f.synthetic=false,f=>f.training_eligible=true,
   f=>f.tab=crypto.randomUUID(),f=>f.through++,f=>f.firstSeq++,f=>f.evicted++,f=>delete f.evicted,
   f=>f.events[0].tick.extra=1,f=>f.events[2].tick.received=row.browser_decision-1,
 ]){
   const broken=structuredClone(file);edit(broken);
   A.throws(()=>matchFixtureEvents(broken,row));
 }
 for(const patch of [{coverage:'partial'},{flags:['stream_stopped']},{browser_decision:row.evidence[1].browser_received},
    {through:3},{evidence:row.evidence.slice(1)},{binding:{...row.binding,stream:2}}])
   A.throws(()=>matchFixtureEvents(file,{...row,...patch}));
 await until(()=>g('fixtureChoice').children.some(x=>x.value===row.id));
 const input=g('fixtureFile'),out=g('fixtureMatch'),btn=g('fixtureCompare');
 g('fixtureChoice').value=row.id;input.files=[p.files[0]];
 await btn.onclick();A.match(out.textContent,/совпало событий до клика — 2/);
 A.match(out.textContent,/или позже — 1/);A.match(out.textContent,/не доказывает просмотр/);
 let release;input.files=[{size:1,text:()=>new Promise(ok=>{release=ok})}];
 const pending=btn.onclick();input.onchange();release(JSON.stringify(file));await pending;
 A.match(out.textContent,/Выбор изменён/);A.equal(btn.disabled,false);
 input.files=[new Blob([JSON.stringify({...file,tab:'other'})])];await btn.onclick();
 A.match(out.textContent,/не подтверждено/);
 click('focusStop');click('testTick');A.match(g('fixtureStatus').textContent,/Тик не добавлен/);
 click('testA');A.doesNotMatch(g('fixtureStatus').textContent,/Тик не добавлен/);
 A.deepEqual(p.external,[]);
});
test('500, 501, 502 events show eviction and reject a missing prefix, retain later complete choices',async t=>{
 const docs=await rolling(t);
 const first=docs[0],event=first.events[0];
 const receipt=(doc,beg,end)=>{
   const e=doc.events.find(x=>x.seq===beg+1);
   const binding={tab:doc.tab,source:doc.source,mode:'fixture',stream:e.stream,symbol:e.symbol,through:beg};
   return {binding,through:end,browser_decision:doc.events.find(x=>x.seq===end).tick.received+1,
     coverage:'observed_only',missing:[],flags:[],evidence:doc.events.filter(x=>x.seq>beg&&x.seq<=end).map(x=>{
       const {frame,frameMs,domMs,...tick}=x.tick;return {seq:x.seq,event:{...x,tick},browser_received:tick.received};
     })};
 };
 const early=receipt(first,0,2);
 for(const [i,doc] of docs.entries()){
   A.equal(doc.evicted,i);A.equal(doc.firstSeq,i+1);
   if(!i)A.equal(matchFixtureEvents(doc,early).events.length,2);
   else A.throws(()=>matchFixtureEvents(doc,early),/вытеснено/);
 }
 const later=structuredClone(docs[2]);
 for(const e of later.events)if(e.seq>498)e.stream=event.stream+2;
 const returned=receipt(later,498,500);
 A.deepEqual(matchFixtureEvents(later,returned).events.map(x=>x.seq),[499,500]);
});

test('same pair and action, exact selection across late list updates and delayed receipts',async t=>{
 const {first,second,p,g,local,until}=await decisionScenario(t,true);
 const pick=g('fixtureChoice'),input=g('fixtureFile'),btn=g('fixtureCompare'),out=g('fixtureMatch');
 const choose=row=>{pick.value=row.id;pick.onchange()};
 const files=[0,2].map((i,n)=>new File([p.files[i]],'sample-'+n+'.json'));
 for(const [i,row] of [first,second].entries()){
   choose(row);
   A.ok(g('fixtureSelected').textContent.includes(row.fields.reason));
   A.ok(g('fixtureSelected').textContent.includes(row.id));
   A.match(g('fixtureSelected').textContent,/Киев/);
   for(let j=0;j<2;j++){
     input.files=[files[j]];input.onchange();await btn.onclick();
     A.equal(out.textContent.includes('С журналом совпало'),j>=i);
     if(j>=i){
       A.ok(out.textContent.includes(row.id));A.ok(out.textContent.includes(files[j].name));
       const steps=g('fixtureSteps').textContent;
       A.equal(g('fixtureTimeline').hidden,false);
       A.equal(steps.split('\n').length,row.through);
       if(i===0)A.match(steps,/№ 2 · Отмена ↑ · получено за 10,0 мс до клика · кадр не раньше клика/);
       A.equal(steps.includes('№ 3'),i===1);
       A.match(out.textContent,/Кадр страницы до клика/);A.match(out.textContent,/за пределами экрана/);
     }
   }
 }
 const update=vm.runInContext('setupFixtureCheck',p.ctx)(g);
 update([second,first]);choose(first);await btn.onclick();
 const proof=out.textContent;
 A.match(proof,/С журналом совпало/);
 update(structuredClone([first,second]));A.equal(out.textContent,proof);
 A.equal(pick.value,first.id);
 const hold=[];
 p.ctx.fetch=(u,o)=>new Promise(resolve=>hold.push({signal:o.signal,
   send:row=>resolve({ok:true,json:async()=>row})}));
 const prior=btn.onclick();await until(()=>hold.length===1);
 choose(second);A.equal(g('fixtureSteps').textContent,'');A.equal(g('fixtureTimeline').hidden,true);
 A.equal(btn.disabled,false);A.ok(hold[0].signal.aborted);
 const newer=btn.onclick();await until(()=>hold.length===2);
 hold[0].send(first);await prior;
 A.equal(btn.disabled,true);A.equal(out.textContent,'Сверяю события…');
 update([first,second]);hold[1].send(second);await newer;
 A.ok(out.textContent.includes(second.id));A.match(out.textContent,/совпало событий до клика — 3/);
 const changed={...second,fields:{...second.fields,reason:'changed'}};
 const wrong=btn.onclick();await until(()=>hold.length===3);
 hold[2].send(changed);await wrong;
 A.match(out.textContent,/Квитанция отличается/);
 update([first,changed]);A.equal(pick.value,'');A.match(out.textContent,/изменилась/);
 p.ctx.fetch=local;choose(first);
 const pending=btn.onclick();update([changed]);await pending;
 A.equal(pick.value,'');A.doesNotMatch(out.textContent,/совпало/);
 update([first,second]);choose(first);await btn.onclick();A.equal(out.textContent,proof);
 p.listeners.pageshow({persisted:true});A.equal(input.value,'');A.equal(pick.value,'');
 A.equal(out.textContent,'');A.equal(g('fixtureSelected').textContent,'');
});
