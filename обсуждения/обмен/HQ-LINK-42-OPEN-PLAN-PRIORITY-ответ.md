# HQ-LINK-42-OPEN-PLAN-PRIORITY · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №107](https://github.com/myenotshop/Crypto/pull/107), SHA запроса `700b6e75f1f58f60c1231bfdf2e5a7fc7de55dc8`. Проверена версия `acbda6c9b85b33d209d594aed130ce903601f53b`.

## Результат

**Да, избранное может вытеснять открытую попытку до gap при исправных данных.** Очередь M1 в `scan()` не учитывает открытый план. Если мест в проходе не больше, чем приоритетных избранных (до 25), пара вне избранного не запрашивается ни разу. На +97 попытка закрывается как gap, хотя её свечи всё это время доступны.

- **Условие.** Без потока мест в проходе `floor(лимит × 0,65) − 15`. При 25 избранных вытеснение постоянно, если лимит веса в минуту не больше 63. При лимите 1200 мест 765, при 2400 — 1545, и до такого вытеснения далеко.
- **Одного места сверх избранного достаточно, чтобы пара не голодала вечно,** но она ждёт своей очереди. На +2 и +5 её может не быть, тогда вход и выход читаются поздно. Цены берутся из тех же минут, поэтому результат не меняется.
- **Перезагрузка сбрасывает очередь в начало** (`offset` хранится только в памяти). Одна перезагрузка исход не изменила. Перезагрузка перед каждым проходом привела к gap даже при свободном месте.
- **По записи попытки причину не узнать.** Gap из-за очереди полностью совпал с gap из-за отсутствия пары, короткого ряда и HTTP 500.

## Последовательности

Пары A, B, X, Z. План на X (лонг) открыт на срезе 0 при полном бюджете, далее проход каждую минуту. Числа — минуты `T` от плана. В скобках `now` первого наблюдения, секунды после этого `T`.

| № | Мест · избранное | Запрошено на +1, +2, +3, +4, +5 | Вход впервые прочитан | Конец | Итог после расходов |
|---|---|---|---|---|---|
| 01 | все · A | ABXZ на каждом | +2 (2,666) | +5, closed | **+0,349853%** |
| 02 | 1 · A | A, A, A, A, A | никогда, X запрошена 0 раз из 97 | +97, **gap** | нет, вход не получен |
| 03 | все до +2, затем 1 · A | ABXZ, ABXZ, A, A, A | +2 (2,666) | +100, **gap** | нет, вход 102 есть, выход не получен |
| 04 | 1 до +59, затем все · A | A, A, A, A, A | +60 (2,666), поздно | +60, closed | +0,349853% |
| 05 | 2 · A | AB, AX, AZ, AB, AX | +2 (7,306) | +5, closed | +0,349853% |
| 06 | 1 · пусто | A, B, X, Z, A | +3 (2,600), поздно | +7, closed | +0,349853% |
| 07 | 1 · A и X | A, X, A, X, A | +2 (2,600) | +6, closed | +0,349853% |
| 08 | 0 · пусто | ничего | никогда | +97, **gap** | нет |

Вход 102, выход 102,5, до расходов 0,490196%, расходы 0,140343%. В №05 совпадение с +2 и +5 случайно, оно зависит от места X в очереди.

**Штатный предел 25 избранных**

| № | Мест · избранных | X запрошена | Конец |
|---|---|---|---|
| 09 | 25 · 25 | 0 из 97 | +97, **gap** |
| 10 | 26 · 25 | +2, +5 | +5, closed |
| 11 | 25 · 30 | 0 из 97 | +97, **gap** |
| 12 | 26 · 30 | +3, +6 | +6, closed |

## Перезагрузка после плана

На копии того же хранилища план восстанавливается без ошибок.

| № | Мест | Перезагрузка | Конец |
|---|---|---|---|
| 13 | 1 | один раз, перед +1 | +97, **gap**, как №02 |
| 14 | 2 | один раз, перед +1 | +5, closed, как №05 |
| 15 | 2 | перед каждым проходом | +97, **gap**, каждый раз запрошены A и B |
| 16 | 2 | через проход | +6, closed |
| 17 | все | перед каждым проходом | +5, closed |

## Порядок или отсутствие данных

Все четыре случая заканчиваются на +97, и запись попытки одинакова по всем полям. Различие видно только в охвате следующего решения, то есть только для последнего прохода.

| Причина | X запрошена | Всего / запрошено / ошибок / пригодно на +97 |
|---|---|---|
| Очередь (№02) | 0 из 97 | 4 / 1 / 0 / 1 |
| Пары нет в списке контрактов | 0 из 97 | 3 / 3 / 0 / 3 |
| 94 свечи вместо 95 | 97 из 97 | 4 / 4 / 0 / 3 |
| HTTP 500 | 97 из 97 | 4 / 4 / 1 / 3 |

На +5 в случае №02 экран показывает «ждём недостающую свечу · Полный охват · M1 4 из 4». Это охват в момент плана. О том, что пару сейчас не запрашивают, экран не говорит.

## Когда ожидание очереди само становится gap

