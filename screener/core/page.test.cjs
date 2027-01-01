'use strict';
// Настоящий Chromium, ответы Binance имитируются. Нужен Playwright: node --test page.test.cjs
const {test:one,describe,before,after}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright'),{next,parse}=require('./market.js'),Trade=require('./trade.js');
const url=pathToFileURL(process.env.ENOT_PAGE||path.join(__dirname,'Enot.html')).href,MIN=60000;
let browser;
// Полная глубина, 20 страниц на каждый из четырёх периодов, нужна только проверкам истории (pages:20, настоящий файл).
// Остальные берут ту же сборку с двумя страницами: иначе почти всё время уходит на имитацию биржи.
const fs=require('node:fs'),os=require('node:os');let brief,quick;
before(async()=>{
 const html=fs.readFileSync(new URL(url),'utf8'),parts=html.split('PAGES=20;');A.equal(parts.length,2);
 brief=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'enot-page-')),'Enot.html');fs.writeFileSync(brief,parts.join('PAGES=2;'));quick=pathToFileURL(brief).href;
 browser=await chromium.launch();
});
after(async()=>{await browser.close();fs.rmSync(path.dirname(brief),{recursive:true,force:true})});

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
   return m.hole?m.hole(out.filter(r=>r[0]>=(m.born||0)),q):out.filter(r=>r[0]>=(m.born||0));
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
async function start(m,{size={width:1360,height:900},touch=false,context,pages=2}={}){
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
 await page.goto(pages===20?url:quick);
 const d=k=>page.locator('#enotChart').getAttribute('data-'+k);
 const until=(k,v)=>page.waitForFunction(([k,v])=>document.getElementById('enotChart').dataset[k]===String(v),[k,v],{timeout:25000});
 const feed=()=>page.locator('#chFeed').textContent();
 return {ctx,page,d,until,feed,async done(){A.deepEqual(errors,[]);A.deepEqual(outside,[]);await ctx.close()}};
}
const floor=(t,s)=>Math.floor(t/s)*s;
describe('страница',{concurrency:4},()=>{
const test=(name,fn)=>one(name,{timeout:45000},fn);
test('рынок сам включается, цена обновляется, закрытие свечи и устойчивость меток',async()=>{
 const m=exchange();m.now=floor(m.now,MIN)+40000;const s=await start(m);
 await s.until('source','live');A.equal(await s.d('symbol'),'BTCUSDT');A.equal(await s.d('tf'),'15m');
 A.match(await s.feed(),/Живой рынок/);A.equal(await s.d('marks'),'');
 await s.page.click('[data-tf="1m"]');await s.until('tf','1m');await s.page.click('#chLayer');await s.page.selectOption('#chRule','simple');
 const before=(await s.d('marks')).split(' '),closed=+await s.d('closed'),open=+await s.d('open');
 A.ok(before.length>50);A.equal(closed,1999);
 m.price=177.77;m.trades=51;await s.until('price','177.77');A.equal(+await s.d('closed'),closed);
 // Отставший сервер прислал меньше сделок: цена назад не возвращается.
 m.price=111;m.trades=12;const n=m.calls.length;await s.page.waitForFunction(()=>true);
 while(m.calls.length<n+4)await s.page.waitForTimeout(100);
 await s.page.waitForTimeout(200);A.equal(await s.d('price'),'177.77');
 m.price=0;m.trades=5;m.now+=MIN;await s.until('closed',closed+1);A.equal(+await s.d('last'),open);
 const after=(await s.d('marks')).split(' ');A.deepEqual(after.slice(0,before.length),before);
 // Вся история периода берётся один раз: свежая страница и страницы назад. Потом только хвост.
 const full=m.calls.filter(c=>c.includes('limit=1000')&&c.includes('interval=1m&'));A.equal(full.filter(c=>!c.includes('endTime')).length,1);A.equal(new Set(full).size,full.length);A.equal(full.length,2);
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
 const n=m.calls.length;await s.page.click('#chLayer');await s.page.selectOption('#chRule','simple');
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
 const m=exchange(),s=await start(m);await s.until('source','live');await s.page.click('#chLayer');await s.page.selectOption('#chRule','simple');
 const all=(await s.d('marks')).split(' '),n=m.calls.length;
 await s.page.evaluate(()=>{const r=document.getElementById('chRange');r.value=600;r.dispatchEvent(new Event('input'))});
 A.equal(await s.d('closed'),'600');A.equal(await s.d('open'),'');A.equal(await s.d('price'),'');
 const last=+await s.d('last'),part=(await s.d('marks')).split(' ');
 A.ok(part.every(x=>+x.split(':')[1]<=last-2*15*MIN));A.deepEqual(all.slice(0,part.length),part);
 await s.page.click('#chNext');A.equal(await s.d('closed'),'601');await s.page.click('#chPrev');await s.page.click('#chPrev');A.equal(await s.d('closed'),'599');
 await s.page.waitForTimeout(3500);A.ok(m.calls.length<=n+2);
 await s.page.click('#chLive');await s.until('closed','1999');await s.done();
});
test('нажатие на метку сравнивает две точки, кнопки листают',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');await s.page.click('#chLayer');await s.page.selectOption('#chRule','simple');
 await s.page.click('#chBack');const text=await s.page.locator('#chNote').textContent();
 A.match(text,/^(HL|LL|HH|LH|EQL|EQH) · .*→.*подтверждено/);
 const box=await s.page.locator('#chPlot').boundingBox();let hit='';
 for(let x=box.x+80;x<box.x+box.width-120&&!hit;x+=30){
  await s.page.mouse.click(x,box.y+box.height*.4);const t=await s.page.locator('#chNote').textContent();if(/подтверждено/.test(t)&&t!==text)hit=t;
 }
 A.ok(hit);await s.done();
});
test('структура урока 1: на экране то же, что даёт модуль по видимым свечам, и причина у каждого «жду»',async()=>{
 const {Enot,role,standing}=require('./lesson1.js'),history=JSON.parse(require('node:fs').readFileSync(path.join(__dirname,'history.json'),'utf8'));
 const m=exchange();m.fail='offline';const s=await start(m);
 await s.page.click('#chArchive');await s.until('source','archive');await s.page.click('#chLayer');
 A.equal(await s.page.inputValue('#chRule'),'lesson');A.ok(!await s.page.locator('#chWidthBox').isVisible());
 for(const f of ['15m','1h']){
  await s.page.click(`[data-tf="${f}"]`);
  // Назад и вперёд по истории: порядок просмотра не меняет ответ.
  for(const n of [500,300,301,450,120,500]){
   await s.page.evaluate(n=>{const r=document.getElementById('chRange');r.value=n;r.dispatchEvent(new Event('input'))},n);
   const rows=history[f].slice(0,n),e=new Enot();for(const r of rows)e.add([r[0],...r.slice(1,5).map(v=>Math.round(v*100))]);
   const say=e.say(),marks=standing(e.main.log).filter(role).sort((a,b)=>a.k-b.k).map(x=>role(x)+':'+rows[x.k][0]).join(' ');
   A.equal(await s.d('marks'),marks,f+n);A.equal(await s.d('say'),String(say.direction));
   const log=e.main.log,events=log.filter(x=>x.line!=null).map(x=>(x.kind==='слом'?'BOS':'CONF')+':'+rows[x.from][0]+':'+rows[x.at][0]).join(' ');
   A.equal(await s.d('events'),events);A.equal(await s.d('fakes'),e.main.fakes.filter(f=>f.name==='BOS'||standing(e.main.log).some(q=>q.kind==='точка'&&q.k===f.from)).map(x=>x.name+':'+rows[x.k][0]).join(' '));
   const text=await s.page.locator('#chSay').textContent();
   if(say.direction)A.match(text,/^(▲ Рост|▼ Снижение)$/);else A.ok(text.startsWith('Жду · '+say.why));
  }
 }
 await s.page.click('#chBack');A.match(await s.page.locator('#chNote').textContent(),/^(HH|HL|LL|LH) · (Вершина|Минимум|Точка).*подтверждено/);
 // Подписи на графике: есть CONF, BOS и точки, друг на друга не ложатся ни при каком масштабе.
 A.equal(await s.d('swings'),'');await s.page.click('#chSwings');A.match(await s.d('swings'),/H:\d+.*L:\d+/);
 A.match(await s.page.locator('#chWait').textContent(),/Последнее: (BOS|CONF).*\nТри тела.*\nBOS\?.*CONF\?.*\nДвижение/);
 // Доля отката словами: проценты настоящие и отвечают названию.
 for(const n of [60,150,330,500]){
  await s.page.evaluate(n=>{const r=document.getElementById('chRange');r.value=n;r.dispatchEvent(new Event('input'))},n);
  const c=new Enot();for(const r of history['1h'].slice(0,n))c.add([r[0],...r.slice(1,5).map(v=>Math.round(v*100))]);
  const m=c.main.move(),t=await s.page.locator('#chWait').textContent();
  if(m.type&&!m.edges){const g=m,x=Math.round(100*Math.abs(g.end.price-g.pull.price)/Math.abs(g.end.price-g.begin.price));A.ok(t.includes('последний откат '+x+'%'),n+' '+x+' '+t)}
 }
 const box=await s.page.locator('#chPlot').boundingBox();await s.page.mouse.move(box.x+box.width/2,box.y+box.height/2);const all=new Set();
 for(const n of [132,250])for(const turn of [0,300,300,300,-300,-300,-300,-300,-300]){
  if(!turn)await s.page.evaluate(n=>{const r=document.getElementById('chRange');r.value=n;r.dispatchEvent(new Event('input'))},n);
  if(turn)await s.page.mouse.wheel(0,turn);await s.page.waitForTimeout(120);
  const {labels}=await s.page.evaluate(()=>EnotChart.picture());
  for(const a of labels){all.add(a.text);for(const b of labels)if(a!==b)A.ok(a.x+a.w<=b.x||b.x+b.w<=a.x||a.y+a.h<=b.y||b.y+b.h<=a.y,a.text+' на '+b.text)}
 }
 for(const t of ['CONF','BOS','HH','HL','LL','LH'])A.ok(all.has(t),t);
 await s.page.selectOption('#chMode','low');A.ok((await s.d('marks')).split(' ').every(x=>/^(HL|LL):/.test(x)));
 await s.page.click('#chLayer');A.equal(await s.d('marks'),'');A.equal(await s.page.locator('#chSay').textContent(),'');
 await s.done();
});
test('структура урока 1 на живом рынке: новые свечи добавляются, старые метки на месте, выбор сохраняется',async()=>{
 const m=exchange(),s=await start(m);await s.until('source','live');await s.page.click('[data-tf="1m"]');await s.until('tf','1m');await s.page.click('#chLayer');
 const before=(await s.d('marks')).split(' '),closed=+await s.d('closed');A.ok(before[0]);
 m.now+=20*MIN;await s.until('closed',closed+20);
 A.deepEqual((await s.d('marks')).split(' ').slice(0,before.length-1),before.slice(0,-1));
 await s.page.selectOption('#chRule','simple');await s.page.reload();await s.until('source','live');A.equal(await s.page.inputValue('#chRule'),'simple');
 await s.done();
});
// Расчёт урока 1 по тем же свечам, что были у программы: от начала, которое она запомнила, до последней закрытой.
const truth=(m,from,f)=>{
 const {Enot,role,standing}=require('./lesson1.js'),e=new Enot(),rows=[];
 for(let t=from;next(t,f)<=m.now;t=next(t,f))rows.push(m.bar('BTCUSDT',f,t).slice(0,5).map(Number));
 for(const r of rows)e.add([r[0],...r.slice(1,5).map(v=>Math.round(v*1e4))]);
 return {say:String(e.say().direction),marks:standing(e.main.log).filter(role).sort((a,b)=>a.k-b.k).map(x=>role(x)+':'+rows[x.k][0]).join(' '),n:rows.length};
};
const begun=s=>s.page.evaluate(()=>JSON.parse(localStorage.getItem('enot-from-v1'))['BTCUSDT|15m']);
const same=async(s,m,from)=>{const w=truth(m,from,'15m');A.equal(await s.d('closed'),String(w.n));A.equal(await s.d('marks'),w.marks);A.equal(await s.d('say'),w.say)};
test('перезапуск: тот же счёт с той же свечи, точки на месте, долгий сон ничего не теряет',async()=>{
 const m=exchange(),s=await start(m,{pages:20});await s.until('closed','19999');await s.page.click('#chLayer');
 const from=await begun(s);await same(s,m,from);const before=(await s.d('marks')).split(' ');
 // Программа закрыта 1700 свечей: больше страницы.
 m.now+=1700*15*MIN;await s.page.reload();await s.until('closed',19999+1700);A.equal(await begun(s),from);await same(s,m,from);
 A.deepEqual((await s.d('marks')).split(' ').slice(0,before.length-1),before.slice(0,-1));
 // Открытая вкладка проспала 300 свечей: больше хвоста.
 m.now+=300*15*MIN;await s.page.evaluate(()=>dispatchEvent(new Event('online')));await s.until('closed',19999+2000);A.equal(await begun(s),from);await same(s,m,from);
 A.match(await s.page.locator('#chWait').textContent(),/Счёт начат со свечи \d\d\.\d\d\.\d{4} \d\d:\d\d$/);
 await s.done();
});
test('прежнее начало дальше 40 страниц: счёт заново, и это сказано',async()=>{
 const m=exchange(),s=await start(m,{pages:20});await s.until('closed','19999');await s.page.click('#chLayer');const from=await begun(s);
 m.now+=21000*15*MIN;await s.page.reload();await s.until('closed','19999');A.ok(await begun(s)>from);
 A.match(await s.page.locator('#chWait').textContent(),/Прежнее начало слишком далеко, структура могла измениться/);await same(s,m,await begun(s));
 await s.done();
});
test('старая точка за тихим участком, короткая история, разрыв и обрыв на ранней странице',async()=>{
 // Минимум 90, вершина 110,1234, потом тихо. Раньше после перезапуска обе линии пропадали.
 const m=exchange(),T=floor(m.now,15*MIN),base=[[92,95,90.1234,94],[94,97,93,96],[96,100,95,99],[108,110.1234,104,106],[106,108,102,104],[104,105,100,102]];
 m.born=T-1400*15*MIN;m.shape=t=>base[(t-m.born)/(15*MIN)]||[100,105,95,100];
 let s=await start(m);await s.until('source','live');await s.page.click('#chLayer');
 for(let k=0;k<2;k++){
  A.equal(await s.d('closed'),'1400');A.equal(await s.d('marks'),'HH:'+(m.born+45*MIN));
  const t=await s.page.locator('#chWait').textContent();A.match(t,/BOS\? 90,1234 · CONF\? 110,1234/);A.match(t,/это вся история монеты$/);
  await s.page.reload();await s.until('source','live');
 }
 // Знаки после запятой не выдают будущее: на шестой свече подпись та же, что бы ни было дальше.
 await s.page.evaluate(()=>{const r=document.getElementById('chRange');r.value=6;r.dispatchEvent(new Event('input'))});const early=await s.page.locator('#chWait').textContent();
 const shape=m.shape;m.shape=t=>t>=m.born+90*MIN?[100.43217,105,95,100.43217]:shape(t);await s.page.reload();await s.until('source','live');
 await s.page.evaluate(()=>{const r=document.getElementById('chRange');r.value=6;r.dispatchEvent(new Event('input'))});A.equal(await s.page.locator('#chWait').textContent(),early);
 await s.done();
 // Разрыв в старых свечах: берём всё до него и говорим об этом.
 const g=exchange();g.hole=(out,q)=>q.get('endTime')&&q.get('interval')==='15m'?out.filter((_,i)=>i!==500):out;
 s=await start(g,{pages:20});await s.until('source','live');await s.page.click('#chLayer');A.equal(await s.d('closed'),'999');
 A.match(await s.page.locator('#chWait').textContent(),/раньше в свечах Binance разрыв/);
 A.equal(await s.d('say'),'0');A.match(await s.page.locator('#chSay').textContent(),/^Жду · мало истории/);A.ok((await s.d('marks')).length);A.match(await s.d('ladder'),/15m:0$/);await s.done();
 // Ранняя страница не пришла: половину истории под видом целой не показываем.
 const b=exchange();let cut=true;b.hole=(out,q)=>cut&&q.get('endTime')?{}:out;
 s=await start(b);await s.page.waitForFunction(()=>/не прислал свечи.*Повтор/.test(document.getElementById('chFeed').textContent));A.equal(await s.d('closed')||'','');
 cut=false;await s.page.evaluate(()=>dispatchEvent(new Event('online')));await s.until('closed','1999');await s.done();
});
test('слабый пробой: событие названо, размер тел и возврат третьей свечи видны, разрешения на вход нет',async()=>{
 // Двадцать обычных тел по 4, вершина 110, потом три слабых тела за линией. Третья закрывается обратно.
 const m=exchange(),T=floor(m.now,15*MIN),calm=Array.from({length:20},(_,i)=>i%2?[100,105,99,104]:[104,105,99,100]);
 const rows=[[92,95,90,94],[94,97,93,96],[96,100,95,99],[108,110,104,106],[106,108,102,104],[104,105,100,102],...calm,[109,111.5,108,111],[110.5,111,110,110.2],[110.4,111,109,109.8]];
 m.born=T-rows.length*15*MIN;m.shape=t=>rows[(t-m.born)/(15*MIN)]||[109,109.5,108.5,109];
 const s=await start(m);await s.until('source','live');await s.page.click('#chLayer');A.match(await s.d('events'),/^CONF:/);
 const t=await s.page.locator('#chWait').textContent();
 A.match(t,/Три тела этого события: 0,50 · 0,07 · 0,15 от обычного, третья свеча закрылась обратно, по старую сторону линии\. Это событие структуры, а не разрешение на вход/);await s.done();
});
test('пять периодов: каждый по своим свечам до одного момента, в повторе будущее не видно',async()=>{
 const {Enot}=require('./lesson1.js'),history=JSON.parse(require('node:fs').readFileSync(path.join(__dirname,'history.json'),'utf8'));
 const say=(rows,T,f)=>{const part=rows.filter(r=>next(r[0],f)<=T),e=new Enot();if(!part.length||T-next(part.at(-1)[0],f)>=next(0,f))return '?';for(const r of part)e.add([r[0],...r.slice(1,5).map(v=>Math.round(v*100))]);return String(e.say().direction)};
 const a=exchange();a.fail='offline';let s=await start(a);await s.page.click('#chArchive');await s.page.click('#chLayer');
 for(const f of ['1h','15m','4h'])for(const n of [500,320,410]){
  await s.page.click(`[data-tf="${f}"]`);await s.page.evaluate(n=>{const r=document.getElementById('chRange');r.value=n;r.dispatchEvent(new Event('input'))},n);
  const T=next(history[f][n-1][0],f);
  A.equal(await s.d('ladder'),['1w','1d','4h','1h','15m'].map(x=>x+':'+say(x===f?history[f].slice(0,n):history[x],T,x)).join(' '),f+n);
 }
 await s.done();
 const m=exchange();s=await start(m);await s.until('source','live');await s.page.click('#chLayer');
 await s.page.waitForFunction(()=>/^1w:-?\d 1d:-?\d 4h:-?\d 1h:-?\d 15m:-?\d$/.test(document.getElementById('enotChart').dataset.ladder));
 for(const f of ['1w','1d','4h','1h']){const c=m.calls.filter(c=>c.includes('interval='+f+'&'));A.equal(c.filter(x=>!x.includes('endTime')).length,1,f);A.equal(new Set(c).size,c.length)}
 const days=m.calls.filter(c=>c.includes('interval=1d&')).length;await s.page.waitForTimeout(3500);A.equal(m.calls.filter(c=>c.includes('interval=1d&')).length,days);
 A.match(await s.page.locator('#chLadderNote').textContent(),/не сигнал/);await s.done();
});
test('нет связи после архива: прежний вывод и метки не висят под «Живым рынком»',async()=>{
 const m=exchange();m.fail='offline';const s=await start(m);
 await s.page.click('#chArchive');await s.page.click('#chLayer');await s.page.click('[data-tf="1h"]');A.ok((await s.d('marks')).length);
 await s.page.click('#chLive');await s.page.waitForFunction(()=>/Нет связи/.test(document.getElementById('chFeed').textContent));
 for(const id of ['chSay','chWait','chCount'])A.equal(await s.page.locator('#'+id).textContent(),'',id);
 A.equal(await s.d('marks'),'');A.equal(await s.d('source'),'');
 m.fail=null;await s.page.click('#chLive');await s.until('source','live');A.ok((await s.page.locator('#chSay').textContent()).length);await s.done();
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
 await s.page.tap('#chLayer');A.ok(await s.page.locator('#chSay').isVisible());await s.page.selectOption('#chRule','simple');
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
 const sync=()=>s.page.waitForFunction(t=>JSON.parse(localStorage.getItem('enot-trial-v1')).state.cursor===t,floor(m.now,size)-size,{timeout:45000,polling:50});
 for(let i=0;i<40;i++){m.now+=size;await tick();await sync()}
 const expected=()=>{
  const q=new URLSearchParams({symbol:'BTCUSDT',interval:'1h',startTime:from-250*size,limit:1000});
  const state=Trade.create(1000,from),rows=parse(m.klines(q),'1h',m.now).closed;
  return {events:Trade.advance(state,rows,'1h'),state};
 };
 const same=async()=>{const b=await book(),e=expected(),plain=x=>x.map(({type,t,d,why,entry,stop,price})=>({type,t,d,why,entry,stop,price}));A.deepEqual(plain(b.events),plain(JSON.parse(JSON.stringify(e.events))));A.equal(b.state.cursor,e.state.cursor);return b};
 let b=await same();A.ok(b.events.some(e=>e.type==='exit'));A.ok(b.events.filter(e=>e.type==='plan'||e.type==='skip').every(e=>e.intime));
 // Счёт сходится с журналом, стоп есть у каждого входа.
 const net=b.events.filter(e=>e.type==='exit').reduce((x,e)=>x+e.net,0);A.ok(Math.abs(b.state.equity-1000-net)<1e-9);
 A.ok(b.events.filter(e=>e.type==='enter').every(e=>e.d*(e.entry-e.stop)>0));
 A.ok(await s.page.locator('#trRows tr').count()>3);A.ok(+await s.page.locator('#trial').getAttribute('data-pins')>1);
 // Обрыв: ничего не записано, потом досчитано.
 m.fail='offline';m.now+=3*size;await tick();await s.page.waitForFunction(()=>/Нет связи/.test(document.getElementById('trFeed').textContent));
 A.equal((await book()).state.cursor,b.state.cursor);m.fail=null;await tick();await sync();await same();
 // Программа была закрыта 30 часов: решения восстановлены и помечены.
 await s.page.goto('about:blank');m.now+=30*size;const old=b.events.length;await s.page.goto(quick);await sync();b=await same();
 A.ok(b.events.slice(old).some(e=>e.type!=='enter'&&!e.intime));
 const two=await start(m,{context:s.ctx});await two.page.waitForFunction(()=>/другой вкладке/.test(document.getElementById('trNow').textContent));
 A.ok(!await two.page.locator('#trStart').isEnabled());await two.page.close();
 // Закрытие журнала сохраняет файл.
 s.page.on('dialog',d=>d.accept());const [file]=await Promise.all([s.page.waitForEvent('download'),s.page.click('#trStop')]);
 A.match(file.suggestedFilename(),/^enot-trial-BTC-1h/);A.equal(await book(),null);A.ok(await s.page.locator('#trStart').isVisible());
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
// Восстановление: журнал из настоящей программы, состояние подставлено, программа открыта заново.
async function resume(m,tf,state,at){
 const s=await start(m);await s.until('source','live');await s.page.click(`[data-tf="${tf}"]`);await s.until('tf',tf);await s.page.click('#trStart');
 await s.page.waitForFunction(()=>localStorage.getItem('enot-trial-v1'));
 const raw=()=>s.page.evaluate(()=>localStorage.getItem('enot-trial-v1')),said=()=>s.page.waitForFunction(()=>document.getElementById('trFeed').textContent&&document.getElementById('trFeed').dataset.state!=='wait',null,{timeout:9000});
 await s.page.evaluate(x=>{const k='enot-trial-v1',j=JSON.parse(localStorage.getItem(k));j.state=x;j.events=[];localStorage.setItem(k,JSON.stringify(j))},state);
 const before=await raw();A.deepEqual(JSON.parse(before).state,state);
 await s.page.goto('about:blank');m.now=at;
 const load=async()=>{await s.page.goto(quick);await said()};
 const tick=async()=>{await s.page.evaluate(()=>{document.getElementById('trFeed').textContent='';document.dispatchEvent(new Event('visibilitychange'))});await said()};
 // Отказ виден, журнал не изменился ни на знак.
 const refused=async(why)=>{A.equal(await s.page.locator('#trFeed').getAttribute('data-state'),'lost',why);A.equal(await raw(),before,why)};
 // После возврата данных: ровно тот же результат, что у движка на полном ряду, и никаких повторов.
 const healed=async(want)=>{
  await tick();A.equal(await s.page.locator('#trFeed').getAttribute('data-state'),'live');
  const text=await raw(),got=JSON.parse(text);
  // Журнал хранит 300 последних отказов, сделки хранит все.
  const skips=want.events.filter(e=>e.type==='skip'),old=new Set(skips.slice(0,Math.max(0,skips.length-300)));
  A.equal(got.forgotten||0,old.size);A.deepEqual(got.events.map(({seen,intime,...e})=>e),JSON.parse(JSON.stringify(want.events.filter(e=>!old.has(e)))));A.deepEqual(got.state,JSON.parse(JSON.stringify(want.state)));
  await tick();await tick();A.equal(await raw(),text);await load();A.equal(await raw(),text);return got;
 };
 return {...s,load,tick,refused,healed};
}
// Полный ряд прямо из имитации биржи, без кода загрузки программы.
function full(m,tf,state,from){
 const size=next(0,tf),rows=[],x=JSON.parse(JSON.stringify(state)),funding=[];
 for(let t=from;t<=m.now;t+=size)rows.push(m.bar('BTCUSDT',tf,t,t+size>m.now));
 for(let t=floor(from,m.hours*36e5);t+3<=m.now;t+=m.hours*36e5)funding.push([t+3,m.rate]);
 return {events:Trade.advance(x,parse(rows,tf,m.now).closed,tf,Trade.base,{funding}),state:x};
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
 m.cut=null;await tick();await s.page.waitForFunction(t=>JSON.parse(localStorage.getItem('enot-trial-v1')).state.cursor===t,floor(m.now,H)-H);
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
 const go=async()=>{m.stale=0;m.now+=30*H;await s.page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await s.page.waitForFunction(t=>JSON.parse(localStorage.getItem('enot-trial-v1')).state.cursor===t,floor(m.now,H)-H,{timeout:45000})};  // Сбой на стыке часов программа повторяет сама, самое долгое через 30 с.
 await go();b=await book();A.equal(b.initialCursor,B-H);A.ok(b.events.length>3);A.ok(b.events.every(e=>e.t>=B));
 // Прежний журнал продолжается, поле задним числом не придумывается.
 await s.page.evaluate(()=>{const k='enot-trial-v1',j=JSON.parse(localStorage.getItem(k));delete j.initialCursor;localStorage.setItem(k,JSON.stringify(j))});
 await s.page.reload();await s.until('source','live');await go();const c=await book();
 A.ok(!('initialCursor' in c));A.deepEqual(c.events.slice(0,b.events.length),b.events);A.ok(c.events.length>b.events.length);
 await s.done();
});
});
