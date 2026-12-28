# HQ-LINK-59-PAIR-JOINT-REVIEW · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №141](https://github.com/myenotshop/Crypto/pull/141), SHA запроса `92537c423ba199b0ad10151e4a6bb20cc19dfba3`. Проверена версия `bc13d362541ce80e8b32ba3ba0db3c2809e435ea`.

## Результат

**«Пересчёт разницы» на экране — это пересмотренный второй минус первый результат лидера.** Если в том же срезе изменился и выход лидера, это не разница по повторному срезу. Знак может получиться обратным.

- **Случай A:** страница пишет «−0,250 п.п. · знак разницы изменился», а по обеим повторным ценам разница +0,150, то есть знак прежний.
- **Случай B:** страница пишет +0,300 без пометки, а по обеим повторным ценам −0,200. Смена знака не показана.
- **Случай C:** изменился только лидер. Строки «пересчёт разницы» нет, хотя по повторному срезу разница −0,200.

Третью разницу страница не считает и не показывает. Данных в выгрузках для неё хватает, если обе сверки взяты из одного среза.

## Таблица

План T = 1700000040000, `now` = T+2622 мс. Вход записан на T+2 мин, выход на T+5 мин, оба с `now` +2622 мс от своей минуты. Лидер AUSDT, вход 110. Второй BUSDT, вход 104. Лонг, разницы в п.п., второй минус лидер.

| Случай | Выход лидера | Выход второго | Сверка лидера | Сверка второго | 1. Обе первые | 2. Пересмотрен только второй | 3. Обе повторные | На экране |
|---|---|---|---|---|---|---|---|---|
| **A. Оба, знак вернулся** | 110,55 → 110,11 | 105,04 → 104,26 | T+6, +2622 мс | T+6, +2622 мс | +0,500 | **−0,250** | **+0,150** | −0,250, «знак разницы изменился» |
| **B. Оба, смена скрыта** | 110,55 → 111,1 | 105,04 → 104,832 | T+6, +2622 мс | T+6, +2622 мс | +0,500 | **+0,300** | **−0,200** | +0,300 |
| C. Только лидер | 110,55 → 111,32 | 105,04, совпал | T+6, +2622 мс | T+6, +2622 мс | +0,500 | +0,500 | −0,200 | пересчёта нет |
| D. Только второй | 110,55, совпал | 105,04 → 104,26 | T+6, +2622 мс | T+6, +2622 мс | +0,500 | −0,250 | −0,250 | −0,250, «знак разницы изменился» |
| E. Контроль без расхождений | 110,55, совпал | 105,04, совпал | T+6, +2622 мс | T+6, +2622 мс | +0,500 | +0,500 | +0,500 | пересчёта нет |
| F. В разных срезах | 110,55 → 110,11 | 105,04 → 104,26 | T+6, +2622 мс | **T+7**, +2622 мс | +0,500 | −0,250 | нельзя | −0,250, «знак разницы изменился» |
| G. Лидер из потока | 110,55, не сверен | 105,04 → 104,26 | нет | T+6, +2600 мс | +0,500 | −0,250 | нельзя | −0,250, «знак разницы изменился» |

`T+6` — минута среза, `+2622 мс` — его `now` от этой минуты. Для шорта с зеркальными ценами все три разницы до трёх знаков те же.

**Почему в F нельзя.** Если сложить сохранённые цены, выйдет +0,150. Но такой разницы не было ни в одном срезе: на T+6 она +0,899 (лидер 110,11, второй 105,04), на T+7 −0,250 (лидер вернулся к 110,55, второй 104,26). Журнал хранит первое расхождение каждой пары отдельно.

## Что показывает страница

В A, B и F в строке сравнения есть «расхождение у лидера», но нет слов, что пересчёт сделан с его первой ценой. Общая подсказка над списком это объясняет: «оставляем первый результат лидера», «сверки могут относиться к разным минутам». Пересмотренный net лидера виден отдельно, в списке расхождений выхода.

Средняя разница, первые цены и итог журнала при пересмотре не меняются.

В выгрузках готовых разниц нет, только цены:

| Файл | Что брать |
|---|---|
| Журнал | первый выход и `net` лидера, `exitAudit.review` |
| Наблюдения второго | первые вход и выход |
| Сверки второго | `exit.T`, `exit.now`, `exit.price` |

