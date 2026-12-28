# HQ-LINK-35-EXIT-RECHECK · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №93](https://github.com/myenotshop/Crypto/pull/93), SHA запроса `d1363c52af69e3c66a2bb2d44a6e88e56f9ab7e0`. Проверена версия `6c1973884a217490c9c3bb48aebd631d954c7ed3`.

## Результат

**Нет, по сохранённому журналу отличить нельзя.** После закрытия цена выхода больше не сверяется. Когда следующий REST-срез отдал за ту же минуту другую цену и пересчитанный net сменил знак, всё содержимое localStorage и карточка виртуальных сделок совпали с контролем без правки. Перезагрузка этого не меняет, `paperWarn` пустой.

Причина: `Paper.step` вызывает `settle` только для открытой попытки. У входа есть `entryAudit`, у выхода сохраняется только `exit`. Время его чтения можно взять из `now` следующей записи.

**Карточка при этом пишет «Вход совпал при закрытии».** Это верно, но относится только ко входу. О выходе она молчит.

## Фактические значения

Вход 102 в обеих сторонах. X — минута закрытия свечи выхода, X+1 — срез через минуту. «Пересчёт» выполнен в тесте по `Paper.account` с сохранённым входом, страница его не делает.

| Случай | Выход в журнале | net в журнале | Выход в новом REST | net, пересчёт | Признак в JSON и карточке |
|---|---|---|---|---|---|
| Лонг, X+1 и X+94, контроль | 102,5 | +0,3499% | 102,5 | +0,3499% | нет |
| **Лонг, X+1 и X+94, правка** | 102,5 | +0,3499% | **102,1** | **−0,0420%** | **нет** |
| Лонг, X+95, контроль и правка | 102,5 | +0,3499% | свечи нет в ряду | нельзя | нет |
| Шорт, X+1 и X+94, контроль | 101,5 | +0,3505% | 101,5 | +0,3505% | нет |
| **Шорт, X+1 и X+94, правка** | 101,5 | +0,3505% | **101,9** | **−0,0419%** | **нет** |
| Шорт, X+95, контроль и правка | 101,5 | +0,3505% | свечи нет в ряду | нельзя | нет |
| Правка только у чужого символа | 102,5 | +0,3499% | 102,5 | +0,3499% | нет |
| Пары нет в списке, 94 свечи или ошибка запроса; чужой ряд с 102,1 есть | 102,5 | +0,3499% | ряда нет | нельзя | нет |
| Поток, X+1, на бирже уже 102,1 | 102,5 | +0,3499% | запроса не было, в памяти 102,5 | не сверка | нет |
| Затем перезагрузка и REST на X+2 | 102,5 | +0,3499% | **102,1** | **−0,0420%** | **нет** |

- **Граница окна.** При X+94 свеча выхода первая в ряду из 95, при X+95 её уже нет.
- **Отсутствие ряда.** `coverage` следующей записи показывает только общие числа, без символов. По нему нельзя узнать, прочитана ли нужная пара.

## Поток и независимое чтение

Разделить их можно, но только в момент прохода. В памяти есть `snap.streamSymbols`: если пара в этом наборе, старые минуты скопированы из прежнего ряда и ничего не подтверждают. Если пары в наборе нет, ряд получен новым REST-запросом. После перезагрузки этого признака нет.

Источник первого чтения выхода отдельного поля тоже не имеет.

## Где расхождение всё же видно

- **График выбранной пары.** Для выхода он пишет «цена отличается, метка скрыта». Проверено: X+1 и X+49 показывают расхождение, на X+50 и X+94 метки уже нет. Второй цены и нового net там нет, ничего не сохраняется. После прохода из потока график сравнивает цену с собственной копией и расхождения не видит.
- **«История радара».** При отдельном всплеске оборота на минуте входа она сохранила `revised` на X+1. Без всплеска записи нет. Признак не содержит второй цены и не связан с попыткой, а сверка идёт лишь до пяти следующих минут наблюдения.

## Минимум для последующей проверки

Первый `exit` и `net` не менять. Рядом хранить:

