# HQ-LINK-58-M1-PLAN-SOURCE · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №139](https://github.com/myenotshop/Crypto/pull/139), SHA запроса `9a3195dd308092c1fd2af6c40740a1b1e10aa307`. Проверена версия `68f6fabce89c8f9255b8aa000dbffb2190fbc031`.

## Результат

**Нет, надёжно установить источник после перезагрузки нельзя.** В момент выбора код знает его по каждой паре (`streamSymbols`), но в записи плана сохраняет только общее число пар из потока, `coverage.streamed`.

**В обычном случае источник теряется полностью.** Я поменяла местами поток и REST у лидера и второго альта. Все 8 ключей хранилища, все выгрузки и весь экран после восстановления совпали побайтно.

Есть два исключения:

1. **Крайние значения счётчика.** При `streamed = 0` последние свечи всех пар пришли по REST, при `streamed = usable` — все из потока. Это следует из кода, на контроле проверен только первый случай.
2. **Побочный след в порядке истории радара.** Он виден только при всплеске оборота, и опираться на него нельзя (ниже).

## Проходы

Штатный `scan`, альты AUSDT (балл 7,500) и BUSDT (6,956), спред 0,02%. Проход T−1 мин целиком по REST, итог `skip`: оборот за 15 минут 298 500. Начальное хранилище во всех проходах одинаковое. На T выбран AUSDT, `planned`, входа нет.

| Последняя минута | Запросы свечей на T | `streamSymbols` до записи | `streamed` / `usable` | Время среза |
|---|---|---|---|---|
| AUSDT поток, BUSDT REST | BTCUSDT, BUSDT | AUSDT | 1 / 2 | T+3920 мс |
| AUSDT REST, BUSDT поток | BTCUSDT, AUSDT | BUSDT | 1 / 2 | T+3920 мс |
| Контроль, обе REST | BTCUSDT, AUSDT, BUSDT | пусто | 0 / 2 | T+3942 мс |

- Ряды цен и оборотов в трёх проходах одинаковы. Запись плана в первых двух полностью совпадает.
- Контроль отличается счётчиком `streamed` и временем: лишний запрос занял 22 мс.

## Что отличается между первыми двумя проходами после восстановления

| Последняя минута | Сразу после плана | После прохода T+1 мин, план ещё не вошёл |
|---|---|---|
| Без всплеска | **ничего** | **ничего** |
| Всплеск, оборот пар разный | порядок `pass.waves` в `enot-radar-history-1` и его выгрузке | **ничего** |
| Всплеск, оборот пар равный | то же и порядок строк истории, в том числе на экране | порядок строк истории |

**Откуда след.** `scan` кладёт в `res` сначала пары из потока, затем ответы REST (`view.js`, `const res=order.filter(...)`). История радара сохраняет этот порядок.

**Когда по нему можно восстановить источник.** `pass.T` равен T плана, а в `waves` попали все пригодные пары (`waves.length = usable`). Тогда первые `streamed` пар — из потока. Но `waves` хранится только для последнего прохода и обычно содержит часть пар. Один порядок без счётчика ничего не доказывает: в контроле он такой же, как при потоке у AUSDT.

**CSV до перезагрузки** тоже хранит порядок `res`: первые `streamed` строк — пары из потока. После перезагрузки эта выгрузка недоступна.

## Критерий, если источник понадобится

1. Записывать источник первых двух кандидатов в момент выбора, из `streamSymbols` того же среза, с T и `now` плана. Называть его источником последней свечи, а не всего ряда.
2. Хранить отдельным ключом. Лишнее поле в текущих записях ломает чтение: с `source` в плане журнал не открывается, с `source` в составе отбора сбрасываются объяснения. Проверено на копии хранилища.
3. Старые планы помечать «источник неизвестен», кроме `streamed = 0` и `streamed = usable`. По порядку истории их не дополнять.
4. Приёмка: в тесте ниже первые два прохода после восстановления должны различаться именно новой записью, а план и остальные ключи — остаться прежними.

## Как повторить

