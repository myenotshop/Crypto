# HQ-LINK-37-PAPER-QUOTE-TIMES · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №97](https://github.com/myenotshop/Crypto/pull/97), SHA запроса `d23b2c157eb6ebd3a38ebdbfa86ae57ecd411cec`. Проверена версия `29782483b87ef48935a2dcb2c77eeb0009094137`.

## Результат

**Нет, по сохранённым данным условия bid/ask на входе и выходе не различить.** Котировки есть только в памяти прохода. Ни bid, ни ask, ни время котировки не попадают ни в одно из четырёх хранилищ журнала и радара.

**Контрпример построен для обеих сторон.** При одном плане и одних закрытиях М1 диагностический итог лонга меняется от +0,340% до −0,100%, шорта от +0,428% до −0,100%. Весь localStorage и карточка после перезапуска при этом совпадают побайтно.

Частичные следы бывают (раздел «Когда след остаётся»), но цену сторон они не восстанавливают.

## Сравнение расчётов

План на T один, котировка выбора 108,99/109,01. Лонг: закрытия 109 → 109,5. Шорт зеркальный: 91 → 90,5. Узкая котировка шириной 0,02, широкая 0,50.

- **Журнал:** закрытия, комиссия 0,05% и модельное ухудшение 0,02% от оборота на каждой стороне.
- **Закрытия:** те же цены, только комиссия 0,05%.
- **Bid/ask:** та же комиссия, без модельного ухудшения. Лонг покупает по ask и продаёт по bid, шорт продаёт по bid и откупает по ask.

| Котировки T+2 / T+5 | Лонг, bid/ask | Шорт, bid/ask | Записи |
|---|---|---|---|
| узкая / узкая | **+0,340%** | **+0,428%** | одинаковы |
| широкая / узкая | +0,120% | +0,165% | одинаковы |
| узкая / широкая | +0,120% | +0,164% | одинаковы |
| широкая / широкая | **−0,100%** | **−0,100%** | одинаковы |
| узкие, цена ушла против позиции | −0,027% | −0,012% | одинаковы |
| узкие, цена ушла в пользу позиции | +0,524% | +0,647% | одинаковы |
| **Для сравнения: закрытия** | +0,358% | +0,450% | |
| **Для сравнения: журнал** | +0,318% | +0,410% | |

«Одинаковы» относится к строкам одной стороны.

Две строки со сдвигом важны: котировка снимается позже закрытия, и цена успевает уйти. Поэтому разница с закрытиями — это спред плюс движение за время задержки. Она может быть и в пользу позиции. Называть её чистой стоимостью спреда нельзя.

## Три разных времени

Числа — задержка от нужного закрытия.

| Случай на T+2 | Котировка | Конец прохода | Свеча прочитана | Сравнение |
|---|---|---|---|---|
| Обычный проход | +2,6 с | +2,6 с | проход T+2 | да |
| Котировка ровно в момент закрытия | 0 | +2,6 с | T+2 | да |
| Свежая, но снята до закрытия | −0,001 с | +2,6 с | T+2 | нет, `before_close` |
| Старше 5 с | −2,401 с | +2,6 с | T+2 | нет, `stale_quote` |
| Медленный проход | +52,6 с | +52,6 с | T+2 | да, задержку показать |
| Проход дольше минуты | +60,6 с | +60,6 с | T+2 | нет, `late_pass` |
| Свеча опоздала, котировка нет | +2,6 с | +2,6 с | T+3 | да, это независимые наблюдения |
| Проход T+3 вместо T+2 | своя, для T+3 | +62,6 с | T+3 | нет, `missed_pass` |

Проверка свежести в радаре сравнивает котировку с концом прохода, а не с закрытием свечи. Поэтому «свежая» котировка может оказаться снятой до закрытия.

**Поздний проход.** Закрытие T+2 журнал честно берёт из окна свечей и на T+3, и на T+5. Текущая котировка к нему не относится. Если подставить её за вход лонга, выйдет −2,349% или +3,181%, смотря куда ушла цена. Проход T+6 вместо T+5 проверен так же.

## Что видно после перезапуска

| Признак | Вход T+2 | Выход T+5 |
|---|---|---|
| Закрытие | `entry` | `exit` |
| Конец прохода | `entryAudit.first.now` | `now` следующего решения |
| Источник свечи | `entryAudit.first.source` | `exitAudit.source` |
| Bid, ask, время котировки | нет | нет |
| Была ли котировка | нет следа | только общий счётчик `coverage.quoted` |
| Спред | нет, кроме всплеска | нет, если пара не попала в новый отбор |
| Спред на T | есть, к входу и выходу не относится | то же |