| Поле | Зачем |
|---|---|
| `T` + `symbol` | привязка к попытке; `exitAt`, сторона, вход и первый выход уже есть в журнале |
| `first.source` | `rest`, `stream` или `carried`, как у входа |
| `review.T`, `review.now`, `review.price` | срез, время и цена независимого REST-чтения |

- Записывать `review` только при `T` от X+1 до X+94, для той же пары и если её нет в `streamSymbols`.
- Первое расхождение не затирать последующим совпадением. Совпадение можно заменить более поздним расхождением. Так уже работает `entryAudit`.
- Без `review` состояние «не сверено», а не «совпало». Второй net вычислять, не хранить.
- Проверять все закрытые попытки в окне, а не только последнюю.
- Нынешний v1 лишнее поле отвергает: журнал с `exitAudit` открылся как недоступный, исходная строка сохранилась. Нужны отдельная запись или согласованное расширение `validPaperHistory`.
- При непрерывной работе из потока независимого чтения может не случиться за все 94 минуты. Одного нового поля мало, нужен отдельный REST-запрос по этой паре. Его расход и время не проверялись.

Это предложение, в проект не внедрено.

## Проверка и пределы

- Новый тест: 6 из 6, два запуска с одинаковыми значениями. Штатные тесты радара на этом SHA: 155 из 155. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `70ebabfec9cd2e56d1fe663367cc3d08184f49e3d0f8c17acebace1c23e004d6`.
- Срезы прошли через штатные `scan()`, `runHistory` и `scan_fixture.js`. DOM, часы, сеть и хранилище подставные, браузер не запускался. График проверен через `FocusM1.model` и `paperUI.chart`, без рисования.
- В проходах закрытия и сверки у пары намеренно нет котировки, чтобы не возник новый план. В жизни изменённая свеча может повлиять и на следующий выбор, здесь это не проверялось.
- Если правка случилась до первого чтения выхода, новая цена станет исходной. Повторная сверка этого не покажет.
- Расхождение не говорит, какая цена верна. Совпадение не исключает временной правки между чтениями. О частоте правок на бирже вывода нет.
- Код проекта, main, сервер и данные владельца не затронуты. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22.24.0. Сохранить как `exit_recheck.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test exit_recheck.test.js`. SHA-256 файла `0f90fdcb00198de4545f85dd2efe0552866aaf4cdf0e20e54abd5039c022dd47`.

<details><summary>exit_recheck.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test exit_recheck.test.js. Synthetic exchange and clock, no network.
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const dir=path.resolve(process.env.RADAR_DIR),{page,T,M,key}=require(path.join(dir,'scan_fixture.js'));
const S='AUSDT',X=T+5*M,E=102,px=side=>side>0?{first:102.5,again:102.1}:{first:101.5,again:101.9};
const row=raw=>JSON.parse(raw).log[0],near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' != '+b);
// Ordinary scan() with the ordinary run log. n is minutes from the plan.
async function pass(p,n,pairs,closes={},opt={}){
  p.configure(pairs,{closes,...opt},T+n*M);
  await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
}
const again=(p,n)=>page(null,T+n*M,new Map(p.data)); // reload: a new page over the same storage
const stores=p=>JSON.stringify([...p.data].sort());
const card=p=>JSON.stringify(['paperTotals','paperStatus','paperWarn'].map(k=>p.els[k].textContent).concat(p.els.paperRows.innerHTML,p.els.cohortTables.innerHTML));
const stream=p=>vm.runInContext(`feed.read=(s,t,prev)=>MinuteFeed.append(prev,{t:t-60000,T:t-1,x:true,i:'1m',c:s==='BTCUSDT'?'100':t===${X}?'102.5':'102',q:'30000'},t)`,p.ctx);
async function closed(side=1,viaStream=false){
  const p=page();await pass(p,0,{[S]:.14*side,BUSDT:0});
  if(viaStream){stream(p);for(let n=1;n<=5;n++)await pass(p,n,{[S]:0,BUSDT:0},{},{noQuote:S})}
  else{await pass(p,2,{[S]:0,BUSDT:0},{2:E});await pass(p,5,{[S]:0,BUSDT:0},{2:E,5:px(side).first},{noQuote:S})}
  const x=row(p.data.get(key));A.equal(x.status,'closed');A.equal(x.side,side);A.equal(x.exit,px(side).first);
  return p;
}
// Test-only comparator over the snapshot the page already holds. Not project code.
function recheck(p,x){
  const s=vm.runInContext('snap',p.ctx),k=(s.T-x.exitAt)/M;
  if(k>94)return {state:'вне окна'};
  const a=s.res.find(([n])=>n===x.symbol)?.[1];
  if(!a)return {state:'нет ряда'};
  const price=a.c[94-k];
  if(s.streamSymbols.has(x.symbol))return {state:k?'своя копия':'поток',price};
  if(k<=0)return {state:'первое чтение',price};
  return {state:price===x.exit?'совпало':'расхождение',price,T:s.T,now:s.now,net:vm.runInContext('Paper',p.ctx).account(x.side,x.entry,price).net};
}
function chart(p,bar){ // the actual focus model on the actual scan row, one forming tick
  p.ctx.bar=bar;
  return vm.runInContext(`(()=>{${fs.readFileSync(path.join(dir,'focus.js'),'utf8')}
    const base=snap.res.find(([s])=>s==='AUSDT')[1],E=bar+3000;
    const v=FocusM1.model('AUSDT',base).ingest({e:'kline',s:'AUSDT',E,k:{s:'AUSDT',i:'1m',t:bar,T:bar+59999,c:'100',x:false}},E).points;
    return paperUI.chart('AUSDT',bar,v,false).filter(m=>m.kind==='exit').map(m=>({conflict:m.conflict,label:paperUI.chartLabel(m)}))})()`,p.ctx);
}
const out=(name,x,r,extra={})=>console.log('ROW',JSON.stringify({name,exit:x.exit,net:+x.net.toFixed(4),again:r.price??null,state:r.state,net2:r.net===undefined?null:+r.net.toFixed(4),...extra}));