После перезагрузки проверенные блоки экрана, три выгрузки и всё хранилище совпали с состоянием до неё.

## Какой вывод можно обосновать

1. **Разницу 2** называть «пересмотрен только второй, лидер по первой цене». Это проверка чувствительности, а не новый итог пары.
2. **Разницу 3** считать, только если у обеих сверок есть цена и равны `T` и `now`. Совпавшая цена тоже подходит, как в C и D. Иначе писать «нет общего среза».
3. О смене знака по повторному срезу судить по разницам 1 и 3. Нынешняя пометка сравнивает 1 и 2.
4. Общий срез не доказывает, что повторные цены верные, и не показывает преимущества второго. Для среднего оставить первые цены.

Если менять экран, достаточно уточнить подпись: «пересчёт разницы с первым итогом лидера». Третью разницу можно вычислять при показе по пункту 2, старые записи менять не нужно. Это предложение, в проект не внесено.

## Как повторить

Нужен Node 22. Сохранить как `joint.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test joint.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html`.

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test joint.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const L='AUSDT',B='BUSDT',ALT='enot-paper-alternative-v1',REV='enot-paper-alt-review-v1',ENTRY={[L]:110,[B]:104};
const px=(s,side,pct)=>+(ENTRY[s]*(1+side*pct/100)).toFixed(6);
const net=(side,e,z)=>100*side*(z/e-1)-.07*(1+z/e); // своя формула: 0,05% + 0,02% с каждой стороны
const show=x=>(x<0?'-':'+')+Math.abs(x).toFixed(3).replace('.',',');
const FIRST={[L]:.5,[B]:1};
// движение выхода от входа, %: [лидер, второй] на T+6, при необходимости и на T+7
const cases={
  'A оба, знак вернулся':[[.1,.25]],
  'B оба, знак скрыт':[[1,.8]],
  'C только лидер':[[1.2,1]],
  'D только второй':[[.5,.25]],
  'E без расхождений':[[.5,1]],
  'F в разных срезах':[[.1,1],[.5,.25]],
  'G лидер из потока':[[.1,.25]],
};
async function pass(p,side,n,exits,stream){
  const pairs=n?{[L]:0,[B]:0}:{[L]:.7*side,[B]:.3*side};
  p.configure(pairs,{},T+n*M);
  const base=p.ctx.fetch;
  p.ctx.fetch=async u=>{
    const r=await base(u),url=new URL(u),s=url.searchParams.get('symbol');
    if(n&&url.pathname.endsWith('bookTicker'))return {...r,json:async()=>[]}; // новых планов нет
    if(!url.pathname.endsWith('klines')||!ENTRY[s])return r;
    const a=await r.json();
    for(const k of a){const i=(k[6]+1-T)/M;if(i===2)k[4]=String(ENTRY[s]);if(i===5)k[4]=String(px(s,side,exits[s]))}
    return {...r,json:async()=>a};
  };
  if(stream)vm.runInContext(`feed.read=(s,t,a)=>s==='${L}'?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'100',q:'30000'},t):null`,p.ctx);
  try{await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx)}finally{p.ctx.fetch=base}
}
function files(p){
  const out={};let body;
  p.ctx.Blob=class{constructor(x){body=x.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  for(const id of ['paperFile','altFile','altReviewFile']){body=null;if(!p.els[id].disabled)p.els[id].onclick();out[id]=body&&JSON.parse(body)}
  return out;
}
const screen=p=>[...['altSummary','altRecent','exitCounts','paperTotals','paperWarn'].map(k=>p.els[k].textContent),p.els.exitList.innerHTML];
const opt={bundle:!!process.env.BUNDLE};
for(const side of [1,-1])for(const [name,later] of Object.entries(cases))test((side>0?'лонг ':'шорт ')+name,async()=>{
  const p=page(null,T,new Map(),opt);
  await pass(p,side,0,{[L]:0,[B]:0});
  const id=()=>{const {T,now,leader,symbol,side}=JSON.parse(p.data.get(ALT)).records[0];return {T,now,leader,symbol,side}};
  const chosen=id();A.deepEqual(chosen,{T,now:chosen.now,leader:L,symbol:B,side}); // пара известна до входа и выхода
  for(const n of [2,5])await pass(p,side,n,FIRST);
  const alt0=p.data.get(ALT),row0=JSON.parse(p.data.get(key)).log[0],mean0=/средняя разница.*/.exec(screen(p)[0])[0];
  A.equal(row0.status,'closed');
  for(const [i,[l,b]] of later.entries())await pass(p,side,6+i,{[L]:l,[B]:b},name[0]==='G');
  const q=page(null,T+(5+later.length)*M,new Map(p.data),opt); // перезагрузка
  A.deepEqual(screen(q),screen(p));A.deepEqual(files(q),files(p));A.deepEqual(q.data,p.data);
  A.deepEqual(id(),chosen);A.equal(q.data.get(ALT),alt0);A.ok(screen(q)[0].endsWith(mean0));
  // дальше только выгрузки
  const f=files(q),row=f.paperFile.log[0],x=f.altFile.records[0],r=f.altReviewFile?.records[0];
  A.deepEqual({...row,exitAudit:0},{...row0,exitAudit:0});A.equal(f.paperFile.log.filter(x=>x.symbol).length,1);
  A.doesNotMatch(JSON.stringify(f.altFile)+JSON.stringify(f.altReviewFile),/net|diff/);
  A.equal(r.entry.price,x.entry.price);
  const lr=row.exitAudit.review,sr=r.exit,same=!!lr&&lr.T===sr.T&&lr.now===sr.now;
  const nl=z=>net(side,row.entry,z),nb=z=>net(side,x.entry.price,z);
  const d1=nb(x.exit.price)-nl(row.exit),d2=nb(sr.price)-nl(row.exit),d3=lr?nb(sr.price)-nl(lr.price):null;
  A.ok(Math.abs(nl(row.exit)-row.net)<1e-9);
  const line=screen(q)[1],shown=/пересчёт разницы (\S+) п\.п\./.exec(line)?.[1]??null,flag=/знак разницы изменился/.test(line);
  A.ok(line.includes('разница '+show(d1)+' п.п.'));
  A.equal(shown,sr.price===x.exit.price?null:show(d2)); // страница считает только вторую разницу
  A.equal(flag,shown!==null&&d1*d2<0);
  A.equal(/расхождение у лидера/.test(line),!!lr&&lr.price!==row.exit);
  A.equal(same,!'FG'.includes(name[0]));
  if('AB'.includes(name[0])){A.ok(d2*d3<0);A.ok(!screen(q).join().includes(show(d3)))}
  if('DE'.includes(name[0]))A.equal(d3,d2);
  if(name[0]==='F')for(const [l,b] of later)A.notEqual(show(d3),show(nb(px(B,side,b))-nl(px(L,side,l))));
  const at=v=>v?'T+'+(v.T-T)/M+' / now +'+(v.now-v.T):'нет';
  console.log('| '+[name,side>0?'лонг':'шорт',row.exit+' → '+(lr?.price??'нет'),x.exit.price+' → '+sr.price,at(lr),at(sr),
    show(d1),show(d2),d3===null?'нельзя':show(d3)+(same?'':' (смесь)'),(shown??'нет строки')+(flag?', «знак изменился»':'')].join(' | ')+' |');
});
```

## Проверка и ограничения

- Тест: 14 из 14 на исходниках и 14 из 14 на собранном `Enot-Radar.html`, таблицы одинаковы. Штатные тесты `screener/radar`: 343 из 343.
- Пара и сторона второго записаны на T, до входа и выхода, и дальше не менялись. Net в тесте посчитан отдельной формулой с теми же расходами, 0,07% с каждой стороны.
- Только синтетика: штатный `scan`, но подставные страница, сеть, часы и поток. Настоящий браузер не запускался. Цены подобраны мной, частоту таких случаев на рынке они не показывают.
- Котировки после T намеренно убраны, чтобы не появлялись новые планы.
- Один `T` и `now` означают один проход. Свечи двух пар всё равно приходят отдельными запросами, биржевой одновременности это не доказывает.
- Код проекта, main и чужие ветки не менялись. Остаток лимита отсюда не виден, запроса оплаты не было.