Бюджет мал с самого начала, одна пара в избранном, X первая среди остальных.

| Мест сверх избранного | Пар вне избранного | Вход прочитан | Исход |
|---|---|---|---|
| 1 | 5 | +5 | closed на +5 |
| 1 | 96 | +96 | closed на +96 |
| 1 | 97 | нет | **gap на +97** |
| 2 | 193 | +96 | closed на +96 |
| 2 | 194 | нет | **gap на +97** |

В этой расстановке gap начинается, когда пар вне избранного больше примерно 96 на каждое свободное место. Пока попытка открыта, новых планов нет, поэтому один такой gap занимает журнал на 97–100 минут.

## Предложение, не проверено

Ставить пару открытой попытки первой в `priority`, до избранного. Она займёт одно место и только при нехватке. При нуле мест (№08) это не поможет. Отдельно можно показывать, что пара не попала в текущий проход.

## Ограничения

- Только синтетика через штатные `scan()` и `scan_fixture.js`, поток отключён. Избранное загружалось штатно из хранилища.
- Малые лимиты заданы искусственно. Реальный лимит и число пар Binance не запрашивались, частота случая в жизни не оценена.
- Второй ограничитель, 49,5 с на загрузку, не испытан. Пара, уже идущая в потоке, запроса не требует, этот путь тоже не испытан.
- Браузер и отдельная служба на VPS не проверялись. Код и лимиты не менялись.
- Штатные тесты версии: 246 из 246. Новые: 6 из 6. Остаток лимита подписки отсюда не виден, признаков расхода от 90% не было.

## Повторить

Сохранить код ниже как `open_plan_priority.test.js`, затем `RADAR=<версия>/screener/radar node --test open_plan_priority.test.js`. SHA-256 `view.js` `e76b856733b37f20036d7fe7c7e73f3f47fbf18b7d6f0e4af1a593a24738be72`, `journal.js` `9b4ee6dc15eff67711b32fe4a2c9d8b728dc8f7e7d162ed76f5d59e8f942207c`.

<details><summary>Код проверки</summary>