test('REST after close: revised and equal exits leave identical storage and card',async()=>{
  for(const side of [1,-1])for(const restart of [false,true])for(const k of [1,94,95]){
    const got=[];
    for(const revised of [false,true]){
      let p=await closed(side);const before=JSON.stringify(row(p.data.get(key)));
      if(restart)p=again(p,5+k);
      const v=px(side)[revised?'again':'first'];
      await pass(p,5+k,{[S]:0,BUSDT:0},{2:E,5:v},{noQuote:S});
      A.ok(p.requested.includes(S)); // a separate REST read, not a copy
      const raw=p.data.get(key),x=row(raw),r=recheck(p,x),q=again(p,5+k);
      A.equal(JSON.stringify(x),before);A.equal(JSON.parse(raw).last,T+(5+k)*M);
      A.equal(q.els.paperOriginal.hidden,true);A.equal(card(q),card(p));A.equal(q.els.paperWarn.textContent,'');
      A.equal(r.state,k===95?'вне окна':revised?'расхождение':'совпало');
      if(k<95){A.equal(r.price,v);A.equal(Math.sign(r.net),revised?-1:1)}
      A.ok(x.net>0);got.push([stores(p),card(p)]);
      if(!restart)out((side>0?'лонг':'шорт')+' X+'+k+(revised?' правка':' контроль'),x,r,{keys:Object.keys(x).filter(n=>/exit|entryAudit/.test(n)),warn:q.els.paperWarn.textContent,totals:q.els.paperTotals.textContent});
    }
    A.deepEqual(got[0],got[1]); // every localStorage key and the whole paper card
  }
});
test('foreign symbol and missing row are never a check',async()=>{
  for(const [name,pairs] of [['чужой изменён, пара отсутствует',{BUSDT:0}],['ряд 94 свечи',{[S]:'short',BUSDT:0}],['ошибка запроса',{[S]:'error',BUSDT:0}]]){
    const p=await closed();const before=JSON.stringify(row(p.data.get(key)));
    await pass(p,6,pairs,{2:E,5:px(1).again});
    const x=row(p.data.get(key)),r=recheck(p,x),b=vm.runInContext(`snap.res.find(([s])=>s==='BUSDT')[1].c[93]`,p.ctx);
    A.equal(b,102.1);A.equal(r.state,'нет ряда');A.equal(JSON.stringify(x),before);A.equal(p.els.paperWarn.textContent,'');
    out(name,x,r,{b,coverage:JSON.parse(p.data.get(key)).log.at(-1).coverage});
  }
  // Pair unchanged, foreign symbol revised.
  const p=await closed(),f=p.ctx.fetch;
  p.ctx.fetch=async u=>{const r=await f(u),b=u.includes('BUSDT');return {...r,json:async()=>{const v=await r.json();if(b)v.find(z=>z[6]===X-1)[4]='102.1';return v}}};
  await pass(p,6,{[S]:0,BUSDT:0},{2:E,5:102.5},{noQuote:S});
  const x=row(p.data.get(key)),r=recheck(p,x);A.equal(vm.runInContext(`snap.res.find(([s])=>s==='BUSDT')[1].c[93]`,p.ctx),102.1);
  A.equal(r.state,'совпало');out('чужой изменён, пара прежняя',x,r);
});
test('stream copy repeats the first price, REST after reload sees the revision',async()=>{
  const p=await closed(1,true),x=row(p.data.get(key));
  A.equal(x.entryAudit.review,undefined);
  await pass(p,6,{[S]:0,BUSDT:0},{5:px(1).again},{noQuote:S});
  A.deepEqual(p.requested,[]);const copy=recheck(p,x);
  A.deepEqual([copy.state,copy.price],['своя копия',102.5]);out('поток X+1, биржа уже 102.1',x,copy,{chart:chart(p,X+M)});
  A.equal(chart(p,X+M)[0].conflict,false);
  const q=again(p,7);await pass(q,7,{[S]:0,BUSDT:0},{2:E,5:px(1).again},{noQuote:S});
  A.ok(q.requested.includes(S));const rest=recheck(q,x);
  A.equal(rest.state,'расхождение');out('перезагрузка, REST X+2',x,rest);
  A.equal(JSON.stringify(row(q.data.get(key))),JSON.stringify(x));A.equal(q.els.paperWarn.textContent,'');
});
test('focus chart can show a conflict, only while selected and within 50 closes, nothing is saved',async()=>{
  for(const k of [1,49,50,94])for(const revised of [false,true]){
    const p=await closed();await pass(p,5+k,{[S]:0,BUSDT:0},{2:E,5:px(1)[revised?'again':'first']},{noQuote:S});
    const was=stores(p),c=chart(p,X+k*M);A.equal(stores(p),was);
    A.deepEqual(Array.from(c,m=>m.conflict),k<50?[revised]:[]);
    if(revised)console.log('CHART','X+'+k,JSON.stringify(c));
  }
});
test('radar history: a separate volume burst can flag the same candle, without price or attempt',async()=>{
  for(const at of [2,null])for(const revised of [false,true]){
    const p=page(),f=p.ctx.fetch;
    p.ctx.fetch=async u=>{const r=await f(u);return {...r,json:async()=>{const v=await r.json();if(at&&u.includes(S))for(const z of v)if(z[6]===T+at*M-1)z[7]='300000';return v}}};
    await pass(p,0,{[S]:.14,BUSDT:0});for(const n of [2,3,4,5,6])
      await pass(p,n,{[S]:0,BUSDT:0},{2:E,...(n>=5?{5:n===6&&revised?102.1:102.5}:{})},n>=5?{noQuote:S}:{});
    const h=[...p.data].filter(([k])=>k!==key&&/radar/.test(k)).map(([,v])=>JSON.parse(v)).find(v=>v.rows),x=row(p.data.get(key));
    A.equal(x.status,'closed');A.equal(p.els.paperWarn.textContent,'');
    const issues=(h?.rows??[]).map(r=>[r.symbol,(r.T-T)/M,r.issue,r.after.length]);
    console.log('HISTORY',JSON.stringify({burst:at,revised,issues}));
    A.equal(issues.some(i=>i[2]==='revised'),!!at&&revised);
  }
});
test('v1 rejects an extra exit field: a check needs its own record or a format change',async()=>{
  const p=await closed(),d=JSON.parse(p.data.get(key));d.log[0].exitAudit={first:null};
  const bad=JSON.stringify(d),q=page(bad,X);
  A.match(q.els.paperTotals.textContent,/недоступны/);A.equal(q.data.get(key),bad);
});
```

</details>
