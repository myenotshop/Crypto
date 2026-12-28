'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const {test}=require('node:test');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const R=vm.runInNewContext(read('radar.js')+'\nRadar');
const T=1700000040000, p={q:25000,m:3,q5:100000,m5:2,h:.35,f:.50};
const a=Array.from({length:R.N-1},(_,i)=>Math.sin(i*2.46)/500), b=a.map((_,i)=>Math.sin(i*1.09)/1000);
function ks(r=a,v=[]){
 let c=10;
 return Array.from({length:R.N},(_,i)=>{
  let t=T+(i-R.N)*60000;if(i)c*=1+r[i-1];
  return [t,null,null,null,String(c),'900000000',t+59999,String(v[i-R.N+v.length]??10000)];
 });
}
const btc=R.series(ks(b),T);
const m=(v=[],r=a,ref=btc)=>R.analyze(R.series(ks(r,v),T),ref,p);
test('new volume and persistence',()=>{
 assert.equal(m().phase,'rest');assert.equal(m([30000]).phase,'wake');
 assert.equal(m([110000]).phase,'wake');assert.equal(m([60000,30000]).phase,'active');
 assert.equal(m([60000,30000]).r5,2.4);assert.equal(m([60000,30000]).r1,3);
});
test('one print fades, disappears and can wake again',()=>{
 assert.equal(m([600000,10000]).phase,'fade');
 assert.equal(m([600000,...Array(5).fill(10000)]).phase,'fade');
 assert.equal(m([600000,...Array(6).fill(10000)]).phase,'rest');
 assert.equal(m([600000,...Array(6).fill(10000),30000]).phase,'wake');
});
test('low absolute turnover and empty baseline',()=>{
 assert.equal(m([...Array(R.N-1).fill(50),5000]).phase,'rest');
 const s=m([...Array(R.N-1).fill(0),100000]);assert.equal(s.r1,null);assert.equal(s.r5,null);assert.equal(s.phase,'rest');
});
test('aligned positive, negative and weak links',()=>{
 assert.ok(m().weak);
 for(const sign of [1,-1]){
  const x=m([],b.map(y=>y*sign));assert.ok(Math.abs(x.hour-sign)<1e-9);assert.equal(x.weak,false);
 }
});
test('lag veto despite low contemporaneous correlation',()=>{
 const r=b.map((_,i)=>Math.sin(i*31.71+0.15*i*i)/400);
 const x=m([],[0,...r.slice(0,-1)],R.series(ks(r),T));
 assert.ok(Math.abs(x.hour)<p.h && Math.abs(x.fast)<p.f);
 assert.ok(x.lag>.99999);assert.equal(x.weak,false);
});
test('quiet benchmark, flat and thin coin',()=>{
 assert.equal(m([],a,R.series(ks(b.map(x=>x/10)),T)).weak,false);
 assert.equal(m([],b.map(()=>0)).hour,null);assert.equal(m([],a.map((x,i)=>i>60?0:x)).weak,false);
});
test('gaps, invalid USDT volume, misalignment, unfinished candles',()=>{
 const k=ks();assert.equal(R.series(k.slice(1),T),null);
 for(const [i,v] of [[0,k[25][0]+1],[6,k[25][6]+1],[4,'0'],[7,'NaN'],[7,-10],[7,null]]){
  const z=ks();z[25][i]=v;assert.equal(R.series(z,T),null);
 }
 assert.equal(m([],a,{...btc,T:T+60000}),null);
});
test('quote age and spread',()=>{
 const good={askPrice:'100.05',bidPrice:'99.95',time:T};
 assert.ok(Math.abs(R.quote(good,T+5000)-.1)<1e-10);
 assert.equal(R.quote(good,T+5001),null);assert.equal(R.quote({...good,bidPrice:102},T),null);
 assert.equal(R.quote(undefined,T),null);
});
const item={underlyingType:'COIN',quoteAsset:'USDT',contractType:'PERPETUAL',status:'TRADING',symbol:'ETHUSDT'};
test('market universe without BTC, tradfi, expired or malformed contracts',()=>{
 const symbols=[item,...[{symbol:'BTCUSDT'},{symbol:'<USDT'},{status:'BREAK'},{underlyingType:'EQUITY'},{quoteAsset:'USDC'},{contractType:'CURRENT_QUARTER'}].map(x=>({...item,...x}))];
 assert.deepEqual([...R.coins({symbols})],['ETHUSDT']);
});
function simulate(status=200,localStorage,quotes){
 const elements={}, doc={hidden:false,addEventListener(){},getElementById(id){return elements[id]??={value:'',checkValidity(){return true},classList:{toggle(){},add(){},remove(){}}}}};
 const now=T+2600;
 class FakeDate extends Date{static now(){return now}}
 const fetch=async (url,opts)=>{
  assert.equal(opts.credentials,'omit');assert.ok(url.startsWith('https://fapi.binance.com/fapi/v1/'));
  const u=new URL(url);let value;
  if(u.pathname.endsWith('/time'))value={serverTime:now};
  else if(u.pathname.endsWith('exchangeInfo'))value={symbols:[item]};
  else if(u.pathname.endsWith('bookTicker'))value=quotes??[{symbol:'ETHUSDT',time:now,bidPrice:'99.99',askPrice:'100.01'}];
  else if(u.pathname.endsWith('klines')){
   assert.equal(u.searchParams.get('endTime'),String(T-1));
   value=u.searchParams.get('symbol')==='BTCUSDT'?ks(b):ks(a,[60000,30000]);
   if(quotes&&u.searchParams.get('symbol')==='ETHUSDT'){
     value.forEach((bar,i)=>{bar[4]=String(100+.14*Math.max(0,i-79));bar[7]='30000'});
   }
  }else throw Error('unexpected path');
  return {ok:status===200,status,json:async()=>value,headers:{get:()=>null}};
 };
 const ctx=vm.createContext({document:doc,localStorage,fetch,Date:FakeDate,setTimeout,clearTimeout,AbortController,setInterval(){},URL});
 vm.runInContext(read('radar.js')+'\n'+read('history.js')+'\n'+read('feed.js')+'\n'+read('view.js')+'\n'+read('journal.js'),ctx);
 vm.runInContext("for(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';$('weak').checked=$('liquid').checked=true",ctx);
 return {elements,doc,run:()=>vm.runInContext('scan(new AbortController().signal)',ctx)};
}
test('public scan to rendered candidate with a simulated exchange',async()=>{
 const env=simulate();await env.run();const d=env.elements;
 assert.equal(d.ng.textContent,1);assert.match(d.rows.innerHTML,/ETHUSDT/);assert.match(d.rows.innerHTML,/Активна/);
 d.sp.value=.001;d.sp.oninput();assert.equal(d.rows.innerHTML,'');
 d.liquid.checked=false;d.liquid.oninput();assert.match(d.rows.innerHTML,/ETHUSDT/);
});
test('one quote per coin: conflicting quotes cannot reverse the scan decision',async()=>{
 const good={symbol:'ETHUSDT',time:T+2500,bidPrice:'99.99',askPrice:'100.01'};
 const wide={...good,askPrice:'110'};
 const run=async quotes=>{
   const data=new Map();
   const env=simulate(200,{getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)},quotes);
   await env.run();
   return [JSON.parse(data.get('enot-paper-v1')).log[0],env.elements.paperStatus.textContent];
 };
 const [one]=await run([good]);
 assert.equal(one.status,'planned');
 assert.deepEqual((await run([good,{...good}]))[0],one);
 const outcomes=[];
 for(const q of [[good,wide],[wide,good],[good,wide,good]])outcomes.push(await run(q));
 assert.deepEqual(outcomes.map(([x])=>x.status),['skip','skip','skip']);
 for(const [x,msg] of outcomes){
   assert.equal(x.checked,1);assert.equal(x.eligible,0);
   assert.match(msg,/конфликт/i);
 }
});
test('rate limit and location errors are fatal',async()=>{
 for(const code of [418,429,451])await assert.rejects(simulate(code).run(),e=>e.fatal);
});
test('pinned coins are visible regardless of filters and accept multiple formats',async()=>{
 const env=simulate(),d=env.elements;
 assert.match(d.watch.innerHTML,/STRKUSDT/);
 await env.run();d.add={};d.add.value='ETHUSDT.P, ETH, BTC, <x>';d.edit.onsubmit({preventDefault(){}});
 assert.equal((d.watch.innerHTML.match(/class="pin"/g)||[]).length,2);
 assert.match(d.watch.innerHTML,/Активна/);assert.doesNotMatch(d.watch.innerHTML,/<x>/);
 d.mode.value='fade';d.mode.oninput();assert.equal(d.rows.innerHTML,'');assert.match(d.watch.innerHTML,/ETHUSDT/);
 d.watch.onclick({target:{dataset:{pin:'ETHUSDT'}}});assert.doesNotMatch(d.watch.innerHTML,/ETHUSDT/);
});
test('impulse, both directions and invalid marks',()=>{
 const x=R.impulse(.05519,.05881,.05709);
 assert.ok(Math.abs(x.mid-.057)<1e-12);assert.ok(Math.abs(x.depth-47.51381215)<1e-6);
 assert.equal(R.impulse(18,12,15).depth,50);assert.equal(R.impulse(14,14,11),null);
 assert.equal(R.impulse(18,12,9).depth,-50);assert.equal(R.impulse(15,20).depth,null);
});
test('a user mark survives filtering and never implies a retest',async()=>{
 const {elements:d}=simulate();d.ticker={value:'STRK'};d.start={value:'0,05519'};d.end={value:'0.05881'};
 d.measure.onsubmit({preventDefault(){}});assert.match(d.watch.innerHTML,/50% · 0,057/);
 d.clear.onclick();assert.doesNotMatch(d.watch.innerHTML,/50% · 0,057/);
});
test('arrival time includes minute 30 but not 31',()=>{
 for(const [n,expected] of [[5,'ongoing'],[6,'repeat'],[30,'repeat'],[31,'first']]){
   const v=[35000,...Array(n-1).fill(10000),35000];
   assert.equal(m(v).wave,expected);
 }
 assert.equal(m([30000]).wave,'first');
 assert.equal(m([...Array(R.N-1).fill(0),30000]).wave,'');
 assert.equal(m([...Array(36).fill(0),...Array(58).fill(10000),30000]).wave,'unknown');
});
test('early growth requires two growing minutes and a quiet window',()=>{
 assert.equal(m([15000,15001]).wave,'build');
 for(const tail of [[14999,21000],[17000,17000],[20000,19000],[35000,15000,16000]])
   assert.equal(m(tail).wave,'');
 assert.equal(m([15000,31000]).wave,'first');
});
test('one click narrows filtered pool and another restores it',async()=>{
 const env=simulate(),d=env.elements;await env.run();
 assert.equal(d.ongoing.textContent,1);assert.equal(d.build.textContent,0);
 d['go-build'].onclick();assert.equal(d.rows.innerHTML,'');
 d['go-build'].onclick();assert.match(d.rows.innerHTML,/Продолжение/);
 d.weak.checked=false;d.find.value='SOL';d.find.oninput();assert.equal(d.ongoing.textContent,0);
});
test('embedded radar pauses before opening a ticker, no chart on return',()=>{
 const get=()=>new EventTarget();
 const desk=get(),panel=get(),elements={radarDesk:desk,radarPanel:panel,radarOpen:{}};
 desk.showModal=()=>{desk.open=true};
 desk.close=()=>{desk.open=false;desk.dispatchEvent(new Event('close'))};
 const inputs={},root={getElementById(id){return inputs[id]??={classList:{remove(){},add(){}}}},addEventListener(k,v){this[k]=v}};
 panel.shadowRoot=root;
 const picks=[];
 const ctx=vm.createContext({enotHost:panel,Event,CustomEvent,document:{addEventListener(){}},
  Workspace:{validSymbol:s=>s==='STRKUSDT'},setInterval(){},clearTimeout,el:id=>elements[id],select:s=>picks.push(s)});
 const {bridge}=require('./integrate.js');
 vm.runInContext('('+bridge.toString()+')(el,()=>false,select);',ctx);
 vm.runInContext(read('radar.js')+'\n'+read('history.js')+'\n'+read('feed.js')+'\n'+read('view.js')+'\n'+read('journal.js')+'\nrunning=true;',ctx);
 elements.radarOpen.onclick();assert.ok(desk.open);assert.equal(inputs.back.hidden,false);
 root.click({target:{closest:()=>({dataset:{tv:'STRKUSDT'},href:'https://www.tradingview.com/chart/?symbol=BINANCE%3ASTRKUSDT.P&interval=15'})},preventDefault(){assert.fail('blocked TradingView')}});
 assert.equal(desk.open,true);assert.deepEqual(picks,[]);
 root.click({target:{closest:()=>({href:'https://digash.live/app/coins-view/BINANCE_FUTURES/STRKUSDT'})},preventDefault(){}});
 assert.deepEqual(picks,['STRKUSDT']);assert.equal(vm.runInContext('running',ctx),false);
 assert.equal(desk.open,false);elements.radarOpen.onclick();inputs.back.onclick();
 assert.equal(desk.open,false);assert.equal(picks.length,1);
});
const H=vm.runInNewContext(read('radar.js')+'\n'+read('history.js')+'\nRadarHistory');
const defaults={...p,sp:.1};
function sample(d=0,tail=[16000,18000],future=[12000,32000,8000,9000,10000],symbol='ETHUSDT'){
 const t=T+d*R.MIN;
 const build=(r,v,step)=>{
  const k=ks(r,v);
  for(let i=1;i<=d;i++){
   const price=Number(k[R.N-1][4])*(1+step*i);
   k.push([T+(i-1)*R.MIN,0,0,0,String(price),0,T+i*R.MIN-1,String(future[i-1]??10000)]);
  }
  return R.series(k.slice(-R.N),t);
 };
 const asset=build(a,tail,.01),bench=build(b,[],.002);
 const signal=R.analyze(asset,bench,defaults);
 return [{T:t,now:t+28000,btc:bench,res:[[symbol,asset]]},[{...signal,symbol,spread:.01,ok:true}]];
}
test('the history uses first detection and identical timestamps for BTC',()=>{
 const log=H.make(),[s,data]=sample();
 assert.equal(log.take({...s,btc:{...s.btc,T:T-60000}},data,defaults,false,true),false);
 assert.equal(log.take(s,data,defaults,false,true),true);
 assert.equal(log.take(s,data,defaults,false,true),false);
 const r=log.rows[0];assert.equal(H.facts(r).wave,'build');
 assert.equal(r.seen-r.T,28000);assert.equal(r.after.length,0);
 s.res[0][1].c[94]=1;assert.notEqual(r.c[94],1);
});
test('later aligned candles fill missing scans, fixed thresholds and horizon survive reload',()=>{
 const log=H.make();log.take(...sample(),defaults,false,true);
 const next=H.make(log.json()),r=next.rows[0];
 next.take(sample(3)[0],[],{...defaults,m:50},false,true);
 assert.equal(r.after.length,3);assert.equal(H.facts(r).burst,2);
 assert.equal(r.p.m,3);assert.equal(r.after[0].seen,T+3*R.MIN+28000);
 next.take(sample(12)[0],[],defaults,false,true);
 const out=H.facts(r);
 assert.equal(out.move.length,5);assert.ok(Math.abs(out.move[4].coin-5)<1e-10);
 assert.ok(Math.abs(out.move[4].btc-1)<1e-10);assert.equal(r.after[1].volume,32000);
 assert.equal(H.make(next.json()).json(),next.json());
});
test('a fourth minute burst is not a three minute success',()=>{
 const log=H.make();log.take(...sample(),defaults,false,true);
 log.take(sample(5,undefined,[9000,8000,8000,35000])[0],[],defaults,false,true);
 assert.equal(H.facts(log.rows[0]).burst,0);
});
test('thin books and strong BTC link do not pass enabled filters',()=>{
 const [s,rows]=sample(),log=H.make();
 log.take(s,[{...rows[0],weak:false}],defaults,true,false);assert.equal(log.rows.length,0);
 const other=H.make();other.take(s,[{...rows[0],spread:null,ok:false}],defaults,false,true);
 assert.equal(other.rows.length,0);
});
test('absence of a quote or a candidate does not stop following an existing event',()=>{
 const log=H.make();log.take(...sample(),defaults,false,true);
 const [s]=sample(2);log.take({...s,res:[]},[],defaults,true,true);
 assert.equal(log.rows[0].after.length,0);assert.equal(log.rows[0].issue,'');
 log.take(sample(5)[0],[],defaults,true,true);assert.equal(log.rows[0].after.length,5);
});
test('crossed time limit and changed candle are explicit, not false negatives',()=>{
 for(const what of ['gap','revised']){
   const log=H.make();log.take(...sample(),defaults,false,true);
   const [next]=sample(what==='gap'?95:2);
   if(what==='revised')next.btc.c[92]*=1.02;
   log.take(next,[],defaults,true,true);
   assert.equal(log.rows[0].issue,what);assert.equal(log.rows[0].after.length,0);
 }
});
test('no duplicate during ongoing activity, early to live starts a new event',()=>{
 const log=H.make();log.take(...sample(),defaults,false,true);
 const later=d=>sample(d,undefined,[32000,33000,34000]);
 log.take(...later(1),defaults,false,true);assert.equal(log.rows.length,2);
 log.take(...later(2),defaults,false,true);assert.equal(log.rows.length,2);
 log.take(...later(3),defaults,false,true);assert.equal(log.rows.length,2);
});
test('reject unsafe, truncated and duplicated stored observations',()=>{
 const log=H.make();log.take(...sample(),defaults,false,true);
 for(const mutate of [r=>r.symbol='<a>',r=>r.c.pop(),r=>r.b[1]=null,r=>r.p.sp='NaN',r=>r.T++,r=>r.after.push({})]){
   const obj=JSON.parse(log.json());mutate(obj.rows[0]);assert.throws(()=>H.make(JSON.stringify(obj)));
 }
 const obj=JSON.parse(log.json());obj.rows.push(obj.rows[0]);assert.throws(()=>H.make(JSON.stringify(obj)));
});
test('the local history survives filter changes, reload and concurrent storage changes',async()=>{
 const store=new Map(),storage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)};
 const e=simulate(200,storage),d=e.elements;await e.run();
 assert.equal(d.eventCount.textContent,1);assert.match(d.eventInfo.innerHTML,/polyline/);
 const prev=d.eventInfo.innerHTML;
 d.sp.value=.001;d.sp.oninput();d.mode.value='all';d.mode.oninput();
 assert.equal(d.eventInfo.innerHTML,prev);assert.equal(d.eventCount.textContent,1);
 assert.equal(simulate(200,storage).elements.eventInfo.innerHTML,prev);
 const another=simulate(200,storage);store.set('enot-radar-history-1','changed');
 const e2=simulate(200,storage);await e2.run();
 assert.match(e2.elements.storageNote.textContent,/не удалось проверить/);
 assert.equal(store.get('enot-radar-history-1'),'changed');
 assert.equal(another.elements.eventCount.textContent,1);
 const fresh=new Map();const racing=simulate(200,{getItem:k=>fresh.get(k)??null,setItem:(k,v)=>fresh.set(k,v)});
 fresh.set('enot-radar-history-1','other tab');await racing.run();
 assert.match(racing.elements.storageNote.textContent,/другой вкладке/);
 assert.equal(fresh.get('enot-radar-history-1'),'other tab');
});
test('open JSON read-only and return to own observations even after bad file',async()=>{
 const d=simulate().elements;
 const log=H.make();log.take(...sample(),defaults,false,true);
 const opened=async(data,size=data.length)=>d.logFile.onchange({target:{files:[{size,text:async()=>data}]}});
 await opened(log.json());
 assert.equal(d.eventCount.textContent,1);assert.equal(d.logSource.textContent,'Архив JSON');
 assert.equal(d.jsonLog.disabled,true);assert.ok(d.ownLog.hidden===false);
 await opened('{}');assert.match(d.loadNote.textContent,/не открыта/);
 assert.equal(d.eventCount.textContent,1);
 await opened(log.json(),2000001);assert.match(d.loadNote.textContent,/2 МБ/);
 d.ownLog.onclick();assert.equal(d.eventCount.textContent,0);assert.equal(d.ownLog.hidden,true);
});
test('retention cap and successful restore of 120 records',()=>{
 const log=H.make(),[s,data]=sample();
 const rows=Array.from({length:130},(_,i)=>({...data[0],symbol:'A'+i+'USDT'}));
 s.res=rows.map(x=>[x.symbol,s.res[0][1]]);
 log.take(s,rows,defaults,false,true);
 assert.equal(log.rows.length,H.limit);assert.equal(H.make(log.json()).rows.length,120);
});
function fakeFeed(){
 class Clock extends Date{static now(){return T}}
 class Socket{
  constructor(url){this.url=url;this.readyState=1;this.sent=[];Socket.last=this}
  send(s){this.sent.push(JSON.parse(s))}
  close(){this.readyState=3}
 }
 const api=vm.runInNewContext(read('radar.js')+'\n'+read('feed.js')+'\nMinuteFeed',{Date:Clock,WebSocket:Socket});
 const feed=api.make();feed.start(['ETHUSDT','BTCUSDT']);const ws=Socket.last;ws.onopen();
 const candle={s:'ETHUSDT',t:T-60000,T:T-1,x:true,i:'1m',c:'14.2',q:'34567.8'};
 const emit=(diff={},s='ETHUSDT')=>ws.onmessage({data:JSON.stringify({e:'kline',s,k:{...candle,...diff}})});
 const prev=R.series(ks().map(x=>[x[0]-60000,...x.slice(1,6),x[6]-60000,x[7]]),T-60000);
 return {api,feed,ws,candle,emit,prev};
}
test('last 95 candles after incremental update equal a full query',()=>{
 const {feed,ws,emit,prev}=fakeFeed();
 assert.equal(ws.sent.length,1);assert.equal(ws.sent[0].params[0],'ethusdt@kline_1m');
 emit();emit();assert.equal(feed.count(T),1);
 const actual=feed.read('ETHUSDT',T,prev);
 const k=ks().slice(1).map(x=>[x[0]-60000,...x.slice(1,6),x[6]-60000,x[7]]);
 k.push([T-60000,0,0,0,'14.2',0,T-1,'34567.8']);
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),JSON.parse(JSON.stringify(R.series(k,T))));
 assert.notEqual(prev.c.at(-1),14.2);assert.equal(feed.read('ETHUSDT',T-60000,prev),null);
});
test('rejects open, unaligned, conflicting, wrong market or missing closes',()=>{
 const {feed,ws,emit,prev}=fakeFeed();
 ws.onmessage({data:'no json'});
 for(const diff of [{x:false},{x:1},{T:T},{i:'5m'},{s:'BTCUSDT'},{t:T-59000}])emit(diff);
 emit({s:'FAKEUSDT'},'FAKEUSDT');assert.equal(feed.count(T),0);
 emit();assert.equal(feed.read('ETHUSDT',T,{...prev,T:T-120000}),null);
 emit({q:'25'});assert.equal(feed.read('ETHUSDT',T,prev),null);
 assert.equal(feed.read('BTCUSDT',T,prev),null);
});
test('disconnect forgets the buffer, obsolete events cannot re-enter it',()=>{
 const {feed,ws,emit}=fakeFeed();
 const old=ws.onmessage;
 emit();assert.equal(feed.count(T),1);
 ws.onerror();assert.equal(feed.connected,false);assert.equal(ws.readyState,3);
 old({data:'{}'});assert.equal(feed.count(T),0);
});
test('bad close or quote amount causes fallback, zero turnover accepted',()=>{
 const {api,candle,prev}=fakeFeed();
 for(const bad of [{q:'NaN'},{q:-1},{c:''},{c:'0'},{c:null}]){
  assert.equal(api.append(prev,{...candle,...bad},T),null);
 }
 assert.equal(api.append(prev,{...candle,q:'0'},T).v.at(-1),0);
});
test('full scan, mixed stream and REST, then disconnection and a full reload',async()=>{
 let now=T+5000,ws;
 const els={},doc={hidden:false,addEventListener(){},getElementById(id){return els[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}}}};
 class Clock extends Date{static now(){return now}}
 class WS{constructor(){ws=this;this.readyState=1}send(){}close(){this.readyState=3}}
 const requests=[],fetch=async url=>{
   const u=new URL(url),sym=u.searchParams.get('symbol');
   let value;
   if(u.pathname.endsWith('/time'))value={serverTime:now};
   else if(u.pathname.endsWith('exchangeInfo'))value={symbols:[item,{...item,symbol:'SOLUSDT'}]};
   else if(u.pathname.endsWith('bookTicker'))value=[];
   else if(u.pathname.endsWith('klines')){
     requests.push(sym);
     const end=+u.searchParams.get('endTime')+1;
     value=ks(sym==='BTCUSDT'?b:a).map(row=>[row[0]+end-T,...row.slice(1,6),row[6]+end-T,row[7]]);
   }
   return {ok:true,status:200,json:async()=>value};
 };
 const ctx=vm.createContext({WebSocket:WS,Date:Clock,document:doc,fetch,AbortController,
   setTimeout:(fn,ms)=>setTimeout(()=>{now+=ms;fn()},ms),clearTimeout,setInterval(){},URL});
 const run=s=>vm.runInContext(s,ctx);
 run(['radar.js','history.js','feed.js','view.js','journal.js'].map(read).join('\n'));
 run("for(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';running=true");
 const scan=()=>run('scan(new AbortController().signal)');
 await scan();assert.deepEqual(requests.splice(0),['BTCUSDT','ETHUSDT','SOLUSDT']);
 ws.onopen();now=T+65000;
 for(const sym of ['BTCUSDT','ETHUSDT','SOLUSDT']){
   ws.onmessage({data:JSON.stringify({e:'kline',s:sym,k:{s:sym,t:T,T:T+59999,x:sym!=='SOLUSDT',i:'1m',q:'30001',c:'10.3'}})});
 }
 await scan();assert.deepEqual(requests.splice(0),['SOLUSDT']);assert.equal(run('snap.streamed'),1);
 assert.equal(run('snap.res.length'),2);assert.equal(run('snap.btcStream'),true);
 ws.onclose();now=T+125000;
 await scan();assert.deepEqual(requests.splice(0),['BTCUSDT','ETHUSDT','SOLUSDT']);
 run("stop('stop')");assert.equal(ws.readyState,3);
});

