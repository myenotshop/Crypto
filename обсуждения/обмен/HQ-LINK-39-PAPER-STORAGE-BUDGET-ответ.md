# HQ-LINK-39-PAPER-STORAGE-BUDGET · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №101](https://github.com/myenotshop/Crypto/pull/101), SHA запроса `934e501d69af9375d0f6b8ea8e1bb8c35b82e880`. Проверена версия `03678024c2851d164edb62143b765e4f68787be2`.

## Результат

**Риск незаметной потери подтверждён.** Когда место кончается, вкладка честно предупреждает, и ручная выгрузка в ней полная. После перезагрузки всё, что не записалось, исчезает вместе с предупреждением. Страница выглядит исправной и показывает старый итог.

- **Хранилище заполняет основной журнал `enot-paper-v1`.** Только он растёт без предела. Остальные пять ключей наблюдений ограничены числом записей.
- **Сохранённое не портится.** Строка журнала после отказа побайтно равна последней удачной записи.
- **Вкладка не пробует снова.** После первого отказа журнал не пишется до перезагрузки, даже если место появилось.
- **Спасает только выгрузка до перезагрузки.** После неё та же кнопка отдаёт укороченный журнал. Полный файл проходит проверку формата, но кнопки загрузить его обратно нет.
- **Дыра не видна и потом.** Если место появилось, журнал продолжается дальше: «пробелов 0», предупреждений нет.

## Рост

Проход каждую минуту, без ограничения места. В ячейках записи / символы значения.

| Ключ | Предел записей | Пропуски, 1 440 мин | Планы с исходами, 1 440 мин |
|---|---|---|---|
| `enot-paper-v1` | **нет** | 1 441 / 262 330 | 289 / 220 986 |
| `enot-paper-selection-v1` | 256 | 0 | 256 / 79 568 |
| `enot-paper-alternative-v1` | 256 | 0 | 256 / 63 680 |
| `enot-paper-quotes-v1` | 256 | 0 | 256 / 88 650 |
| `enot-paper-runs-v1` | 256 | 256 / 32 059 | 256 / 32 059 |
| `enot-radar-history-1` | 120 | 0 / 102 | 0 / 102 |
| Всего с именами ключей | | 294 542 | 485 164 |

- Пропуск занимает 182 символа с запятой, завершённая попытка в среднем около 766. За сутки непрерывной работы это примерно 262 и 221 тыс. символов. Рост линейный.
- Байты посчитаны двумя способами. UTF-8 через `Buffer.byteLength`: 294 542 и 485 164, все строки ASCII. UTF-16, по 2 байта на символ: 589 084 и 970 328. Как считает браузер владельца, не проверялось.
- **История всплесков тоже занимает общий бюджет.** В отдельной серии она дошла до 120 записей и 364 775 символов: в каждой три ряда по 95 значений. Дальше записей не прибавляется.
- В тесте три монеты. При трёхзначном числе пар запись пропуска длиннее примерно на 10–12 символов.
- Избранное `enot-radar-watch-v1` не измерялось: оно меняется только вручную.

## До и после перезагрузки

Бюджет 240 000 символов на ключи и значения выбран только для теста. Запись сверх него отклоняется, прежнее значение остаётся.

**Штатные пропуски.** Журнал не записался на минуте 1 141.

| Момент | В хранилище | Последняя сохранённая | На экране | В файле | Предупреждение |
|---|---|---|---|---|---|
| Сразу после отказа | 1 141 | 1 140 | 1 142 | 1 142 | есть |
| Ещё 60 проходов | 1 141 | 1 140 | 1 202 | 1 202 | есть |
| Место появилось, ещё проход | 1 141 | 1 140 | 1 203 | 1 203 | есть |
| **Перезагрузка** | 1 141 | 1 140 | **1 141** | **1 141** | **нет** |
| Затем проход, места нет | 1 141 | 1 140 | 1 142 | 1 142 | снова есть |
| Затем проход, место есть | 1 142 | 1 203 | 1 142 | 1 142 | нет |

