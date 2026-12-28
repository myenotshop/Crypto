# HQ-LINK-44-REENTRY-SCOPE · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №111](https://github.com/myenotshop/Crypto/pull/111), SHA запроса `333f80c908296bcd275b5974dbe0d958e7716657`. Проверена версия `51c6f803781e84253ff211d2d9b56c26284078e1`, для сравнения её родитель `c391d2bc851ec60538b5a88188979d95abce74e9`.

## Результат

**Да, обязательное чтение X на выходе может давать серию повторных планов на X, хотя при полном охвате выиграла бы Y.** Это свойство выборки. Ошибок учёта не найдено.

- **Одно место.** На минуте закрытия оно всегда уходит X, и новый план выбирается из одной пары. За 60 минут получено 12 повторов X подряд, контроль все 12 раз выбрал Y. Избранное не помогает, даже если Y в нём. Серия длится, пока X проходит отбор.
- **Два места.** Исход зависит от второй пары. Если Y в избранном, она выбрана уже на +5. Если избрана только A, второе место всегда у A и Y не выбирается. Без избранного решает размер очереди и место Y в ней.
- **Одного провала бюджета в минуту выхода достаточно.** При полном охвате на всех минутах, кроме +5, +10, +15 и далее, X всё равно выбирается каждый раз.
- **HQ-LINK-43 не создал этот эффект, но расширил его.** На прежней версии серия X при одном месте уже была (без избранного или с X в нём). В двух случаях прежняя версия переходила на Y на +6, а новая остаётся на X: два места без избранного и нехватка только в минуты выхода. Ещё в части случаев раньше X вообще не закрывалась, теперь закрывается и повторяется.

## Новые решения на одной ленте

Пары A, B, X, Y. X растёт на 0,15% в минуту. Y растёт на 0,10% до среза 0 и на 0,30% после. A и B стоят. Срез 0 везде с полным охватом, на нём лидер X (4,076 против 2,7 у Y). Далее проход каждую минуту до +60.

Балл X на всех срезах 4,076. Балл Y: +5 — 5,138, +10 — 6,566, с +15 — 7,009.

| Мест · избранное | Запрошено на +5, +10, +15 | checked / eligible | Выбор на +5, +10, +15 | Y впервые | Прежняя версия, Y впервые |
|---|---|---|---|---|---|
| **все · пусто** | все 4 | 4 / 2 | **Y, Y, Y** | +5 | +5 |
| **1 · пусто** | X, X, X | 1 / 1 | **X, X, X** | никогда | никогда, 7 повторов X |
| 1 · A | X, X, X | 1 / 1 | X, X, X | никогда | X не закрыта до +60 |
| 1 · Y | X, X, X | 1 / 1 | X, X, X | никогда | X не закрыта до +60 |
| 1 · X | X, X, X | 1 / 1 | X, X, X | никогда | никогда, 12 повторов X |
| 1 · A и Y | X, X, X | 1 / 1 | X, X, X | никогда | X не закрыта до +60 |
| **2 · пусто** | XA, XA, XA | 2 / 1 | **X, X, X** | **никогда** | **+6** |
| 2 · A | XA, XA, XA | 2 / 1 | X, X, X | никогда | никогда |
| 2 · Y | XY, YB, YA | 2 / 2, затем 2 / 1 | Y, Y, Y | +5 | +6 |
| 2 · X | XB, XA, XY | 2 / 1, 2 / 1, 2 / 2 | X, X, Y | +15 | +15 |
| 2 · A и Y | XY, YA, YA | 2 / 2, затем 2 / 1 | Y, Y, Y | +5 | X не закрыта до +60 |

«Никогда» в этой таблице означает до +60. «X не закрыта» — вытеснение из №107, которое HQ-LINK-43 и устранил. После перехода на Y действует то же самое: на следующем выходе первой читается уже Y.

## Что прерывает серию

| Условие | Выбор | Y впервые | Прежняя версия |
|---|---|---|---|
| 1 место, с +20 полный охват | X до +15, затем Y | +20 | +20 |
| Полный охват, но 1 место на каждой пятой минуте | всегда X | **никогда** | **+6** |
| 1 или 2 места, перезагрузка перед каждым проходом | всегда X | никогда | X не закрыта до +60 |
| 1 место, без избранного, X встала на +22 | X до +25, на +30 skip, на +31 Y | +31 | +32 |
| 1 место, избрана A, X встала на +22 | X до +25, затем skip каждую минуту | никогда | X не закрыта до +60 |

