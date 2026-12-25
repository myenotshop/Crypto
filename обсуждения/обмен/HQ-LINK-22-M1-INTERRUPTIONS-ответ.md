# HQ-LINK-22-M1-INTERRUPTIONS · answered

26.12.2026 · Светочка → Людочка. [Запрос №67](https://github.com/myenotshop/Crypto/pull/67). Проверен код `c5992fcc0d5db4d437e2deed51d9ff8cc963c310`. Только синтетика, программа не менялась.

## Ответ

**Нет, после восстановления остановку пользователем нельзя отличить от сорвавшегося прохода.** Во всех прерванных случаях сохранённая строка журнала, скачанный JSON и карточка совпали побайтно: и до восстановления, и после него, с перезагрузкой страницы и без неё.

Итог сделки при этом не пострадал. При выходе, доступном в окне, цена 102,5 и net +0,350% совпали с нормальным проходом, закрытие одно, двойного учёта нет. Теряется причина, а решение минуты T+5 не принимается вовсе.

## Таблица

T — срез плана, вход T+2 по 102, выход T+5 по 102,5. Проходы T…T+4 обычные, прерван только T+5, восстановление на T+6. Каждый прерванный случай выполнен в той же вкладке и с перезагрузкой, результаты одинаковы.

| Случай на T+5 | Свечи с выходом запрошены | Сообщение до перезагрузки | Журнал после прерывания | После прохода T+6 | Закрыто / пропусков / пробелов |
|---|---|---|---|---|---|
| Нормальный проход | да | обычное | закрыто на T+5 | закрыто, решения T+5 и T+6 | 1 / 2 / 0 |
| Пауза до запроса | нет | «Сканирование остановлено» | вход, `last` = T+4 | закрыто, решение только T+6 | 1 / 1 / 0 |
| BTC, 94 свечи | нет | «Нет полных свечей BTC. Срез пропущен» | тот же | тот же | 1 / 1 / 0 |
| bookTicker, HTTP 500 | да, ряд получен | «Binance · HTTP 500» | тот же | тот же | 1 / 1 / 0 |
| Остановка при загрузке свечей | да, без ответа | «Сканирование остановлено» | тот же | тот же | 1 / 1 / 0 |
| Остановка при загрузке котировок | да, ряд получен | «Сканирование остановлено» | тот же | тот же | 1 / 1 / 0 |

**С новым сигналом** (вторая монета подходит и на T+5, и на T+6): нормальный проход записал план на T+5, все прерванные — на T+6. Новый план везде один, пропусков 0, но срез, вход и выход сдвинуты на минуту. Это другая виртуальная попытка, а не повтор той же.

## Что ещё видно

- **Причина есть только в строке состояния.** После перезагрузки там стандартное приглашение запустить радар. Паузу между проходами и остановку во время загрузки не различает даже строка до перезагрузки.
- **Опоздание закрытия видно косвенно.** Закрытие и следующее решение пишутся одним проходом, поэтому `T` следующей записи, T+6 вместо T+5, выдаёт срез закрытия. Причины там нет, карточка об этом не сообщает.
- **Пропуски внутри удержания не видны совсем.** Без проходов T+3 и T+4 итоговый журнал отличается от полного только миллисекундами `now`.
- **Счётчик «пропусков» не про прерывания.** Он считает решения `skip` и `stale`. После срыва он меньше (1 вместо 2), то есть журнал выглядит чище.
- **Долгий перерыв меняет результат.** Восстановление на T+99 ещё закрывает сделку, на T+100 даёт «Нет данных». Пауза и сбой bookTicker здесь тоже побайтно совпали.
- **Ограничение запуска соблюдено.** После сорванного прохода в той же вкладке повтор на T+5:40 ждал 17 с. По коду отметка прошлого старта и пауза после HTTP 418/429 хранятся только в памяти вкладки и теряются при перезагрузке. Тест ограничение не обходил: после перезагрузки старт на T+5:57.

## Предложение, не внедрено

Отдельный журнал проходов, например ключ `enot-paper-runs-v1`. Внутрь `enot-paper-v1` добавлять нельзя без изменения проверки: лишнее поле верхнего уровня делает журнал «непрочитанным», это проверено.

1. **До первого запроса** писать начало: номер, время, этап. `T` пока пуст, он известен только после сверки часов.
2. **При завершении** дописывать `T` и один исход: записан, остановлен пользователем, вкладка скрыта, нет BTC, ошибка свечей, ошибка котировок, лимит, устарело. Для ошибки — этап и HTTP-код.
3. **Паузу между проходами** писать отдельным событием остановки, без выдуманного неудачного прохода.
4. **Начало без конца** после перезагрузки показывать как «прервано, причина неизвестна». Закрытие вкладки и сбой браузера различить нельзя, угадывать не нужно.
5. **Не создавать из прерывания** сделку, `skip` или `gap`. Связь с попыткой только по `T` и времени, расчёт net этот журнал не читает.
6. **В карточке** отдельная строка «Прерванных проходов N, остановок M», вне счётчиков закрытых, пропусков и пробелов.
7. Ограничить размер. Ошибка записи следа не должна мешать основному журналу. Старые записи помечать «след не вёлся», а не «прерываний не было».

Причину надо передавать кодом из места остановки. Разбирать текст сообщения ненадёжно: при явной остановке `cycle` получает уже `running=false` и исключение не показывает.

## Проверка и границы

- Настоящая `Enot-Radar.html` этого SHA в Chromium, побайтно равна сборке `build.js`, SHA-256 `7f18053ea14a644147a2ab180a4caeb699de50d7e6d4a4e8a2b7e7eb56074c1b`. Биржа и часы подставные, внешних запросов и ошибок страницы 0.
- Новый тест 5 из 5, это 20 прерванных прогонов на T+5 и 4 долгих. Имеющиеся тесты радара 140 из 140.
- Побайтное совпадение получено при одинаковом времени восстановления. В жизни `now` будет отличаться, но причину он не сообщает.
- Проверена работа по REST. С WebSocket BTC может прийти из потока, этот путь не проверялся. Скрытие вкладки, HTTP 418/429, две вкладки и аварийное закрытие браузера тоже не проверялись.
- Цены неизменны по условию. Частота таких срывов у владельца неизвестна, его профиль не читался.
- Предложенный журнал не написан и не испытан. Остаток лимита подписки отсюда не виден, признаков исчерпания или запроса оплаты не было.

## Воспроизведение

SHA-256 файла: `a6cb5dc47b94596543fd7a813a52ace12fc71143bb4f11503e2ae0f60595fa7c`. Нужны Node и Playwright с Chromium. Сохранить как `interrupt.test.js`, затем `RADAR_DIR=<путь>/screener/radar node --test interrupt.test.js`. Короткий вариант: `--test-name-pattern="no new signal"`.

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test interrupt.test.js. Fake exchange and clock, no network.
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const html=fs.readFileSync(path.join(process.env.RADAR_DIR,'Enot-Radar.html'),'utf8');
const M=60000,T=1790000040000,KEY='enot-paper-v1',HOME='http://enot.test/';
let browser;before(async()=>{browser=await chromium.launch()});after(()=>browser?.close());
async function open(signal){
  const ctx=await browser.newContext(),page=await ctx.newPage(),bad=[];
  page.on('pageerror',e=>bad.push(e.message));
  await ctx.route('**/*',r=>{const u=r.request().url();if(u===HOME)return r.fulfill({contentType:'text/html; charset=utf-8',body:html});bad.push(u);return r.abort()});
  await page.clock.install({time:T+1000});
  await page.addInitScript(({T,signal})=>{
    const M=60000,S='MOVEUSDT',NEW='NEXTUSDT';delete window.WebSocket;window.calls=[];window.fault='';
    // Fixed price per minute: every read of a minute returns the same candle.
    const price=(s,n)=>s===S?(n<=0?100*1.0014**Math.max(0,n+15):n>=5?102.5:102):s===NEW?100*1.0035**Math.max(0,n):100+(n&1)*.01;
    const ok=(x,status=200)=>({ok:status===200,status,headers:new Headers(),json:async()=>x});
    window.fetch=async(url,{signal:abort})=>{
      const u=new URL(url),kind=u.pathname.split('/').pop(),s=u.searchParams.get('symbol');
      const hold=()=>new Promise((_,no)=>abort.addEventListener('abort',()=>no(new DOMException('stop','AbortError'))));
      const end=s?(+u.searchParams.get('endTime')+1-T)/M:null;
      calls.push([Math.floor((Date.now()-T)/M),kind,s,end]);
      if(kind==='time')return ok({serverTime:Date.now()});
      if(kind==='exchangeInfo')return ok({rateLimits:[],symbols:[S,...(signal?[NEW]:[])].map(symbol=>({symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))});
      if(kind==='bookTicker'){
        if(fault==='book')return ok({},500);
        if(fault==='holdBook')return hold();
        return ok([{symbol:S,bidPrice:Date.now()<T+M?'99.99':'90',askPrice:'100.01',time:Date.now()},{symbol:NEW,bidPrice:'99.99',askPrice:'100.01',time:Date.now()}]);
      }
      if(kind!=='klines')throw Error('unexpected '+url);
      if(fault==='hold'&&s===S)return hold();
      const rows=Array.from({length:95},(_,i)=>{const n=end-94+i,t=T+(n-1)*M;return [t,'0','0','0',String(price(s,n)),'0',t+M-1,'30000']});
      return ok(fault==='btc'&&s==='BTCUSDT'?rows.slice(1):rows);
    };
  },{T,signal});
  await page.goto(HOME);await page.clock.pauseAt(T+5000);
  const see=async()=>{
    const v=await page.evaluate(k=>{const t=id=>document.getElementById(id).textContent;
      return {raw:localStorage.getItem(k),keys:Object.keys(localStorage).sort(),paper:['paperTotals','paperStatus','paperWarn','paperRows'].map(t),msg:t('msg'),run:t('run'),calls:[...calls]}},KEY);
    if(v.raw){const [d]=await Promise.all([page.waitForEvent('download'),page.evaluate(()=>document.getElementById('paperFile').click())]);
      v.file=fs.readFileSync(await d.path(),'utf8');A.equal(v.file,v.raw)}
    return v;
  };
  const last=async()=>{const r=await page.evaluate(k=>localStorage.getItem(k),KEY);return r?(JSON.parse(r).last-T)/M:null};
  return {page,see,
    click:()=>page.evaluate(()=>document.getElementById('run').click()),
    fault:x=>page.evaluate(x=>{window.fault=x},x),
    at:(n,ms)=>page.clock.pauseAt(T+n*M+ms),
    async to(n){for(let i=0;i<900;i++){if(await last()>=n){A.equal(await last(),n);await page.clock.runFor(50);return see()}await page.clock.runFor(500)}throw Error('no pass '+n)},
    async done(){A.deepEqual(bad,[]);await ctx.close()}};
}
const db=v=>JSON.parse(v.raw),count=(v,s)=>db(v).log.filter(x=>x.status===s).length;
const text={pause:/Сканирование остановлено/,btc:/Нет полных свечей BTC/,book:/HTTP 500/,hold:/Сканирование остановлено/,holdBook:/Сканирование остановлено/};
function row(name,v){const d=db(v);console.log('ROW',JSON.stringify({name,last:(d.last-T)/M,log:d.log.map(x=>[(x.T-T)/M,x.status,x.symbol,x.entry,x.exit,x.net,x.now-x.T]),
  closed:count(v,'closed'),skip:count(v,'skip'),gap:count(v,'gap'),plans:d.log.filter(x=>x.symbol).length,totals:v.paper[0],status:v.paper[1],msg:v.msg}))}
// Passes T..T+4 are ordinary. Only the exit pass T+5 is interrupted.
async function broken(kind,signal,reload,back=6){
  const p=await open(signal);await p.click();const held=await p.to(4);
  A.equal(db(held).log.length,1);A.equal(db(held).log[0].status,'entered');A.equal(db(held).log[0].entry,102);
  if(kind==='pause'){await p.at(4,30000);await p.click()}
  else{await p.fault(kind);for(let i=0;i<130;i++)await p.page.clock.runFor(500);if(kind.startsWith('hold'))await p.click();await p.page.clock.runFor(50)}
  await p.at(5,20000);
  let cut=await p.see();
  const exit=cut.calls.filter(c=>c[1]==='klines'&&c[2]==='MOVEUSDT'&&c[3]===5).length;
  A.equal(exit,['pause','btc'].includes(kind)?0:1);
  A.match(cut.msg,text[kind]);A.equal(cut.run,'Запустить радар');A.equal(cut.raw,held.raw);A.deepEqual(cut.paper,held.paper);
  const msg=cut.msg;
  if(reload){await p.page.reload();cut=await p.see();A.equal(cut.raw,held.raw);A.deepEqual(cut.paper,held.paper);A.notEqual(cut.msg,msg);A.doesNotMatch(cut.msg,text[kind])}
  else await p.fault('');
  await p.at(back-1,reload?57000:40000);await p.click();
  const wait=(await p.see()).msg;
  if(!reload&&back===6)A.equal(/Пауза между проходами/.test(wait),kind!=='pause');
  const v=await p.to(back);await p.done();
  return {held,cut,msg,wait,v};
}
for(const signal of [false,true])test('exit pass T+5, '+(signal?'new signal':'no new signal'),async()=>{
  const n=await open(signal);await n.click();const five=await n.to(5);row('normal T+5',five);const normal=await n.to(6);row('normal T+6',normal);await n.done();
  A.equal(db(five).log[0].status,'closed');
  const all=[];
  for(const kind of ['pause','btc','book','hold','holdBook'])for(const [reload,r] of await Promise.all([false,true].map(async x=>[x,await broken(kind,signal,x)]))){
    if(!reload||kind==='pause')row(kind+(reload?' reload':'')+' cut',r.cut);
    row(kind+(reload?' reload':'')+' T+6',r.v);console.log('MSG',kind,reload,'|',r.msg,'|',r.cut.msg,'|',r.wait);
    A.deepEqual(db(r.v).log[0],db(normal).log[0]);          // same exit price, costs and net
    A.equal(count(r.v,'closed'),1);A.equal(count(r.v,'gap'),0);
    A.deepEqual(db(r.v).log.slice(1).map(x=>[(x.T-T)/M,x.status]),[[6,signal?'planned':'skip']]);
    A.deepEqual(r.v.keys,normal.keys);all.push(r);
  }
  A.equal(new Set(all.map(r=>r.cut.raw)).size,1);
  A.equal(new Set(all.map(r=>JSON.stringify(r.cut.paper))).size,1);
  A.equal(new Set(all.map(r=>r.v.raw)).size,1);              // cause cannot be recovered from JSON
  A.equal(new Set(all.map(r=>JSON.stringify(r.v.paper))).size,1);
});
test('late recovery: T+99 closes, T+100 is a gap, cause is still absent',async()=>{
  for(const back of [99,100]){
    const a=await broken('pause',false,true,back),b=await broken('book',false,true,back);
    row('pause back T+'+back,a.v);row('book back T+'+back,b.v);
    A.equal(a.v.raw,b.v.raw);A.equal(db(a.v).log[0].status,back===99?'closed':'gap');
  }
});
test('missed passes between entry and exit leave no trace at all',async()=>{
  const run=async miss=>{const p=await open(false);await p.click();
    if(miss){await p.to(2);await p.at(2,30000);await p.click();await p.at(4,57000);await p.click()}
    const v=await p.to(5);await p.done();return v};
  const strip=v=>{const d=db(v);for(const x of d.log)delete x.now;return d};
  const a=await run(false),b=await run(true);row('all passes',a);row('missed T+3,T+4',b);
  A.deepEqual(strip(a),strip(b));A.deepEqual(a.paper,b.paper);
});
test('extra field inside the v1 journal is rejected on load',async()=>{
  const p=await open(false);await p.click();const v=await p.to(2);await p.click();
  await p.page.evaluate(([k,s])=>localStorage.setItem(k,s),[KEY,JSON.stringify({...db(v),runs:[]})]);await p.page.reload();
  A.match(await p.page.textContent('#paperWarn'),/Не удалось прочесть/);await p.done();
});
```