Пропали 62 записи, минуты 1 141–1 202.

**Планы с исходами.** Журнал не записался на минуте 621. В числах закрытые попытки.

| Момент | В хранилище | Последняя сохранённая | На экране | В файле | Предупреждение |
|---|---|---|---|---|---|
| Сразу после отказа | 124 | 620, план | 124 | 124 | есть |
| Ещё 60 проходов | 124 | 620, план | 136 | 136 | есть |
| Место появилось, ещё проход | 124 | 620, план | 136 | 136 | есть |
| **Перезагрузка** | 124 | 620, план | **124** | **124** | **нет** |
| Затем проход, места нет | 124 | 620, план | 125 | 125 | снова есть |
| Затем проход, место есть | 125 | 683, план | 125 | 125 | нет |

- Пропали 12 закрытых исходов. Попытка с минуты 620 после перезагрузки снова стала незакрытым планом.
- Проход через час закрыл её с той же ценой, но вход прочитан на минуте 683 вместо 622, то есть с пометкой позднего чтения.
- Если вернуться примерно через 200 минут, уже известный исход превращается в «нет данных». Предупреждения нет.
- Объяснения и котировки отказали раньше журнала, на минуте 620. После перезагрузки их предупреждения тоже сняты.

**Другой остаток места.** Для каждого режима проверен 61 вариант свободного места, от 0 до 3 000 символов. Во всех 122 журнал в итоге отказал, и после перезагрузки не осталось ни одного предупреждения. В режиме планов первым отказывал любой из пяти ключей, в пропусках всегда журнал.

## Что из этого следует

`enot-paper-runs-v1` часто сохраняет след: его последний «срез обработан» позже последнего среза журнала. Так было в 60 из 61 случая с пропусками и в 51 из 61 с планами. Сейчас страница это не сравнивает. Сам «срез обработан» не означает, что журнал сохранён.

Предложения, не испытаны:

1. При загрузке сравнивать эти два времени и показывать разрыв. Это помогает не всегда, потому что история проходов тоже может не записаться.
2. Заранее занять короткую отметку постоянной длины и менять в ней только состояние при отказе журнала. Так предупреждение может пережить перезагрузку.
3. Предупреждать о размере журнала до отказа и дать загрузку выгруженного файла со штатной проверкой.

До исправления: увидев предупреждение, сначала скачать журнал, потом закрывать или обновлять вкладку. Более ранний файл не заменять более поздним без сравнения.

## Проверка и пределы

- Тест 7 из 7, показатели двух прогонов совпали. Серию со всплесками во втором прогоне я сократил с 1 440 до 900 минут, у неё совпали общие точки 360 и 900. Штатные тесты на этом SHA: 228 из 228. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `8a0c2b5da9d34d1305fbbbad37e68fd6bbc29314e0e7ae940fc87dfbed7c2299`.
- Все записи сделаны штатным `scan()` с историей проходов, без ручной сборки. Перезагрузка — новая страница на той же копии хранилища.
- Биржа, часы, DOM и хранилище подставные, диск не заполнялся. Настоящий браузер, его квота и очистка данных не проверялись. Срок заполнения у Стаса отсюда не следует.
- Все ряды приходят запросом, без потока WebSocket. Размер записей с потоком немного другой. Штаб с дополнительными ключами не проверялся.
- Подмена полей из №61 и разрыв между записями из №99 не повторялись. Приложение, правила, main и сервер не менялись. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22.24.0. Сохранить как `storage_budget.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test storage_budget.test.js`, это одна-две минуты. SHA-256 файла `c159d2acac2ab4faaf9cdd35e22425b9288cd243d0fb788d2db170f4a481569e`.

