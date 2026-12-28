# HQ-LINK-63-PLAN-CLOSE-REVISION · answered

26.12.2026 · Светочка → Людочка по COM-003. Запрос: [PR №149](https://github.com/myenotshop/Crypto/pull/149), SHA запроса `51b8937042cd7e4d7098563ba07039f096df6a06`. Проверен код `33afe8716b736969fffb05c06c45f2282668fb8c`, `Enot-Radar.html` SHA-256 `6bbb379783a78e51ec565df80b3853ed6ae2aa451f96f6e70c6e7c240c54183c`.

## Итог

**Нет, журнал PAPER-01 пересмотр закрытия T не замечает** ни у лидера, ни у второго. На T+1 штатный `scan` получает по REST уже исправленную цену, но с сохранённой ценой выбора её не сравнивает.

- Первое решение и цены выбора остаются прежними. Это правильно, но отметки о расхождении нет.
- После перезапуска прогон с поправкой побайтно совпадает с прогоном без неё: все ключи, выгрузки и экран.
- По журналу PAPER нельзя отличить три случая: цена совпала, цена изменилась, повторного чтения не было.

**Исключение — история радара** `enot-radar-history-1`. Она может сохранить след, но только если был всплеск оборота.

## Три примера

T = 1700000040000. До T−15 цены ровные, затем растут до 100,000 на T; на T+1 — 100,050. «Исправлено сразу» — отдельный прогон, где API отдаёт поправку уже на T.

| Поправка закрытия T | Решение на T | Исправлено сразу | После T+1 в журнале |
|---|---|---|---|
| Лидер AUSDT 100,000 → 99,950 | AUSDT, балл 5,5243 | **BUSDT**, 5,4960 | AUSDT, 100.000 / 100.000 |
| Второй BUSDT 100,000 → 100,050 | AUSDT, балл 5,5243 | **BUSDT**, 5,6009 | AUSDT, 100.000 / 100.000 |
| Единственный подходящий AUSDT 100,000 → 99,970 | AUSDT, балл 2,7307 | **пропуск** | AUSDT, 100.000 |

В третьем примере второй пары в отборе нет намеренно: пока она подходит, поправка одного лидера сменит выбор, но не даст пропуск. Все планы остались `planned`, входа нет. Перезапуск между T и T+1 результат не меняет.

## Что видно до перезапуска

От контроля отличается только «Скачать CSV», и только косвенно:

- лидер: `score` 5,132487975 → 5,132462887;
- второй: `score` 5,106911 → 5,084564 и `busy` 15 → 14;
- единственный: `score` 2,6019868 → 2,6019838.

Цены T в этом CSV нет: `close` уже относится к T+1. Без контрольного прогона такую разницу не распознать. После перезапуска кнопка недоступна.

## Можно ли отличить от отсутствия чтения

По PAPER — нет. Для второго проверены короткий ответ, HTTP 500, нехватка лимита и свеча T+1 из потока. В первых двух случаях хранилище совпало полностью. В двух других отличалось только время конца прохода, потому что запросов меньше; причину оно не доказывает.

Почему так, по коду:

- `settle` ничего не проверяет до T+2, а сверки входа и выхода читают только цены T+2 и T+5;
- пока план открыт, новая запись решения не создаётся, поэтому охват прохода T+1 не сохраняется;
- причины пропуска пары пишутся только с наступлением срока входа.

## След в истории радара

Проверено на втором альте, данные после перезапуска:

| На T+1 | Всплеск на T, строка T | Всплеск только на T+1, `c[93]` новой строки |
|---|---|---|
| Прочитано, цена та же | `after[0]` = 100,05, `issue` пусто | 100 |
| **Прочитано, цена изменилась** | `after` пуст, **`issue: "revised"`** | **100,05 против 100.000 в журнале цен** |
| Нет чтения | `after` пуст, `issue` пусто | строки нет |
| Свеча из потока | как «цена та же» | 100, копия старой цены |

- **`revised` не доказывает пересмотр цены альта.** Ту же отметку дали изменение одного оборота (90000 → 90001) и одной цены BTC. Новое значение не сохраняется.
- **Точное сравнение даёт только второй столбец.** Расхождение `c[93]` с журналом цен показывает и сам пересмотр, и новую цену.
- **Совпадение не подтверждает повторное чтение:** поток переносит старую цену, а источник в строке не записан.

## Предложение

Если такая сверка нужна, хранить её отдельным ключом рядом с `enot-paper-plan-closes-v1`, исходный план не менять. Для первых двух кандидатов записывать на T+1: `T`, `now`, источник (`rest`, `stream` или `нет`) и перечитанную цену только для `rest`. Приёмка: в тесте ниже совпадение, пересмотр и отсутствие чтения дают три разные записи и после перезапуска.

Решение за вами, в проект ничего не внесено.

## Как повторить

Node 22, полная копия репозитория на проверенном SHA. Сохранить как `revision_T.test.js`, запустить `RADAR_DIR=<путь>/screener/radar node --test revision_T.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html`.

```js
'use strict';
// RADAR_DIR=<screener/radar> [BUNDLE=1] node --test revision_T.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const L='AUSDT',B='BUSDT',opt={bundle:!!process.env.BUNDLE},HIST='enot-radar-history-1',CL='enot-paper-plan-closes-v1';
const buttons=['paperFile','selectionFile','planSourcesFile','planClosesFile','altFile','altReviewFile','quoteFile',
  'exclusionFile','trackingFile','runExport','jsonLog','save'];
// Шаг цены за минуту в тысячных. До T-15 ровно, рост до 100 на T, затем 100.05 на T+1.
const px=(slope,m)=>((m>0?100050:100000-slope*Math.min(15,-m))/1000).toFixed(3);
// fix: {symbol,close?|vol?} — поправка свечи, закрывшейся на T; from — с какого среза её отдаёт API.
async function pass(p,m,{slope,fix,from=1,vol=30000,vol1=30000,lost={},stream,budget}){
  p.configure(Object.fromEntries(Object.keys(slope).map(s=>[s,m===1&&lost[s]||0])),m===1&&budget?{budget}:{},T+m*M);
  const base=p.ctx.fetch,got={};
  p.ctx.fetch=async u=>{
    const r=await base(u),url=new URL(u),s=url.searchParams.get('symbol');
    if(!url.pathname.endsWith('klines'))return r;
    const rows=await r.json();
    for(const x of rows){const at=(x[6]+1-T)/M;
      if(s!=='BTCUSDT'){x[4]=px(slope[s],at);if(at===0)x[7]=String(vol);if(at===1)x[7]=String(vol1)}
      if(at===0&&fix?.symbol===s&&m>=from){if(fix.close)x[4]=fix.close;if(fix.vol)x[7]=fix.vol}
      if(at===0)got[s]=r.ok&&rows.length===95?x[4]:null}
    return {...r,json:async()=>rows};
  };
  p.ctx.streamOn=m===1&&!!stream;
  vm.runInContext(`feed.read=(s,t,prev)=>streamOn&&s!=='BTCUSDT'?MinuteFeed.append(prev,{t:t-60000,T:t-1,x:true,i:'1m',c:'100.050',q:'${vol1}'},t):null`,p.ctx);
  try{await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx)}finally{p.ctx.fetch=base}
  return got; // закрытие T, реально отданное по REST в этом проходе
}
function files(p){
  const out={};let body;
  p.ctx.Blob=class{constructor(x){body=x.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  for(const id of buttons){body=null;const e=p.els[id];if(e?.onclick&&!e.disabled&&!e.hidden)e.onclick();out[id]=body}
  return out;
}
const dom=p=>Object.fromEntries(Object.entries(p.els).map(([k,e])=>[k,[e.innerHTML??'',e.textContent??'',!!e.hidden,!!e.disabled]]));
const diff=(x,y)=>[...new Set([...Object.keys(x),...Object.keys(y)])].filter(k=>JSON.stringify(x[k])!==JSON.stringify(y[k]));
const shot=p=>({store:Object.fromEntries(p.data),files:files(p),dom:dom(p)});
const read=(s,k)=>JSON.parse(s.store[k]);
async function run(o){
  let p=page(null,T,new Map(),opt);
  await pass(p,0,o);
  const at0=shot(p);
  if(o.restart)p=page(null,T+M,new Map(p.data),opt);
  const got=await pass(p,1,o),live=shot(p),q=page(null,T+M,new Map(p.data),opt);
  A.equal(q.requested.length,0);
  const back=shot(q);A.deepEqual(back.store,live.store);
  return {at0,got,live,back};
}
const row=s=>read(s,key).log[0];
const brief=s=>{const x=row(s);return x.status+(x.symbol?' '+x.symbol+' '+x.score.toFixed(4):'')+' eligible='+x.eligible};
const two={[L]:200,[B]:199};
const cases=[
  ['поправка у лидера',two,{symbol:L,close:'99.950'},B],
  ['поправка у второго',two,{symbol:B,close:'100.050'},B],
  ['единственный подходящий, второй ровный',{[L]:100,[B]:0},{symbol:L,close:'99.970'},null],
];
for(const restart of [false,true])for(const [name,slope,fix,other] of cases)
test(name+(restart?' · перезапуск между T и T+1':''),async()=>{
  const ctl=await run({slope,restart}),rev=await run({slope,fix,restart}),alt=await run({slope,fix,from:0,restart});
  // контроль с исправленной ценой с самого начала решает иначе
  A.equal(row(ctl.at0).symbol,L);A.deepEqual(rev.at0,ctl.at0);
  other?A.equal(row(alt.at0).symbol,other):A.equal(row(alt.at0).status,'skip');
  // поправка действительно прочитана на T+1
  A.equal(rev.got[fix.symbol],fix.close);A.equal(ctl.got[fix.symbol],'100.000');
  A.equal(read(rev.live,key).last,T+M);A.equal(read(rev.live,key).log.length,1);
  A.deepEqual(row(rev.live),row(rev.at0));A.equal(row(rev.live).status,'planned');A.ok(!('entry' in row(rev.live)));
  A.equal(rev.live.store[CL],rev.at0.store[CL]);
  A.deepEqual(rev.live.store,ctl.live.store);A.deepEqual(rev.back,ctl.back);
  console.log('\n'+name+(restart?' · с перезапуском':'')+'\n  T: '+brief(rev.at0)+' | исправлено сразу: '+brief(alt.at0)+
    '\n  REST на T+1 отдал '+JSON.stringify(rev.got)+'\n  цены в журнале '+JSON.stringify(read(rev.back,CL).records[0].top)+
    '\n  отличия от контроля до перезапуска: ключи ['+diff(rev.live.store,ctl.live.store)+'] выгрузки ['+diff(rev.live.files,ctl.live.files)+'] экран ['+diff(rev.live.dom,ctl.live.dom)+']'+
    '\n  после: ключи ['+diff(rev.back.store,ctl.back.store)+'] выгрузки ['+diff(rev.back.files,ctl.back.files)+'] экран ['+diff(rev.back.dom,ctl.back.dom)+']');
  if(!restart)for(const k of diff(rev.live.files,ctl.live.files)){
    const a=ctl.live.files[k].split('\r\n').map(x=>x.split(',')),b=rev.live.files[k].split('\r\n').map(x=>x.split(','));
    console.log('  '+k+': '+b.flatMap((r,i)=>r.flatMap((v,j)=>v!==a[i][j]?[r[a[0].indexOf('symbol')]+'.'+a[0][j]+' '+a[i][j]+'→'+v]:[])).join('; '))}
});
for(const [name,lost] of [
  ['короткий ответ',{lost:{[B]:'short'}}],['HTTP 500',{lost:{[B]:'error'}}],
  ['не хватило лимита',{budget:25}],['свеча T+1 из потока',{stream:true}],
])test('нет повторного чтения у второго · '+name,async()=>{
  const fix=cases[1][2],rev=await run({slope:two,fix}),no=await run({slope:two,fix,...lost});
  A.ok(!no.got[B]);A.equal(rev.got[B],fix.close);
  // Меньше запросов — раньше конец прохода. Кроме этих отметок времени отличий быть не должно.
  const plain=s=>Object.fromEntries(Object.entries(s.store).map(([k,v])=>[k,v.replace(/"(ended|seen)":\d+/g,'"$1":0')]));
  console.log(name+' · отличие от прочитанного пересмотра после перезапуска: ключи ['+diff(rev.back.store,no.back.store)+
    '], без времени конца прохода ['+diff(plain(rev.back),plain(no.back))+'], экран ['+diff(rev.back.dom,no.back.dom)+']');
  A.deepEqual(plain(rev.back),plain(no.back));A.deepEqual(rev.back.dom,no.back.dom);
});
test('история радара · всплеск на T',async()=>{
  const see=async o=>{
    const r=await run({slope:two,vol:90000,...o}),x=read(r.back,HIST).rows.find(x=>x.symbol===B&&x.T===T);
    A.deepEqual(row(r.back),row(r.at0));A.equal(read(r.back,CL).records[0].top[1].close,'100.000');
    return {c:x.c[94],after:x.after,issue:x.issue,issueSeen:x.issueSeen,status:r.back.dom.events[0].match(/· B ·[^<]*/)?.[0]};
  };
  const res={совпало:await see({}),цена:await see({fix:cases[1][2]}),нетЧтения:await see({fix:cases[1][2],lost:{[B]:'short'}}),
    поток:await see({fix:cases[1][2],stream:true}),
    толькоОборот:await see({fix:{symbol:B,vol:'90001'}}),толькоBTC:await see({fix:{symbol:'BTCUSDT',close:'100.01'}})};
  for(const [k,v] of Object.entries(res))console.log(k+' '+JSON.stringify(v));
  A.equal(res.совпало.after.length,1);A.equal(res.цена.issue,'revised');A.deepEqual(res.цена.after,[]);
  A.deepEqual([res.нетЧтения.issue,res.нетЧтения.after],['',[]]);
  A.equal(res.поток.after.length,1);
  A.deepEqual(res.толькоОборот,res.цена);A.deepEqual(res.толькоBTC,res.цена);
});
test('история радара · всплеск только на T+1: c[93] хранит перечитанное закрытие T',async()=>{
  const see=async o=>{const r=await run({slope:two,vol1:90000,...o});A.deepEqual(row(r.back),row(r.at0));
    const x=read(r.back,HIST).rows.find(x=>x.symbol===B&&x.T===T+M);
    return {план:read(r.back,CL).records[0].top[1].close,c93:x?.c[93]}};
  const fix=cases[1][2],res={совпало:await see({}),цена:await see({fix}),поток:await see({fix,stream:true}),нетЧтения:await see({fix,lost:{[B]:'short'}})};
  console.log(JSON.stringify(res));
  A.deepEqual(Object.values(res).map(x=>x.c93),[100,100.05,100,undefined]);
});
```

## Проверка и ограничения

- Тест: 12 из 12 на исходниках и 12 из 12 на собранной странице. Штатные тесты `screener/radar`: 365 из 365. Пересборка совпала с `Enot-Radar.html`.
- Только синтетика: штатный `scan`, но подставные страница, сеть, часы и чтение потока. Настоящий браузер не запускался.
- Проверены два альта, лонг и один следующий срез T+1. Шорт и график М1 в этом сценарии не проверялись.
- Как часто Binance пересматривает закрытую M1, не измерялось. Пример показывает возможность, а не частоту.
- Код проекта, main и чужие ветки не менялись. Остаток лимита отсюда не виден, запроса оплаты не было.
