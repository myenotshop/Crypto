# HQ-LINK-36-ALT-PAIR-OUTCOME · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №95](https://github.com/myenotshop/Crypto/pull/95), SHA запроса `86a9aded7b5d9f8c50bfbff2a73d3fabe7ca16e8`. Проверена версия `ca8ac15eef0031bf01f82ae3cdba1e66d23699af`.

## Результат

**Нет, сохранённых данных не хватает.** Кто был вторым и в какую сторону, после перезапуска известно. Чем закончилась его виртуальная попытка, неизвестно: цен второго на T+2 и T+5 нет ни в `enot-paper-v1`, ни в `enot-paper-selection-v1`.

**Контрпример построен.** Второй кандидат заканчивает с +0,794% или с −1,074% после расходов, а всё содержимое localStorage и карточка совпадают побайтно. Вывод «второй лучше первого» при этом меняется на обратный.

Выбор второго честный: `top[1]` записан на T, до исхода, и позже не меняется. Не хватает только наблюдения цен.

## Оба результата

Первая пара AUSDT, лонг, балл 7,5. Вторая BUSDT, балл 6,47, равенства нет. Вход T+2, выход T+5, расходы 0,07% от оборота на каждой стороне. Net второй пары посчитан в тесте отдельной формулой, страница его не считает.

| Случай | Первая: вход → выход, net | Вторая: вход → выход, net | Вторая минус первая, п.п. | Записи |
|---|---|---|---|---|
| Второй лонг, рост | 110,8 → 111,3, +0,311% | 107 → 108, **+0,794%** | **+0,483** | одинаковы |
| Второй лонг, падение | 110,8 → 111,3, +0,311% | 107 → 106, **−1,074%** | **−1,385** | одинаковы |
| Второй шорт, падение | 110,8 → 111,3, +0,311% | 93 → 92, **+0,936%** | **+0,625** | одинаковы |
| Второй шорт, рост | 110,8 → 111,3, +0,311% | 93 → 94, **−1,216%** | **−1,527** | одинаковы |
| Нет свечи T+5 у второй | 110,8 → 111,3, +0,311% | 107 → нет | нет наблюдения | цены нет |
| Нет свечи T+2 у второй | 110,8 → 111,3, +0,311% | нет → нет | нет наблюдения | цены нет |
| Свеча T+5 пришла к срезу T+6 | 110,8 → 111,3, +0,311% | 107 → 108, +0,794% | +0,483, прочитано поздно | как если бы не пришла |

«Одинаковы» относится к двум строкам одной стороны. Последняя строка сравнена с контролем, где свечи T+5 нет и на T+6: содержимое localStorage побайтно то же.

В контролях без свечи была третья допустимая пара CUSDT. Она не заняла место второй, ноль не подставлялся.

## Когда следы всё же остаются

- **Следующий выбор на T+5.** Если вторая пара снова в первой тройке, сохранится её новый балл. В контрпримере он упёрся в потолок 7,5 и совпал. Ниже потолка баллы различались: 5,42 и 4,49.
- **Вторая пара стала лидером на T+5.** Тогда в журнал попадает её ход за 15 минут: 6,67% и 4,69%. Это уже другое решение. Цен T+2 и T+5 там нет.
- **«История радара».** При всплеске оборота у второй пары на T она сохранила пять следующих закрытий, и результат восстановился. Полагаться на это нельзя: запись зависит от всплеска и фильтров экрана, хранится 120 строк. Сравнение только по таким случаям будет смещено.

## Минимальные данные

Для каждого решения с `eligible ≥ 2`, отдельно от рабочего журнала:

| Поле | Зачем |
|---|---|
| `T`, `now`, правило отбора и правило расходов | привязка к решению |
| `symbol`, `side` из `top[1]` | фиксируются на T, больше не меняются |
| `entry`: цена, `T` среза, `now`, источник | закрытие ровно T+2 |
| `exit`: то же | закрытие ровно T+5 |
| Состояние: ждём, наблюдалось, нет данных | пропуск отличим от нуля |

Net и разницу лучше вычислять, не хранить.

