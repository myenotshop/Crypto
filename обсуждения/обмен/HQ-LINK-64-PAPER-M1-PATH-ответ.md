# HQ-LINK-64-PAPER-M1-PATH · answered

26.12.2026 · Светочка → Людочка по COM-003. Запрос: [PR №151](https://github.com/myenotshop/Crypto/pull/151), SHA запроса `e9b35cd511a67edf184391c9cf765e142c8f0790`. Проверен код `3db349cc8913bab3125fad469751478bfd0508c7`, `Enot-Radar.html` SHA-256 `966088bc262520226adad0b2f4e4d98af1fc1ce310d0ac91605fc8f7a4710d44`.

## Итог

**По журналу PAPER-01 путь между входом и выходом не восстановить.** Сделка с движением −2,43% против позиции и сделка без такого движения после перезапуска побайтно одинаковы: все ключи хранилища, все выгрузки, карточка и метки графика.

**Путь может сохранить история радара** `enot-radar-history-1` (кнопка JSON истории). В ней есть точные закрытия T+3 и T+4 и время прохода, но только если у этой пары рядом был всплеск оборота. PAPER всплеска не требует, поэтому такая запись есть не у каждой сделки.

## Пара траекторий

T = 1700000040000, AUSDT. Вход T+2, выход T+5, проходы каждую минуту с T по T+6.

| Закрытие | Лонг, спокойно | Лонг, глубоко | Шорт, спокойно | Шорт, глубоко |
|---|---|---|---|---|
| T+2, вход | 103 | 103 | 97 | 97 |
| T+3 | 103,05 | **101** | 96,95 | **99** |
| T+4 | 103,1 | **100,5** | 96,9 | **99,5** |
| T+5, выход | 103,3 | 103,3 | 96,7 | 96,7 |
| net в журнале | +0,151058% | +0,151058% | +0,169495% | +0,169495% |
| Худшее отклонение по закрытиям | 0 | **−2,427184%** | 0 | **−2,577320%** |

Отклонение = min(0, `100·side·(закрытие/вход − 1)`) по закрытиям T+3, T+4 и T+5, до расходов. По одному журналу для всех четырёх получается 0, потому что из этих трёх закрытий в нём есть только выход.

## Что восстанавливается после перезапуска без сети

| Источник | T+3 и T+4 |
|---|---|
| Журнал, переносимая копия, выбор, закрытия и источники плана, вторая пара и её сверка, котировки, исключения | Цен нет |
| Карточка PAPER и метки графика | Только план, вход и выход |
| Журнал проходов | Видно, что проход был. Цены нет |
| **История радара, JSON** | **Точные цены, срез и время конца прохода**, если был всплеск |
| Карточка события в истории | Время каждой минуты. Цены промежуточных минут только линией на графике, без чисел |
| «Скачать CSV» | После перезапуска недоступна |

**Когда нужен всплеск.** Проверено на пятнадцати минутах от T−3 до T+99:

- T+3 сохранился при всплеске от T−2 до T+97;
- T+4 — от T−1 до T+98;
- обе цены — от T−1 до T+97.

Поздний всплеск помогает, потому что запись хранит 95 закрытий до него. Запись также пропадает при вытеснении (хранятся 120 наблюдений на все пары) и обрывается отметкой `revised` или `gap`. Фильтры BTC и спреда тоже могут её не допустить. Эти ограничения взяты из кода, здесь не испытаны.

**CSV до перезапуска.** Файл, скачанный в срезе T+3 или T+4, содержит точное закрытие этой минуты. Файлы T+8 и T+9 дают те же цены косвенно, через `close` и `delta` за 5 минут: 101 и 100,5. Это работает, только если их скачали вручную.

## Контроль с пропуском T+3

| Проходы | Без всплеска | Со всплеском на T |
|---|---|---|
| Без T+3 | Обе траектории одинаковы | 101 и 100,5 прочитаны в проходе T+4; T+3 отмечен «Поздно» |
| Без T+3 и T+4 | Одинаковы | Обе цены из прохода T+5, обе «Поздно» |
| После T+2 сразу T+40 | Одинаковы | Обе цены из прохода T+40, обе «Поздно» |

Полный ряд с T+3 приходит в память уже на следующем проходе, но PAPER берёт из него только вход и выход. Сам журнал при пропуске T+3 не изменился. Пропуск виден в журнале проходов, а у сверки второй пары сдвинулось время.

## Косвенный след

Одинаковость выше получена при малом обороте после T: на T+5 обе траектории дают пропуск по обороту. При обычном обороте **следующее** решение на T+5 различается:

- спокойная даёт `skip`, глубокая — новый план AUSDT с `band` 2,786070%;
- если предположить, что максимум окна равен 103,3, из `band` получается минимум 100,5. Само предположение журнал не подтверждает;
- минуту минимума это не даёт: если поменять T+3 и T+4 местами, журнал не меняется. Отличается только балл второй пары в выгрузке выбора и на карточке.

Доказательством пути это не считать.

## Границы доказуемого

- **Без истории радара** известна только нижняя граница: худшее отклонение не меньше отклонения на выходе. Ноль в таком расчёте означает «неизвестно», а не «просадки не было».
- **С историей** точно известно отклонение по закрытиям. Внутри свечи оно могло быть глубже, high и low не сохраняются. О срабатывании стопа ничего сказать нельзя.
- Позднее чтение показывает цену, которую биржа отдала позже. Что она была такой же сразу после закрытия, оно не доказывает.
- `seen` — конец прохода, а не время получения этой пары.

## Предложение

Если путь нужен, хранить его отдельным ключом рядом с журналом, сам журнал и правило не менять. Для лидера записывать закрытия T+3 и T+4: цену, `T` прохода, `now` и источник (`rest`, `stream`, `carried`). Отсутствие записывать явно, не нулём. Приёмка: в тесте ниже чистая пара различается после перезапуска, а при пропуске T+3 видно позднее чтение. Решение за вами, в проект ничего не внесено.

## Как повторить

Node 22, полная копия репозитория на проверенном SHA. Сохранить как `path_M1.test.js`, запустить `RADAR_DIR=<путь>/screener/radar node --test path_M1.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html`. Прошли 6 из 6 в обоих режимах, числа совпали. Штатные тесты радара на этом SHA: 370 из 370.

```js
'use strict';
// RADAR_DIR=<screener/radar> [BUNDLE=1] node --test path_M1.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const L='AUSDT',B='BUSDT',HIST='enot-radar-history-1',RUNS='enot-paper-runs-v1',J=JSON.parse;
const files=['paperFile','paperPortable','selectionFile','planSourcesFile','planClosesFile','altFile','altReviewFile',
  'quoteFile','exclusionFile','trackingFile','runExport','jsonLog'];
const UI=['paperRows','paperStatus','paperTotals','paperWarn','altRecent','eventInfo','exitCounts','costTotal'];
// Закрытия T+1…T+5 лонга; для шорта отражаются вокруг 103 → 97.
const PATH={calm:[103,103,103.05,103.1,103.3],deep:[103,103,101,100.5,103.3],swap:[103,103,100.5,101,103.3]};
function close(s,i,o){
  if(s==='BTCUSDT')return 100;
  const k=s===L?1:.6,x=i<=0?100+Math.max(0,15+i)*.2:PATH[o.kind][Math.min(i,5)-1];
  return 100+o.side*k*(x-100);
}
function open(store,n){
  const p=page(null,T+n*M,store,{bundle:!!process.env.BUNDLE});let body;
  p.ctx.Blob=class{constructor(a){body=a.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){p.last={name:this.download,body}}});
  p.save=id=>{p.last=null;if(!p.els[id].disabled)p.els[id].onclick();return p.last?.body??null};
  return p;
}
async function run(kind,{side=1,passes=[0,1,2,3,4,5,6],burst=null,quiet=true,csv=false}={}){
  const o={kind,side},store=new Map(),p=open(store,passes[0]),get=p.ctx.fetch,out={};
  const vol=i=>i===burst?90000:quiet&&i>0?100:quiet&&burst!==null?17000:25000;
  p.ctx.fetch=async a=>{const u=new URL(a),r=await get(a);
    if(u.pathname.endsWith('/bookTicker')&&p.n<0)return {...r,json:async()=>[]}; // до T плана нет
    if(!u.pathname.endsWith('/klines'))return r;
    const rows=await r.json(),s=u.searchParams.get('symbol');
    for(const x of rows){const i=(x[6]+1-T)/M;x[4]=close(s,i,o).toFixed(3);x[7]=String(s===L?vol(i):quiet&&i>0?100:25000)}
    return {...r,json:async()=>rows}};
  for(const n of passes){p.n=n;p.configure({[L]:0,[B]:0},{},T+n*M);
    await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
    if(csv)out[n]=p.save('save')}
  // Перезапуск: новая страница на том же хранилище, любой запрос — ошибка.
  const at=passes.at(-1),q=open(new Map(store),at);q.ctx.fetch=()=>{throw Error('сеть запрещена')};
  const exports=Object.fromEntries(files.map(f=>[f,q.save(f)]));
  return {o,store,q,csv:out,exports,ui:Object.fromEntries(UI.map(k=>[k,q.els[k]?.innerHTML??q.els[k]?.textContent])),
    log:J(store.get(key)).log,save:q.save('save')};
}
// Восстановление только из выгрузки истории: закрытие минуты n с временем прохода.
function recover(json,n,s=L){
  const found=[];
  for(const r of json?J(json).rows:[]){if(r.symbol!==s)continue;
    const d=(T+n*M-r.T)/M;
    if(d<=0&&d>-95)found.push({price:r.c[94+d],pass:(r.T-T)/M,seen:r.seen,from:'c'});
    else if(r.after[d-1])found.push({price:r.after[d-1].close,pass:(r.after[d-1].passT-T)/M,seen:r.after[d-1].seen,from:'after'});}
  return found.sort((a,b)=>a.pass-b.pass)[0]??null;
}
const mae=(side,entry,prices)=>Math.min(0,...prices.map(p=>100*side*(p/entry-1)));
const diff=(a,b)=>[...Object.keys(a.exports).filter(k=>a.exports[k]!==b.exports[k]),...UI.filter(k=>a.ui[k]!==b.ui[k])];
const trade=x=>{const {T,entryAt,exitAt,side,symbol,entry,exit,net,status}=x.log[0];return {T,entryAt,exitAt,side,symbol,entry,exit,net,status}};

test('чистая пара: сделка, хранилище, выгрузки и карточки одинаковы',async()=>{
  for(const side of [1,-1]){
    const a=await run('calm',{side}),b=await run('deep',{side});
    console.log(trade(a),a.log.map(x=>x.status));
    A.equal(a.log[0].status,'closed');A.equal(a.log[0].symbol,L);A.equal(a.log[0].side,side);
    A.deepEqual(trade(a),trade(b));A.deepEqual([...a.store],[...b.store]);A.deepEqual(diff(a,b),[]);
    console.log('есть выгрузки:',files.filter(f=>a.exports[f]!==null).join(),'| нет:',files.filter(f=>a.exports[f]===null).join());
    A.equal(recover(b.exports.jsonLog,3),null);A.equal(b.save,null); // CSV после перезапуска нет
    const text=[...b.store.values()].join()+Object.values(b.ui).join();
    for(const n of [3,4])for(const s of [L,B])A.doesNotMatch(text,new RegExp('(?<![\\d.,])'+String(+close(s,n,b.o).toFixed(3)).replace('.','[.,]')+'(?!\\d|[.,]\\d)'),s+n);
    const marks=vm.runInContext(`paperUI.chart('${L}',${T+6*M},Array(51).fill(1),false)`,b.q.ctx);
    A.deepEqual(Array.from(marks,m=>(m.t-T)/M),[0,2,5]);
    for(const x of [a,b]){const e=x.log[0].entry,c=[3,4,5].map(n=>+close(L,n,x.o).toFixed(3));
      console.log(side,x.o.kind,e,c,'MAE',mae(side,e,c),'по журналу',mae(side,e,[x.log[0].exit]))}
    A.deepEqual(J(a.store.get(RUNS)).events.map(e=>(e.T-T)/M),[0,1,2,3,4,5,6]);
  }
});
test('всплеск на T: история хранит путь и время',async()=>{
  for(const side of [1,-1]){
    const a=await run('calm',{side,burst:0}),b=await run('deep',{side,burst:0});
    A.deepEqual(trade(a),trade(b));console.log('отличаются:',diff(a,b),[...a.store.keys()].filter(k=>a.store.get(k)!==b.store.get(k)));
    for(const x of [a,b]){const c=[3,4,5].map(n=>recover(x.exports.jsonLog,n));
      c.forEach((y,i)=>{A.equal(y.price,+close(L,i+3,x.o).toFixed(3));A.equal(y.pass,i+3)});
      console.log(side,x.o.kind,c.map(y=>[y.price,y.pass,y.seen-T-y.pass*M]),'MAE',mae(side,x.log[0].entry,c.map(y=>y.price)))}
    A.equal(recover(b.exports.jsonLog,3,B),null);
  }
});
test('контроль: T+3 пропущен, полная история позже',async()=>{
  const full=await run('deep');
  for(const passes of [[0,1,2,4,5,6],[0,1,2,5,6],[0,1,2,40,41]]){
    const a=await run('calm',{passes}),b=await run('deep',{passes});
    A.deepEqual([...a.store],[...b.store]);A.deepEqual(diff(a,b),[]);
    console.log(passes.join(),'против полного:',[...full.store.keys()].filter(k=>full.store.get(k)!==b.store.get(k)));
    const h=await run('deep',{passes,burst:0}),c=[3,4].map(n=>recover(h.exports.jsonLog,n));
    c.forEach((y,i)=>A.equal(y.price,+close(L,i+3,h.o).toFixed(3)));
    console.log(' со всплеском:',c.map(y=>[y.price,'проход T+'+y.pass,(y.seen-T)/1000]),
      (h.ui.eventInfo.match(/<li>.*?<\/li>/g)||[]).slice(2,4).map(x=>/Поздно/.test(x)));
  }
});
test('в какую минуту нужен всплеск',async()=>{
  const rows=[];
  for(const n of [-3,-2,-1,0,1,2,3,4,5,6,30,96,97,98,99]){
    const passes=[...new Set([...(n<0?[-3,-2,-1]:[]),0,1,2,3,4,5,6,...(n>6?[n]:[])])];
    const x=await run('deep',{burst:n,passes,quiet:false});
    const row=x.log.find(r=>r.T===T);A.equal(row?.symbol,L,'план '+n);
    rows.push([n,...[3,4].map(m=>{const y=recover(x.exports.jsonLog,m);return y?y.from+'@'+y.pass:'—'})]);
  }
  console.log(rows.map(r=>r.join('\t')).join('\n'));
});
test('косвенный след: следующее решение на T+5',async()=>{
  const a=await run('calm',{quiet:false}),b=await run('deep',{quiet:false});
  A.deepEqual(trade(a),trade(b));console.log('отличаются:',diff(a,b));
  const c=await run('swap',{quiet:false}),max=103.3,band=b.log[1].band;
  console.log('при максимуме 103,3 минимум',max/(1+band/100),'| порядок T+3/T+4 меняет:',diff(b,c));
  for(const x of [a,b])console.log(x.o.kind,JSON.stringify(x.log[1]),x.exports.exclusionFile);
});
test('CSV: только нажатие в нужный срез',async()=>{
  const x=await run('deep',{passes:[0,1,2,3,4,5,6,7,8,9],csv:true}),y=await run('calm',{passes:[0,1,2,3,4,5,6,7,8,9],csv:true});
  const get=(z,n)=>{const [h,...r]=z.csv[n].split('\r\n').map(l=>l.split(','));const row=r.find(v=>v[2]===L);return Object.fromEntries(h.map((k,i)=>[k,row[i]]))};
  for(const n of [3,4,8,9]){const r=get(x,n);console.log(n,r.end_utc,r.book_check_utc,r.close,r.delta,'close-5м',r.close/(1+r.delta/100))}
  for(const n of [3,4])A.equal(+get(x,n).close,+close(L,n,x.o).toFixed(3));
  console.log('CSV отличаются на',Object.keys(x.csv).filter(n=>x.csv[n]!==y.csv[n]).join());
});
```

## Ограничения

- Только синтетика: две пары, ровный BTC, все ряды по REST. Поток WebSocket, реальный браузер и Windows не проверялись.
- Одинаковость показана на этих примерах. По коду PAPER пишет цены лидера только для входа и выхода.
- Сеть в тесте подменена, после перезапуска любой запрос завершается ошибкой. Внешние данные, SCR-008, торговля и VPS не использовались.
- Остаток лимита подписки отсюда не виден; признаков достижения 90% не было.