<details><summary>storage_budget.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test storage_budget.test.js. Synthetic exchange, clock and storage. No network, no disk.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M}=require(path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js'));
const MAIN='enot-paper-v1',SEL='enot-paper-selection-v1',ALT='enot-paper-alternative-v1',QUO='enot-paper-quotes-v1',
  RUN='enot-paper-runs-v1',HIST='enot-radar-history-1',KEYS=[MAIN,SEL,ALT,QUO,RUN,HIST];
const WARN={[MAIN]:'paperWarn',[SEL]:'selectionWarning',[ALT]:'altWarning',[QUO]:'quoteWarning',[RUN]:'runWarning'};
const BUDGET=240000; // UTF-16 code units, keys plus values. A test constant, not any browser's quota.
const wob=(n,k)=>((Math.imul(n+5000,k)>>>7)%1000)/1000-.5;
const NAMES={AUSDT:0,BUSDT:0,CUSDT:0},ORDER=Object.keys(NAMES);
const trend={AUSDT:n=>+(100*Math.exp(.004*n%2+.0012*wob(n,7919))).toFixed(6),
  BUSDT:n=>+(1000*Math.exp(-.0025*n%2+.0008*wob(n,104729))).toFixed(6),
  CUSDT:n=>+(10*Math.exp(.0018*n%2+.0006*wob(n,15485863))).toFixed(6)};
const flat={AUSDT:()=>100.123456,BUSDT:()=>1000.12345,CUSDT:()=>10.123456};
const used=s=>[...s].reduce((n,[k,v])=>n+k.length+v.length,0);
const size=(s,k)=>s.get(k)?.length??0;
const db=(s,k)=>JSON.parse(s.get(k)??'{"log":[],"records":[],"events":[],"rows":[]}');
const count=(s,k)=>{const d=db(s,k);return (d.log??d.records??d.events??d.rows).length};
// As the Storage specification says: a write over the limit throws and leaves the old value in place.
function open(store,n,{mode,budget=Infinity,spikes=false}){
  const p=page(null,T+n*M,store),plain=p.ctx.fetch,prices=mode==='plan'?trend:flat;
  p.limit={budget};p.failed=[];p.blob=null;
  p.ctx.localStorage.setItem=(k,v)=>{
    const next=used(store)-(store.has(k)?k.length+store.get(k).length:0)+k.length+v.length;
    if(next>p.limit.budget){p.failed.push(k);throw Object.assign(Error('quota'),{name:'QuotaExceededError'})}
    store.set(k,v);
  };
  p.ctx.fetch=async url=>{
    const r=await plain(url),s=new URL(url).searchParams.get('symbol');
    if(!prices[s])return r;
    const rows=await r.json(),shift=7*ORDER.indexOf(s);
    for(const z of rows){
      const m=(z[6]+1-T)/M;z[4]=String(prices[s](m));
      z[7]=spikes?(((m+shift)%20+20)%20===0?'90000.1234':'8000.5678'):'30000.1234';
    }
    return {...r,json:async()=>rows};
  };
  p.ctx.Blob=class{constructor(c){p.blob=c.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'} static revokeObjectURL(){}};
  vm.runInContext('document.createElement=()=>({click(){}})',p.ctx);
  p.warnings=()=>Object.keys(WARN).filter(k=>p.els[WARN[k]].textContent!=='');
  p.save=id=>{p.blob=null;if(!p.els[id].disabled)p.els[id].onclick();return p.blob&&JSON.parse(p.blob)};
  return p;
}
async function go(p,n){
  p.configure(NAMES,{},T+n*M);
  await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
}
const row=(name,x)=>console.log('ROW',name.padEnd(34),JSON.stringify(x));
const last=log=>{const x=log.at(-1);return x?(x.T-T)/M+':'+x.status:null};
const closed=log=>log.filter(x=>x.status==='closed').length;

for(const [mode,spikes] of [['skip',false],['skip',true],['plan',false]])test('growth '+mode+(spikes?' with volume events':''),async()=>{
  const store=new Map(),p=open(store,0,{mode,spikes}),at={},end=spikes?900:1440;
  for(let n=0;n<=end;n++){
    await go(p,n);
    if([360,900,1440].includes(n))at[n]=Object.fromEntries(KEYS.map(k=>[k,[count(store,k),size(store,k)]]));
  }
  for(const n in at)row(mode+(spikes?'+всплески':'')+' · '+n+' мин',at[n]);
  A.deepEqual(p.warnings(),[]);
  const v=store.get(MAIN),all=used(store),ascii=[...store.values()].every(x=>/^[\x00-\x7f]*$/.test(x));
  row(mode+' · итог '+end,{units:all,utf16bytes:2*all,utf8bytes:[...store].reduce((s,[k,x])=>s+Buffer.byteLength(k)+Buffer.byteLength(x),0),ascii,
    mainShare:+(100*(v.length+MAIN.length)/all).toFixed(1),last540min:at[end][MAIN][1]-at[end===900?360:900][MAIN][1]});
  A.equal(ascii,true);
  const log=db(store,MAIN).log;
  const lens=log.slice(0,-1).map(x=>JSON.stringify(x).length+1);
  row(mode+' · запись журнала',{min:Math.min(...lens),max:Math.max(...lens),mean:+(lens.reduce((a,b)=>a+b,0)/lens.length).toFixed(1)});
  row(mode+' · последняя полная',log.at(-3));
  // Main is linear and never trimmed. Everything else is at or below its cap.
  A.equal(log[0].T,T);A.equal(log.length,mode==='skip'?end+1:289);
  if(mode==='skip')A.ok(log.every(x=>x.status==='skip'));else A.equal(closed(log),288);
  if(!spikes)A.ok(Math.abs((at[1440][MAIN][1]-at[900][MAIN][1])/(at[900][MAIN][1]-at[360][MAIN][1])-1)<.01);
  for(const [k,cap] of [[SEL,256],[ALT,256],[QUO,256],[RUN,256],[HIST,120]])A.ok(count(store,k)<=cap);
  A.equal(count(store,RUN),256);if(spikes)A.equal(count(store,HIST),120);
  if(mode==='plan')for(const k of [SEL,ALT,QUO])A.equal(count(store,k),256);
  const again=open(new Map(store),end+1,{mode,spikes});A.deepEqual(again.warnings(),[]);
});

function view(p,store,name){
  const file=p.save('paperFile'),kept=db(store,MAIN),run=db(store,RUN).events;
  const ok=run.filter(e=>e.outcome==='accepted').at(-1);
  const x={stored:kept.log.length,storedLast:last(kept.log),storedThrough:(kept.last-T)/M,
    file:file.log.length,fileLast:last(file.log),fileThrough:(file.last-T)/M,fileClosed:closed(file.log),storedClosed:closed(kept.log),
    warn:p.warnings().map(k=>k.replace(/enot-(paper-)?/,'')),totals:p.els.paperTotals.textContent.split(' · ').slice(0,3).join(' · '),
    runsLastOk:ok?(ok.T-T)/M:null,free:p.limit.budget-used(store)};
  row(name,x);return {...x,data:file};
}
for(const mode of ['skip','plan'])test('budget reached · '+mode,async()=>{
  const store=new Map(),p=open(store,0,{mode,budget:BUDGET});let n=0,good,before;
  for(;!p.failed.includes(MAIN);n++){good=store.get(MAIN);before=p.failed.slice();await go(p,n);A.ok(n<3000)}
  const fail=n-1;row(mode+' · первый отказ журнала',{minute:fail,earlierFailures:before,units:used(store),text:p.els.paperWarn.textContent});
  A.equal(store.get(MAIN),good);
  const now=view(p,store,mode+' · сразу после отказа');
  A.ok(now.warn.includes('v1'));A.equal(now.fileThrough,fail);A.equal(now.storedThrough,fail-1);
  for(;n<=fail+60;n++)await go(p,n);
  A.equal(store.get(MAIN),good);
  A.equal(p.failed.filter(k=>k===MAIN).length,1); // one attempt, then the tab never retries
  const live=view(p,store,mode+' · ещё 60 проходов, та же вкладка');
  A.equal(live.fileThrough,fail+60);A.ok(live.warn.includes('v1'));
  // Room appears, the same tab still does not save.
  p.limit.budget=Infinity;await go(p,n);A.equal(store.get(MAIN),good);p.limit.budget=BUDGET;
  view(p,store,mode+' · место появилось, та же вкладка');
  const full=p.save('paperFile'),bytes=JSON.stringify([...store]);
  const q=open(store,n,{mode,budget:BUDGET}),after=view(q,store,mode+' · после перезагрузки');
  A.equal(JSON.stringify([...store]),bytes);
  A.deepEqual(after.warn,[]);A.equal(after.fileThrough,fail-1);A.deepEqual(after.data,JSON.parse(good));
  row(mode+' · пропало из вида',{records:full.log.length-after.file,closed:closed(full.log)-after.fileClosed,minutes:(full.last-after.data.last)/M});
  // The manual export is a complete, valid journal: a fresh page accepts the very same text.
  const copy=open(new Map([[MAIN,JSON.stringify(full)]]),n,{mode});A.deepEqual(copy.warnings(),[]);A.deepEqual(copy.save('paperFile'),full);
  // First pass after reload, no room.
  const s2=new Map(store),r=open(s2,n+1,{mode,budget:BUDGET});await go(r,n+1);
  view(r,s2,mode+' · перезагрузка и ещё проход');A.equal(s2.get(MAIN),good);
  // Room appears before the reload: the ledger continues and shows no trace of the hole.
  const s3=new Map(store),z=open(s3,n+1,{mode});await go(z,n+1);
  const joined=view(z,s3,mode+' · перезагрузка, место есть');A.equal(joined.warn.length,0);
  const lost=full.log.filter(x=>x.T>after.data.log.at(-1).T);
  A.ok(lost.length&&lost.every(x=>!joined.data.log.some(y=>y.T===x.T)));
  if(mode==='plan'){
    const a=full.log.find(x=>x.T===after.data.log.at(-1).T),b=joined.data.log.find(x=>x.T===a.T);
    row('plan · спорная попытка',{tab:[a.status,a.net,a.entryAudit?.first],stored:after.data.log.at(-1).status,rebuilt:[b.status,b.net,b.entryAudit?.first]});
    const far=new Map(store),y=open(far,n+200,{mode});await go(y,n+200);
    row('plan · та же попытка через 200 мин',{status:db(far,MAIN).log.find(x=>x.T===a.T).status,warn:y.warnings()});
  }
});

for(const mode of ['skip','plan'])test('sweep of free room · '+mode,async()=>{
  {
    const base=new Map(),p=open(base,0,{mode});for(let n=0;n<300;n++)await go(p,n);
    const first={},silent={main:0,runs:0};let cases=0;
    for(let room=0;room<=3000;room+=50){
      const s=new Map(base),budget=used(s)+room,q=open(s,300,{mode,budget});let n=300;
      for(;n<320;n++)await go(q,n);
      const f=q.failed[0];A.ok(f);first[f]=(first[f]??0)+1;cases++;
      if(!q.failed.includes(MAIN))continue;
      A.ok(q.warnings().includes(MAIN));
      const kept=db(s,MAIN),r=open(s,320,{mode,budget});
      A.ok(q.save('paperFile').last>kept.last);A.deepEqual(r.save('paperFile'),kept);
      if(!r.warnings().length)silent.main++;
      const e=db(s,RUN).events.filter(x=>x.outcome==='accepted').at(-1);
      if(e.T>kept.last)silent.runs++;
    }
    row(mode+' · 61 запас',{cases,first,reloadWithoutWarning:silent.main,runsShowLaterPass:silent.runs});
    A.equal(silent.main>0,true);
  }
});
```

</details>