const motion=(prices,vol=45000)=>R.movement({c:Array(95-prices.length).fill(100).concat(prices),v:Array(95).fill(vol)});
const trend=sign=>Array.from({length:16},(_,i)=>100+sign*.14*i);
test('moving both ways at equal activity',()=>{
  for(const [sign,regime] of [[1,'up'],[-1,'down']]){
    const x=motion(trend(sign)); assert.ok(x.moving); assert.equal(x.regime,regime);
  }
});
test('high turnover without movement and a single jump do not qualify',()=>{
  assert.equal(motion(Array(16).fill(100),1e8).moving,false);
  assert.equal(motion([100,105,100],1e8).moving,false);
  assert.equal(motion(trend(1),1000).reason,'low_cash');
});
test('churning range with no net move qualifies, dead range does not',()=>{
 const c=[100,101,102,101,100,101,102,101,100,101,102,101,100,101,102,100];
 assert.ok(motion(c).moving);assert.equal(motion(c).regime,'swing');
 assert.equal(motion(c.map(x=>100+(x-100)*.05)).moving,false);
});
test('old pump and prolonged pause are excluded',()=>{
 assert.equal(motion([...trend(1),...Array(6).fill(102)]).moving,false);
});
test('recent acceleration has a separate lane below the hourly floor',()=>{
 const c=Array(90).fill(100).concat([100.20,100.4,100.6,100.8,101]);
 const v=Array(90).fill(20000).concat(Array(5).fill(60000));
 assert.equal(R.movement({c,v}).moving,true);
 assert.equal(R.movement({c,v:Array(95).fill(60000)}).moving,false);
});
test('refuse damaged and incomplete input',()=>{
 const a={c:Array(95).fill(100),v:Array(95).fill(30000)};
 assert.equal(R.movement({...a,c:a.c.slice(1)}),null);a.v[70]=NaN;
 assert.equal(R.movement(a),null);
});
test('motion screen does not display a stagnant volume spike',async()=>{
 const env=simulate(),d=env.elements;await env.run();
 d.mode.value='moving';d.mode.oninput();assert.equal(d.rows.innerHTML,'');
 d.mode.value='all';d.mode.oninput();assert.match(d.rows.innerHTML,/ETHUSDT/);
});