- **Нет котировки на T+2:** записи побайтно равны обычным.
- **Нет котировки на T+5:** `quoted` меняется с 1/1 на 0/1. Когда пар две, видно 1/2, но не видно, у какой пары пропуск. Устаревшая котировка неотличима от отсутствующей.

## Когда след остаётся

- **Пара снова прошла отбор на T+5.** Её спред сохранится в новом плане; в объяснении отбора — если она в первой тройке. Контрпример: спред 0,0244% в обоих случаях, записи равны, а результат −0,109% или +0,349% из-за разного уровня цены.
- **Спред выше 0,05%.** Единственная пара даёт `skip`. Ширины 0,50 и 1,00 дали одинаковые записи и результат +0,120% и −0,109%.
- **Всплеск оборота на T+2.** «История радара» сохранила спред 0,0183% или 0,4587%, без сторон и времени самой котировки. Запись зависит от всплеска и фильтров, поэтому выборка будет смещённой.

## Когда сравнение невозможно

Считать только при двух состояниях `observed`: проход именно T+2 или T+5, котировка не раньше закрытия и не старше 5 с, конец прохода раньше минуты. В остальных случаях итог по bid/ask пуст, не ноль. Причину и число выпавших попыток показывать рядом. Основной результат по закрытиям от этого не меняется.

Если решишь сохранять, хватит отдельной записи на каждый конец попытки. Рабочий журнал v1 отвергает лишние поля, в него добавлять нельзя.

| Поле | Зачем |
|---|---|
| `T`, `symbol`, `side` | привязка к плану |
| `needAt`, `passT`, `passEnd` | нужная свеча, срез, конец прохода |
| `quoteTime`, `bid`, `ask` | сама котировка |
| `state` | наблюдалась или причина отказа |

Старые попытки задним числом не восстановить. Это предложение, в проект не внедрено. Минутная граница и отказ от котировки до закрытия — мой выбор для диагностики, не правило проекта.

## Проверка и пределы

- Новый тест: 8 из 8, два запуска с одинаковыми значениями. Три намеренные поломки теста (приём поздней котировки, обмен сторон, отключение проверки времени) он ловит. Штатные тесты радара на этом SHA: 214 из 214. Сборка побайтно совпала с `Enot-Radar.html`, SHA-256 `e41f37f009c8d2a48b2e97b82d904d02352dbec656ae52806425a2d894bf0163`.
- Каждый проход — штатный `scan()` на новой странице с тем же хранилищем, то есть с перезапуском. Сеть, часы и DOM подставные. Браузер и WebSocket не проверялись.
- Числа заданы мной. Насколько часто и сильно расходятся расчёты на рынке, тест не показывает.
- **Объёма и глубины нет.** Лучшая цена могла держать меньше нужного размера. Расчёт годится для сравнения наблюдаемых цен, но не доказывает исполнение и не является нижней границей расходов. Очередь, задержка ордера и движение внутри прохода не учтены.
- **Открытый вопрос.** Что означает `time` у биржи для редко меняющейся котировки, я не проверяла. Если это время последнего изменения, действующая котировка может считаться устаревшей.
- Конфликтующие копии котировки не испытывались, это уже закрытая часть по T.
- Код проекта, main, сервер и данные владельца не затронуты. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22.24.0. Сохранить как `quote_times.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test quote_times.test.js`. Строки `ROW` и `SAVED` — исходные значения таблиц. SHA-256 файла `903fd00a2b7e6ba7fe3bc2228bcefd77ee032210000fcf4293b1d90f6c09f120`.

