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
function simulate(status=200){
 const elements={}, doc={hidden:false,addEventListener(){},getElementById(id){return elements[id]??={value:'',checkValidity(){return true},classList:{toggle(){},add(){},remove(){}}}}};
 const now=T+2600;
 class FakeDate extends Date{static now(){return now}}
 const fetch=async (url,opts)=>{
  assert.equal(opts.credentials,'omit');assert.ok(url.startsWith('https://fapi.binance.com/fapi/v1/'));
  const u=new URL(url);let value;
  if(u.pathname.endsWith('/time'))value={serverTime:now};
  else if(u.pathname.endsWith('exchangeInfo'))value={symbols:[item]};
  else if(u.pathname.endsWith('bookTicker'))value=[{symbol:'ETHUSDT',time:now,bidPrice:'99.99',askPrice:'100.01'}];
  else if(u.pathname.endsWith('klines')){
   assert.equal(u.searchParams.get('endTime'),String(T-1));
   value=u.searchParams.get('symbol')==='BTCUSDT'?ks(b):ks(a,[60000,30000]);
  }else throw Error('unexpected path');
  return {ok:status===200,status,json:async()=>value,headers:{get:()=>null}};
 };
 const ctx=vm.createContext({document:doc,fetch,Date:FakeDate,setTimeout,clearTimeout,AbortController,setInterval(){},URL});
 vm.runInContext(read('radar.js')+'\n'+read('view.js'),ctx);
 vm.runInContext("for(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';$('weak').checked=$('liquid').checked=true",ctx);
 return {elements,run:()=>vm.runInContext('scan(new AbortController().signal)',ctx)};
}
test('public scan to rendered candidate with a simulated exchange',async()=>{
 const env=simulate();await env.run();const d=env.elements;
 assert.equal(d.ng.textContent,1);assert.match(d.rows.innerHTML,/ETHUSDT/);assert.match(d.rows.innerHTML,/Активна/);
 d.sp.value=.001;d.sp.oninput();assert.equal(d.rows.innerHTML,'');
 d.liquid.checked=false;d.liquid.oninput();assert.match(d.rows.innerHTML,/ETHUSDT/);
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
 vm.runInContext(read('radar.js')+'\n'+read('view.js')+'\nrunning=true;',ctx);
 elements.radarOpen.onclick();assert.ok(desk.open);assert.equal(inputs.back.hidden,false);
 root.click({target:{closest:()=>({href:'https://digash.live/app/coins-view/BINANCE_FUTURES/STRKUSDT'})},preventDefault(){}});
 assert.deepEqual(picks,['STRKUSDT']);assert.equal(vm.runInContext('running',ctx),false);
 assert.equal(desk.open,false);elements.radarOpen.onclick();inputs.back.onclick();
 assert.equal(desk.open,false);assert.equal(picks.length,1);
});
