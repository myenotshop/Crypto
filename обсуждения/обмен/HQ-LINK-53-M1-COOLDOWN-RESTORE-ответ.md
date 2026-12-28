# HQ-LINK-53-M1-COOLDOWN-RESTORE · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №129](https://github.com/myenotshop/Crypto/pull/129), SHA запроса `64af055aef7879bcd669b8f64034e7fa29af299a`. Проверена версия `7d3beb47bc4f662782ea2aa5bab7509106927bae`.

## Результат

**Дефект воспроизведён: пауза после 429 и 418 живёт только в открытой странице.** После перезагрузки или во второй вкладке кнопка «Запустить радар» сразу отправляет 2 запроса, хотя срок не истёк. Для 429 и 418 результат одинаков.

**В той же вкладке всё верно.** До срока 0 обращений, в том числе за 1 мс. Ровно на границе запуск разрешён.

**Два почти одновременных ответа могут сократить паузу.** Последний обработанный ответ заменяет срок, даже если он короче. Но это случилось только когда оба ответа пришли в одной задаче браузера. При доставке отдельными задачами первый ответ отменяет второй запрос.

**Причина.** В `view.js` срок хранится в переменной `cooldown`, в хранилище он не пишется. `get()` присваивает `cooldown=Date.now()+sec*1000` без сравнения с прежним сроком. Проверяет срок только `toggle()`.

## Временна́я шкала

Время от первого ответа. Число — обращения к заглушке после нажатия кнопки. Срок: 600 с для 429 и 1800 с для 418.

| Сценарий | 0 с | +2 с | За 1 мс до срока | На границе | Лишних до срока |
|---|---|---|---|---|---|
| Та же вкладка (контроль) | 2 | 0 | 0 | запуск | 0 |
| Перезагрузка | 2 | **2** | 0 | запуск | **2** |
| Вторая вкладка, открыта после ответа | 2 | **2** | 0 | запуск | **2** |
| Вторая вкладка, открыта до ответа | 2 | **2** | 0 | запуск | **2** |

- Два обращения — это `exchangeInfo` и `time`, они уходят вместе. Ноль за 1 мс до срока получен потому, что страница уже узнала срок из нового отказа на +2 с.
- **Каждая перезагрузка с запуском стоит ещё 2 обращения.** Три перезагрузки (+2 с, +60 с, за 1 мс до срока) дали 6 лишних.
- Перезагрузка с запуском за 1 мс до срока отодвигает его почти на 2 минуты: заглушка вернула `Retry-After: 1`, а минимум в коде 120 с.
- Сама перезагрузка запросов не отправляет, нужен запуск кнопкой.

## Экран и журнал

| Момент | Сообщение (429) |
|---|---|
| Ответ | «Лимит Binance. Повтори после 10:10:05 UTC+02:00 по Киеву.» |
| Нажатие до срока, та же вкладка | «Пауза до 10:10:05 UTC+02:00 Киев.» |
| После перезагрузки или в новой вкладке | «Нажми «Запустить радар». Данные запрашиваются напрямую у Binance без ключей.» О паузе ничего нет |

- `enot-paper-runs-v1` сохраняет отказ: `setup`, `limit`, HTTP 429 или 418. **Срока в записи нет**, восстановить его из журнала нельзя. Других ключей хранилища после отказа не появилось.
- После перезагрузки или во вкладке, открытой после ответа, журнал содержит и первый отказ, и лишний второй.
- Вкладка, открытая до ответа, второй отказ в хранилище не записывает: «История проходов изменилась в другой вкладке. Новые события только в этой вкладке».

## Два ответа 429, сроки 600 и 130 с

Результат одинаков для пары `exchangeInfo` + `time` и для свечей двух альтов.

| Доставка | Порядок | Действует пауза | На экране | Обращений на +131 с |
|---|---|---|---|---|
| Отдельные задачи | 600 → 130 | 600 с | 600 с | 0 |
| Отдельные задачи | 130 → 600 | 130 с, второй ответ отменён и не прочитан | 130 с | 4 |
| Одна задача | 600 → 130 | **130 с, пауза сокращена** | **600 с** | **4** |
| Одна задача | 130 → 600 | 600 с | 130 с | 0 |

В обоих случаях доставки одной задачей экран и действующий срок расходятся. Бывает ли такая доставка в настоящей сети, не проверялось. Сравнение сроков не спасёт случай «130 → 600» отдельными задачами: длинный срок страница не видит.

## Критерий исправления