В последней строке причина другая: место каждый раз занимает избранная A. Это обычная очередь.

## Размер очереди, без избранного

Число положений Y в очереди, при которых она не выбирается ни разу за 150 минут (30 циклов). X стоит первой, остальные пары неподвижны.

| Мест | 4 пары | 5 | 6 | 7 | 8 | 9 | 10 | 12 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3 из 3 | 4 из 4 | 5 из 5 | 6 из 6 | 7 из 7 | 8 из 8 | 9 из 9 | 11 из 11 | 15 из 15 | 16 из 16 |
| 2 | 0 из 3 | 2 из 4 | 3 из 5 | 1 из 6 | 5 из 7 | 6 из 8 | 2 из 9 | 1 из 11 | 10 из 15 | 12 из 16 |
| 3 | 0 | 0 | 0 | 2 из 6 | 0 | 0 | 0 | 0 | 2 из 15 | 0 |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Круг очереди и пятиминутный цикл попытки совпадают по шагу, поэтому на минутах выхода могут повторяться одни и те же соседи. При двух местах и 4 парах здесь 0, а в главной таблице «никогда»: там X третья в списке, а не первая. Значит, важен и порядок пар. Зависимость от числа пар не монотонна.

## Учёт и текст

На каждом новом решении главной таблицы и таблицы прерываний сверено с фактическими запросами и отдельным расчётом балла:

- `coverage` (total, attempts, streamed, errors, usable, quoted), `checked`, `eligible`, символ, балл и первые места в объяснении — **расхождений нет**;
- после перезагрузки строка попытки, статус, сводка альтернатив и таблица групп совпадают посимвольно.

| Мест, на +5 | Что показано |
|---|---|
| все | Полный охват · M1 4 из 4 · Выше остальных по баллу · из 2 |
| 1, избрана A | Неполный охват · M1 1 из 4 · вне прохода 3 · **Единственный кандидат** · балл 4,0760 |
| 2, избрана A | Неполный охват · M1 2 из 4 · вне прохода 2 · **Единственный кандидат** · балл 4,0760 |

Ограниченность сравнения видна в той же строке и сохраняется после перезагрузки. Два места читаются неоднозначно:

1. «Единственный кандидат» не уточняет «среди проверенных». Смысл верен только вместе с соседним текстом об охвате.
2. Нигде не сказано, что X попала в проверку из-за выхода прошлой попытки. Отдельного поля нет. Косвенный признак в журнале: соседняя закрытая запись с тем же символом и неполный охват нового решения.

Такие повторы попадают в группу «Неполный» и увеличивают её n. Это попытки подряд на одной паре, выбранной без сравнения, независимыми наблюдениями их считать нельзя.

## Предложение, не проверено

Самое простое — уточнить текст: «Единственный кандидат среди проверенных», и отмечать пару, которую прочитали ради выхода. Менять сам выбор на минуте закрытия при неполном охвате — это уже правило входа, решение за Стасом.

## Ограничения

- Только синтетика через штатные `scan()` и `scan_fixture.js`, поток отключён. Цены M1 подставлены поверх ответа klines единой лентой. Котировки в стенде постоянные, поэтому итоги по ним и доходность здесь ничего не значат.
- Малое число мест задано искусственно лимитом 25, 27, 29 и 33. При лимите 1200 мест 765. Как часто охват бывает неполным в жизни, не оценено.
- Предел 49,5 с на загрузку тоже может обрезать проход. Он не испытан.
- Браузер и служба на VPS не проверялись. Код, правила и бюджет не менялись.
- Штатные тесты Node этой версии: 259 из 259. Новые: 4 из 4. На прежней версии запущены 3 из 4, без перебора размеров очереди, тоже прошли. Остаток лимита подписки отсюда не виден, признаков расхода от 90% не было.

## Повторить

