# HQ-LINK-61-PLAN-CLOSE-REPLAY · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №145](https://github.com/myenotshop/Crypto/pull/145), SHA запроса `f0d1f79affe41bea63bce8fe02e9fe3bcd137741`. Проверена версия `b955052a2fc273716c7d74b0f4cf29a6fb912c4c`.

## Результат

**В общем случае нет.** После перезапуска без сети закрытие M1 на T нельзя определить ни у лидера, ни у второго. В плане и составе отбора есть только относительные величины: `score`, `spread`, а у лидера ещё `band` и `drift`. Поля с ценой нет. Записи котировок на этом этапе содержат `entry: null`, поэтому bid/ask выбора тоже не сохранены.

Воспроизвела три пары состояний. В каждой цены на T разные, а после перезапуска все 9 ключей, все доступные выгрузки и весь экран, включая карточку, совпали побайтно.

**Исключение — история радара.** При всплеске оборота в `enot-radar-history-1` может остаться точное закрытие T. Это проверяемый способ восстановления, но такой след необязателен.

## Пары состояний

T = 1700000040000, `now` = T+2622 мс, REST, охват 2 из 2. Котировки у всех пар 99,99 / 100,01. План AUSDT лонг, второй BUSDT лонг.

| Что изменено | Закрытие T, AUSDT | Закрытие T, BUSDT | Различия после перезапуска |
|---|---|---|---|
| Оба ряда целиком сдвинуты на 0,009% | 100 → 100,009 | 100 → 100,009 | **нет** |
| **Только последняя свеча второго** | 100 | 100 → 100,005 | **нет** |
| Ряды умножены на 2 и 4 | 100 → 200 | 100 → 400 | **нет** |

- В первых двух строках обе цены лежат внутри bid/ask, так что котировка их тоже не различила бы.
- **Почему хватает одной свечи у второго.** Балл ограничен сверху: 4 + 2 + 1,5 = 7,5. При сильном движении он не меняется от последней цены, а `band` и `drift` второго не сохраняются.
- **У лидера** `drift` задаёт отношение закрытия T к закрытию T−15. Если меняется только последняя свеча, план отличается (проверено), но без цены T−15 абсолютное значение всё равно неизвестно.
- Третья строка показывает неопределённость масштаба. На рынке такая цена при котировке около 100 нереальна; код эту согласованность не проверяет.
- При малом сдвиге полное совпадение зависит от округления: подошли 14 из 18 сдвигов в пределах ±0,009%. При баллах ниже 7,5 (наклоны 0,20 и 0,12 в минуту) не подошёл ни один. Там различаются последние знаки чисел, но это не цена.

## Какие следы бывают

| Источник | До перезапуска | После | Обязателен? |
|---|---|---|---|
| CSV | точное `close` всех пригодных пар, `end_utc` = T, `book_check_utc` = `now` | кнопка недоступна | нет, только если скачать до следующего среза |
| История, всплеск на T | `c[94]` в строке пары | **сохраняется**, видна на экране и в JSON | нет |
| История, всплеск раньше | `after[i].close` | **сохраняется** в JSON | нет |
| Избранное | «Закрытие М1» на экране | «Ждёт сканирования» | нет, только для закреплённых пар |
| График М1, выбран после T | линия по 49 закрытиям без подписи цены T; подпись показывает новую живую цену | исчезает | нет |
| Выгрузка событий графика | цена T только если график выбран до T и сообщение о закрытии T дало событие: пересечение средних или разрыв | пустая, кнопка выключена | нет |

Сам график в хранилище ничего не пишет.

## Как восстановить по истории

Для нужной пары подходит одно из двух:

1. Строка с `row.T = plan.T` и `row.seen = plan.now`: цена в `c[94]`.
2. Более ранняя строка, i = (plan.T − row.T) / 60 000 − 1, у которой `after[i].passT = plan.T` и `after[i].seen = plan.now`: цена в `after[i].close`.

Равенство времени обязательно: оно подтверждает, что цена взята в том же проходе. Более позднее чтение той же минуты — это уже последующая сверка.

| Сценарий | AUSDT | BUSDT |
|---|---|---|
| Нет всплеска | нет | нет |
| Всплеск на T только у BUSDT | нет | `c[94]` = 100,005 |
| Всплеск у обеих на T−1, продолжение на T | `after[0]` = 100 | `after[0]` = 100,005 |

В третьем сценарии новых строк на T нет: продолжение всплеска отдельно не записывается. Одного `pass.waves` поэтому недостаточно.

Следа не будет, если всплеска не было, его скрыл включённый отбор BTC или спреда, строка вытеснена из 120, хранилище истории недоступно или поля порогов заполнены неверно. Эти ограничения взяты из кода, отдельно я прогнала только отсутствие всплеска.

## Если цена нужна в карточке