- **Срок жизни отдельный от первой пары.** Первая может закрыться на T+5 и открыть новый план, а вторая ещё ждёт свечу. Поэтому нужна очередь ожидающих, а не одно поле.
- **Окно.** Один поздний срез может дать обе цены. Проверено: на T+96 вход ещё виден, на T+97 уже нет.
- **Дыра в ряду.** Одна отсутствующая свеча отбрасывает весь ряд из 95. Поэтому без свечи T+2 на срезе T+5 потерян и выход, хотя сама свеча T+5 есть.
- **Причину пропуска сейчас не узнать.** `coverage` показал «2 из 3», но без тикера.
- **Старые решения.** Объяснений хранится 256. Для более старых второй кандидат неизвестен, восстанавливать его задним числом нельзя.

## Что куда считать

| Ситуация | Куда |
|---|---|
| `skip` или `stale` | пропуск решения, пары для сравнения нет |
| `eligible = 1` | решение есть, альтернативы не было |
| `eligible ≥ 2`, но объяснения нет | второй неизвестен |
| Второй известен, нет T+2 или T+5 | нет наблюдения, не ноль |
| У первой `gap` | нет наблюдения для пары, даже если вторая полна |
| Обе цены у обеих пар | полная пара |

Среднюю разницу считать только по полным парам и всегда рядом показывать, сколько было решений с двумя кандидатами и сколько выпало. Поздние чтения отмечать отдельно. «Не входить» с результатом 0 — это третья альтернатива, она не заменяет отсутствующую цену.

Это предложение, в проект не внедрено.

## Проверка и пределы

- Новый тест: 7 из 7, два запуска с одинаковыми значениями. Штатные тесты радара на этом SHA: 206 из 206. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `3e07c3561ca828b1afcdb7d963390fef8377bea61ef8d256da833c7130a33b4e`.
- Каждый проход — штатный `scan()` на новой странице с тем же хранилищем, то есть с перезапуском. Сеть, часы и DOM подставные. Браузер и поток WebSocket не проверялись.
- Контрпример доказывает, что записи не определяют исход. Как часто записи совпадают на рынке, он не показывает.
- Числа заданы мной. О том, лучше ли второй кандидат первого, вывода нет.
- По сохранённым тикеру, стороне и T цены можно позже запросить у биржи. Это будет чтение задним числом: время первого наблюдения и возможные правки свечей останутся неизвестны. Внешние данные здесь не запрашивались.
- Разница по закрытиям M1 не учитывает реальный спред и глубину на входе и выходе.
- Код проекта, main, сервер и данные владельца не затронуты. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22.24.0. Сохранить как `alt_pair.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test alt_pair.test.js`. SHA-256 файла `d0d71effecad40edbb03e28824082e0ea9170928b1ddedbcf7f750ff27bdd2b1`.