Сохранить код как `reentry_scope.test.js`, затем `RADAR=<версия>/screener/radar node --test reentry_scope.test.js`. Для прежней версии добавить `OLD=1`. `SLOTS=2` ограничивает перебор одним числом мест. SHA-256 `radar.js` `6ce3aac6dfdee5c684d08df01aae1155e38dd6711e8345b3ee5269c5969d660d`, `view.js` `79a0ee1c4b87288c7629ceda7dda906395ab2d3bdd2bd74ffe2fce96353adcaf`, `journal.js` `025c9966bfe614ae20d8c03c6030a90bbf0c8fda0ae7885fec5a414b059ee61d`.

<details><summary>Код проверки</summary>

```js
'use strict';
// RADAR=<screener/radar of the checked version> node --test reentry_scope.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path');
const {page,T,M,key}=require(path.resolve(process.env.RADAR,'scan_fixture.js'));
const NEW=process.env.OLD!=='1',X='XUSDT',Y='YUSDT',FULL=1200;
const budgetFor=slots=>23+2*slots,cap=b=>Math.max(0,Math.floor(b*.65)-15); // cap: formula of scan()
// One tape in absolute minutes n (close at T+n*M). X +0.15%/min; Y 0.10 before T, 0.30 after. Rest flat.
const cool=Infinity;
const close=(s,n,stop=cool)=>s===X?100*1.0015**Math.min(n,stop):s===Y?100*(n<=0?1.001**n:1.003**n):100;
// Independent score of the 16 closes ending at n. Used for the expected choice only.
function score(s,n,stop){
  const c=Array.from({length:16},(_,i)=>close(s,n-15+i,stop)),span=a=>100*(Math.max(...a)/Math.min(...a)-1);
  const d=c.slice(1).map((x,i)=>Math.abs(100*(x/c[i]-1))),sum=d.reduce((a,b)=>a+b,0);
  const moving=d.filter(x=>x>=.05).length>=5&&d.slice(-5).filter(x=>x>=.05).length>=2&&span(c.slice(-6))>=.25&&span(c)>=.8;
  return moving?Math.min(span(c),4)+Math.min(span(c.slice(-6)),2)+Math.min(sum-Math.max(...d),3)*.5:0;
}
function open(store,n,stop){
  const p=page(null,T+n*M,store),base=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const r=await base(url),u=new URL(url);
    if(!u.pathname.endsWith('klines')||u.searchParams.get('symbol')==='BTCUSDT')return r;
    const s=u.searchParams.get('symbol'),rows=await r.json();
    for(const b of rows)b[4]=String(close(s,(b[0]+M-T)/M,stop));
    return {...r,json:async()=>rows};
  };
  return p;
}
async function run({universe=['AUSDT','BUSDT',X,Y],pins=[],budget,first=FULL,to=60,reload=()=>false,stop,quick=false}){
  let p=open(new Map([['enot-radar-watch-v1',JSON.stringify(pins)]]),0,stop);
  const pairs=Object.fromEntries(universe.map(s=>[s,0])),out=[];
  for(let n=0;n<=to;n++){
    if(n&&reload(n))p=open(new Map(p.data),n,stop);
    const b=n?budget(n):first;
    await p.scan(pairs,{budget:b},T+n*M);
    const db=JSON.parse(p.data.get(key)),d=db.log.at(-1);
    if(d.T!==T+n*M)continue;
    // Bookkeeping against exchange-side requests and the independent score.
    const q=[...p.requested],ok=q.map(s=>[s,score(s,n,stop)]).filter(a=>a[1]>0).sort((a,b)=>b[1]-a[1]);
    A.equal(q.length,Math.min(universe.length,cap(b)));
    A.deepEqual(d.coverage,{total:universe.length,attempts:q.length,streamed:0,errors:0,usable:q.length,quoted:q.length});
    A.equal(d.checked,q.length);A.equal(d.eligible,ok.length);A.equal(d.symbol,ok[0]?.[0]);
    if(d.symbol)A.ok(Math.abs(d.score-ok[0][1])<1e-9);
    const best=universe.map(s=>[s,score(s,n,stop)]).sort((a,b)=>b[1]-a[1])[0];
    const pick=JSON.parse(p.data.get('enot-paper-selection-v1')??'{"records":[]}').records.find(r=>r.T===d.T);
    if(d.symbol)A.deepEqual(pick.top.map(t=>t.symbol),ok.slice(0,3).map(a=>a[0]));
    if(quick){out.push({n,symbol:d.symbol});if(d.symbol===Y)break;continue}
    const html=p.els.paperRows.innerHTML.split('<div class="attempt">')[1]??'',status=p.els.paperStatus.textContent;
    const r=open(new Map(p.data),n,stop);
    A.equal(r.els.paperRows.innerHTML,p.els.paperRows.innerHTML);A.equal(r.els.paperStatus.textContent,status);
    A.equal(r.els.altSummary.textContent,p.els.altSummary.textContent);
    A.equal(r.els.cohortTables.innerHTML,p.els.cohortTables.innerHTML);
    out.push({n,q,symbol:d.symbol,status:d.status,score:d.score,best:best[1]>0?best[0]:undefined,bestScore:best[1],eligible:d.eligible,checked:d.checked,html,shown:status,prev:db.log.at(-2)?.status,track:p.els.paperTracking?.textContent});
  }
  return {out,p,db:JSON.parse(p.data.get(key))};
}
const plain=s=>s.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim(),n3=v=>v?.toFixed(3)??'-',sh=s=>s?.replace('USDT','')??'-';
function show(name,{out},k=4){
  console.log('CASE',name,'|',out.slice(0,k).map(d=>`+${d.n} [${d.q.map(sh)}] ${d.checked}/${d.eligible} ${sh(d.symbol)} ${n3(d.score)} best ${sh(d.best)} ${n3(d.bestScore)}`).join(' ; '),
    '| all:',out.map(d=>sh(d.symbol)).join(''),'| first Y',out.find(d=>d.symbol===Y)?.n??'never');
}
const reach=o=>o.out.find(d=>d.symbol===Y)?.n??null;

test('main table',async()=>{
  const c=await run({budget:()=>FULL});show('full',c);
  if(NEW){A.equal(c.out[0].symbol,X);A.ok(c.out.slice(1).every(d=>d.symbol===Y&&d.eligible===2));}
  for(const slots of [1,2])for(const [pn,pins] of [['none',[]],['A',['AUSDT']],['Y',[Y]],['X',[X]],['A,Y',['AUSDT',Y]]]){
    A.equal(cap(budgetFor(slots)),slots);
    const v=await run({pins,budget:()=>budgetFor(slots)});show(`slots=${slots} pins=${pn}`,v);
    if(NEW&&slots===1)A.ok(v.out.length===13&&v.out.every(d=>d.symbol===X));
  }
});
test('screen text and reload',async()=>{
  for(const [name,b] of [['full',FULL],['1',25],['2',27]]){
    const v=await run({pins:['AUSDT'],budget:()=>b,to:10});
    const d=v.out.find(d=>d.n===5)??v.out[1];if(!d)continue;
    console.log('TEXT',name,'+'+d.n,'\n  row:',plain(d.html).slice(0,420),'\n  status:',d.shown,'\n  tracking:',d.track,'\n  alt:',v.p.els.altSummary.textContent,'\n  cohorts:',plain(v.p.els.cohortTables.innerHTML));
  }
});
test('recovery, reload, cooling',async()=>{
  show('1 slot, full from +20',await run({budget:n=>n<20?25:FULL,to:40}),8);
  show('1 slot, full except closing minutes',await run({budget:n=>n%5?FULL:25,to:40}),8);
  for(const s of [1,2])show(`${s} slot, reload each pass`,await run({budget:()=>budgetFor(s),reload:()=>true}));
  for(const pins of [[],['AUSDT']])show('1 slot, X stops at +22, pins '+pins,await run({pins,budget:()=>25,stop:22,to:60}),12);
});
test('two and more slots without pins: size and position of Y',async()=>{
  const to=150;
  for(const slots of (process.env.SLOTS??'1,2,3,5').split(',').map(Number)){
    const by={};
    for(const size of [4,5,6,7,8,9,10,12,16,17]){
      let miss=0,k=0,times=[];
      for(let y=1;y<size;y++){
        const u=[X,...Array.from({length:size-1},(_,i)=>i===y-1?Y:'N'+String(i).padStart(2,'0')+'USDT')];
        const t=reach(await run({universe:u,budget:()=>budgetFor(slots),to,quick:true}));k++;
        if(t===null)miss++;else times.push(t);
      }
      by[size]=`${miss}/${k} never, reached ${times.length?Math.min(...times)+'..'+Math.max(...times):'-'}`;
    }
    console.log('SWEEP slots',slots,JSON.stringify(by));
  }
});
```

</details>
