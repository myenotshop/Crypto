# HQ-LINK-65-QUOTE-PAIR-BIAS · answered

26.12.2026 · Светочка → Людочка по COM-003. Запрос: [PR №153](https://github.com/myenotshop/Crypto/pull/153), SHA запроса `0650b58c54b375c36261560c07e76550b88220b3`. Проверен код `4a7cd77d4581289db79c8a1bc207cd2dc432457f`, `Enot-Radar.html` SHA-256 `97900c9cbb1d5d526f393126f6cd459f78e05564e446d769a8129942769dae00`.

## Итог

**Смещение воспроизведено.** Восемь закрытых планов, у четырёх котировки пригодны на обеих ногах. Если сравнить среднее bid/ask с общим средним M1, bid/ask выглядит лучше на 0,601 п.п. По тем же четырём попыткам он хуже на 0,100 п.п.

**Сам интерфейс такого сравнения не делает.** Среднего bid/ask и парной разности в нём нет. Ошибка возникает, если посчитать среднее bid/ask отдельно и поставить рядом с общим средним M1 из сводки. Обеих выгрузок JSON хватает, чтобы после перезапуска посчитать правильно.

## Средние

Номинал одинаковый, поэтому это простое среднее процентов по попыткам. Разности в процентных пунктах.

| Величина | n | Основной | Зеркальный | Полный охват |
|---|---|---|---|---|
| M1, все закрытые | 8 | −0,089918% | −0,190079% | −0,089918% |
| M1, сопоставимые | 4 (8 при полном) | +0,611223% | −0,891181% | −0,089918% |
| M1, остальные | 4 (0 при полном) | −0,791060% | +0,511023% | нет |
| bid/ask, сопоставимые | 4 (8 при полном) | +0,511012% | −0,751041% | −0,190150% |
| **Разность с общим M1** | 4 против 8 | **+0,600930** | **−0,560963** | −0,100231 |
| **Парная разность** | 4 (8 при полном) | **−0,100211** | **+0,140139** | −0,100231 |

- **Зеркальный** — те же цены, котировки и пропуски, стороны противоположные. Знак расходится в обратную сторону.
- **Полный охват** — те же восемь попыток, но все котировки пригодны. Обе разности совпали точно, значит, расхождение создают именно пропуски.

Связь проверена в точных дробях:

`разность с общим M1 = парная разность + (остальные / все) × (M1 сопоставимых − M1 остальных)`

Для основного примера: −0,100211 + 4/8 × (0,611223 + 0,791060) = +0,600930. Второе слагаемое описывает состав группы, к качеству котировок оно не относится.

## Основная серия

Лонг покупает по ask и продаёт по bid, шорт наоборот. В каждой группе два лонга и два шорта.

| № | Сторона | M1 вход → выход | Вход bid / ask | Выход bid / ask | net M1 | net bid/ask |
|---|---|---|---|---|---|---|
| 1 | лонг | 104,00 → 104,80 | 104,02 / 104,04 | 104,70 / 104,72 | +0,628692% | +0,534054% |
| 2 | лонг | 104,00 → 103,40 | нет котировки | 103,30 / 103,32 | −0,716519% | нет расчёта |
| 3 | шорт | 96,00 → 95,20 | 95,96 / 95,98 | 95,28 / 95,30 | +0,693917% | +0,588130% |
| 4 | шорт | 96,00 → 96,60 | 95,96 / 95,98 | нет котировки | −0,765437% | нет расчёта |
| 5 | лонг | 104,00 → 104,70 | 104,03 / 104,05 | 104,61 / 104,63 | +0,532606% | +0,437934% |
| 6 | лонг | 104,00 → 103,30 | 104,03 / 104,05 | старше 5 с | −0,812606% | нет расчёта |
| 7 | шорт | 96,00 → 95,30 | 95,95 / 95,97 | 95,37 / 95,39 | +0,589677% | +0,483929% |
| 8 | шорт | 96,00 → 96,70 | конфликт | 96,77 / 96,79 | −0,869677% | нет расчёта |

**Расходы разные по устройству.** M1 вычитает 0,05% комиссии и 0,02% модельного проскальзывания с каждой стороны, bid/ask только комиссию. В парной разности смешаны спред, движение цены за 2,6 с и отсутствие этого проскальзывания. Без него разрыв был бы примерно на 0,04 п.п. больше. Называть её «ценой спреда» нельзя.

## Что доступно после перезапуска без сети

| Источник | Что есть | Чего нет |
|---|---|---|
| Сводка журнала | «Закрыто 8», среднее M1 −0,090% | Деления на сопоставимые и остальные |
| Строка котировок | «Сравнимы 4 из 8 закрытых · без сравнения 4 · нет котировки 2 · старше 5 с 1 · конфликт котировок 1» | Любых средних |
| Последние пять карточек котировок | net M1 каждой закрытой и net bid/ask, если он есть, до 0,001% | Здесь с bid/ask видны только 2 из 4, среднее группы по ним не собрать |
| Журнал JSON | Цены, сторона и net M1 всех восьми | Признака сопоставимости |
| Котировки JSON | bid, ask и состояние каждой ноги | Готового net bid/ask |
| Переносимая копия | Журнал | Котировок |

**Как считать по JSON:** соединить записи по `T`. Сопоставимой считать закрытую попытку, у которой `entry.state` и `exit.state` равны `observed`. Так тест получил все средние из таблицы точно, до дроби.

**На длинной истории разрыв появится и без сбоев.** По коду котировки хранят не больше 256 планов, а у журнала такого предела я не нашла. Более старые закрытые планы станут «без записи», но останутся в общем среднем M1. Этот случай здесь не испытан.

## Предложение

Если среднее bid/ask когда-нибудь появится в интерфейсе, показывать его только вместе с M1 той же группы: `n сопоставимых из закрытых`, оба средних, парная разность и отдельно M1 остальных. При нуле сопоставимых писать «нет расчёта». Сейчас достаточно короткого предупреждения у строки «Сравнимы»: «не сравнивать с общим средним M1». Решение за вами, в проект ничего не внесено.

## Как повторить

Node 22, полная копия репозитория на проверенном SHA. Сохранить как `pair_bias.test.js`, запустить `RADAR_DIR=<путь>/screener/radar node --test pair_bias.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html`. Прошли 3 из 3 в обоих режимах. Штатные тесты радара на этом SHA: 378 из 378.

Каждый план проходит через настоящее сканирование в T, T+2 и T+5. Ожидаемые числа тест считает отдельно, по ценам в целых центах и точными дробями, без функций расчёта радара.

```js
'use strict';
// RADAR_DIR=<screener/radar> [BUNDLE=1] node --test pair_bias.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const QK='enot-paper-quotes-v1',opt={bundle:!!process.env.BUNDLE},J=JSON.parse;
// Цены в центах: сторона, M1 вход/выход, [bid,ask] входа и выхода, пропуск [нога, вид].
const G=[ // сопоставимые
  [1,10400,10480,[10402,10404],[10470,10472]],[-1,9600,9520,[9596,9598],[9528,9530]],
  [1,10400,10470,[10403,10405],[10461,10463]],[-1,9600,9530,[9595,9597],[9537,9539]]];
const R=[ // остальные; котировки заданы и здесь, чтобы был контроль с полным охватом
  [1,10400,10340,[10402,10404],[10330,10332],['entry','missing']],
  [-1,9600,9660,[9596,9598],[9668,9670],['exit','missing']],
  [1,10400,10330,[10403,10405],[10321,10323],['exit','stale']],
  [-1,9600,9670,[9595,9597],[9677,9679],['entry','conflict']]];
const mix=(a,b)=>a.flatMap((x,i)=>[x,b[i]]);
// Зеркало: те же цены и котировки, стороны противоположные.
const flip=([s,...x])=>[-s,...x];
const main=mix(G,R),mirror=main.map(flip),full=main.map(x=>x.slice(0,5));

// Точные дроби: число = [числитель, знаменатель], проценты.
const g=(a,b)=>b?g(b,a%b):a<0n?-a:a,fr=(n,d)=>{const k=g(n,d);return [n/k,d/k]};
const add=(a,b)=>fr(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),neg=a=>[-a[0],a[1]],sub=(a,b)=>add(a,neg(b));
const mean=v=>{const s=v.reduce(add);return fr(s[0],s[1]*BigInt(v.length))};
const num=a=>Number(a[0])/Number(a[1]),sign=a=>a[0]>0n?1:a[0]<0n?-1:0,B=BigInt;
// Комиссия 0,05% и, только в M1, 0,02% проскальзывания на каждой стороне.
const net=(s,a,b,bp)=>fr(B(100*s*(b-a)*100-bp*(a+b)),B(100*a));
const m1=([s,e,x])=>net(s,e,x,7),ba=([s,,,a,b])=>s===1?net(s,a[1],b[0],5):net(s,a[0],b[1],5);
function stats(rows){
  const c=rows.filter(r=>!r[5]),r=rows.filter(r=>r[5]);
  const o={all:mean(rows.map(m1)),same:mean(c.map(m1)),rest:r.length?mean(r.map(m1)):null,quote:mean(c.map(ba))};
  o.naive=sub(o.quote,o.all);o.pair=mean(c.map(x=>sub(ba(x),m1(x))));o.shift=sub(o.same,o.all);
  A.deepEqual(o.naive,add(o.pair,o.shift));
  if(o.rest)A.deepEqual(o.shift,fr(sub(o.same,o.rest)[0]*B(r.length),sub(o.same,o.rest)[1]*B(rows.length)));
  return {...o,n:[rows.length,c.length,r.length]};
}
async function play(rows){
  const store=new Map();
  for(const [i,[side,e,x,qa,qb,miss]] of rows.entries())for(const [d,leg] of [[0],[2,'entry'],[5,'exit']]){
    const at=T+(6*i+d)*M,s='X'+i+'USDT',p=page(null,at,store,opt),get=p.ctx.fetch;
    p.ctx.fetch=async u=>{const r=await get(u);if(!leg||!u.endsWith('bookTicker'))return r;
      const [bid,ask]=leg==='entry'?qa:qb,bad=miss?.[0]===leg?miss[1]:'',time=at+2600+(bad==='stale'?-6000:0);
      const q={symbol:s,time,bidPrice:String(bid/100),askPrice:String(ask/100)};
      return {...r,json:async()=>bad==='missing'?[]:bad==='conflict'?[q,{...q,bidPrice:String((bid-1)/100)}]:[q]}};
    await p.scan({[s]:d?0:.25*side},{closes:{[6*i+2]:e/100,[6*i+5]:x/100}},at);
  }
  // Перезапуск: новая страница, любой запрос завершается ошибкой.
  const q=page(null,T+(6*rows.length-1)*M,new Map(store),opt);let body;
  q.ctx.fetch=()=>{throw Error('сеть запрещена')};
  q.ctx.Blob=class{constructor(a){body=a.join('')}};
  q.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  q.ctx.document.createElement=()=>({click(){}});
  const save=id=>{body=null;q.els[id].onclick();return J(body)};
  return {ui:q.els,ledger:save('paperFile'),quotes:save('quoteFile'),portable:save('paperPortable')};
}
// Только из двух выгрузок: соединение по T, пропуск не превращается в число.
function fromJson({ledger,quotes}){
  const by=new Map(quotes.records.map(r=>[r.T,r])),c=v=>Math.round(v*100);
  return ledger.log.filter(r=>r.status==='closed').map(r=>{
    const q=by.get(r.T),ok=q?.entry?.state==='observed'&&q?.exit?.state==='observed';
    const row=[r.side,c(r.entry),c(r.exit)];
    A.ok(Math.abs(num(m1(row))-r.net)<1e-11);
    return ok?[...row,...[q.entry,q.exit].map(p=>[c(p.book.bid),c(p.book.ask)])]:[...row,null,null,[q?.entry?.state,q?.exit?.state]];
  });
}
const text=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,k==='n'?v.join('/'):v&&num(v).toFixed(6)]));
for(const [name,rows,signs] of [['основной',main,[1,-1]],['зеркальный',mirror,[-1,1]],['полный охват',full,[-1,-1]]])
test(name,async()=>{
  const o=stats(rows),p=await play(rows),j=stats(fromJson(p));
  console.log(name,text(o));
  if(name==='основной')rows.forEach((r,i)=>console.log(i+1,r[0],r[1],r[2],String(r[3]),String(r[4]),r[5]?.join()??'',num(m1(r)).toFixed(6),r[5]?'—':num(ba(r)).toFixed(6)));
  A.deepEqual(j,o);A.deepEqual([sign(o.naive),sign(o.pair)],signs);
  if(name==='полный охват')A.deepEqual(o.naive,o.pair);
  const {paperTotals:t,quoteSummary:q,quoteRecent:r}=p.ui;
  console.log(t.textContent,'\n',q.textContent,'\n',p.ui.costTotal.textContent,'\n',r.textContent);
  A.equal(p.ui.quoteWarning.textContent,'');
  A.match(t.textContent,new RegExp('Закрыто '+o.n[0]+' '));
  A.ok(q.textContent.startsWith('Сравнимы '+o.n[1]+' из '+o.n[0]+' закрытых · без сравнения '+o.n[2]));
  const shown=r.textContent.split('\n\n');A.equal(shown.length,5);
  console.log('в последних пяти с расчётом',shown.filter(x=>/по bid\/ask/.test(x)).length,Object.keys(p.portable));
  // Ни одного среднего bid/ask или парной разности в интерфейсе.
  const ui=Object.values(p.ui).map(e=>(e.textContent??'')+(e.innerHTML??'')).join(' ').replace(/−/g,'-');
  const signed=a=>(a[0]>0n?'+':'')+num(a).toFixed(3).replace('.',',')+'%';
  A.ok(ui.includes(signed(o.all)));
  for(const k of ['quote','pair','naive',...(o.rest?['same','rest']:[])])A.ok(!ui.includes(signed(o[k])),k);
  A.ok(p.quotes.records.every(x=>!('net' in x)));
});
```

## Ограничения

- Пример построен намеренно: пропуски поставлены на попытки с противоположным результатом. Он показывает, что ошибка возможна, а не что она есть в реальном журнале. Связаны ли реальные пропуски с исходом, не проверялось.
- Парная разность относится только к сопоставимым попыткам. О bid/ask остальных она ничего не говорит.
- Выводов об исполнении и доходности нет. Время и порядок котировок одной попытки не разбирались, это отдельный вопрос.
- Реальный браузер и Windows не проверялись. Сеть в тесте подменена, внешние данные, SCR-008, торговля и VPS не использовались.
- Остаток лимита подписки отсюда не виден; признаков достижения 90% не было.