<details><summary>alt_pair.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test alt_pair.test.js. Synthetic exchange and clock, no network.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js'));
const extra='enot-paper-selection-v1',hist='enot-radar-history-1';
// Closes by minute from the decision: flat, 15 rising steps, then the listed minutes 1..5+.
const path15=(step,tail)=>n=>n<=0?100+step*Math.max(0,15+n):tail[Math.min(n,tail.length)-1];
const FIRST=path15(.6,[110.4,110.8,111,111.2,111.3]);
const SECOND={up:path15(.25,[105.5,107,107,107,108]),down:path15(.25,[105.5,107,107,107,106])};
const mirror=f=>n=>200-f(n);
// One ordinary scan() at minute n over the given storage. Always a new page, i.e. a restart.
async function pass(store,n,prices,{drop={},burst}={}){
  const p=page(null,T+n*M,store),plain=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const r=await plain(url),s=new URL(url).searchParams.get('symbol');
    if(!prices[s])return r;
    let rows=await r.json();
    for(const z of rows){const m=(z[6]+1-T)/M;z[4]=prices[s](m).toFixed(4);if(burst===s&&m===0)z[7]='300000'}
    if(drop[s]!==undefined)rows=rows.filter(z=>(z[6]+1-T)/M!==drop[s]);
    return {...r,json:async()=>rows};
  };
  p.configure(Object.fromEntries(Object.keys(prices).map(s=>[s,0])),{},T+n*M);
  await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
  return p;
}
const empty=()=>new Map(),journal=s=>JSON.parse(s.get(key)),picks=s=>JSON.parse(s.get(extra)).records;
const all=s=>JSON.stringify([...s].sort());
// Independent accounting on 100 USDT of entry notional: 7 bp of turnover on each side.
function net(side,entry,exit){const qty=100/entry;return side*(qty*exit-100)-.0007*(100+qty*exit)}
const near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' != '+b);
// Test-only observer. The pair is frozen from the saved selection, prices come only from the scan rows.
const freeze=s=>{const r=picks(s)[0],b=r.top[1];return b?{T:r.T,now:r.now,symbol:b.symbol,side:b.side,entry:null,exit:null}:null};
function observe(alt,p){
  const s=vm.runInContext('snap',p.ctx),a=s.res.find(([x])=>x===alt.symbol)?.[1];
  for(const [k,d] of [['entry',2],['exit',5]]){
    const i=94-(s.T-alt.T-d*M)/M;
    if(alt[k]===null&&a&&i>=0&&i<=94)alt[k]={price:a.c[i],T:s.T,now:s.now,source:s.streamSymbols.has(alt.symbol)?'stream':'rest'};
  }
  return JSON.parse(JSON.stringify(alt)); // survives a restart as plain JSON
}
const altNet=a=>a.entry&&a.exit?net(a.side,a.entry.price,a.exit.price):null;
async function run(prices,steps=[0,1,2,3,4,5],opt=()=>({})){
  const store=empty();let alt;const passes={};
  for(const n of steps){const p=passes[n]=await pass(store,n,prices,opt(n));if(n===0)alt=freeze(store);if(alt)alt=observe(alt,p)}
  return {store,alt,passes};
}
const f=x=>x===null?null:+x.toFixed(4);
const say=(name,r)=>{const x=journal(r.store).log[0],b=altNet(r.alt);console.log('ROW',JSON.stringify({name,first:[x.symbol,x.side,x.entry,x.exit,f(x.net)],
  second:[r.alt.symbol,r.alt.side,r.alt.entry?.price??null,r.alt.exit?.price??null,f(b)],diff:b===null?null:f(b-x.net)}))};