<details><summary>quote_times.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test quote_times.test.js. Synthetic exchange and clock, no network.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js'));
const S='AUSDT',hist='enot-radar-history-1',extra='enot-paper-selection-v1';
// Closes by minute from the decision: 100, 15 rising steps to 109, then minutes +1..+5 and on.
const line=tail=>n=>n<=0?100+.6*Math.max(0,15+n):tail[Math.min(n,tail.length)-1];
const CALM=line([109,109,109,109,109.5]);           // at +5 the pair fails the movement filter
const BUSY=line([109.4,109,109.5,109.9,109.5]);     // at +5 the pair is a candidate again
const N2=[108.99,109.01],W2=[108.75,109.25],N5=[109.49,109.51],W5=[109.25,109.75],Q0=[108.99,109.01];
const flip=([b,a])=>[+(200-a).toFixed(6),+(200-b).toFixed(6)];
// One ordinary scan() at minute n over given storage. Always a new page, i.e. a restart.
// q: [bid,ask], null (absent), {q,age} (quote time = pass clock minus age). late: ms before quotes arrive.
async function pass(store,n,{f,quotes,late=0,burst,noCandle,others=[]}){
  const at=T+n*M,p=page(null,at,store),plain=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const r=await plain(url),u=new URL(url),kind=u.pathname.split('/').at(-1);
    if(kind==='bookTicker'){
      const now=vm.runInContext('Date.now()',p.ctx),list=[];
      for(const [symbol,v] of Object.entries(quotes)){
        if(v===null)continue;
        const {q,age=0}=Array.isArray(v)?{q:v}:v;
        list.push({symbol,time:now-age,bidPrice:String(q[0]),askPrice:String(q[1])});
      }
      return {...r,json:async()=>list};
    }
    if(kind!=='klines'||u.searchParams.get('symbol')!==S)return r;
    const rows=await r.json();
    for(const z of rows){const m=(z[6]+1-T)/M;z[4]=f(m).toFixed(4);if(burst===m)z[7]='300000'}
    return {...r,json:async()=>noCandle?rows.slice(1):rows};
  };
  p.configure(Object.fromEntries([S,...others].map(s=>[s,0])),{late},at);
  await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
  return p;
}
const log=s=>JSON.parse(s.get(key)).log,all=s=>JSON.stringify([...s].sort());
// Test-only observer. The plan is read from the saved journal, never changed by quotes.
// A slot accepts only the pass whose T is the needed close. Everything else is a reason, not a price.
function observe(o,p){
  const s=vm.runInContext('snap',p.ctx);
  for(const [k,need] of [['entry',o.T+2*M],['exit',o.T+5*M]]){
    if(o[k]||s.T<need)continue;
    if(s.T>need){o[k]={state:'missed_pass',needAt:need,passT:s.T};continue}
    const b=s.books.get(o.symbol),x={needAt:need,passT:s.T,passEnd:s.now};
    if(b===undefined)o[k]={...x,state:'no_quote'};
    else if(b===null)o[k]={...x,state:'conflict'};
    else{
      const y={...x,quoteTime:b.time,bid:+b.bidPrice,ask:+b.askPrice};
      o[k]={...y,state:vm.runInContext('Radar',p.ctx).quote(b,s.now)===null?'stale_quote':
        b.time<need?'before_close':s.now>=need+M?'late_pass':'observed'};
    }
  }
  return JSON.parse(JSON.stringify(o)); // survives a restart as plain JSON
}
// Independent accounting on 100 USDT of entry turnover, bp per side on both turnovers.
function net(side,a,b,bp){const qty=100/a;return side*(qty*b-100)-bp/1e4*(100+qty*b)}
function byQuotes(o){
  if(o.entry?.state!=='observed'||o.exit?.state!=='observed')return null;
  return o.side===1?net(1,o.entry.ask,o.exit.bid,5):net(-1,o.entry.bid,o.exit.ask,5);
}
const near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' != '+b),r3=x=>x===null||x===undefined?null:+x.toFixed(3);
async function run({side=1,f=CALM,e=N2,x=N5,steps=[0,1,2,3,4,5],per={},...rest}={}){
  const g=side===1?f:n=>200-f(n),t=q=>side===1||!q?q:Array.isArray(q)?flip(q):{...q,q:flip(q.q)};
  const store=new Map();let o,p;
  for(const n of steps){
    p=await pass(store,n,{f:g,...rest,...per[n],quotes:{[S]:t(per[n]?.q??(n===2?e:n===5?x:Q0)),...rest.more,...per[n]?.more}});
    if(!o){const r=log(store)[0];A.equal(r.symbol,S);A.equal(r.side,side);o={T:r.T,symbol:r.symbol,side:r.side}}
    o=observe(o,p);
  }
  // Restart once more, then read what a user can still see.
  const q=page(null,T+steps.at(-1)*M,new Map(store));
  A.equal(q.els.paperOriginal.hidden,true);
  return {store,o,bytes:all(store),card:q.els.paperRows.innerHTML+q.els.paperTotals.textContent};
}
const saved=r=>{const [a,b]=log(r.store),h=JSON.parse(r.store.get(hist)).rows;return {plan:a.spread.toFixed(4),status:a.status,entry:a.entry,exit:a.exit,
  net:r3(a.net),entryPass:a.entryAudit&&[(a.entryAudit.first.T-T)/M,a.entryAudit.first.now-a.entryAt],exitSource:a.exitAudit?.source,
  next:b&&[b.status,(b.T-T)/M,b.now-b.T,b.spread?.toFixed(4)??null],quoted:b?.coverage&&b.coverage.quoted+'/'+b.coverage.usable,hist:h.map(z=>[(z.T-T)/M,z.spread?.toFixed(4)??null])}};
