'use strict';
// Настоящий Chromium, ответы Binance имитируются. Нужен Playwright: node --test page.test.cjs
const {test:one,describe,before,after}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright'),{next,parse}=require('./market.js'),Trade=require('./trade.js'),V=require('./account.js');
const url=pathToFileURL(process.env.ENOT_PAGE||path.join(__dirname,'Enot.html')).href,MIN=60000;
let browser;
before(async()=>{browser=await chromium.launch()});
after(()=>browser.close());

const noise=(s,i)=>{const x=Math.sin(i*12.9898+s.length*78.233+s.charCodeAt(0))*43758.5453;return x-Math.floor(x)};
// Биржа с управляемыми часами. Свеча зависит только от пары, интервала и времени.
function exchange(){
 const m={now:Date.now(),price:0,trades:50,fail:null,hold:null,calls:[],late:0,
  bar(s,f,t,open){
   if(m.shape)return [t,...m.shape(t).map(String),'10',next(t,f)-1,'900000',open?m.trades:80];
   const i=Math.floor(t/MIN),b=100+s.charCodeAt(0),o=b+noise(s,i)*4,c=b+noise(s,i+1)*4;
   const r=[o,Math.max(o,c)+noise(s,i+2),Math.min(o,c)-noise(s,i+3),open&&m.price||c];
   if(open){r[1]=Math.max(r[1],r[3]);r[2]=Math.min(r[2],r[3])}
   return [t,...r.map(v=>v.toFixed(2)),'10',next(t,f)-1,'900000',open?m.trades:80];
  },
  klines(q){
   if(q.get('startTime')){
    const s=q.get('symbol'),f=q.get('interval'),size=next(0,f),out=[];
    for(let t=Math.ceil(Math.max(+q.get('startTime'),m.born||0)/size)*size;t<=m.now&&out.length<Math.min(+q.get('limit'),m.page||1000);t+=size)out.push(m.bar(s,f,t,t+size>m.now));
    return m.cut&&+q.get('startTime')?m.cut(out):out;
   }
   const s=q.get('symbol'),f=q.get('interval'),n=+q.get('limit'),now=q.get('endTime')?+q.get('endTime'):m.now-m.late-(m.stale||0);
   const size=next(0,f==='1M'||f==='1w'?'1d':f),out=[];
   let t=Math.floor(now/size)*size;
   if(f==='1w')t-=((t/864e5+3)%7)*864e5;
   if(f==='1M'){const d=new Date(t);t=Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),1)}
   for(let i=0;i<n;i++){
    out.unshift(m.bar(s,f,t,i===0&&!q.get('endTime')));
    if(f==='1M'){const d=new Date(t);t=Date.UTC(d.getUTCFullYear(),d.getUTCMonth()-1,1)}else t-=f==='1w'?7*864e5:size;
   }
   return out;
  },
  // Ставки по возрастанию времени с начала запроса, как у Binance: не больше limit за раз.
  hours:8,rate:.0001,
  funding(from,limit){
   const size=m.hours*36e5,out=[];
   for(let t=floor(from-3,size);t+3<=m.now&&out.length<limit;t+=size)if(t+3>=from)out.push([t+3,m.rate]);
   return m.cutFunding?m.cutFunding(out):out;
  }};
 return m;
}
async function start(m,{size={width:1360,height:900},touch=false,context}={}){
 const ctx=context||await browser.newContext({viewport:size,hasTouch:touch});
 const page=await ctx.newPage(),errors=[],outside=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('https://fapi.binance.com/fapi/v1/'))outside.push(r.url())});
 await page.addInitScript(()=>{const now=Date.now.bind(Date);window.__skew=0;Date.now=()=>now()+window.__skew});
 await page.routeWebSocket(/.*/,ws=>ws.close());
 await page.route(/^https:/,async route=>{
  const u=new URL(route.request().url()),p=u.pathname.split('/').pop();m.calls.push(p+u.search);
  const headers={'access-control-allow-origin':'*'},json=b=>route.fulfill({headers,json:b}).catch(()=>{});
  if(m.fail==='offline')return route.abort('internetdisconnected');
  if(m.fail)return route.fulfill({status:m.fail,headers,json:{}});
  if(m.hold&&u.search.includes(m.hold.match)){const body=m.klines(u.searchParams);await m.hold.until;return json(body)}
  // Часы компьютера идут вместе с биржей, кроме проверок старого и чужого времени (stale).
  if(p==='time'){if(!m.stale)await page.evaluate(s=>{window.__skew=s},m.now-Date.now()).catch(()=>{});return json({serverTime:m.now-(m.stale||0)})}
  if(p==='fundingRate')return json(m.funding(+u.searchParams.get('startTime'),+u.searchParams.get('limit')).map(([fundingTime,r])=>({symbol:u.searchParams.get('symbol'),fundingTime,fundingRate:String(r)})));
  if(p==='klines')return u.searchParams.get('symbol')==='NOPEUSDT'?route.fulfill({status:400,headers,json:{code:-1121}}):json(m.klines(u.searchParams));
  const list=['SOLUSDT','XRPUSDT','DOGEUSDT'];
  if(p==='exchangeInfo')return json({rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:2400}],symbols:['BTCUSDT',...list].map(symbol=>({symbol,pair:symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',marginAsset:'USDT',baseAsset:symbol.slice(0,-4),underlyingType:'COIN',underlyingSubType:[]}))});
  if(p==='bookTicker')return json(['BTCUSDT',...list].map(symbol=>({symbol,bidPrice:'100.00',askPrice:'100.01',bidQty:'9',askQty:'9',time:m.now})));
  return route.abort();
 });
 await page.goto(url);
 const d=k=>page.locator('#enotChart').getAttribute('data-'+k);
 const until=(k,v)=>page.waitForFunction(([k,v])=>document.getElementById('enotChart').dataset[k]===String(v),[k,v],{timeout:9000});
 const feed=()=>page.locator('#chFeed').textContent();
 return {ctx,page,d,until,feed,async done(){A.deepEqual(errors,[]);A.deepEqual(outside,[]);await ctx.close()}};
}
const floor=(t,s)=>Math.floor(t/s)*s;
// Енот пропускает сигнал «вкладка открыта», пока прошлый запрос не закончен, и сам просыпается позже, чем ждёт тест.
// Поэтому сигнал повторяем, пока журнал не дойдёт до нужной свечи.
const reach=(page,t)=>page.waitForFunction(t=>{
 if(JSON.parse(localStorage.getItem('enot-trial-v1')).state.cursor===t)return true;
 document.dispatchEvent(new Event('visibilitychange'));return false;
},t,{timeout:9000,polling:50});
describe('страница',{concurrency:4},()=>{
const test=(name,fn)=>one(name,{timeout:45000},fn);
test('рынок сам включается, цена обновляется, закрытие свечи и устойчивость меток',async()=>{
 const m=exchange();m.now=floor(m.now,MIN)+40000;const s=await start(m);
 await s.until('source','live');A.equal(await s.d('symbol'),'BTCUSDT');A.equal(await s.d('tf'),'15m');
 A.match(await s.feed(),/Живой рынок/);A.equal(await s.d('marks'),'');
 await s.page.click('[data-tf="1m"]');await s.until('tf','1m');await s.page.click('#chLayer');
 const before=(await s.d('marks')).split(' '),closed=+await s.d('closed'),open=+await s.d('open');
 A.ok(before.length>50);A.equal(closed,999);
 m.price=177.77;m.trades=51;await s.until('price','177.77');A.equal(+await s.d('closed'),closed);
 // Отставший сервер прислал меньше сделок: цена назад не возвращается.
 m.price=111;m.trades=12;const n=m.calls.length;await s.page.waitForFunction(()=>true);
 while(m.calls.length<n+4)await s.page.waitForTimeout(100);
 await s.page.waitForTimeout(200);A.equal(await s.d('price'),'177.77');
 m.price=0;m.trades=5;m.now+=MIN;await s.until('closed',closed+1);A.equal(+await s.d('last'),open);
 const after=(await s.d('marks')).split(' ');A.deepEqual(after.slice(0,before.length),before);
 A.ok(m.calls.filter(c=>c.includes('limit=1000')).length<=2);
 await s.done();
});
test('обрыв, более старый ответ, восстановление',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');
 const closed=await s.d('closed');m.fail='offline';
 await s.page.waitForFunction(()=>/Нет связи/.test(document.getElementById('chFeed').textContent));
 A.equal(await s.d('price'),'');A.equal(await s.page.locator('#chPrice').textContent(),'');
 A.equal(await s.d('source'),'live');A.equal(await s.d('closed'),closed);A.match(await s.feed(),/закрытые свечи до/);
 // Связь есть, но данные из прошлого.
 m.fail=null;m.late=3*3600000;await s.page.evaluate(()=>dispatchEvent(new Event('online')));
 await s.page.waitForFunction(()=>/устарела|старый/.test(document.getElementById('chFeed').textContent));A.equal(await s.d('closed'),closed);
 m.late=0;await s.page.evaluate(()=>dispatchEvent(new Event('online')));
 await s.page.waitForFunction(()=>/Живой рынок/.test(document.getElementById('chFeed').textContent));A.notEqual(await s.d('price'),'');
 await s.done();
});
test('старый ответ с согласованным старым временем, чужие часы, время назад, смена пары',async()=>{
 const m=exchange();m.stale=1800000;const s=await start(m);
 const says=(re)=>s.page.waitForFunction(x=>new RegExp(x).test(document.getElementById('chFeed').textContent),re.source,{timeout:9000});
 const again=()=>s.page.evaluate(()=>dispatchEvent(new Event('online')));
 // Холодный старт: ни цены, ни свечей из прошлого.
 await says(/Часы/);A.equal(await s.page.locator('#chPrice').textContent(),'');A.notEqual(await s.d('source'),'live');
 m.stale=0;await again();await s.until('source','live');const last=await s.d('last'),closed=await s.d('closed');
 for(const [stale,re] of [[1800000,/Часы/],[-1800000,/Часы/],[5000,/устаревш/]]){
  m.stale=stale;await again();await says(re);A.equal(await s.d('price'),'');A.equal(await s.d('open'),'');
  A.equal(await s.d('last'),last);A.equal(await s.d('closed'),closed);m.stale=0;await again();await says(/Живой рынок/);A.notEqual(await s.d('price'),'');
 }
 // Время не идёт назад и при смене пары.
 m.stale=20000;await s.page.fill('#chSymbol','sol');await s.page.press('#chSymbol','Enter');await says(/устаревш/);A.equal(await s.page.locator('#chPrice').textContent(),'');
 m.stale=0;await again();await s.until('symbol','SOLUSDT');await says(/Живой рынок/);
 // Пробная сделка на старом ответе не включается и ничего не записывает.
 m.stale=1800000;await s.page.click('#trStart');await s.page.waitForFunction(()=>/Часы/.test(document.getElementById('trFeed').textContent));
 A.equal(await s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),null);
 await s.done();
});
test('смена пары: опоздавший ответ прежней пары отбрасывается, неизвестная пара объяснена',async()=>{
 const m=exchange();let release;m.hold={match:'BTCUSDT',until:new Promise(r=>release=r)};
 const s=await start(m);await s.page.fill('#chSymbol','sol');await s.page.press('#chSymbol','Enter');
 await s.until('symbol','SOLUSDT');release();m.hold=null;await s.page.waitForTimeout(400);
 A.equal(await s.d('symbol'),'SOLUSDT');A.match(await s.page.locator('#chName').textContent(),/^SOL/);
 await s.page.fill('#chSymbol','nope');await s.page.press('#chSymbol','Enter');
 await s.page.waitForFunction(()=>/не знает пару NOPEUSDT/.test(document.getElementById('chEmpty').textContent));
 A.ok(await s.page.locator('#chEmpty').isVisible());
 const n=m.calls.length;await s.page.waitForTimeout(3500);A.equal(m.calls.length,n);
 // Выбор пары и интервала переживает перезапуск.
 await s.page.fill('#chSymbol','sol');await s.page.press('#chSymbol','Enter');await s.until('symbol','SOLUSDT');
 await s.page.click('[data-tf="1h"]');await s.until('tf','1h');await s.page.reload();await s.until('symbol','SOLUSDT');A.equal(await s.d('tf'),'1h');
 await s.done();
});
test('запрет доступа и лимит Binance останавливают запросы',async()=>{
 for(const [code,text] of [[451,/закрыл доступ/],[429,/Пауза до/]]){
  const m=exchange();m.fail=code;const s=await start(m);
  await s.page.waitForFunction(t=>new RegExp(t).test(document.getElementById('chFeed').textContent),text.source);
  const n=m.calls.length;await s.page.waitForTimeout(5500);A.equal(m.calls.length,n);await s.done();
 }
});
test('архив подписан, работает без сети, на всех интервалах, рынок возвращается',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m);
 await s.page.click('#chArchive');await s.until('source','archive');A.match(await s.feed(),/архив/i);
 const n=m.calls.length;await s.page.click('#chLayer');
 for(const f of ['1m','3m','5m','1h','4h','1d','1w','1M','15m']){
  await s.page.click(`[data-tf="${f}"]`);A.equal(await s.d('tf'),f);
  for(const mode of ['low','high','all'])for(const w of ['1','2','3']){
   await s.page.selectOption('#chMode',mode);await s.page.selectOption('#chWidth',w);
   const tags=(await s.d('marks')).split(' ').map(x=>x.split(':')[0]);A.ok(tags.length>1,f+mode+w);
   if(mode==='low')A.ok(tags.every(t=>['L','HL','LL','EQL'].includes(t)));
   if(mode==='high')A.ok(tags.every(t=>['H','HH','LH','EQH'].includes(t)));
  }
 }
 A.equal(await s.d('price'),'');A.equal(m.calls.length,n);
 m.fail=null;await s.page.click('#chLive');await s.until('source','live');A.match(await s.feed(),/Живой/);
 await s.done();
});
test('повтор истории не показывает будущее, рынок ждёт',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');await s.page.click('#chLayer');
 const all=(await s.d('marks')).split(' '),n=m.calls.length;
 await s.page.evaluate(()=>{const r=document.getElementById('chRange');r.value=600;r.dispatchEvent(new Event('input'))});
 A.equal(await s.d('closed'),'600');A.equal(await s.d('open'),'');A.equal(await s.d('price'),'');
 const last=+await s.d('last'),part=(await s.d('marks')).split(' ');
 A.ok(part.every(x=>+x.split(':')[1]<=last-2*15*MIN));A.deepEqual(all.slice(0,part.length),part);
 await s.page.click('#chNext');A.equal(await s.d('closed'),'601');await s.page.click('#chPrev');await s.page.click('#chPrev');A.equal(await s.d('closed'),'599');
 await s.page.waitForTimeout(3500);A.ok(m.calls.length<=n+2);
 await s.page.click('#chLive');await s.until('closed','999');await s.done();
});
test('нажатие на метку сравнивает две точки, кнопки листают',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');await s.page.click('#chLayer');
 await s.page.click('#chBack');const text=await s.page.locator('#chNote').textContent();
 A.match(text,/^(HL|LL|HH|LH|EQL|EQH) · .*→.*подтверждено/);
 const box=await s.page.locator('#chPlot').boundingBox();let hit='';
 for(let x=box.x+80;x<box.x+box.width-120&&!hit;x+=30){
  await s.page.mouse.click(x,box.y+box.height*.4);const t=await s.page.locator('#chNote').textContent();if(/подтверждено/.test(t)&&t!==text)hit=t;
 }
 A.ok(hit);await s.done();
});
test('радар работает рядом с графиком, монета открывается на графике',async()=>{
 const m=exchange();m.now=floor(Date.now(),MIN)+20000;const base=Date.now();
 const real=Object.getOwnPropertyDescriptor(m,'now').value-base;Object.defineProperty(m,'now',{get:()=>Date.now()+real});
 const s=await start(m);await s.until('source','live');
 A.ok(!await s.page.locator('#paper').isVisible());
 await s.page.click('#run');await s.page.click('[data-screen=radar]');A.ok(!await s.page.locator('#enotChart').isVisible());
 await s.page.waitForFunction(()=>/3 \/ 3/.test(document.getElementById('total').textContent),null,{timeout:20000});
 await s.page.selectOption('#mode','all');await s.page.setChecked('#weak',false);await s.page.setChecked('#liquid',false);
 await s.page.click('#rows a[href*="digash"][href$="XRPUSDT"]');
 await s.until('symbol','XRPUSDT');A.equal(await s.d('tf'),'1m');A.ok(await s.page.locator('#enotChart').isVisible());
 A.equal(await s.page.locator('#run').textContent(),'Остановить');
 await s.page.click('[data-screen=paper]');A.ok(await s.page.locator('#paper').isVisible());A.ok(!await s.page.locator('#tabs').isVisible());
 await s.done();
});
test('телефон: без вылета вбок, касание выбирает метку',async()=>{
 const m=exchange(),s=await start(m,{size:{width:390,height:844},touch:true});await s.until('source','live');
 await s.page.tap('#chLayer');
 for(const name of ['chart','radar','paper','proof']){
  await s.page.tap(`[data-screen=${name}]`);
  A.ok(await s.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name);
 }
 await s.page.tap('[data-screen=chart]');const box=await s.page.locator('#chPlot').boundingBox();let ok=false;
 for(let x=box.x+30;x<box.x+box.width-90&&!ok;x+=24){await s.page.touchscreen.tap(x,box.y+box.height*.4);await s.page.waitForTimeout(350);ok=/подтверждено/.test(await s.page.locator('#chNote').textContent())}
 A.ok(ok);await s.done();
});
test('пробная сделка: журнал равен движку, перезапуск, обрыв, пауза, вторая вкладка',async()=>{
 const m=exchange(),size=36e5;m.now=floor(Date.now(),size)+1000;const s=await start(m);
 await s.until('source','live');A.ok(await s.page.locator('#trStart').isEnabled());
 await s.page.click('[data-tf="1h"]');await s.until('tf','1h');await s.page.click('#trStart');
 const book=()=>s.page.evaluate(()=>JSON.parse(localStorage.getItem('enot-trial-v1')));
 await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));
 const from=(await book()).state.cursor;A.equal(from,floor(m.now,size)-size);A.equal((await book()).events.length,0);
 const tick=async()=>{await s.page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));};
 const sync=()=>reach(s.page,floor(m.now,size)-size);
 // Движок идёт теми же шагами, что и программа: от времени показа зависит, можно ли ещё войти.
 const e={state:Trade.create(1000,from),events:[]},follow=()=>{
  const q=new URLSearchParams({symbol:'BTCUSDT',interval:'1h',startTime:from-250*size,limit:1000});
  e.events.push(...Trade.advance(e.state,parse(m.klines(q),'1h',m.now).closed,'1h',Trade.base,{now:m.now}));
 };
 const same=async()=>{const b=await book(),plain=x=>x.map(({type,t,d,why,entry,stop,price})=>({type,t,d,why,entry,stop,price}));A.deepEqual(plain(b.events),plain(JSON.parse(JSON.stringify(e.events))));A.equal(b.state.cursor,e.state.cursor);return b};
 for(let i=0;i<40;i++){m.now+=size;await tick();await sync();follow()}
 let b=await same();A.ok(b.events.some(e=>e.type==='exit'));A.ok(b.events.filter(e=>e.type==='plan'||e.type==='skip').every(e=>e.intime));
 // Счёт сходится с журналом, стоп есть у каждого входа.
 const net=b.events.filter(e=>e.type==='exit').reduce((x,e)=>x+e.net,0);A.ok(Math.abs(b.state.equity-1000-net)<1e-9);
 A.ok(b.events.filter(e=>e.type==='enter').every(e=>e.d*(e.entry-e.stop)>0));
 A.ok(await s.page.locator('#trRows tr').count()>3);A.ok(+await s.page.locator('#trial').getAttribute('data-pins')>1);
 // Обрыв: ничего не записано, потом досчитано.
 m.fail='offline';m.now+=3*size;await tick();await s.page.waitForFunction(()=>/Нет связи/.test(document.getElementById('trFeed').textContent));
 A.equal((await book()).state.cursor,b.state.cursor);m.fail=null;await tick();await sync();follow();await same();
 // Программа была закрыта 30 часов: решения восстановлены и помечены.
 await s.page.goto('about:blank');m.now+=30*size;const old=b.events.length;await s.page.goto(url);await sync();follow();b=await same();
 A.ok(b.events.slice(old).some(e=>e.type!=='enter'&&!e.intime));
 const two=await start(m,{context:s.ctx});await two.page.waitForFunction(()=>/другой вкладке/.test(document.getElementById('trNow').textContent));
 A.ok(!await two.page.locator('#trStart').isEnabled());await two.page.close();
 // Закрытие журнала сохраняет файл.
 s.page.on('dialog',d=>d.accept());const [file]=await Promise.all([s.page.waitForEvent('download'),s.page.click('#trStop')]);
 A.match(file.suggestedFilename(),/^enot-trial-BTC-1h/);A.equal(await book(),null);A.ok(await s.page.locator('#trStart').isVisible());
 await s.done();
});
test('виртуальный счёт: риск 2%, пополнение в журнале и в итогах, испытания на экране',async()=>{
 const m=exchange(),size=36e5;m.now=floor(Date.now(),size)+1000;const s=await start(m);
 await s.until('source','live');await s.page.click('[data-tf="1h"]');await s.until('tf','1h');
 // Настройка риска видна на вкладке «Сделки» до запуска и попадает в журнал.
 await s.page.click('[data-screen=paper]');await s.page.selectOption('#trRisk','0.02');await s.page.click('#trStart');
 const KEY='enot-trial-v1',book=()=>s.page.evaluate(k=>JSON.parse(localStorage.getItem(k)),KEY);
 await s.page.waitForFunction(k=>localStorage.getItem(k),KEY);let b=await book();A.equal(b.risk,.02);A.ok(!await s.page.locator('#trRisk').isVisible());
 // Почти пустой счёт: было внесено 1000, осталось 3.
 const from=b.state.cursor,was=entered({d:1,t:from-size,entry:100,stop:99,target:102,risk:1,qty:1}),lost={type:'exit',t:from,bar:from,d:1,opened:from-size,entry:100,stop:99,target:102,price:99,why:'stop',qty:1,gross:-996,costs:1,funding:0,net:-997,r:-1,netR:-1.1,equity:3,seen:from,intime:true};
 await s.page.evaluate(([k,e])=>{const j=JSON.parse(localStorage.getItem(k));j.state.equity=3;j.events=e;localStorage.setItem(k,JSON.stringify(j))},[KEY,[...was,lost]]);await s.page.reload();
 const tick=()=>s.page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
 for(let i=0;i<40;i++){m.now+=size;await tick();await s.page.waitForFunction(([k,t])=>JSON.parse(localStorage.getItem(k)).state.cursor===t,[KEY,floor(m.now,size)-size],{timeout:9000,polling:50})}
 b=await book();A.equal(b.events.filter(e=>e.type==='refill').length,1);A.equal(b.state.deposited,2000);A.equal(b.state.refills,1);
 const q=new URLSearchParams({symbol:'BTCUSDT',interval:'1h',startTime:from-250*size,limit:1000}),state={...Trade.create(1000,from),equity:3};
 const events=Trade.advance(state,parse(m.klines(q),'1h',m.now).closed,'1h',{...Trade.base,risk:.02});A.deepEqual(b.events.slice(3).map(e=>[e.type,e.t,e.qty]),JSON.parse(JSON.stringify(events)).map(e=>[e.type,e.t,e.qty]));
 await s.page.click('[data-screen=paper]');const text=await s.page.locator('#trStats').textContent(),sum=V.summary(b.events);
 A.match(text,/Внесено 2.000,00 USDT/);A.match(text,/Из них пополнений 1 на 1.000,00 USDT/);A.ok(sum.net<-900);
 A.match(text,new RegExp('Итог −'+Math.abs(sum.net).toFixed(2).replace(/(\d)(\d{3}\.)/,'$1.$2').replace(/\.(\d\d)$/,',$1')));
 await s.page.locator('#trBox summary').click();A.match(await s.page.locator('#trRows').textContent(),/Пополнение1.000 USDTДенег не хватало/);
 // Испытания: строки равны trials.json, риск основной пачки первым.
 A.ok(!await s.page.locator('#virtual').isVisible());for(const x of ['chart','radar']){await s.page.click('[data-screen='+x+']');A.ok(!await s.page.locator('#virtual').isVisible(),x)}
 await s.page.click('[data-screen=proof]');A.ok(await s.page.locator('#virtual').isVisible());A.ok(await s.page.locator('#proof').isVisible());const T=require('./trials.json'),rows=s.page.locator('#vaRows tr');A.equal(await rows.count(),T.packs.length);
 for(let i=0;i<T.packs.length;i++){
  const p=T.packs[i],cells=await rows.nth(i).locator('td').allTextContents(),n=x=>+x.split('·')[0].replace(/−/,'-').replace(/[^\d-]/g,'');
  A.equal(cells[1],p.pack==='random'?'Придумано':'История');A.equal(n(cells[2]),Math.round(p.deposited));A.equal(n(cells[3]),Math.round(p.equity));A.equal(n(cells[6]),Math.round(p.net));A.ok(Math.abs(n(cells[3])-n(cells[2])-n(cells[6]))<=1);A.equal(n(cells[10]),p.trades);
  A.equal(n(cells[5]),-Math.round(p.costs));A.ok(Math.abs(n(cells[4])+n(cells[5])-n(cells[6]))<=1);
 }
 // По интервалам: сумма трёх строк равна общей. «Итог» виден без прокрутки таблицы.
 const F=await s.page.locator('#vaFrames tr').evaluateAll(a=>a.map(r=>[...r.cells].map(c=>c.textContent)));A.equal(F.length,6);
 for(const p of T.packs.filter(p=>p.pack==='history')){const f=F.filter(r=>r[1]===p.risk*100+'%').map(r=>r.map(x=>+x.replace(/−/,'-').replace(/[^\d-]/g,'')));for(const [i,v] of [[3,p.net+p.costs],[4,-p.costs],[5,p.net],[6,p.trades]])A.ok(Math.abs(f.reduce((a,r)=>a+r[i],0)-v)<=2)}
 A.ok(await rows.first().evaluate(r=>r.cells[6].getBoundingClientRect().right<=r.closest('.frame').getBoundingClientRect().right));A.match(await s.page.locator('#virtual').textContent(),/не участвует/);
 A.match(await s.page.locator('#vaVerdict').textContent(),/теряет деньги/);
 for(const width of [1360,390]){await s.page.setViewportSize({width,height:844});A.ok(await s.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),String(width))}
 await s.done();
});
test('журнал не сохраняется или повреждён: наблюдение останавливается, старое не стирается',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');
 await s.page.evaluate(()=>{const f=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='enot-trial-v1')throw Error('full');return f.call(this,k,v)}});
 await s.page.click('#trStart');await s.page.waitForFunction(()=>/не сохранился/.test(document.getElementById('trFeed').textContent));
 A.equal(await s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),null);
 await s.page.evaluate(()=>{delete Storage.prototype.setItem});await s.page.reload();
 for(const text of ['{битый','{"v":1}']){
  await s.page.evaluate(x=>localStorage.setItem('enot-trial-v1',x),text);await s.page.reload();
  await s.page.waitForFunction(()=>/повреждён/.test(document.getElementById('trNow').textContent));
  A.equal(await s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),text);
 }
 await s.done();
});
test('сделки на архиве: до выбранной свечи, вкладка «Проверка» без сети',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m);
 await s.page.click('#chArchive');await s.page.click('#chTrades');await s.page.click('[data-tf="1h"]');
 const pins=async()=>+await s.page.locator('#trial').getAttribute('data-pins'),all=await pins();A.ok(all>10);
 await s.page.evaluate(()=>{const r=document.getElementById('chRange');r.value=250;r.dispatchEvent(new Event('input'))});A.ok(await pins()<all&&await pins()>0);
 await s.page.click('[data-screen=proof]');A.equal(await s.page.locator('#pfRows tr').count(),9);A.match(await s.page.locator('#pfVerdict').textContent(),/не зарабатывает/);
 await s.page.locator('#pfPlot [data-v="3"]').click();A.match(await s.page.locator('#pfTip').textContent(),/^1 ч · точка ±1/);A.ok(!await s.page.locator('#trial').isVisible());
 await s.done();
});
test('EVAL03: проверять нечего, сроки и репетиция на экране',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m),R=require('./exam.json'),box=s.page.locator('#exam'),text=x=>s.page.locator(x).textContent();A.ok(!await box.isVisible());
 await s.page.click('#screens [data-screen=proof]');A.ok(await box.isVisible());for(const x of ['chart','radar','paper']){await s.page.click('[data-screen='+x+']');A.ok(!await box.isVisible(),x)}
 A.equal(R.today.able,0);A.equal(R.today.tried,9);A.equal(await box.getAttribute('data-able'),'0');A.equal(await text('#exVerdict'),'Проверять нечего');A.match(await text('#exWhy'),/^Ни у одной из 9 версий/);
 const terms=await s.page.locator('#exTerms tr').allTextContents(),routes=await s.page.locator('#exRoutes tr').allTextContents();A.equal(terms.length,4);A.match(terms[0],/^\+0,05 R/);A.equal(routes.length,6);
 A.ok(routes.every(x=>/ из 200$/.test(x)&&!/undefined|null|NaN/.test(x)),routes.join());A.ok(!/undefined|null|NaN/.test(await box.textContent()));
 await s.done();
});
test('BRAIN-07: пропала ли польза, ответ на экране и журнал не тронут',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m),R=require('./drift.json'),live=s.page.locator('#drLive');A.ok(!await s.page.locator('#drift').isVisible());
 await s.page.click('#screens [data-screen=proof]');A.ok(await s.page.locator('#drift').isVisible());for(const x of ['chart','radar','paper']){await s.page.click('[data-screen='+x+']');A.ok(!await s.page.locator('#drift').isVisible(),x)}
 A.ok(R.net.interval[0]<=0);A.match(await s.page.locator('#drVerdict').textContent(),/Польза не доказана/);A.equal(await s.page.locator('#drRows tr').count(),4);A.match(await live.textContent(),/не включена/);
 // Две закрытые сделки и одна открытая: только чтение, «держится» и «пропала» говорить нельзя.
 const engine=(await s.page.content()).match(/log\.engine==='(\w{12})'/)[1],put=(engine,symbol)=>s.page.evaluate(([engine,symbol])=>{const raw=JSON.stringify({v:1,engine,symbol,tf:'1h',since:0,events:[{type:'exit',opened:1,t:2,netR:-1.1,r:-1},{type:'refill',t:3},{type:'exit',opened:3,t:4,netR:1.8,r:2}],state:{pos:{t:5}}});localStorage.setItem('enot-trial-v1',raw);return raw},[engine,symbol]);
 for(const x of [['old','BTCUSDT'],[engine,'PEPEUSDT']]){await put(...x);await s.page.click('#screens [data-screen=proof]');A.match(await live.textContent(),/польза не проверялась/)}
 const raw=await put(engine,'BTCUSDT');
 await s.page.click('#screens [data-screen=proof]');A.match(await live.textContent(),/закрыто 2, открыто 1\. Ответ: сравнивать не с чем/);A.equal(await s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),raw);
 await s.page.evaluate(()=>localStorage.setItem('enot-trial-v1','{битый'));await s.page.click('#screens [data-screen=proof]');A.match(await live.textContent(),/не читается/);
 await s.page.evaluate(()=>localStorage.removeItem('enot-trial-v1'));await s.done();
});
test('BRAIN-06: помогает ли память, соседи с источником, журнал не тронут',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m),R=require('./memory.json'),say=s.page.locator('#meCase');A.ok(!await s.page.locator('#memory').isVisible());
 await s.page.click('#screens [data-screen=proof]');A.ok(await s.page.locator('#memory').isVisible());for(const x of ['chart','radar','paper']){await s.page.click('[data-screen='+x+']');A.ok(!await s.page.locator('#memory').isVisible(),x)}
 A.equal(R.real.state,'silent');A.match(await s.page.locator('#meVerdict').textContent(),/не помогает/);A.equal(await s.page.locator('#meRows tr').count(),3);
 // Пример с экрана равен расчёту по всей истории.
 await s.page.click('#screens [data-screen=proof]');A.match(await say.textContent(),new RegExp('Похожих '+R.example.chosen+', они из '+R.example.weeks+' '));A.equal(await say.getAttribute('data-answer'),R.example.answer);A.equal(await s.page.locator('#meList li').count(),5);
 for(const t of await s.page.locator('#meList li').allTextContents())A.match(t,/^[A-Z]+ · (лонг|шорт) \d\d\.\d\d\.\d{4} · [+−]?\d+,\d\d R/);A.match(await s.page.locator('#meLeft').textContent(),/не похожи — \d+/);
 // Открытая сделка: соседи считаются по свечам до входа, запрос один, журнал только читается.
 const t=R.until+30*864e5,HOUR=36e5,engine=(await s.page.content()).match(/log\.engine!=='(\w{12})'/)[1];
 const go=(tf,rows)=>s.page.evaluate(([engine,tf,t,rows])=>{window.asked=[];window.get=async p=>{window.asked.push(p);if(!rows)throw Error('нет');return rows};const raw=JSON.stringify({v:1,engine,symbol:'BTCUSDT',tf,since:0,events:[],state:{pos:{t,d:1,stop:95,entry:100,risk:5,target:110,qty:1}}});localStorage.setItem('enot-trial-v1',raw);return raw},[engine,tf,t,rows]);
 const rows=Array.from({length:200},(_,i)=>[t-(200-i)*HOUR,'100','102','98',String(100+Math.sin(i)),'1',0,String(1e6+i*1e3)]);
 await go('4h',rows);await s.page.click('#screens [data-screen=proof]');await s.page.waitForTimeout(50);A.match(await say.textContent(),/^Пример/);
 const raw=await go('1h',rows);await s.page.click('#screens [data-screen=proof]');await s.page.waitForFunction(()=>/^Открытая сделка: BTC/.test(document.getElementById('meCase').textContent));
 A.match(await say.textContent(),/Похожих \d+/);const asked=await s.page.evaluate(()=>window.asked);A.equal(asked.length,1);A.match(asked[0],new RegExp('endTime='+(t-1)+'&limit=200'));
 await s.page.click('#screens [data-screen=proof]');await s.page.waitForTimeout(50);A.equal(await s.page.evaluate(()=>window.asked.length),1);A.equal(await s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),raw);
 await s.page.evaluate(()=>localStorage.removeItem('enot-trial-v1'));await s.page.click('#screens [data-screen=proof]');await s.page.waitForFunction(()=>/^Пример/.test(document.getElementById('meCase').textContent));
 await go('1h',null);await s.page.click('#screens [data-screen=proof]');await s.page.waitForFunction(()=>/свечи до входа не получены/.test(document.getElementById('meCase').textContent));A.equal(await s.page.locator('#meList li').count(),0);
 await s.page.evaluate(()=>localStorage.removeItem('enot-trial-v1'));await s.done();
});
// Восстановление: журнал обязан сам объяснять открытую позицию, поэтому подставляем и план, и вход.
const entered=p=>[{type:'plan',t:p.t,d:p.d,stop:p.stop,tag:'HL',other:'HH',point:p.t,price:p.entry,share:.1,seen:p.t,intime:true},{type:'enter',...p,seen:p.t,intime:true}];
const whole=s=>({...Trade.create(1000,s.cursor),...s});
// Журнал из настоящей программы, состояние подставлено, программа открыта заново.
async function resume(m,tf,state,at){
 state=whole(state);const past=state.pos?entered(state.pos):[];
 const s=await start(m);await s.until('source','live');await s.page.click(`[data-tf="${tf}"]`);await s.until('tf',tf);await s.page.click('#trStart');
 await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));
 const raw=()=>s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),said=()=>s.page.waitForFunction(()=>document.getElementById('trFeed').textContent&&document.getElementById('trFeed').dataset.state!=='wait',null,{timeout:9000});
 await s.page.evaluate(([x,e])=>{const k='enot-trial-v1',j=JSON.parse(localStorage.getItem(k));j.state=x;j.events=e;localStorage.setItem(k,JSON.stringify(j))},[state,past]);
 const before=await raw();A.deepEqual(JSON.parse(before).state,state);
 await s.page.goto('about:blank');m.now=at;
 const load=async()=>{await s.page.goto(url);await said()};
 const tick=async()=>{await s.page.evaluate(()=>{document.getElementById('trFeed').textContent='';document.dispatchEvent(new Event('visibilitychange'))});await said()};
 // Отказ виден, журнал не изменился ни на знак.
 const refused=async(why)=>{A.equal(await s.page.locator('#trFeed').getAttribute('data-state'),'lost',why);A.equal(await raw(),before,why)};
 // После возврата данных: ровно тот же результат, что у движка на полном ряду, и никаких повторов.
 const healed=async(want)=>{
  await tick();A.equal(await s.page.locator('#trFeed').getAttribute('data-state'),'live');
  const text=await raw(),got=JSON.parse(text);
  // Журнал хранит 300 последних отказов, сделки хранит все.
  const skips=want.events.filter(e=>e.type==='skip'),old=new Set(skips.slice(0,Math.max(0,skips.length-300)));
  A.equal(got.forgotten||0,old.size);A.deepEqual(got.events.slice(past.length).map(({seen,intime,...e})=>e),JSON.parse(JSON.stringify(want.events.filter(e=>!old.has(e)))));A.deepEqual(got.state,JSON.parse(JSON.stringify(want.state)));
  await tick();await tick();A.equal(await raw(),text);await load();A.equal(await raw(),text);return got;
 };
 return {...s,load,tick,refused,healed};
}
// Полный ряд прямо из имитации биржи, без кода загрузки программы.
function full(m,tf,state,from){
 const size=next(0,tf),rows=[],x=JSON.parse(JSON.stringify(whole(state))),funding=[];
 for(let t=from;t<=m.now;t+=size)rows.push(m.bar('BTCUSDT',tf,t,t+size>m.now));
 for(let t=floor(from,m.hours*36e5);t+3<=m.now;t+=m.hours*36e5)funding.push([t+3,m.rate]);
 return {events:Trade.advance(x,parse(rows,tf,m.now).closed,tf,Trade.base,{funding,now:m.now}),state:x};
}
const H=36e5;
test('CORE-RESUME-GAP-29: неполный ответ не превращает стоп в цель',async()=>{
 const m=exchange(),T=floor(Date.now(),H)-10*H;m.rate=0;
 const bars={0:[100,102,98,100],1:[100,101,94,100],2:[100,111,99,110],3:[110,111,109,110]};
 m.shape=t=>bars[(t-T)/H]||[100,102,99,100];
 const state={cursor:T,equity:1000,pos:{d:1,t:T,entry:100,stop:95,target:110,risk:5,qty:1},plan:null};
 const s=await resume(m,'1h',state,T+3*H+1000);
 const cuts={
  'нет +1 и всего до неё':r=>r.filter(x=>x[0]>T+H),'нет только +1':r=>r.filter(x=>x[0]!==T+H),
  'есть +1, но нет предыстории':r=>r.filter(x=>x[0]>T),'есть позиция, но нет предыстории':r=>r.filter(x=>x[0]>=T),
  'не хватает одной первой свечи':r=>r.slice(1),'не хватает последних':r=>r.filter(x=>x[0]<=T+H),
  'только прошлое':r=>r.filter(x=>x[0]<T),'пусто':()=>[],'не список':()=>({}),
  'лишняя свеча раньше запроса':r=>[[r[0][0]-H,...r[0].slice(1,6),r[0][0]-1,...r[0].slice(7)],...r],'повтор свечи':r=>[...r.slice(0,9),...r.slice(8)]};
 let first=true;
 for(const [why,cut] of Object.entries(cuts)){m.cut=cut;await(first?s.load():s.tick());first=false;await s.refused(why)}
 // Перезапуск во время неполных ответов тоже ничего не портит.
 m.cut=cuts['нет +1 и всего до неё'];await s.load();await s.refused('перезапуск');
 m.cut=null;const got=await s.healed(full(m,'1h',state,T-250*H)),exits=got.events.filter(e=>e.type==='exit');
 A.equal(exits.length,1);A.equal(exits[0].why,'stop');A.ok(Math.abs(got.state.equity-994.8635)<1e-9);
 await s.done();
});
test('восстановление через страницы: стык, короткие страницы, большой перерыв',async()=>{
 const S=3e5,m=exchange();m.now=floor(Date.now(),S)-2300*S+1000;const T=floor(m.now,S)-S;
 const state=Trade.create(1000,T),s=await resume(m,'5m',state,m.now+2300*S);
 const second=T+750*S,later=f=>r=>r[0]?.[0]>=second?f(r):r;
 m.cut=later(r=>r.slice(1));await s.load();await s.refused('вторая страница без первой свечи');
 for(const [why,f] of [['вторая страница пуста',()=>[]],['вторая повторяет хвост первой',r=>[m.bar('BTCUSDT','5m',r[0][0]-S,false),...r]],['дыра внутри второй',r=>r.filter((_,i)=>i!==5)]]){m.cut=later(f);await s.tick();await s.refused(why)}
 m.cut=null;const n=m.calls.length,got=await s.healed(full(m,'5m',state,T-250*S));A.ok(got.events.length>100);
 A.ok(m.calls.slice(n).filter(c=>/klines.*startTime/.test(c)).length>=3);
 await s.done();
 // Биржа отдаёт меньше, чем просили: это не конец данных.
 const k=exchange();k.now=m.now-2300*S;const z=await resume(k,'5m',Trade.create(1000,T),m.now);
 k.page=500;await z.load();const short=JSON.parse(await z.page.evaluate(()=>localStorage.getItem('enot-trial-v1')));
 A.equal(short.state.cursor,got.state.cursor);A.deepEqual(short.state,got.state);A.equal(short.events.length,got.events.length);
 await z.done();
});
test('финансирование длинной позиции: все страницы, без дыр, цена своей свечи',async()=>{
 const m=exchange(),T=floor(Date.now(),8*H)-1200*H;m.hours=1;m.rate=.00001;
 // Цена медленно растёт: неверная свеча для старых ставок сразу меняет сумму. Последняя закрытая свеча задевает стоп.
 m.shape=t=>{const i=(t-T)/H,p=100+i/100;return i===1150?[p,p+1,80,p]:[p,p+1,p-1,p]};
 const state={cursor:T+900*H,equity:1000,pos:{d:1,t:T,entry:100,stop:85,target:130,risk:15,qty:.5},plan:null};
 const s=await resume(m,'1h',state,T+1151*H+1000);let first=true;
 for(const [why,cut] of [['пусто',()=>[]],['нет начала',r=>r.filter(x=>x[0]>T+20*H)],['нет конца',r=>r.filter(x=>x[0]<T+1100*H)],['дыра',r=>r.filter(x=>x[0]<T+500*H||x[0]>T+520*H)],['не число',r=>[[r[0]?.[0],'x'],...r.slice(1)]],['назад во времени',r=>r.slice().reverse()]]){
  m.cutFunding=cut;await(first?s.load():s.tick());first=false;await s.refused(why);
 }
 m.cutFunding=null;const n=m.calls.length,got=await s.healed(full(m,'1h',state,T-250*H)),e=got.events.find(x=>x.type==='exit');
 A.equal(e.why,'stop');A.ok(m.calls.slice(n).filter(c=>c.startsWith('fundingRate')).length>=2);
 // Отдельный счёт в лоб: 1150 ставок, каждая по цене открытия своей свечи.
 let paid=0;for(let i=1;i<=1150;i++)paid+=.5*(100+i/100)*.00001;A.ok(Math.abs(e.funding-paid)<1e-9,e.funding+' '+paid);
 await s.done();
});
test('RISK03: задним числом не входим, вовремя входим',async()=>{
 // Час, на закрытии которого движок ставит план.
 const m=exchange();let B=floor(Date.now(),H)-60*H;const rows=b=>{const r=[];for(let t=b-252*H;t<b;t+=H)r.push(m.bar('BTCUSDT','1h',t,false));return parse(r,'1h',b).closed};
 while(!Trade.advance(Trade.create(1000,B-2*H),rows(B),'1h').some(e=>e.type==='plan'))B+=H;
 for(const [delay,type] of [[110000,'plan'],[600000,'skip']]){
  m.now=B-H+1000;const s=await start(m);await s.until('source','live');await s.page.click('[data-tf="1h"]');await s.until('tf','1h');await s.page.click('[data-screen=paper]');await s.page.click('#trStart');
  await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));await s.page.goto('about:blank');m.now=B+delay;await s.page.goto(url);
  await s.page.waitForFunction(t=>JSON.parse(localStorage.getItem('enot-trial-v1')).state.cursor===t,B-H,{timeout:9000,polling:50});
  const b=await s.page.evaluate(()=>JSON.parse(localStorage.getItem('enot-trial-v1'))),e=b.events.at(-1);A.equal(e.type,type);await s.page.click('[data-screen=paper]');
  if(type==='skip'){A.equal(e.why,'late');A.equal(b.state.plan,null);A.match(await s.page.locator('#trNow').textContent(),/поздно, задним числом не вхожу/)}
  else{A.ok(b.state.plan);A.match(await s.page.locator('#trGuard').textContent(),/стоп/i)}
  await s.done();
 }
});
test('RISK03: защита видна, без связи неизвестна, журнал со сбитым счётом не продолжается',async()=>{
 const m=exchange(),T=floor(Date.now(),H)-10*H;m.rate=0;m.shape=()=>[100,102,98,100];
 const s=await resume(m,'1h',{cursor:T,equity:1000,pos:{d:1,t:T,entry:100,stop:95,target:110,risk:5,qty:1},plan:null},T+2*H+1000);await s.load();
 await s.page.click('[data-screen=paper]');const line=s.page.locator('#trGuard'),state=()=>line.getAttribute('data-state');
 A.ok(await line.isVisible());A.equal(await state(),'ok');A.match(await line.textContent(),/Защита стоит: виртуальный стоп 95,00, сверено в \d\d:\d\d/);
 m.fail='offline';await s.tick();A.equal(await state(),'unknown');A.match(await line.textContent(),/Защита неизвестна\. Последняя сверка в \d\d:\d\d.*Новых входов нет/);
 m.fail=null;await s.tick();A.equal(await state(),'ok');
 // Текущая свеча задела стоп.
 m.shape=t=>t+H>m.now?[100,102,94,96]:[100,102,98,100];await s.tick();A.equal(await state(),'hit');
 // Счёт исправлен мимо журнала.
 await s.page.evaluate(()=>{const k='enot-trial-v1',j=JSON.parse(localStorage.getItem(k));j.state.equity+=50;localStorage.setItem(k,JSON.stringify(j))});
 const raw=()=>s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),before=await raw();m.now+=3*H;await s.page.reload();
 await s.page.waitForFunction(()=>/не сходится/.test(document.getElementById('trNow').textContent));await s.page.waitForTimeout(300);A.equal(await raw(),before);A.equal(await state(),'unknown');
 await s.done();
});
test('RISK03: учебные сбои на экране, все сценарии сходятся с биржей',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m),R=require('./guard.json');A.ok(!await s.page.locator('#guard').isVisible());
 await s.page.click('[data-screen=proof]');A.ok(await s.page.locator('#guard').isVisible());for(const x of ['chart','radar','paper']){await s.page.click('[data-screen='+x+']');A.ok(!await s.page.locator('#guard').isVisible(),x)}await s.page.click('[data-screen=proof]');
 const why=(await s.page.locator('#gdWhy').textContent()).replace(/\s/g,'');for(const n of [R.one,R.two,R.random])A.ok(why.includes(String(n)),String(n));A.match(why,/Нарушений0\./);
 const names=await s.page.locator('#gdScene option').allTextContents(),got={};A.equal(names.length,8);
 for(const name of names){
  await s.page.selectOption('#gdScene',{label:name});A.equal(await s.page.locator('#guard').getAttribute('data-equal'),'true',name);A.match(await s.page.locator('#gdEnd').textContent(),/заявок входа [01],/);
  got[name]=await s.page.locator('#gdRows tr').evaluateAll(l=>l.map(r=>[...r.cells].map(c=>c.textContent)));A.ok((await s.page.locator('#gdRows tr').last().boundingBox()).height>20);
 }
 const last=n=>got[n].at(-1);
 A.deepEqual(got['Программа упала сразу после входа'].map(r=>r[1]),['Неизвестна','Неизвестна','Потеряна','Стоит']);A.match(got['Программа упала сразу после входа'][2][4],/^Отказ/);
 A.equal(last('Связь пропала, стоп сработал без Енота')[4],'Можно');A.deepEqual(got['Биржа сняла стоп'].map(r=>r[1]),['Стоит','Неизвестна','Стоит']);
 A.equal(got['Стоп не ставится'][1][2],'позиции нет');A.match(got['Стоп не ставится'][2][4],/^Отказ/);A.equal(last('Стоп не ставится')[4],'Можно');
 A.deepEqual(got['Стоп пропал неизвестно почему'].map(r=>r[1]),['Стоит','Потеряна','Не нужна']);A.deepEqual(got['Стас взял управление, потом пропал стоп'].map(r=>r[1]),['Стоит','Стоит','Потеряна','Потеряна']);A.match(last('Стас взял управление, потом пропал стоп')[4],/Управляет Стас/);
 A.equal(last('Ответ на закрытие потерялся')[2],'позиции нет');A.equal(got['Запись оборвалась на середине'][0][2],'позиции нет');A.equal(last('Запись оборвалась на середине')[4],'Можно');
 for(const width of [1360,390]){await s.page.setViewportSize({width,height:844});A.ok(await s.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),String(width))}
 await s.done();
});
test('новая монета: короткая история принимается только целиком',async()=>{
 const m=exchange();m.now=floor(m.now,H)+1000;m.born=floor(m.now,H)-150*H;const s=await start(m);
 await s.until('source','live');await s.page.click('[data-tf="1h"]');await s.until('tf','1h');
 m.cut=r=>r.slice(3);await s.page.click('#trStart');await s.page.waitForFunction(()=>/не все свечи/.test(document.getElementById('trFeed').textContent));
 const raw=()=>s.page.evaluate(()=>localStorage.getItem('enot-trial-v1'));A.equal(await raw(),null);
 m.cut=null;await s.page.click('#trStart');await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));
 A.equal(JSON.parse(await raw()).initialCursor,floor(m.now,H)-H);
 const before=await raw(),tick=()=>s.page.evaluate(()=>{document.getElementById('trFeed').textContent='';document.dispatchEvent(new Event('visibilitychange'))});
 await s.page.waitForFunction(()=>document.getElementById('trFeed').dataset.state==='live');
 m.now+=5*H;m.cut=r=>r.slice(1);await tick();await s.page.waitForFunction(()=>/не все свечи/.test(document.getElementById('trFeed').textContent));A.equal(await raw(),before);
 m.cut=null;await reach(s.page,floor(m.now,H)-H);
 await s.done();
});
test('начало журнала: смена часа между запросами, прежний журнал без initialCursor',async()=>{
 const m=exchange();let B=floor(Date.now(),H)-60*H;
 // Берём час, где на свече перед границей есть решение: ошибка начала на одну свечу тогда заметна.
 const rows=b=>{const r=[];for(let t=b-252*H;t<b;t+=H)r.push(m.bar('BTCUSDT','1h',t,false));return parse(r,'1h',b).closed};
 while(!Trade.advance(Trade.create(1000,B-2*H),rows(B),'1h').length)B+=H;
 m.now=B+1000;const s=await start(m);await s.until('source','live');await s.page.click('[data-tf="1h"]');await s.until('tf','1h');
 const book=()=>s.page.evaluate(()=>JSON.parse(localStorage.getItem('enot-trial-v1')));
 m.stale=1010;await s.page.click('#trStart');
 await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));let b=await book();
 A.equal(b.since,B-10);A.equal(b.initialCursor,B-H);A.equal(b.state.cursor,B-H);
 const go=async()=>{m.stale=0;m.now+=30*H;await reach(s.page,floor(m.now,H)-H)};
 await go();b=await book();A.equal(b.initialCursor,B-H);A.ok(b.events.length>3);A.ok(b.events.every(e=>e.t>=B));
 // Прежний журнал продолжается, поле задним числом не придумывается.
 await s.page.evaluate(()=>{const k='enot-trial-v1',j=JSON.parse(localStorage.getItem(k));delete j.initialCursor;localStorage.setItem(k,JSON.stringify(j))});
 await s.page.reload();await s.until('source','live');await go();const c=await book();
 A.ok(!('initialCursor' in c));A.deepEqual(c.events.slice(0,b.events.length),b.events);A.ok(c.events.length>b.events.length);
 await s.done();
});
});