1. Срок сохраняется в хранилище отдельно от журнала. До него перезагрузка и новая вкладка дают 0 обращений и показывают «Пауза до …».
2. Вкладка, открытая раньше, перечитывает срок перед запуском. Для уже идущего прохода нужна проверка перед каждым запросом.
3. Новый срок — максимум из прежнего и полученного, в памяти и в хранилище. Экран показывает его же.
4. На границе запуск разрешён, поведение в той же вкладке прежнее.
5. Отдельно решить, что делать с испорченной записью, недоступным хранилищем и сдвигом часов, чтобы радар не заблокировался навсегда.

## Как повторить

Собрать `node build.js built.html` в `screener/radar`, сохранить код ниже как `probe.js` и запустить `node probe.js built.html 429`, затем `418` и `pair`. Нужен Playwright с Chromium.

```js
'use strict';
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path');
const url='file://'+path.resolve(process.argv[2]),T0=1800000000000,AT=T0+5000,RUNS='enot-paper-runs-v1';
const hms=ms=>'+'+(ms/1000)+' с';
// Подставной fetch: ban={until,status} общий для всех вкладок. Настоящих запросов нет.
function stub(){
  window.WebSocket=undefined;
  const hop=()=>new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=()=>{c.port1.close();r()};c.port2.postMessage(0)});
  const bad=(status,ra)=>({ok:false,status,headers:{get:k=>k==='Retry-After'?String(ra):null}});
  window.pair=null;const held=[];
  window.fetch=(u,o)=>{
    const x=new URL(u),route=x.pathname.split('/').at(-1),s=x.searchParams.get('symbol'),now=Date.now();
    const ban=window.ban,name=route+(s?':'+s:'');
    window.hit(now,name);
    const answer=v=>({ok:true,status:200,headers:{get:()=>null},json:async()=>v});
    if(window.pair&&name in window.pair.ra){
      return new Promise((ok,no)=>{
        o.signal.addEventListener('abort',()=>no(new DOMException('Aborted','AbortError')),{once:true});
        held.push({name,go:()=>ok(bad(429,window.pair.ra[name]))});
        if(held.length<2)return;
        const p=window.pair,run=p.order.map(n=>held.find(h=>h.name===n).go);
        hop().then(async()=>{run[0]();if(!p.same)await hop();run[1]()});
      });
    }
    if(ban&&now<ban.until)return Promise.resolve(bad(ban.status,Math.ceil((ban.until-now)/1000)));
    if(route==='time')return Promise.resolve(answer({serverTime:now}));
    if(route==='exchangeInfo')return Promise.resolve(answer({symbols:['BTCUSDT','AUSDT','BUSDT'].map(symbol=>({symbol,status:'TRADING',underlyingType:'COIN',contractType:'PERPETUAL',quoteAsset:'USDT'})),rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:1200}]}));
    if(route==='bookTicker')return Promise.resolve(answer(['AUSDT','BUSDT'].map(symbol=>({symbol,time:now,bidPrice:'99.99',askPrice:'100.01'}))));
    const end=+x.searchParams.get('endTime')+1;
    return Promise.resolve(answer(Array.from({length:95},(_,i)=>{const t=end-(95-i)*60000;return [t,0,0,0,String(100+i%3/100),0,t+59999,'30000']})));
  };
}
const hops=async(p,n)=>{for(let i=0;i<n;i++)await p.evaluate(()=>new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=()=>{c.port1.close();r()};c.port2.postMessage(0)}))};
const part=process.argv[3];
(async()=>{
  const b=await chromium.launch();
  async function world(ban){
    const ctx=await b.newContext(),hits=[],leaks=[];
    ctx.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('blob:'))leaks.push(r.url())});
    await ctx.route(/^https?:/,r=>r.abort());
    await ctx.exposeBinding('hit',({page},t,n)=>hits.push({page,t,n}));
    await ctx.addInitScript(stub);await ctx.addInitScript(v=>{window.ban=v},ban);
    await ctx.clock.install({time:T0});await ctx.clock.pauseAt(AT);
    const open=async()=>{const p=await ctx.newPage();await p.goto(url);assert.equal(await p.evaluate(()=>document.hidden),false);return p};
    const to=async ms=>{const p=ctx.pages()[0],n=await p.evaluate(()=>Date.now());if(AT+ms>n)await ctx.clock.runFor(AT+ms-n)};
    async function press(p,at){
      const from=hits.length;await p.locator('#run').click();
      await ctx.clock.runFor(0);
      await hops(p,40);
      const h=hits.slice(from);
      return {n:h.length,msg:await p.locator('#msg').textContent(),t:h[0]?.t-AT,at,hits:h.map(x=>x.n)};
    }
    const log=async p=>({ls:await p.evaluate(k=>JSON.parse(localStorage.getItem(k)),RUNS),counts:await p.locator('#runCounts').textContent(),warn:await p.locator('#runWarning').textContent()});
    return {ctx,hits,leaks,open,to,press,log,keys:p=>p.evaluate(()=>Object.keys(localStorage).sort())};
  }
  const rows=j=>j.ls.events.map(e=>[e.id,hms(e.started-AT),e.stage,e.outcome,e.http].join(' ')).join('; ');
  if(part!=='pair')for(const [status,sec] of [[429,600],[418,1800]].filter(x=>String(x[0])===part)){
    const end=sec*1000,ban={until:AT+end,status};
    for(const kind of ['та же вкладка','перезагрузка','вторая вкладка, открыта после ответа','вторая вкладка, открыта до ответа','три перезагрузки']){
      const w=await world(ban),p=await w.open();let q=p;
      const early=kind.endsWith('до ответа')?await w.open():null;
      console.log(`\n## HTTP ${status}, Retry-After ${sec} · ${kind}`);
      const say=(ms,r)=>console.log(`${hms(ms)} | обращений ${r.n} | ${r.msg}`);
      const first=await w.press(p);say(0,first);assert.equal(first.n,2);
      console.log('  журнал: '+rows(await w.log(p))+' | ключи: '+(await w.keys(p)).join(','));
      if(kind==='перезагрузка'){await w.to(1000);await p.reload();console.log('  после загрузки: '+await p.locator('#msg').textContent()+' | '+(await w.log(p)).counts)}
      else if(kind.endsWith('после ответа')){await w.to(1000);q=await w.open();console.log('  после загрузки: '+await q.locator('#msg').textContent()+' | '+(await w.log(q)).counts)}
      else if(early)q=early;
      let extra=0;
      if(kind==='три перезагрузки'){
        for(const ms of [2000,60000,end-1]){await w.to(ms);await p.reload();const r=await w.press(p);say(ms,r);extra+=r.n}
        console.log('  лишних обращений до срока: '+extra);assert.deepEqual(w.leaks,[]);await w.ctx.close();continue;
      }
      for(const ms of [2000,end-1,end]){
        await w.to(ms);const r=await w.press(q);say(ms,r);
        if(ms<end)extra+=r.n;
        if(kind==='та же вкладка'&&ms<end)assert.equal(r.n,0);
        if(ms===end)assert.ok(r.n>=2);
      }
      const l=await w.log(q);console.log(`  лишних обращений до срока: ${extra}\n  журнал: ${rows(l)} | ${l.counts} | ${l.warn}`);
      if(q!==p)console.log('  первая вкладка: '+(await w.log(p)).counts);
      assert.deepEqual(w.leaks,[]);await w.ctx.close();
    }
  }
  if(part==='pair'){console.log('\n## Два ответа 429 почти одновременно, 600 и 130 с, та же вкладка');
  for(const [stage,names] of [['setup',['exchangeInfo','time']],['alts',['klines:AUSDT','klines:BUSDT']]])
  for(const same of [false,true])for(const longFirst of [true,false]){
    const w=await world(null),p=await w.open(),order=names;
    await p.evaluate(v=>{window.pair=v},{ra:{[order[0]]:longFirst?600:130,[order[1]]:longFirst?130:600},order,same});
    await p.locator('#run').click();
    for(let i=0;i<30;i++){await w.ctx.clock.runFor(10);await hops(p,3)}
    const msg=await p.locator('#msg').textContent(),cd=await p.evaluate(()=>cooldown-Date.now());
    const set=await p.evaluate(()=>cooldown);
    const j=rows(await w.log(p));await p.evaluate(()=>{window.pair=null});
    await w.to(131000);const r=await w.press(p);
    console.log(`${stage} | ${same?'одна задача':'разные задачи'} | ${longFirst?'600→130':'130→600'} | срок ${hms(Math.round((set-AT)/1000)*1000)} | ${msg} | на +131 с обращений ${r.n} | ${j}`);
    assert.deepEqual(w.leaks,[]);await w.ctx.close();
  }
  }
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Chromium через Playwright, штатная собранная страница по `file://`, кнопка «Запустить радар», синтетические часы. `fetch` полностью подставной, WebSocket отключён, поэтому свечи шли через резервный опрос. Попыток выйти в сеть не зафиксировано.
- Собранный `Enot-Radar.html` совпал с результатом `build.js`. Штатные тесты `screener/radar`: 314 из 314.
- На границе проверены разрешение и начало прохода, до готового среза он не доводился.
- Не проверялись: вторая вкладка с уже идущим проходом, версия внутри Штаба, `Retry-After` в виде даты, другой браузер и частота таких отказов на реальных данных.
- Проект, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