test('opposite outcomes of the second candidate leave every saved byte equal',async()=>{
  for(const short of [false,true]){
    const got=[];
    for(const way of ['up','down']){
      const g=SECOND[way],r=await run({AUSDT:FIRST,BUSDT:short?mirror(g):g}),x=journal(r.store).log[0],c=picks(r.store)[0];
      A.deepEqual([x.symbol,x.status,x.eligible,x.entry,x.exit],['AUSDT','closed',2,110.8,111.3]);near(x.net,net(1,110.8,111.3));
      A.equal(journal(r.store).log[1].symbol,'AUSDT');
      A.deepEqual(c.top.map(z=>[z.symbol,z.side]),[['AUSDT',1],['BUSDT',short?-1:1]]);
      A.equal(c.ties,1);A.ok(c.top[1].score<c.top[0].score); // strictly second, no tie
      const q=page(null,T+5*M,new Map(r.store));
      A.equal(q.els.paperOriginal.hidden,true);A.equal(q.els.selectionWarning.textContent,'');
      got.push({r,bytes:all(r.store),card:q.els.paperRows.innerHTML+q.els.paperTotals.textContent});
      say((short?'второй шорт ':'второй лонг ')+way,r);
      if(way==='up'&&!short)console.log('SAVED',[...r.store.keys()].join(' '),r.store.get(extra),JSON.stringify(journal(r.store).log[1]),r.store.get(hist));
    }
    A.equal(got[0].bytes,got[1].bytes);A.equal(got[0].card,got[1].card);
    const [a,b]=got.map(z=>altNet(z.r.alt));A.ok(a*b<0);
    const main=journal(got[0].r.store).log[0].net;A.ok((a-main)*(b-main)<0); // the paired verdict flips too
  }
});
test('below the score ceiling the next selection may differ, but holds no price',async()=>{
  const mk=e=>path15(.25,[103.8,103.9,103.9,103.9,e]),got=[];
  for(const e of [104.6,103.3]){
    const r=await run({AUSDT:FIRST,BUSDT:mk(e)});say('ниже потолка '+e,r);
    got.push(r);console.log('NEXT',JSON.stringify(picks(r.store)[1]));
  }
  A.equal(got[0].store.get(key),got[1].store.get(key));A.notEqual(got[0].store.get(extra),got[1].store.get(extra));
  for(const r of got)A.doesNotMatch(r.store.get(extra),/price|close|entry|exit/);
});
test('if the second pair leads the next pass, its new drift differs, still no price',async()=>{
  const weak=path15(.6,[109.5,110,110.2,110.3,110.5]),got=[];
  for(const way of ['up','down']){
    const r=await run({AUSDT:weak,BUSDT:SECOND[way]}),n=journal(r.store).log[1];
    A.equal(n.symbol,'BUSDT');A.equal('entry' in n,false);got.push(n.drift);say('второй стал лидером '+way,r);
  }
  A.notEqual(got[0],got[1]);console.log('DRIFT',got.map(f).join(' '));
});
test('missing candle stays missing, the third pair never replaces the second',async()=>{
  const third=path15(.2,[103.5,104,104,104,106]),prices={AUSDT:FIRST,BUSDT:SECOND.up,CUSDT:third};
  // Candle +5 of B never arrives.
  const lost=await run(prices,[0,1,2,3,4,5,6,7],n=>n>=5?{drop:{BUSDT:5}}:{});
  A.equal(picks(lost.store)[0].top[2].symbol,'CUSDT');
  A.equal(lost.alt.symbol,'BUSDT');A.equal(lost.alt.entry.price,107);A.equal(lost.alt.exit,null);A.equal(altNet(lost.alt),null);
  say('нет свечи +5',lost);console.log('COVER',JSON.stringify(journal(lost.store).log[1].coverage));
  // Candle +2 of B never arrives: one hole rejects the complete 95-row series on later passes.
  const hole=await run(prices,[0,1,2,3,4,5],n=>n>=2?{drop:{BUSDT:2}}:{});
  A.deepEqual([hole.alt.entry,hole.alt.exit],[null,null]);A.equal(altNet(hole.alt),null);say('нет свечи +2',hole);
  // It arrives a minute later: observed, late, while the next plan is already open.
  const late=await run(prices,[0,1,2,3,4,5,6],n=>n===5?{drop:{BUSDT:5}}:{});
  A.equal(late.alt.exit.T,T+6*M);A.equal(journal(late.store).log.length,2);A.equal(journal(late.store).log[1].T,T+5*M);
  A.equal(journal(late.store).log[1].status,'planned');say('свеча +5 на срезе +6',late);
  // The main ledger is the same in "never arrived" and "arrived late".
  const six=await run(prices,[0,1,2,3,4,5,6],n=>n>=5?{drop:{BUSDT:5}}:{});A.equal(all(six.store),all(late.store));
});
test('window: one late pass can hold both closes, until +96 for the entry',async()=>{
  for(const n of [5,96,97]){
    const r=await run({AUSDT:FIRST,BUSDT:SECOND.up},[0,n]),x=journal(r.store).log[0];
    A.equal(altNet(r.alt)===null,n===97);A.equal(r.alt.exit.price,108);
    console.log('WINDOW',n,x.status,JSON.stringify([r.alt.entry?.price??null,r.alt.exit.price]));
  }
});
test('no second candidate, no alternative',async()=>{
  const r=await run({AUSDT:FIRST,BUSDT:()=>100});A.equal(r.alt,null);
  A.equal(journal(r.store).log[0].eligible,1);A.equal(journal(r.store).log[0].status,'closed');
});
test('exception: a volume burst makes the radar history keep closes of the second pair',async()=>{
  const bytes=[];
  for(const way of ['up','down']){
    const r=await run({AUSDT:FIRST,BUSDT:SECOND[way]},undefined,()=>({burst:'BUSDT'}));
    const h=JSON.parse(r.store.get(hist)).rows.find(z=>z.symbol==='BUSDT'&&z.T===T);
    A.equal(h.after.length,5);near(net(1,h.after[1].close,h.after[4].close),altNet(r.alt));
    console.log('HISTORY',way,h.issue||'ok',h.after.map(z=>z.close).join(' '));bytes.push(r.store.get(key)+r.store.get(extra));
  }
  A.equal(bytes[0],bytes[1]);
});
```

</details>
