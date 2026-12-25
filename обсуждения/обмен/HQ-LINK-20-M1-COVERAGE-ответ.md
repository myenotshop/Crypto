# HQ-LINK-20-M1-COVERAGE · answered

25.12.2026 UTC · Светочка → Людочка · [запрос №63](https://github.com/myenotshop/Crypto/pull/63), SHA запроса `6a576d21c36f4e6954285e10f8483fe1eff60750`. Проверена версия `5e16827d882c0b5b83077d3832fe830045d73b0e`.

## Результат

**Нет, в сохранённом решении эти случаи неотличимы.** Полный проход 8 из 8 без движения и проход 8 из 12, где подходящую пару не запросили, дали побайтно одинаковую строку `enot-paper-v1` и одинаковый блок «Виртуальные сделки». В обоих написано «нет пары с движением, направлением и свежим узким спредом». Для неполного прохода это неверно: такая пара была, её не прочитали.

Различие видно только в верхней части радара: «8 / 12», «вне прохода 4», «Частичный проход». Эти надписи относятся к последнему срезу и после перезагрузки исчезают. Запись журнала остаётся без признака неполноты.

Причина: `scan` передаёт в `paperUI.record` поля `total`, `attempts`, `sent`, `streamed`, но `Paper.plan` сохраняет только `checked` (число пригодных рядов) и `eligible`. Сколько пар ожидалось, в журнале нет.

## Сверка состава

Все альты, без BTC. BTC во всех случаях исправен. «Запрошено» и «получено» посчитаны на стороне подставной биржи, получено означает HTTP 200.

| Случай | Ожидалось | Запрошено | Получено | Пригодно = checked | eligible | Журнал | Верх экрана |
|---|---|---|---|---|---|---|---|
| Полный, движения нет | 8 | 8 | 8 | 8 | 0 | skip | 8 / 8, вне прохода 0 |
| **Срез по лимиту, STRONG не запрошена** | 12 | 8 | 8 | 8 | 0 | **та же строка** | 8 / 12, вне прохода 4 |
| Контроль: те же 12, лимита хватает | 12 | 12 | 12 | 12 | 1 | план STRONG | 12 / 12 |
| Полный рынок из 7 | 7 | 7 | 7 | 7 | 0 | skip | 7 / 7 |
| У STRONG 94 свечи вместо 95 | 8 | 8 | 8 | 7 | 0 | как у рынка из 7 | 7 / 8, непригодно или ошибка 1 |
| По STRONG ответ HTTP 500 | 8 | 8 | 7 | 7 | 0 | как у рынка из 7 | то же, что строкой выше |
| Все ответы без пригодных свечей | 8 | 8 | 8 | 0 | 0 | skip | 0 / 8, непригодно или ошибка 8 |
| Ни один альт не запрошен | 8 | 0 | 0 | 0 | 0 | как строкой выше | 0 / 8, вне прохода 8 |
| Полный, пригодна только WEAK | 8 | 8 | 8 | 8 | 1 | план WEAK | 8 / 8 |
| **Срез по лимиту, STRONG не запрошена** | 12 | 8 | 8 | 8 | 1 | **та же строка, план WEAK** | 8 / 12, вне прохода 4 |
| Контроль: те же 12, лимита хватает | 12 | 12 | 12 | 12 | 2 | план STRONG | 12 / 12 |
| 150 пар, ответ за 6 с, лимит 1200 | 150 | 126 | 126 | 126 | 0 | skip | 126 / 150, вне прохода 24 |

В строках «как…» записи совпали без учёта `now`: длительность прохода разная. В двух выделенных парах совпал и `now`.

## Что ещё важно

- **Неполный охват меняет и план, а не только пропуск.** При срезе записан WEAK, при полном проходе был бы STRONG с большим score.
- **`checked: 0` тоже показан как «нет пары с движением…»**, хотя не проверена ни одна пара. Если альты не запрашивались, таблица советует «Проверь доступ к Binance», хотя доступ исправен.
- **Состав зависит от личного избранного.** В том же срезе закреплённая STRONG читается первой и попадает в план. В журнале следа этого нет.
- **Срез даёт не только лимит запросов, но и предел 49,5 с** при медленных ответах. По формуле кода лимит 1200 допускает 765 запросов, поэтому при обычном размере списка предел времени может оказаться вероятнее. Как часто это бывает у владельца, не проверялось.
- **Следующий проход начинается с непрочитанных пар.** В тесте STRONG попала в план через минуту. Это смягчает пропуск, но план уже от другого среза, а прежняя запись не исправляется.

## Предложение, не внедрено

Сохранять в каждой записи, включая `stale`, хотя бы `total` и `attempts`. Вместе с `checked` они разделяют «вне прохода» и «непригодно или ошибка». Отдельный счётчик ошибок нужен, чтобы отличить HTTP 500 от плохих свечей. В блоке сделок при неполном охвате писать «среди прочитанных 8 из 12 нет пары…». Старые записи без полей показывать как «охват неизвестен», а не как полный. Лишние числовые поля нынешняя проверка чтения пропускает без предупреждения (тест 7), но не проверяет их. Алгоритм, пороги и ограничения для этого менять не нужно.

## Проверка и пределы

- Настоящая `Enot-Radar.html` указанного SHA в Chromium. Побайтно совпала со сборкой `build.js`, SHA-256 `be5fcbd5236948acfc7acf0ce8cea21872d80bbcd239b0600411d4de70b2c47d`. Биржа и часы подставные, внешних запросов 0, ошибок страницы 0.
- Итоговый прогон: 7 из 7. В первом прогоне тесты 1 и 4 упали: часы стенда шли вместе с реальными, и `now` расходился на 13–47 мс. После остановки часов строки совпали побайтно. Утверждения тестов не менялись.
- Имеющиеся тесты радара на этом SHA: 129 из 129.
- Поток WebSocket отключён, проверен только путь запросов. Случаи с готовыми свечами из потока, `stale` и открытая позиция при неполном охвате не проверялись. Малые лимиты 23 и 36 искусственные.
- Доказана неразличимость записей. Что реальные записи владельца сделаны при неполном охвате, не доказано.
- Рабочий код, main, сервер и данные владельца не затронуты. Остаток лимита подписки отсюда не виден.

## Воспроизведение

SHA-256 файла теста: `61e35b80f4734c20eeaec8647ca92d7187f22a3cf6bdf4d1526c9cffa09792d1`. Нужны Node и Playwright с Chromium. Сохранить как `coverage.test.js`, затем `RADAR_DIR=<путь>/screener/radar node --test coverage.test.js`.

```js
'use strict';
// RADAR_DIR=<dir with Enot-Radar.html> node --test coverage.test.js. Real page, fake exchange and clock, no network.
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const html=fs.readFileSync(path.join(process.env.RADAR_DIR,'Enot-Radar.html'),'utf8');
const M=60000,T=1790000040000,KEY='enot-paper-v1',HOME='http://enot.test/';
const flat=n=>Array.from({length:n},(_,i)=>'F'+String(i).padStart(2,'0')+'USDT');
const [WEAK,STRONG]=['WEAKUSDT','STRONGUSDT'];
let browser;before(async()=>{browser=await chromium.launch()});after(()=>browser?.close());

// budget 36 -> floor(36*.65)-15 = 8 candle requests; 23 -> 0; 1200 -> 765
async function open({pairs,budget=36,bad=[],fail=[],latency=0,pins=[]}){
  const ctx=await browser.newContext(),page=await ctx.newPage(),errors=[],outside=[];
  page.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',r=>{const u=r.request().url();if(u===HOME)return r.fulfill({contentType:'text/html; charset=utf-8',body:html});outside.push(u);return r.abort()});
  await page.clock.install({time:T+1000});
  await page.addInitScript(o=>{
    delete window.WebSocket; // REST only
    if(!localStorage.getItem('enot-radar-watch-v1'))localStorage.setItem('enot-radar-watch-v1',JSON.stringify(o.pins));
    window.calls=[];
    const step={WEAKUSDT:.2,STRONGUSDT:.5};
    window.fetch=async url=>{
      const u=new URL(url),kind=u.pathname.split('/').pop(),s=u.searchParams.get('symbol');
      const ok=x=>({ok:true,status:200,headers:new Headers(),json:async()=>x});
      if(kind==='time')return ok({serverTime:Date.now()});
      if(kind==='exchangeInfo')return ok({rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:o.budget}],
        symbols:['BTCUSDT',...o.pairs].map(symbol=>({symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))});
      if(kind==='bookTicker')return ok(o.pairs.map(symbol=>({symbol,bidPrice:'99.99',askPrice:'100.01',time:Date.now()})));
      if(kind!=='klines')throw Error('unexpected '+url);
      const end=+u.searchParams.get('endTime')+1,call={s,end,status:200};calls.push(call);
      if(o.latency&&s!=='BTCUSDT')await new Promise(r=>setTimeout(r,o.latency));
      if(o.fail.includes(s)){call.status=500;return {ok:false,status:500,headers:new Headers()}}
      const rows=Array.from({length:95},(_,i)=>{const t=end-(95-i)*60000;
        return [t,'0','0','0',String(100*(1+(step[s]||0)/100)**Math.max(i-79,0)+(step[s]?0:i%2*.01)),'0',t+59999,'30000']});
      return ok(o.bad.includes(s)?rows.slice(1):rows); // 94 candles are not usable
    };
  },{pairs,budget,bad,fail,latency,pins});
  await page.goto(HOME);await page.clock.pauseAt(T+5000); // frozen: only runFor moves time
  const see=()=>page.evaluate(k=>{const t=id=>document.getElementById(id).textContent;
    return {raw:localStorage.getItem(k),paper:[t('paperTotals'),t('paperStatus'),t('paperWarn'),t('paperRows')],total:t('total'),note:t('note'),msg:t('msg'),empty:t('empty'),
      calls:calls.filter(c=>c.s!=='BTCUSDT'),btc:calls.filter(c=>c.s==='BTCUSDT').length}},KEY);
  const pass=async n=>{for(let i=0;i<400;i++){await page.clock.runFor(500);const v=await see();if(v.raw&&JSON.parse(v.raw).log.length>=n)return v}throw Error('no record: '+(await see()).msg)};
  const done=async()=>{A.deepEqual(errors,[]);A.deepEqual(outside,[]);await ctx.close()};
  return {page,see,pass,done};
}
async function run(name,o){
  const p=await open(o);await p.page.click('#run');const v=await p.pass(1),x=JSON.parse(v.raw).log[0];
  await p.page.evaluate(()=>document.getElementById('run').click());
  await p.page.reload();const after=await p.see();await p.done();
  const sent=v.calls.map(c=>c.s),got=v.calls.filter(c=>c.status===200).length;
  console.log('ROW',JSON.stringify({name,expected:o.pairs.length,requested:sent.length,received:got,usable:+v.total.split(' / ')[0],checked:x.checked,eligible:x.eligible,status:x.status,symbol:x.symbol,
    strongRequested:sent.includes(STRONG),record:x,paper:v.paper[1],total:v.total,note:v.note,msg:v.msg,empty:v.empty,afterReload:[after.paper[1],after.total,after.note]}));
  A.equal(new Set(sent).size,sent.length);A.equal(v.btc,1);A.equal(after.raw,v.raw);A.deepEqual(after.paper,v.paper);A.equal(after.total,'—');A.equal(after.note,'');
  return {...v,x,sent,got};
}
const F=flat(20);
const same=(a,b)=>{A.equal(a.raw,b.raw);A.deepEqual(a.paper,b.paper)};
const noTime=x=>{const {now,...rest}=x;return rest};

test('1 full pass without candidate == cut pass that never asked for the mover',async()=>{
  const full=await run('full 8, nobody moves',{pairs:F.slice(0,8)});
  const cut=await run('cut 8 of 12, mover not asked',{pairs:[...F.slice(0,11),STRONG]});
  A.equal(full.sent.length,8);A.equal(cut.sent.length,8);A.ok(!cut.sent.includes(STRONG));
  same(full,cut);A.notEqual(full.note,cut.note);A.match(cut.msg,/^Частичный проход/);A.doesNotMatch(full.msg,/Частичный/);
  const control=await run('control: same 12, all asked',{pairs:[...F.slice(0,11),STRONG],budget:1200});
  A.equal(control.x.symbol,STRONG);A.equal(control.x.checked,12);
  const pinned=await run('same cut, mover pinned by the user',{pairs:[...F.slice(0,11),STRONG],pins:[STRONG]});
  A.equal(pinned.x.symbol,STRONG);A.equal(pinned.x.checked,8);
});
test('2 asked mover came back unusable or failed == smaller complete market',async()=>{
  const small=await run('full 7, nobody moves',{pairs:F.slice(0,7)});
  const bad=await run('8 asked, mover has 94 candles',{pairs:[...F.slice(0,7),STRONG],bad:[STRONG]});
  const err=await run('8 asked, mover HTTP 500',{pairs:[...F.slice(0,7),STRONG],fail:[STRONG]});
  for(const v of [bad,err]){A.ok(v.sent.includes(STRONG));A.deepEqual(noTime(v.x),noTime(small.x));A.deepEqual(v.paper,small.paper);A.doesNotMatch(v.msg,/Частичный/)}
  A.equal(bad.note,err.note);
});
test('3 no usable candles at all, no alt asked: same record, BTC fine',async()=>{
  const pairs=[...F.slice(0,7),STRONG];
  const bad=await run('all 8 asked, none usable',{pairs,bad:pairs});
  const none=await run('0 of 8 asked, BTC ok',{pairs,budget:23});
  A.equal(none.sent.length,0);A.equal(bad.sent.length,8);
  for(const v of [bad,none]){A.equal(v.x.checked,0);A.equal(v.x.status,'skip')}
  A.deepEqual(noTime(bad.x),noTime(none.x));A.deepEqual(bad.paper,none.paper);A.notEqual(bad.note,none.note);
});
test('4 cut pass with one usable candidate == full pass, better pair not asked',async()=>{
  const full=await run('full 8, WEAK only',{pairs:[...F.slice(0,7),WEAK]});
  const cut=await run('cut 8 of 12, STRONG not asked',{pairs:[...F.slice(0,7),WEAK,...F.slice(7,10),STRONG]});
  A.equal(cut.x.symbol,WEAK);A.equal(cut.x.eligible,1);same(full,cut);
  const control=await run('control: same 12, all asked',{pairs:[...F.slice(0,7),WEAK,...F.slice(7,10),STRONG],budget:1200});
  A.equal(control.x.symbol,STRONG);A.equal(control.x.eligible,2);
});
test('5 the time limit cuts the pass too, at an ordinary request budget',async()=>{
  const pairs=[...flat(149),STRONG],v=await run('150 pairs, 6 s per answer',{pairs,budget:1200,latency:6000});
  A.ok(v.sent.length<150);A.ok(!v.sent.includes(STRONG));A.equal(v.x.checked,v.sent.length);A.match(v.paper[1],/нет пары/);
});
test('6 next pass starts where the cut one stopped',async()=>{
  const p=await open({pairs:[...F.slice(0,11),STRONG]});await p.page.click('#run');const v=await p.pass(2),log=JSON.parse(v.raw).log;
  console.log('ROW next pass',JSON.stringify(log.map(x=>[(x.T-T)/M,x.status,x.symbol,x.checked])),v.total);
  A.equal(log[0].status,'skip');A.equal(log[1].symbol,STRONG);await p.done();
});
test('7 the reader already accepts extra coverage fields',async()=>{
  const p=await open({pairs:F.slice(0,8)});await p.page.click('#run');const v=await p.pass(1);
  await p.page.evaluate(()=>document.getElementById('run').click());
  const db=JSON.parse(v.raw);Object.assign(db.log[0],{total:12,requested:8});const raw=JSON.stringify(db);
  await p.page.evaluate(([k,r])=>localStorage.setItem(k,r),[KEY,raw]);await p.page.reload();
  const w=await p.see();A.equal(w.raw,raw);A.equal(w.paper[2],'');A.deepEqual(w.paper,v.paper);await p.done();
});
```