- Записывать закрытия T первых двух кандидатов в момент выбора, из того же среза, вместе с T и `now`. Хранить отдельным ключом: проверка плана и состава отбора не принимает лишних полей.
- Старые планы помечать «цена при выборе неизвестна», кроме подтверждённых историей по правилу выше.
- Приёмка: в тесте ниже первые две пары состояний должны различаться только новой записью и её выгрузкой и показом.

В проект ничего не внесено.

## Как повторить

Node 22. Сохранить как `planclose.test.js`, запустить `RADAR_DIR=<путь>/screener/radar node --test planclose.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html` и добавляются два теста графика.

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test planclose.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const L='AUSDT',B='BUSDT',opt={bundle:!!process.env.BUNDLE},HIST='enot-radar-history-1',PINS='enot-radar-watch-v1';
const buttons=['paperFile','paperOriginal','selectionFile','planSourcesFile','altFile','altOriginal','altReviewFile',
  'quoteFile','exclusionFile','trackingFile','runExport','jsonLog','save','focusExport'];
// Цена в сотых × множитель k в 1e-5: в ответ API уходит точная десятичная строка.
const text=(units,k)=>{const n=String(units*k).padStart(9,'0');return n.slice(0,-7)+'.'+n.slice(-7)};
const rise=(slope,m)=>10000-slope*Math.min(15,Math.max(0,-m)); // до T-15 ровно, затем рост до 100,00
const same={[L]:100000,[B]:100000};
async function pass(p,m,{slope,k=same,last={},vol=()=>30000}){
  p.configure({[L]:0,[B]:0},{},T+m*M);
  const base=p.ctx.fetch,asked=[];
  p.ctx.fetch=async u=>{
    const r=await base(u),url=new URL(u),s=url.searchParams.get('symbol');
    if(!url.pathname.endsWith('klines')||s==='BTCUSDT')return r;
    asked.push(s);
    const rows=await r.json();
    for(const x of rows){const at=(x[6]+1-T)/M;
      x[4]=at===0&&last[s]||text(rise(slope[s],at),k[s]);x[7]=String(vol(s,at))}
    return {...r,json:async()=>rows};
  };
  try{await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx)}finally{p.ctx.fetch=base}
  A.deepEqual(asked.sort(),[L,B]);
}
function files(p){
  const out={};let body;
  p.ctx.Blob=class{constructor(x){body=x.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  for(const id of buttons){body=null;const e=p.els[id];if(id==='focusExport'&&e)e.disabled??=true; // в разметке кнопка выключена
    if(e?.onclick&&!e.disabled&&!e.hidden)e.onclick();out[id]=body}
  return out;
}
const dom=p=>Object.fromEntries(Object.entries(p.els).map(([k,e])=>[k,[e.innerHTML??'',e.textContent??'',!!e.hidden,!!e.disabled]]));
const diff=(x,y)=>[...new Set([...Object.keys(x),...Object.keys(y)])].filter(k=>JSON.stringify(x[k])!==JSON.stringify(y[k]));
async function run(o){
  const data=new Map(o.pins?[[PINS,JSON.stringify(o.pins)]]:[]),p=page(null,T,data,opt);
  if(o.before)await pass(p,-1,o);
  await pass(p,0,o);
  const close=Object.fromEntries(vm.runInContext('snap.res.map(([s,a])=>[s,a.c[94]])',p.ctx));
  const live={store:Object.fromEntries(data),files:files(p),dom:dom(p)};
  const q=page(null,T,new Map(data),opt); // перезапуск, ни одного запроса
  A.deepEqual(q.data,data);A.equal(q.requested.length,0);
  for(const id of ['paperWarn','selectionWarning','planSourcesWarning','altWarning','quoteWarning','exclusionWarning','runWarning'])A.equal(q.els[id].textContent??'','',id);
  const log=JSON.parse(data.get(key)).log,plan=log.at(-1);
  A.equal(plan.status,'planned');A.equal(plan.T,T);A.ok(!('entry' in plan));
  const top=JSON.parse(data.get('enot-paper-selection-v1')).records.at(-1).top;
  A.deepEqual(top.map(x=>x.symbol),[L,B]);
  A.equal(JSON.parse(data.get('enot-paper-quotes-v1')).records.at(-1).entry,null);
  return {close,live,plan,top,p,q,back:{store:Object.fromEntries(q.data),files:files(q),dom:dom(q)}};
}
const report=(name,x,y)=>{
  console.log('\n'+name+'\n  закрытие на T: '+JSON.stringify(x.close)+' | '+JSON.stringify(y.close));
  console.log('  план: '+JSON.stringify(x.plan)+'\n  top: '+JSON.stringify(x.top));
  for(const [t,k] of [['до перезапуска','live'],['после','back']])
    console.log('  '+t+' различаются · ключи ['+diff(x[k].store,y[k].store)+'] · выгрузки ['+diff(x[k].files,y[k].files)+'] · экран ['+diff(x[k].dom,y[k].dom)+']');
  console.log('  ключей '+Object.keys(x.back.store).length+' · доступные выгрузки '+buttons.filter(b=>x.back.files[b]!==null));
};
const nothing=(x,y)=>{A.deepEqual(x.back,y.back);A.deepEqual(x.live.store,y.live.store);
  A.deepEqual(diff(x.live.files,y.live.files),['save'])};
const slope={[L]:20,[B]:12},steep={[L]:70,[B]:50};
const inside=c=>A.ok(c>99.99&&c<100.01);

test('малый сдвиг ряда внутри bid/ask, обе пары',async()=>{
  const x=await run({slope:steep}),ok=[]; // при баллах 7,5 остаётся совпадение band и drift лидера
  for(let d=-9;d<=9;d++){
    const y=await run({slope:steep,k:{[L]:100000+d,[B]:100000+d}});
    if(d&&!diff(x.back.store,y.back.store).length)ok.push(d);
  }
  console.log('подходящие сдвиги из ±9, в 0,001%: '+ok);
  A.ok(ok.length);const k=100000+ok.at(-1),y=await run({slope:steep,k:{[L]:k,[B]:k}});
  for(const r of [x,y])Object.values(r.close).forEach(inside);
  for(const s of [L,B])A.notEqual(x.close[s],y.close[s]);
  nothing(x,y);report('Сдвиг обеих пар',x,y);
});
test('ряд лидера ×2, второй ×4: любая шкала',async()=>{
  const x=await run({slope}),y=await run({slope,k:{[L]:200000,[B]:400000}});
  nothing(x,y);A.deepEqual(y.close,{[L]:200,[B]:400});report('×2 / ×4',x,y);
});
test('у второго изменено только закрытие T',async()=>{
  const x=await run({slope:steep}),y=await run({slope:steep,last:{[B]:'100.005'}});
  nothing(x,y);inside(y.close[B]);A.equal(x.close[L],y.close[L]);A.notEqual(x.close[B],y.close[B]);
  report('Только последняя свеча второго',x,y);
});
test('контроль: другое закрытие T у лидера без сдвига ряда видно в плане',async()=>{
  const x=await run({slope}),y=await run({slope,last:{[L]:'100.005'}});
  A.notEqual(x.plan.drift,y.plan.drift);A.ok(diff(x.back.store,y.back.store).includes(key));
});
test('CSV до перезапуска хранит цену, после недоступен',async()=>{
  const r=await run({slope:steep,last:{[B]:'100.005'}}),rows=r.live.files.save.split('\r\n').map(x=>x.split(','));
  const c=n=>rows[0].indexOf(n);
  for(const row of rows.slice(1)){
    A.equal(Date.parse(row[c('end_utc')]),r.plan.T);A.equal(Date.parse(row[c('book_check_utc')]),r.plan.now);
    A.equal(+row[c('close')],r.close[row[c('symbol')]]);
  }
  A.equal(rows.length,3);A.equal(r.back.files.save,null);
});
test('избранное показывает закрытие только до перезапуска',async()=>{
  const o={slope:steep,pins:[B]},x=await run(o),y=await run({...o,last:{[B]:'100.005'}});
  A.match(y.live.dom.watch[0],/Закрытие М1 · 100,005</);
  A.ok(diff(x.live.dom,y.live.dom).includes('watch'));nothing(x,y);
  A.match(y.back.dom.watch[0],/Ждёт сканирования/);
});
// История: точная цена среза выбора. seen обязан совпасть с now плана.
function recover(r,symbol){
  const found=[],rows=JSON.parse(r.back.store[HIST]??'{"rows":[]}').rows.filter(x=>x.symbol===symbol);
  for(const x of rows){
    if(x.T===r.plan.T&&x.seen===r.plan.now)found.push(['c[94]',x.c[94]]);
    const i=(r.plan.T-x.T)/M-1,a=x.after[i];
    if(a?.passT===r.plan.T&&a.seen===r.plan.now)found.push(['after['+i+']',a.close]);
  }
  return found;
}
for(const [name,o,want] of [
  ['нет всплеска',{},{[L]:[],[B]:[]}],
  ['всплеск на T у второго',{vol:(s,m)=>s===B&&m===0?90000:30000},{[L]:[],[B]:[['c[94]',100.005]]}],
  ['всплеск на T-1, продолжение на T',{before:true,vol:(s,m)=>m===0?200000:m===-1?35000:10000},{[L]:[['after[0]',100]],[B]:[['after[0]',100.005]]}],
])test('история радара · '+name,async()=>{
  const x=await run({slope:steep,...o}),y=await run({slope:steep,...o,last:{[B]:'100.005'}});
  A.deepEqual(x.plan,y.plan);A.deepEqual(x.top,y.top);
  for(const s of [L,B])A.deepEqual(recover(y,s),want[s]);
  const trace=want[B].length?[HIST]:[];
  A.deepEqual(diff(x.back.store,y.back.store),trace);
  A.deepEqual(diff(x.back.files,y.back.files),trace.length?['jsonLog']:[]);
  console.log(name+' · ключи после ['+diff(x.back.store,y.back.store)+'] · экран после ['+diff(x.back.dom,y.back.dom)+'] · найдено '+JSON.stringify([recover(y,L),recover(y,B)])+
    ' · waves '+JSON.stringify(JSON.parse(y.back.store[HIST]).pass.waves)+' · решения '+JSON.parse(y.back.store[key]).log.map(z=>z.status));
});
test('график М1',{skip:!process.env.BUNDLE},async()=>{
  const see=async o=>{
    const r=await run({slope:steep,...o}),{p}=r,pts=[];let ws;
    const store=JSON.stringify([...p.data]);
    Object.assign(p.ctx,{crypto:{randomUUID:()=>'id'},performance:{now:()=>1,timeOrigin:1},requestAnimationFrame:f=>f(),
      WebSocket:class{constructor(){ws=this}send(){}close(){}}});
    const pen=new Proxy({},{get:(_,k)=>k==='lineTo'||k==='moveTo'?(...a)=>pts.push(a):()=>{},set:()=>true});
    p.ctx.document.getElementById('focusPlot').getContext=()=>pen;
    vm.runInContext("running=true;focusM1.select('BUSDT')",p.ctx);
    const E=r.plan.now;
    ws.onmessage({data:JSON.stringify({e:'kline',s:B,E,k:{s:B,i:'1m',t:T,T:T+M-1,x:false,c:'100.003',h:'100.003',l:'100.003'}})});
    const shown=[p.els.focusText.textContent,p.els.focusPaper.textContent];
    vm.runInContext('focusM1.stop()',p.ctx);
    A.equal(JSON.stringify([...p.data]),store); // график ничего не сохраняет
    const out=files(p).focusExport,q=page(null,T,new Map(p.data),opt);
    A.ok(out);A.equal(files(q).focusExport,null);
    return {pts,shown,out};
  };
  const x=await see({}),y=await see({last:{[B]:'100.005'}});
  A.notDeepEqual(x.pts,y.pts);A.deepEqual(x.shown,y.shown);A.equal(x.out,y.out);
  A.ok(!y.out.includes('100.005'));
  console.log('подписи: '+JSON.stringify(y.shown)+'\nвыгрузка: '+y.out);
});
test('график М1 выбран до T, пересечение на закрытии T',{skip:!process.env.BUNDLE},async()=>{
  const p=page(null,T-M,new Map(),opt),o={slope:steep,last:{[B]:'20.005'},vol:(s,m)=>m===0?200000:10000};let ws;
  await pass(p,-1,o);
  Object.assign(p.ctx,{crypto:{randomUUID:()=>'id'},performance:{now:()=>1,timeOrigin:1},requestAnimationFrame(){},
    WebSocket:class{constructor(){ws=this}send(){}close(){}}});
  vm.runInContext("running=true;focusM1.select('BUSDT')",p.ctx);
  p.configure({[L]:0,[B]:0},{},T);
  ws.onmessage({data:JSON.stringify({e:'kline',s:B,E:T+1000,k:{s:B,i:'1m',t:T-M,T:T-1,x:true,c:'20.005',h:'99.5',l:'20.005'}})});
  await pass(p,0,o);
  A.equal(JSON.parse(p.data.get(key)).log.at(-1).status,'planned');
  const e=JSON.parse(files(p).focusExport).events.find(x=>x.status==='closeOnly');
  A.equal(e.bar,T-M);A.equal(e.tick.price,20.005); // закрытие T, только если на этом сообщении есть событие
  A.equal(files(page(null,T,new Map(p.data),opt)).focusExport,null);
});
```

## Проверка и ограничения

- Тест: 9 из 9 на исходниках (два теста графика пропущены, модуль `focus.js` туда не входит) и 11 из 11 на собранной странице. Штатные тесты `screener/radar`: 354 из 354. Сборка совпала с `Enot-Radar.html`.
- Только синтетика: штатный `scan`, но подставные страница, сеть, часы, холст и WebSocket. Настоящий браузер не запускался. Перезапуск — новая страница с тем же хранилищем.
- Все планы остановлены на `planned`. Проверены два альта, лонг и чтение по REST. Шорт и свечи из потока не проверялись.
- Как часто на рынке остаётся след в истории или балл достигает 7,5, не измерялось.
- Код проекта, main и чужие ветки не менялись. Остаток лимита отсюда не виден, запроса оплаты не было.