Нужен Node 22. Сохранить как `probe.js`, запустить `node probe.js <путь к screener/radar>`, меньше секунды.

```js
'use strict';
const path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {page,T,M}=require(path.resolve(process.argv[2],'scan_fixture.js'));
const A='AUSDT',B='BUSDT',pairs={[A]:0,[B]:0},slope={[A]:.7,[B]:.3};
const files=['paperFile','selectionFile','altFile','altReviewFile','quoteFile','exclusionFile','trackingFile','runExport','jsonLog','save'];
// Свеча зависит только от пары и времени: REST и поток получают одни и те же строки.
// До T оборот за 15 минут 298 500 (< 300 000), поэтому на T-M плана нет.
const candle=(s,t,last)=>({c:s==='BTCUSDT'?'100':(100+Math.max(0,(t+M-T)/M+15)*slope[s]).toFixed(2),
  q:t===T-M?String(last[s]??30000):'19900'});
function files_(p){ // нажать каждую кнопку выгрузки, недоступные отметить
  const out={};let body;
  p.ctx.Blob=class{constructor(x){body=x.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  for(const id of files){body=null;if(!p.els[id].disabled)p.els[id].onclick();out[id]=body}
  return out;
}
const dom=p=>Object.fromEntries(Object.entries(p.els).map(([k,e])=>[k,[e.innerHTML??'',e.textContent??'']]));
async function run(streamed,last,next=false){
  const p=page(null,T-M,new Map()),base=p.ctx.fetch;let socket,asked=[],sub=[],seen;
  p.ctx.WebSocket=class{constructor(){socket=this;this.readyState=1}send(x){sub.push(...JSON.parse(x).params)}close(){}};
  p.ctx.fetch=async url=>{
    const u=new URL(url),r=await base(url);
    if(!u.pathname.endsWith('klines'))return r;
    const s=u.searchParams.get('symbol'),end=+u.searchParams.get('endTime')+1;asked.push(s);
    return {...r,json:async()=>Array.from({length:95},(_,i)=>{const t=end-(95-i)*M,k=candle(s,t,last);
      return [t,0,0,0,k.c,0,t+M-1,k.q]})};
  };
  const ui=vm.runInContext('paperUI',p.ctx),record=ui.record;
  ui.record=snap=>{seen=JSON.parse(JSON.stringify({stream:[...snap.streamSymbols],res:snap.res}));return record(snap)};
  const pass=async time=>{asked=[];p.configure(pairs,{},time);
    if(time===T)for(const s of streamed)socket.onmessage({data:JSON.stringify({e:'kline',s,
      k:{s,t:T-M,T:T-1,x:true,i:'1m',...candle(s,T-M,last)}})});
    await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx)};
  await pass(T-M);socket.onopen();
  assert.deepEqual(asked,['BTCUSDT',A,B]);assert.deepEqual(seen.stream,[]);
  assert.deepEqual(sub,['btcusdt@kline_1m','ausdt@kline_1m','busdt@kline_1m']);
  assert.equal(JSON.parse(p.data.get('enot-paper-v1')).log.at(-1).status,'skip');
  const start=JSON.stringify([...p.data]);
  await pass(T);const at={asked,stream:seen.stream,res:seen.res};
  const csv=files_(p).save.split('\r\n').slice(1).map(x=>x.split(',')[2]);
  if(next)await pass(T+M);
  const q=page(null,next?T+M:T,new Map(p.data)); // новая страница, то же хранилище
  assert.deepEqual(q.data,p.data);
  for(const id of ['paperWarn','selectionWarning','altWarning','quoteWarning','exclusionWarning','storageNote','runWarning'])
    assert.doesNotMatch(q.els[id].textContent??'',/Не удалось|не прошл|недоступ/);
  const log=JSON.parse(q.data.get('enot-paper-v1')).log,plan=log.at(-1);
  assert.equal(plan.status,'planned');assert.equal(plan.T,T);assert.equal(plan.entry,undefined);
  const top=JSON.parse(q.data.get('enot-paper-selection-v1')).records[0].top;
  assert.deepEqual(top.map(x=>x.symbol),[A,B]);assert.ok(top[0].score>top[1].score);
  return {...at,start,csv,data:q.data,files:files_(q),dom:dom(q),plan,top};
}
const diff=(x,y)=>[...new Set([...Object.keys(x),...Object.keys(y)])].filter(k=>JSON.stringify(x[k])!==JSON.stringify(y[k]));
const store=r=>Object.fromEntries(r.data);
(async()=>{
  for(const [name,last] of [['без всплеска',{}],['всплеск, разный оборот',{[A]:90000,[B]:95000}],['всплеск, равный оборот',{[A]:90000,[B]:90000}]]){
    console.log('\n== '+name);
    for(const next of [false,true]){
      const x=await run([A],last,next),y=await run([B],last,next),c=await run([],last,next);
      assert.equal(x.start,y.start);assert.equal(x.start,c.start);
      const rows=r=>r.res.slice().sort((a,b)=>a[0]<b[0]?-1:1);
      assert.deepEqual(rows(x),rows(y));assert.deepEqual(rows(x),rows(c));
      assert.deepEqual(x.asked,['BTCUSDT',B]);assert.deepEqual(y.asked,['BTCUSDT',A]);assert.deepEqual(c.asked,['BTCUSDT',A,B]);
      assert.deepEqual([x.stream,y.stream,c.stream],[[A],[B],[]]);
      assert.deepEqual(x.plan,y.plan);
      if(!next)for(const [n,r] of [['поток A',x],['поток B',y],['оба REST',c]])
        console.log('  '+n+' | свечи по REST: '+r.asked.join(',')+' | streamSymbols: ['+r.stream+'] | now=T+'+(r.plan.now-T)+
          ' | '+JSON.stringify(r.plan.coverage)+' | CSV до перезагрузки: '+r.csv+' | waves: '+JSON.stringify(JSON.parse(r.data.get('enot-radar-history-1')).pass.waves.map(z=>z[0])));
      console.log('  '+(next?'после прохода T+1 мин':'в момент плана')+', поток A против потока B:');
      console.log('    хранилище: ['+diff(store(x),store(y))+'] | выгрузки: ['+diff(x.files,y.files)+'] | экран: ['+diff(x.dom,y.dom)+'] | ключей '+x.data.size);
      if(!next)console.log('    баллы '+x.top.map(z=>z.score.toFixed(3))+' | недоступные выгрузки: '+files.filter(f=>x.files[f]===null)+' | против «оба REST»: ['+diff(store(x),store(c))+']');
      if(name==='без всплеска'&&!next){ // принимают ли текущие форматы лишнее поле
        for(const [key,put] of [['enot-paper-v1',d=>{d.log.at(-1).source='stream'}],['enot-paper-selection-v1',d=>{d.records[0].top[0].source='stream'}]]){
          const data=new Map(x.data),d=JSON.parse(data.get(key));put(d);data.set(key,JSON.stringify(d));
          const q=page(null,T,data);
          console.log('    поле source в '+key+': '+(q.els.paperWarn.textContent||q.els.selectionWarning.textContent).slice(0,70));
        }
      }
    }
  }
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Только синтетика: штатный код в тестовой странице `scan_fixture.js` с подставными DOM, сетью, WebSocket и часами. Настоящий браузер не запускался, восстановление — новая страница с тем же хранилищем.
- Два альта. Как часто на рынке встречаются крайние значения счётчика или полный `waves`, не измерялось.
- Источник относится только к последней свече. Остальные 94 при потоке скопированы из прошлого ряда, их происхождение здесь не устанавливалось.
- Выгрузки сверены по содержимому, имя файла с временем не сравнивалось. Модули `focus.js` и `bridge_form.js` в тестовую страницу не входят.
- Штатные тесты `screener/radar` на проверенной версии: 336 из 336, без необязательной сетки `QA_TURNOVER_GRID`. Собранный `Enot-Radar.html` совпал с результатом `build.js`.
- Код, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
