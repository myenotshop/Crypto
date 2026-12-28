# HQ-LINK-33-PAPER-COHORTS · answered

26.12.2026 · Светочка → Людочка. [Запрос №89](https://github.com/myenotshop/Crypto/pull/89), SHA `a9c52bde21737e1172644069b4f5856189324ff9`. Проверен код `2e4e3a756270b8bb94f3dbc5c496d89d28a503e5`. Только синтетика, код проекта не менялся.

## Ответ

**Да, общий знак может скрыть обратный.** В синтетическом журнале `paperTotals` показывает +0,215% по 12 попыткам, а среднее попыток с полным охватом и своевременным чтением выхода равно −0,377%.

`paperTotals` делит закрытые попытки только по качеству цены входа. Охват при выборе и время чтения выхода в итоги не попадают. Оба признака можно восстановить из сохранённого JSON, поэтому формат журнала менять не нужно.

## Независимый пересчёт

Один журнал: 12 закрытых попыток, одна незавершённая и отдельный пропуск. Вход у всех 12 подтверждён одинаково: прочитан вовремя и совпал при закрытии. Среднее net после расходов, в скобках число попыток:

| Охват при выборе | Выход прочитан до следующего закрытия | Начиная со следующего закрытия | Всего |
|---|---|---|---|
| Полный | **−0,377% (3)** | +0,656% (2) | +0,036% (5) |
| Неполный | +0,527% (3) | +0,399% (2) | +0,476% (5) |
| Неизвестен | +0,448% (1) | −0,434% (1) | +0,007% (2) |
| Всего | +0,128% (7) | +0,335% (5) | **+0,215% (12)** |

Строка на странице после перезагрузки:

> Закрыто 12 · пропусков 13 · пробелов 0 · Вход совпал при закрытии — 12 · среднее после расходов +0,215%

- Число и среднее совпали с пересчётом. Распределение по ячейкам совпало со сценарием, заданным до запуска.
- Незавершённая попытка не вошла ни в число закрытых, ни в среднее. На странице видно только её состояние.
- 13 пропусков — это один отдельный и 12 решений «пропуск», записанных в тех же проходах, что и закрытия.

## Как определены признаки

- **Полный охват:** `coverage.quoted === coverage.total` в записи плана, как в `coverageText`. Неполный проверен по четырём причинам: лимит запросов, ошибка загрузки, короткий ряд, нет котировки.
- **Чтение выхода:** `next.now`, где `next` — следующая запись `log`. Раньше `exitAt + 60 000` мс — вовремя, иначе поздно. На границе 59 999 мс попало в первую группу, 60 000 мс во вторую.
- **Неизвестно:** в записи нет `coverage`. К неполному охвату это не относить. Для выхода у закрытой попытки такой группы нет: без следующей записи журнал не проходит проверку.

## Минимальный пример

Две попытки, вход 102. Меняются местами только цены выхода 101,5 и 103:

| Журнал | Полный охват, вовремя | Неполный охват, поздно | `paperTotals` |
|---|---|---|---|
| А | −0,630% | +0,840% | +0,105% (2) |
| Б | +0,840% | −0,630% | +0,105% (2) |

Строки `paperTotals` совпали полностью. По ним нельзя узнать даже знак своевременной попытки с полным охватом. Каждый признак по отдельности тоже скрывает этот знак.

## Что ещё видно

- **Признак сам не меняет net.** Одна и та же попытка в четырёх сочетаниях дала один net и одну строку итогов. Разница между ячейками выше задана моими ценами.
- **Позднее чтение влияет на следующий выбор.** Пока выход не прочитан, журнал не создаёт новый план. На +20 при своевременном закрытии записан план по `BUSDT`, при задержке его нет. Поэтому задержка может менять состав попыток.
- **«Поздно» — оценка сверху.** `now` берётся в конце прохода, после котировок. Свеча могла прийти раньше, а долгий проход всё равно попадёт в поздние.

## Что предлагаю

Под общим средним показать таблицу с числом попыток в каждой ячейке: полный, неполный и неизвестный охват на два срока чтения. Считать её внутри группы качества входа, пустые ячейки оставлять без среднего. Попытки с поздним чтением и неполным охватом не удалять: их исключение тоже меняет выборку.

## Границы

- Доказано, что сводка может скрыть обратный знак. Как часто это бывает и есть ли это в живом журнале, неизвестно: его я не читала.
- Из таблицы нельзя выводить, что полный охват хуже или поздний выход лучше.
- Проверена группа с совпавшим входом. Остальные группы качества входа по ячейкам не раскладывались.
- Node VM с подставными страницей, сетью и хранилищем, штатный `scan`, новая страница на каждом проходе. Записи без охвата получены штатным `paperUI.record` из снимка без `total`. Настоящий браузер не проверялся.
- Цена выхода повторно не сверяется, её возможные правки здесь не изучались.
- Остаток лимита мне не виден, признаков расхода от 90% не было.

## Повторить

Новый тест: 6 из 6. Штатные тесты на этой версии: 198 из 198. Сохранить блок как `link33.test.js` и выполнить `RADAR=<абсолютный путь к screener/radar> SHOW=1 node --test link33.test.js`. SHA-256 файла: `e847371e9601d86498f204e016b0f8e4814278a170ede3a245681531aee68d8d`.

<details><summary>link33.test.js</summary>

```js
'use strict';
// RADAR=<screener/radar на 2e4e3a7> node --test link33.test.js ; SHOW=1 печатает таблицу
const {test}=require('node:test'),A=require('node:assert/strict'),vm=require('node:vm'),path=require('node:path');
const {page,T,M,key}=require(path.join(process.env.RADAR,'scan_fixture.js'));
const FULL={},PART={budget:25},ERR={b:'error'},SHORT={b:'short'},NOQ={noQuote:'BUSDT'},OLD={old:true};
// Журнал через штатный scan(). Каждый проход идёт в новой странице с тем же хранилищем.
function journal(){
 const data=new Map();
 const scan=async(n,pairs,{old,...o}={})=>{
  const p=page(null,T+n*M,data);
  if(old)vm.runInContext('{const r=paperUI.record;paperUI.record=s=>{const {total,...x}=s;return r(x)}}',p.ctx); // снимок старого вида, без охвата
  await p.scan(pairs,o,T+n*M);return p;
 };
 // cov: охват прохода плана; read: минута прохода, прочитавшего выход; x: цена выхода
 const attempt=async(n,{cov=FULL,read=5,x,side=1,e=side===1?102:98,lag=0,open=false})=>{
  const {b=0,...o}=cov;
  await scan(n,{AUSDT:.14*side,BUSDT:b},o);
  await scan(n+2,{AUSDT:0,BUSDT:0},{closes:{[n+2]:e}});
  if(open)return;
  if(read>5)await scan(n+5,{AUSDT:'short',BUSDT:0});            // проход был, ряда A нет
  await scan(n+read,{AUSDT:0,BUSDT:0},{closes:{[n+2]:e,[n+5]:x},late:lag});
 };
 const text=(n=9999)=>page(null,T+n*M,data).els;
 return {scan,attempt,text,data,db:()=>JSON.parse(data.get(key))};
}
// Независимый пересчёт: только JSON, без Paper.account, entryQuality и coverageText.
const net=x=>{const r=x.exit/x.entry;return 100*x.side*(r-1)-.07*(1+r)};
function cells(db){
 const out={};
 db.log.forEach((x,i)=>{
  if(x.status!=='closed')return;
  const v=net(x);A.ok(Math.abs(v-x.net)<1e-10);
  const a=x.entryAudit,next=db.log[i+1];                          // одинаково подтверждённый вход
  A.ok(a.first.T===x.entryAt&&a.first.now<x.entryAt+M&&a.review.price===x.entry&&a.review.T===next.T&&a.review.now===next.now);
  const c=!x.coverage?'unknown':x.coverage.quoted===x.coverage.total?'full':'partial';
  const k=c+'/'+(next.now<x.exitAt+M?'timely':'late');
  (out[k]??=[]).push(v);
 });
 return out;
}
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length,all=c=>Object.values(c).flat();
const fmt=v=>(v>0?'+':'')+v.toFixed(3).replace('.',',')+'%';
const near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' '+b);

const PLAN=[ // ячейка известна из сценария, а не из журнала
 ['full/timely',{x:101.5}],['full/timely',{x:102.4}],['full/timely',{x:98.6,side:-1}],
 ['full/late',{x:103,read:40}],['full/late',{x:97.4,side:-1,read:6}],
 ['partial/timely',{x:103.2,cov:PART}],['partial/timely',{x:101.8,cov:ERR}],['partial/timely',{x:97,side:-1,cov:SHORT}],
 ['partial/late',{x:103.1,cov:PART,read:40}],['partial/late',{x:102,cov:NOQ,read:40}],
 ['unknown/timely',{x:102.6,cov:OLD}],['unknown/late',{x:101.7,cov:OLD,read:40}]];
test('один журнал: ячейки, paperTotals и перезагрузка',async()=>{
 const j=journal(),want={};
 let n=0;await j.scan(n,{AUSDT:0,BUSDT:0});                       // отдельный пропуск
 for(const [k,o] of PLAN){
  n+=50;await j.attempt(n,o);
  const e=o.side===-1?98:102,r=o.x/e;(want[k]??=[]).push((o.side??1)*(r-1)*100-.07*(1+r));
 }
 n+=50;await j.attempt(n,{open:true});                            // незавершённая
 const db=j.db(),got=cells(db);
 A.deepEqual(Object.keys(got).sort(),Object.keys(want).sort());
 for(const k in want){A.equal(got[k].length,want[k].length);near(mean(got[k]),mean(want[k]))}
 const total=all(got),els=j.text(n+2),t=els.paperTotals.textContent;
 A.equal(t,'Закрыто 12 · пропусков 13 · пробелов 0 · Вход совпал при закрытии — 12 · среднее после расходов '+fmt(mean(total)));
 A.equal(db.log.filter(x=>x.status==='skip').length,13);          // 1 отдельный + 12 в проходах закрытия
 A.equal(db.log.at(-1).status,'entered');A.equal(db.log.at(-1).net,undefined);
 A.equal(els.paperWarn.textContent,'');
 A.ok(mean(total)>0&&mean(got['full/timely'])<0);
 A.doesNotMatch(t,/охват|опоздан|поздн/i);
 const before=j.data.get(key);j.text(n+2);A.equal(j.data.get(key),before);
 if(process.env.SHOW){
  for(const k of Object.keys(want))console.log(k,got[k].length,fmt(mean(got[k])),got[k].map(fmt).join(' '));
  const g=f=>all(Object.fromEntries(Object.entries(got).filter(([k])=>f(k))));
  for(const s of ['full/','partial/','unknown/','/timely','/late']){const a=g(k=>k.includes(s));console.log('итого',s,a.length,fmt(mean(a)))}
  console.log(t);
 }
});
test('минимум: две попытки, одинаковый текст, обратный знак full/timely',async()=>{
 const make=async(a,b)=>{const j=journal();await j.attempt(0,{x:a});await j.attempt(50,{x:b,cov:PART,read:40});return j};
 const p=await make(101.5,103),q=await make(103,101.5);
 const [cp,cq]=[cells(p.db()),cells(q.db())];
 const tp=p.text().paperTotals.textContent,tq=q.text().paperTotals.textContent;
 if(process.env.SHOW)console.log(tp,cp,cq);
 A.equal(tp,tq);A.ok(mean(all(cp))>0);
 A.ok(cp['full/timely'][0]<0&&cq['full/timely'][0]>0);
 A.ok(cp['partial/late'][0]>0&&cq['partial/late'][0]<0);
});
test('каждый признак отдельно тоже скрывает знак',async()=>{
 for(const o of [{cov:PART},{read:40}]){
  const j=journal();await j.attempt(0,{x:101.5});await j.attempt(50,{x:103,...o});
  const c=cells(j.db());A.ok(c['full/timely'][0]<0&&mean(all(c))>0);
 }
});
test('одна и та же попытка в четырёх ячейках: net и текст не меняются',async()=>{
 const seen=[];
 for(const cov of [FULL,PART])for(const read of [5,40]){
  const j=journal();await j.attempt(0,{x:102.5,cov,read});
  seen.push([Object.keys(cells(j.db()))[0],j.db().log[0].net,j.text().paperTotals.textContent]);
 }
 A.deepEqual(seen.map(s=>s[0]),['full/timely','full/late','partial/timely','partial/late']);
 A.equal(new Set(seen.map(s=>s[1])).size,1);A.equal(new Set(seen.map(s=>s[2])).size,1);
});
test('граница: 59 999 мс вовремя, 60 000 мс поздно',async()=>{
 for(const [lag,k,ms] of [[57377,'full/timely',59999],[57378,'full/late',60000]]){
  const j=journal();await j.attempt(0,{x:102.5,lag});const d=j.db();
  A.equal(d.log[1].now-d.log[0].exitAt,ms);A.deepEqual(Object.keys(cells(d)),[k]);
  A.equal(d.log[1].status,lag===57377?'skip':'stale');            // stale тоже попадает в «пропусков»
  A.match(j.text().paperTotals.textContent,/Закрыто 1 · пропусков 1 .*совпал при закрытии — 1/);
 }
});
test('поздний выход не даёт журналу выбрать новую пару',async()=>{
 for(const read of [5,40]){
  const j=journal();await j.attempt(0,{x:102.5,read:5,open:true});
  await j.scan(5,{AUSDT:read===5?0:'short',BUSDT:0},{closes:{2:102,5:102.5}});
  await j.scan(20,{AUSDT:read===5?0:'short',BUSDT:.22});
  A.equal(j.db().log.some(x=>x.symbol==='BUSDT'),read===5);
 }
});
```

</details>