const say=(tag,r)=>{const a=log(r.store)[0],s=z=>z?.state&&[z.state,z.bid,z.ask,z.quoteTime&&z.quoteTime-z.needAt,z.passEnd&&z.passEnd-z.needAt,(z.passT-T)/M];
  console.log('ROW',tag,JSON.stringify({close7:r3(a.net),close5:a.exit?r3(net(a.side,a.entry,a.exit,5)):null,quotes:r3(byQuotes(r.o)),e:s(r.o.entry),x:s(r.o.exit)}),'SAVED',JSON.stringify(saved(r)))};

test('narrow or wide sides at +2 and +5 leave every saved byte equal, the diagnostic flips sign',async()=>{
  for(const side of [1,-1]){
    const got=[];
    for(const [tag,e,x] of [['уз/уз',N2,N5],['шир/уз',W2,N5],['уз/шир',N2,W5],['шир/шир',W2,W5],['сдвиг',[109.19,109.21],[109.29,109.31]],['сдвиг+',[108.89,108.91],[109.59,109.61]]]){
      const r=await run({side,e,x});say((side===1?'лонг ':'шорт ')+tag,r);got.push(r);
      const a=log(r.store)[0];A.equal(a.status,'closed');near(a.net,net(side,a.entry,a.exit,7));
      A.equal(log(r.store)[1].status,'skip');A.equal(r.o.entry.state,'observed');A.equal(r.o.exit.state,'observed');
    }
    for(const r of got){A.equal(r.bytes,got[0].bytes);A.equal(r.card,got[0].card)}
    A.ok(byQuotes(got[0].o)>0&&byQuotes(got[3].o)<0);
    const a=log(got[0].store)[0],c=net(side,a.entry,a.exit,5);
    A.ok(byQuotes(got[0].o)<c);A.ok(byQuotes(got[5].o)>c); // moved level can beat the close
  }
});
test('missing quote: +2 leaves no trace, +5 only an anonymous count',async()=>{
  for(const side of [1,-1]){
    const ok=await run({side}),e=await run({side,e:null}),x=await run({side,x:null});
    say('нет котировки +2',e);say('нет котировки +5',x);
    A.equal(e.bytes,ok.bytes);A.notEqual(x.bytes,ok.bytes);
    A.equal(log(ok.store)[1].coverage.quoted,1);A.equal(log(x.store)[1].coverage.quoted,0);
    A.equal(log(x.store)[0].net,log(ok.store)[0].net);A.equal(byQuotes(e.o),null);A.equal(byQuotes(x.o),null);
    const old=await run({side,x:{q:N5,age:5001}});A.equal(old.o.exit.state,'stale_quote');A.equal(old.bytes,x.bytes); // stale looks like absent
  }
  // Two pairs: the count is the same whichever one is absent.
  const base={others:['BUSDT'],more:{BUSDT:[99.99,100.01]}};
  const a=await run({...base,x:null}),b=await run({...base,per:{5:{more:{BUSDT:null}}}});
  A.equal(a.bytes,b.bytes);A.equal(a.o.exit.state,'no_quote');A.equal(b.o.exit.state,'observed');say('нет у A',a);say('нет у B',b);
});
test('quote time, needed close and end of pass are three different times',async()=>{
  const ok=await run(),old=await run({e:{q:N2,age:5001}}),edge=await run({e:{q:N2,age:5000}}),before=await run({e:{q:N2,age:2601}}),at=await run({e:{q:N2,age:2600}});
  A.equal(old.o.entry.state,'stale_quote');A.equal(edge.o.entry.state,'before_close');
  A.equal(before.o.entry.state,'before_close');A.equal(at.o.entry.state,'observed');A.equal(at.o.entry.quoteTime,at.o.entry.needAt);
  for(const r of [old,edge,before,at])A.equal(r.bytes,ok.bytes);
  say('старше 5 с',old);say('до закрытия',before);say('ровно закрытие',at);
  const slow=await run({per:{2:{late:50000}}}),over=await run({per:{2:{late:58000}}});
  A.equal(slow.o.entry.state,'observed');A.equal(over.o.entry.state,'late_pass');say('+52 с',slow);say('+60 с',over);
  A.equal(log(slow.store)[0].entryAudit.first.now-slow.o.entry.needAt,slow.o.entry.passEnd-slow.o.entry.needAt);
  const same=await run({e:W2,per:{2:{late:50000}}});A.equal(same.bytes,slow.bytes);
});
test('late pass takes the old close but its current quote never enters the old slot',async()=>{
  const now=[[111.99,112.01],[105.99,106.01]];
  for(const side of [1,-1]){
    for(const [tag,steps,slot,n] of [['+3 вместо +2',[0,1,3,4,5],'entry',3],['+6 вместо +5',[0,1,2,3,4,6],'exit',6],['только +5',[0,5],'entry',5]]){
      const rs=[];
      for(const q of n===5?[N5,W5]:now){
        const r=await run({side,steps,per:{[n]:{q}}}),a=log(r.store)[0];rs.push(r);
        A.equal(a.status,'closed');A.equal(a.entry,side===1?109:91);A.equal(r.o[slot].state,'missed_pass');
        A.equal('bid' in r.o[slot],false);A.equal(byQuotes(r.o),null);
      }
      say(tag,rs[0]);A.equal(rs[0].bytes,rs[1].bytes);
    }
  }
  // What a wrong substitution of the +3 quote would have reported for the long.
  console.log('WRONG',r3(net(1,112.01,109.49,5)),r3(net(1,106.01,109.49,5)));
});
test('candle and quote fail independently',async()=>{
  const r=await run({per:{2:{noCandle:true}}}),a=log(r.store)[0];
  A.equal(r.o.entry.state,'observed');A.equal(a.entryAudit.first.T,T+3*M);A.equal(a.entry,109);A.ok(byQuotes(r.o)!==null);say('свеча поздно',r);
  // The candle at +5 is late as well: the quote belongs to +5, the settlement to +6.
  const z=await run({steps:[0,1,2,3,4,5,6],per:{5:{noCandle:true}}});
  A.equal(z.o.exit.state,'observed');A.equal(log(z.store)[1].T,T+6*M);say('свеча выхода поздно',z);
});
test('exception at +5: a candidate again keeps its spread, not its sides',async()=>{
  const a=await run({f:BUSY}),w=await run({f:BUSY,x:W5});
  A.equal(log(a.store)[1].status,'planned');A.equal(log(w.store)[1].status,'skip');A.notEqual(a.bytes,w.bytes);
  A.equal(log(w.store)[1].coverage.quoted,1); // quoted, yet nothing says how wide
  const w2=await run({f:BUSY,x:[109,110]});A.equal(w2.bytes,w.bytes);
  say('снова кандидат уз',a);say('снова кандидат шир',w);say('снова кандидат шире',w2);
  // Same spread (exact binary fractions), another level: equal bytes, opposite diagnostic result.
  const lo=await run({f:BUSY,x:[109,109+109/4096]}),hi=await run({f:BUSY,x:[109.5,109.5+109.5/4096]});
  A.equal(lo.bytes,hi.bytes);A.ok(byQuotes(lo.o)*byQuotes(hi.o)<0);say('равный спред ниже',lo);say('равный спред выше',hi);
});
test('exception at +2: a volume burst keeps the spread in the radar history',async()=>{
  const n=await run({burst:2}),w=await run({burst:2,e:W2}),none=await run({burst:2,e:null});
  A.equal(n.store.get(key),w.store.get(key));A.equal(n.store.get(extra),w.store.get(extra));A.notEqual(n.store.get(hist),w.store.get(hist));
  const row=JSON.parse(w.store.get(hist)).rows.find(z=>z.T===T+2*M);A.ok(row.spread>.4);
  A.equal(JSON.parse(none.store.get(hist)).rows.find(z=>z.T===T+2*M).spread,null);
  for(const r of [n,w])A.doesNotMatch(r.store.get(hist),/bid|ask/i);
  say('всплеск уз',n);say('всплеск шир',w);say('всплеск нет',none);
});
test('no store has bid, ask or quote time',async()=>{
  const r=await run({f:BUSY,burst:2});
  for(const [k,v] of r.store)A.doesNotMatch(v,/bid|ask|book|quoteTime/i,k);
  console.log('KEYS',[...r.store.keys()].join(' '));
});
```

</details>