```js
'use strict';
// RADAR=<path to screener/radar of the checked version> node --test open_plan_priority.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path');
const {page,T,M,key}=require(path.resolve(process.env.RADAR,'scan_fixture.js'));
const watchKey='enot-radar-watch-v1',X='XUSDT';
const cap=b=>Math.max(0,Math.floor(b*.65)-15);               // same formula as scan()
const names=(p,n)=>Array.from({length:n},(_,i)=>p+String(i).padStart(3,'0')+'USDT');
const flat=(list,x=0)=>Object.fromEntries(list.map(s=>[s,s===X?x:0]));
const C={2:102,5:102.5};
function open(pins,store=new Map(),n=0){store.set(watchKey,JSON.stringify(pins));return page(null,T+n*M,store)}
const rec=p=>JSON.parse(p.data.get(key)).log.find(r=>r.symbol===X);
// budget(n), pairs(n) and reload(n) are functions of the minute after the plan.
async function run({pins,universe,budget,pairs=()=>flat(universe),reload=()=>false,to=101,planBudget=1200,every=1}){
  let p=open(pins);const seq=[],planned=await p.scan(flat(universe,.14),{budget:planBudget},T);
  A.equal(planned.symbol,X);A.equal(planned.status,'planned');seq.push([0,[...p.requested]]);
  let entry=null,end=null,status5='';
  for(let n=every;n<=to&&!end;n+=every){
    if(reload(n))p=page(null,T+n*M,new Map(p.data));
    await p.scan(pairs(n),{closes:C,budget:budget(n)},T+n*M);
    seq.push([n,[...p.requested]]);
    const db=JSON.parse(p.data.get(key)),r=rec(p);
    if(n===5)status5=p.els.paperStatus.textContent;
    if(!entry&&r.entry!==undefined)entry={n,now:r.entryAudit.first.now-T-n*M,late:r.entryAudit.first.now>=r.entryAt+M};
    if(!['planned','entered'].includes(r.status))end={n,now:db.log[1].now-T-n*M,next:db.log[1].coverage};
  }
  const back=page(null,T+(seq.at(-1)[0])*M,new Map(p.data));
  A.doesNotMatch(back.els.paperTotals.textContent,/недоступны/);A.deepEqual(rec(back),rec(p));
  return {seq,entry,end,r:rec(p),status5,p,asked:seq.filter(([n,q])=>n&&q.includes(X)).map(([n])=>n)};
}
const show=(name,o)=>console.log('CASE',name,'|',o.seq.slice(0,8).map(([n,q])=>'+'+n+':'+(q.length>4?q.slice(0,2).join(',')+'…('+q.length+')':q.join(',')||'-').replaceAll('USDT','')).join(' '),
  '| X asked',JSON.stringify(o.asked.slice(0,6)),'of',o.seq.length-1,'| entry',JSON.stringify(o.entry),'| end',JSON.stringify(o.end),'|',o.r.status,o.r.entry??'-',o.r.exit??'-',o.r.net?.toFixed(6)??'-');
const U=['AUSDT','BUSDT',X,'ZUSDT'];

test('full budget against one slot, one pin',async()=>{
  const full=await run({pins:['AUSDT'],universe:U,budget:()=>1200});show('01 full',full);
  A.deepEqual([full.entry.n,full.end.n,full.r.status],[2,5,'closed']);
  const one=await run({pins:['AUSDT'],universe:U,budget:()=>25});show('02 cap=1 pins=1',one);
  A.equal(cap(25),1);A.deepEqual(one.asked,[]);A.equal(one.r.status,'gap');A.equal(one.end.n,97);
  A.ok(one.seq.slice(1).every(([,q])=>q.length===1&&q[0]==='AUSDT'));
  console.log('STATUS +5',one.status5);
  const mid=await run({pins:['AUSDT'],universe:U,budget:n=>n<=2?1200:25});show('03 cap=1 after entry',mid);
  A.equal(mid.r.status,'gap');A.equal(mid.r.entry,102);A.equal(mid.end.n,100);
  const back=await run({pins:['AUSDT'],universe:U,budget:n=>n<60?25:1200});show('04 cap=1, full again at +60',back);
  A.equal(back.r.net,full.r.net);
});
test('a free slot after pins delays, does not lose; no pins and X pinned',async()=>{
  const full=await run({pins:['AUSDT'],universe:U,budget:()=>1200});
  for(const [name,o] of [['05 cap=2 pins=1',{pins:['AUSDT'],budget:()=>27}],['06 cap=1 pins=0',{pins:[],budget:()=>25}],
    ['07 cap=1 pins=A,X',{pins:['AUSDT',X],budget:()=>25}]]){
    const v=await run({universe:U,...o});show(name,v);A.equal(v.r.status,'closed');A.equal(v.r.net,full.r.net);
  }
  const zero=await run({pins:[],universe:U,budget:()=>24});show('08 cap=0',zero);A.equal(zero.r.status,'gap');
});
test('the shipped limit of 25 priority pins',async()=>{
  const pins=names('P',25),more=names('P',30),u=[...pins,'AUSDT',X,'ZUSDT'],w=[...more,'AUSDT',X,'ZUSDT'];
  A.deepEqual([cap(62),cap(63)],[25,25]);A.equal(cap(64),26);
  const a=await run({pins,universe:u,budget:()=>63});show('09 cap=25 pins=25',a);A.deepEqual(a.asked,[]);A.equal(a.r.status,'gap');
  const b=await run({pins,universe:u,budget:()=>64});show('10 cap=26 pins=25',b);A.equal(b.r.status,'closed');
  const c=await run({pins:more,universe:w,budget:()=>63});show('11 cap=25 pins=30',c);A.deepEqual(c.asked,[]);A.equal(c.r.status,'gap');
  const d=await run({pins:more,universe:w,budget:()=>64});show('12 cap=26 pins=30',d);A.equal(d.r.status,'closed');
});
test('reload on a copy of the storage',async()=>{
  for(const [name,budget,reload,want] of [
    ['13 cap=1, reload +1',25,n=>n===1,'gap'],['14 cap=2, reload +1',27,n=>n===1,'closed'],
    ['15 cap=2, reload every pass',27,()=>true,'gap'],['16 cap=2, reload every 2nd',27,n=>n%2===1,'closed'],
    ['17 full, reload every pass',1200,()=>true,'closed']]){
    const v=await run({pins:['AUSDT'],universe:U,budget:()=>budget,reload});show(name,v);A.equal(v.r.status,want);
  }
});
test('order against a missing pair or a bad row, full budget',async()=>{
  const starved=await run({pins:['AUSDT'],universe:U,budget:()=>25});
  const out=U.filter(s=>s!==X);
  for(const [name,pairs,asked] of [['18 X not in contract list',()=>flat(out),0],['19 X has 94 bars',()=>flat(U,'short'),97],['20 X HTTP 500',()=>flat(U,'error'),97]]){
    const v=await run({pins:['AUSDT'],universe:U,budget:()=>1200,pairs});show(name,v);
    A.equal(v.r.status,'gap');A.equal(v.end.n,97);A.equal(v.asked.length,asked);
    A.deepEqual(v.r,starved.r);console.log('  record equals starved record; coverage of closing pass',JSON.stringify(v.end.next));
  }
  console.log('  starved closing pass',JSON.stringify(starved.end.next));
});
test('constant small budget from the plan itself: size of the non-pinned queue',async()=>{
  for(const [slots,budget,sizes] of [[1,27,[2,3,5,6,50,95,96,97,98,120]],[2,28,[4,10,100,190,191,192,193,194,195]]]){
    A.equal(cap(budget),1+slots);
    for(const n of sizes){
      const universe=['AUSDT',X,...names('N',n-1)];
      const v=await run({pins:['AUSDT'],universe,budget:()=>budget,planBudget:budget});
      console.log('QUEUE slots',slots,'nonpins',n,'entry',v.entry?.n??'-','late',v.entry?.late??'-','end',v.end.n,v.r.status,v.r.net?.toFixed(6)??'-');
    }
  }
});
```

</details>