const PaperTest=vm.runInNewContext(read('radar.js')+'\nPaper');
const ps=(n=0,sign=1,s='ETHUSDT')=>{
 const t=T+n*60000;
 return {T:t,now:t+2222,res:[[s,{T:t,c:Array(79).fill(100).concat(trend(sign)),v:Array(95).fill(30000)}]],
   books:new Map([[s,{bidPrice:99.99,askPrice:100.01,time:t+2220}]])};
};
const startPaper=(x=ps())=>PaperTest.step(PaperTest.fresh(),x);
test('paper plan is fixed before entry, duplicate and older snapshots cannot rewrite it',()=>{
 const st=startPaper(),x=st.log[0];
 assert.equal(x.status,'planned');assert.equal(x.entry,undefined);assert.equal(x.side,1);
 assert.equal(x.entryAt,T+120000);assert.equal(x.exitAt,T+300000);
 assert.equal(PaperTest.step(st,ps(0,-1)),st);assert.equal(PaperTest.step(st,ps(-1)),st);
});
test('paper both directions count fees on both notionals after restart',()=>{
 for(const sign of [1,-1]){
   let st=JSON.parse(JSON.stringify(startPaper(ps(0,sign))));
   const a=ps(2);a.res[0][1].c[94]=100;st=PaperTest.step(st,a);
   assert.equal(st.log[0].status,'entered');assert.equal(st.log[0].entry,100);
   const b=ps(5);b.res[0][1].c[94]=100+sign;b.res[0][1].c[91]=111;
   const row=PaperTest.step(st,b).log[0];
   assert.equal(row.entry,100);assert.equal(row.status,'closed');
   assert.ok(Math.abs(row.net-(1-.07*(2+.01*sign)))<1e-9);
 }
});
test('paper refuses stale scan, wide or old quote, BTC and directionless prices',()=>{
 assert.equal(startPaper({...ps(),now:T+60000}).log[0].status,'stale');
 for(const x of [ps(0,1,'BTCUSDT'),ps(0,0),{...ps(),books:new Map()}])
   assert.equal(startPaper(x).log[0].status,'skip');
 const x=ps(),b=x.books.get('ETHUSDT');b.time-=6000;
 assert.equal(startPaper(x).log[0].status,'skip');b.time=T;b.askPrice=105;
 assert.equal(startPaper(x).log[0].status,'skip');
 assert.equal(PaperTest.step(PaperTest.fresh(),x,true).log[0].historical,true);
});
test('paper waits for missing symbol and reconstructs exact closes after pause',()=>{
 let s=PaperTest.step(startPaper(),ps(6,1,'SOLUSDT'));
 assert.equal(s.log.length,1);assert.equal(s.log[0].status,'planned');
 const x=ps(10);x.res[0][1].c[86]=100;x.res[0][1].c[89]=100;
 s=PaperTest.step(s,x);assert.equal(s.log[0].net,-.14);assert.equal(s.log[0].status,'closed');
});
test('paper never substitutes a later close outside the 95-bar window',()=>{
 const row=PaperTest.step(startPaper(),ps(97)).log[0];assert.equal(row.status,'gap');assert.equal(row.net,undefined);
});
test('paper uses deterministic tie break regardless of scan order',()=>{
 const x=ps(),y=ps(0,1,'AAAUSDT');x.res.push(...y.res);x.books=new Map([...x.books,...y.books]);
 assert.equal(startPaper(x).log[0].symbol,'AAAUSDT');x.res.reverse();
 assert.equal(startPaper(x).log[0].symbol,'AAAUSDT');
});
test('paper UI writes on scan only, restores and warns on concurrent update',async()=>{
 const mem=new Map(),storage={getItem:k=>mem.get(k)??null,setItem:(k,v)=>mem.set(k,v)};
 const key='enot-paper-v1',env=simulate(200,storage);assert.equal(mem.has(key),false);
 await env.run();const raw=mem.get(key);assert.ok(raw);assert.equal(JSON.parse(raw).log.length,1);
 env.elements.mode.oninput();assert.equal(mem.get(key),raw);
 assert.equal(simulate(200,storage).elements.paperTotals.textContent,env.elements.paperTotals.textContent);
 mem.clear();const other=simulate(200,storage);mem.set(key,'conflict');await other.run();
 assert.match(other.elements.paperWarn.textContent,/вкладка/);assert.equal(mem.get(key),'conflict');
 const bad=simulate(200,storage);await bad.run();assert.match(bad.elements.paperWarn.textContent,/прочесть/);assert.equal(mem.get(key),'conflict');
});
test('paper UI renders stored plan and refuses unsafe symbols',()=>{
 const storage={getItem:k=>k==='enot-paper-v1'?JSON.stringify(state):null};
 const state=startPaper();assert.match(simulate(200,storage).elements.paperRows.innerHTML,/ETHUSDT/);
 state.log[0].symbol='<img>USDT';assert.equal(simulate(200,storage).elements.paperRows.innerHTML,'');
});
test('TradingView changes only the chart links, with no rescanning',async()=>{
 const env=simulate(),d=env.elements;
 d.tvPeriod.value='15';await env.run();
 assert.match(d.rows.innerHTML,/BINANCE%3AETHUSDT\.P&amp;interval=15"/);
 assert.match(d.watch.innerHTML,/data-tv="STRKUSDT" target="_blank" rel="noopener noreferrer"/);
 assert.match(d.rows.innerHTML,/digash\.live/);
 const link={dataset:{tv:'ETHUSDT'},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}};
 env.doc.querySelectorAll=s=>{assert.equal(s,'a[data-tv]');return [link]};
 for(const name of ['watch','rows'])Object.defineProperty(d[name],'innerHTML',{set(){assert.fail('redraw')}});
 for(const value of ['1','5','15','60','240']){
  d.tvPeriod.value=value;d.tvPeriod.onchange();
  assert.equal(link.href,'https://www.tradingview.com/chart/?symbol=BINANCE%3AETHUSDT.P&interval='+value);
  assert.equal(link.title,link['aria-label']);assert.equal(link.hidden,false);
 }
 d.tvPeriod.value='5&other=bad';d.tvPeriod.onchange();
 assert.equal(link.href,undefined);assert.equal(link.hidden,true);
});
test('TradingView shortcut does not redirect ambiguous symbols',()=>{
 const env=simulate(),d=env.elements;d.tvPeriod.value='15';
 d.add={value:'1000PEPE, АБВ, ABC_DEF'};d.edit.onsubmit({preventDefault(){}});
 assert.match(d.watch.innerHTML,/1000PEPEUSDT\.P&amp;interval=15/);
 assert.doesNotMatch(d.watch.innerHTML,/BINANCE%3A(?:АБВ|ABC_DEF)/);
});
