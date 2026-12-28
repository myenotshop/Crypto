# HQ-LINK-60-PAIR-READ-TIMES · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №143](https://github.com/myenotshop/Crypto/pull/143), SHA запроса `0b7790e3be146a8ff5a4c187d504af08b7ddd98e`. Проверена версия `9a51b8c9e4a1ac768a5531b9346790b63e8bdfd0`.

## Результат

**Да, знаки могут быть противоположными.** `altSummary` показывает среднюю разницу **+0,350 п.п.** по двум полным сравнениям. По единственному сравнению, где все четыре цены получены вовремя, разница **−0,500 п.п.**

- Страница пишет «из них поздних 1» и помечает позднюю строку, но среднюю по своевременным не считает.
- Для разделения хватает двух выгрузок: журнала и наблюдений второго. Формат записей менять не нужно.
- Если время первого чтения входа лидера не сохранено, страница не сообщает об этом: такое сравнение остаётся в полных и не попадает в поздние.
- Задержка здесь меняет не цены, а состав подмножества. С теми же ценами без задержки обе средние равны +0,350.

## Основной пример

Лонг, лидер AUSDT, второй BUSDT. T₀ = 1700000040000. Охват при выборе у всех трёх планов полный, 2 из 2. В ячейках указаны минута среза и `now` в мс от закрытия нужной свечи (вход T+2, выход T+5). Вовремя — меньше 60 000 мс.

| План | Вход лидера | Выход лидера | Вход второго | Выход второго | Группа | Разница, п.п. |
|---|---|---|---|---|---|---|
| 1, T = T₀ | T+2, +2622 | T+5, +2622 | T+2, +2622 | T+5, +2622 | вовремя | **−0,500** |
| 2, T = T₀+120 мин | T+2, +2622 | T+5, +2622 | T+2, +2622 | **T+6, +62622** | позднее | **+1,199** |
| 3, контроль, T = T₀+240 мин | T+2, +2622 | T+5, +2622 | T+2, +2622 | **нет** | неполное | нет |

- **План 2:** в срезе T+5 ряд второго короткий, в T+6 восстановлен. Лидер закрыт в T+5.
- **Контроль:** ряда второго нет в срезах T+5, T+50 и T+99. T+99 — последняя минута, когда свеча выхода ещё в окне. В T+100 ряд вернулся, но цена уже не записывается.

| Подмножество | n | Средняя разница |
|---|---|---|
| Планов с двумя кандидатами | 3 | — |
| Полные сравнения, как на странице | 2 | **+0,350** |
| Все четыре цены вовремя | 1 | **−0,500** |
| Поздние | 1 | +1,199 |

Net до сравнения, лидер / второй: план 1 +0,859% / +0,360%, план 2 +0,160% / +1,359%. Расходы действующие, 0,07% с каждой стороны.

## Другие варианты

| Вариант | Чтение второго в плане 2 | Все полные | Вовремя |
|---|---|---|---|
| Поздний вход | вход T+5, +182622; выход вовремя | +0,350 (2) | −0,500 (1) |
| Поздние оба | вход T+6, +242622; выход T+6, +62622 | +0,350 (2) | −0,500 (1) |
| Обратные знаки | выход T+6, +62622 | −0,350 (2) | +0,500 (1) |
| Те же цены без задержки | вход и выход +2622 | +0,350 (2) | +0,350 (2) |

В скобках n. В варианте «Поздние оба» у контроля нет и входа второго. Для шорта с зеркальными движениями группы и знаки те же, средние до трёх знаков совпали.

## Что показывает страница

> С выбором из двух и более — 3 · полных сравнений 2 · из них поздних 1 · ждём 0 · нет наблюдения 1 (для полного сравнения) · без записи сравнения 0 · один кандидат 0 · полных пар с расхождением у второго 0 · средняя разница +0,350 п.п.

- План 2 в списке: «разница +1,199 п.п. · позднее чтение». Какая из четырёх цен опоздала, не сказано.
- Контроль: «нет полного сравнения · нет выхода второй пары». В среднюю он не входит и нулём не заменяется.
- Подсказка честно говорит: «В среднем только полные пары, включая поздние».
- Таблица «Охват и задержка» относит все три попытки к «Полный / До минуты», n = 3. Она описывает только лидера, судить по ней о паре нельзя.

После перезагрузки сводка, список, предупреждения, таблица, обе выгрузки и всё хранилище совпали. Прогон в одной вкладке и прогон с перезагрузкой перед каждым срезом дали одинаковые экран и выгрузки.

## Хватает ли записей

| Время | Где лежит | Когда неизвестно |
|---|---|---|
| Вход лидера | `log[i].entryAudit.first.now` | нет `entryAudit` или `first = null` |
| Выход лидера | `log[i+1].now` | у закрытой попытки известно всегда, иначе журнал не проходит проверку |
| Вход второго | `records[].entry.now` | у полного сравнения известно всегда |
| Выход второго | `records[].exit.now` | у полного сравнения известно всегда |

1. **Неизвестный вход лидера.** Я убрала `entryAudit` у плана 1, затем отдельно поставила `first = null`. Оба журнала приняты, строка `altSummary` не изменилась ни на символ. В коде `undefined >= …` даёт `false`, поэтому сравнение не считается поздним. Правильно отнести его к «неизвестно», и тогда своевременных здесь 0. `entryAudit` появился в `d92b752`, раньше сравнений (`32caad8`), поэтому в новых записях такого быть не должно. Частоту в реальных журналах не проверяла.
2. **Нет записи сравнения** (старый журнал или вытеснение из последних 256 объяснений): сравнения нет вовсе, разделить нечего.
3. **Причина задержки второго не сохраняется.** Видно, что лидер прочитан в срезе T+5, а второй позже. Короткий ряд, ошибку или лимит по этим двум выгрузкам не различить: сопровождение M1 следит только за лидером.
4. `now` — конец прохода, то есть верхняя граница времени получения цены.

## Предложение

Рядом с нынешней средней показать «вовремя N · поздних K · время неизвестно U» и среднюю для каждой непустой группы. Порядок проверки: есть известное опоздание — позднее; иначе нет хотя бы одного времени — неизвестно; иначе вовремя. Всё считается при показе. Общую среднюю оставить. В проект не внесено.

Своевременная средняя не обязательно «правильнее» общей. Если пропуски второго связаны с движением рынка, отбор по времени сам сместит результат. Поэтому нужны обе средние и их n.

## Как повторить

Нужен Node 22. Сохранить как `pairtime.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test pairtime.test.js`. С `BUNDLE=1` проверяется собранный `Enot-Radar.html`.

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test pairtime.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const L='AUSDT',B='BUSDT',ALT='enot-paper-alternative-v1',opt={bundle:!!process.env.BUNDLE};
const ENTRY={[L]:110,[B]:104},SLOPE={[L]:.7,[B]:.3},START=[0,120,240];
const net=(side,e,z)=>100*side*(z/e-1)-.07*(1+z/e); // своя формула: 0,05% + 0,02% с каждой стороны
const show=x=>(x<0?'-':'+')+Math.abs(x).toFixed(3).replace('.',',');
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
// Движение от входа к выходу, %: [лидер, второй] для планов 1, 2 и контроля 3.
const UP=[[1,.5],[.3,1.5],[.4,2]],DOWN=[[.5,1],[1.5,.3],[2,.4]];
// Минуты плана, когда ряда второго нет: [план 2, контроль 3].
const cases={
  'поздний выход':[UP,[5],[5,50,99]],
  'поздний вход':[UP,[2],[5,50,99]],
  'поздние оба':[UP,[2,5],[2,5,50,99]],
  'обратные знаки':[DOWN,[5],[5,50,99]],
  'без задержки':[UP,[],[5,50,99]],
};
// Один непротиворечивый ряд цен для всех проходов.
function price(s,side,moves,m){
  for(const [k,d] of START.entries()){
    const r=m-d;
    if(r>-15&&r<=0)return 100+(r+15)*SLOPE[s]*side;
    if(r>0&&r<5)return ENTRY[s];
    if(r===5)return +(ENTRY[s]*(1+side*moves[k][s===L?0:1]/100)).toFixed(6);
  }
  return 100;
}
async function pass(p,side,moves,m,lost){
  p.configure({[L]:0,[B]:lost?'short':0},{},T+m*M);
  const base=p.ctx.fetch;
  p.ctx.fetch=async u=>{
    const r=await base(u),url=new URL(u),s=url.searchParams.get('symbol');
    if(!START.includes(m)&&url.pathname.endsWith('bookTicker'))return {...r,json:async()=>[]}; // лишних планов нет
    if(!url.pathname.endsWith('klines')||!ENTRY[s])return r;
    const a=await r.json();
    for(const k of a)k[4]=String(price(s,side,moves,(k[6]+1-T)/M));
    return {...r,json:async()=>a};
  };
  try{await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx)}finally{p.ctx.fetch=base}
}
function files(p){
  const out={};let body;
  p.ctx.Blob=class{constructor(x){body=x.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  for(const id of ['paperFile','altFile']){p.els[id].onclick();out[id]=JSON.parse(body)}
  return out;
}
const screen=p=>[...['altSummary','altRecent','altWarning','paperWarn','paperTotals'].map(k=>p.els[k].textContent),p.els.cohortTables.innerHTML];
// Разделение только по двум выгрузкам.
function split({paperFile:{log},altFile:{records}}){
  return log.flatMap((x,i)=>{
    if(!x.symbol)return [];
    const r=records.find(r=>r.T===x.T),c=x.coverage,le=x.entryAudit?.first,n=log[i+1];
    const reads=[[x.entryAt,le?.now],[x.exitAt,x.status==='closed'?n?.now:undefined],[x.entryAt,r?.entry?.now],[x.exitAt,r?.exit?.now]];
    const full=x.status==='closed'&&!!r?.exit;
    const time=!full?'неполное':reads.some(([at,now])=>now>=at+M)?'позднее':reads.some(([,now])=>!Number.isFinite(now))?'неизвестно':'вовремя';
    return [{T:x.T,cover:!!c&&c.quoted===c.total,time,reads,
      T4:[le?.T,x.status==='closed'?n?.T:undefined,r?.entry?.T,r?.exit?.T],
      diff:full?net(r.side,r.entry.price,r.exit.price)-net(x.side,x.entry,x.exit):null}];
  });
}
async function run(side,[moves,late,none],reload=true){
  const data=new Map();let p=page(null,T,data,opt);
  for(const [k,d] of START.entries())for(const n of k<2?[0,2,5,6]:[0,2,5,50,99,100]){
    if(reload)p=page(null,T+(d+n)*M,data,opt);
    await pass(p,side,moves,d+n,(k===1?late:k===2?none:[]).includes(n));
  }
  return p;
}
const last=T+340*M;
for(const side of [1,-1])for(const [name,c] of Object.entries(cases))test((side>0?'лонг · ':'шорт · ')+name,async()=>{
  const p=await run(side,c),before=[screen(p),files(p),JSON.stringify([...p.data])];
  const q=page(null,last,new Map(p.data),opt);
  A.deepEqual([screen(q),files(q),JSON.stringify([...q.data])],before); // перезагрузка
  const whole=await run(side,c,false); // та же вкладка без перезагрузок
  A.deepEqual(screen(whole),before[0]);A.deepEqual(files(whole),before[1]);
  const f=files(q),rows=split(f),[one,two,ctl]=rows,s=screen(q)[0];
  A.equal(rows.length,3);A.ok(rows.every(x=>x.cover));
  A.ok(f.altFile.records.every((r,i)=>r.leader===L&&r.symbol===B&&r.side===side&&r.T===T+START[i]*M));
  for(const x of rows)for(const i of [0,1])A.ok(x.reads[i][1]<x.reads[i][0]+M); // лидер всегда вовремя
  const isLate=c[1].length>0;
  A.deepEqual(rows.map(x=>x.time),['вовремя',isLate?'позднее':'вовремя','неполное']);
  const full=rows.filter(x=>x.diff!==null),timely=full.filter(x=>x.time==='вовремя');
  const all=mean(full.map(x=>x.diff)),on=mean(timely.map(x=>x.diff));
  A.ok(s.includes('полных сравнений 2 · из них поздних '+(isLate?1:0)+' · ждём 0 · нет наблюдения 1 '));
  A.ok(s.endsWith('средняя разница '+show(all)+' п.п.'));
  A.equal(all*on<0,isLate);
  A.equal(screen(q).join().match(/средняя разница/g).length,1); // отдельной своевременной средней нет
  A.equal((screen(q)[1].match(/позднее чтение/g)??[]).length,isLate?1:0);
  A.match(screen(q)[1],/нет полного сравнения · нет (входа|выхода) второй пары/);
  const at=(x,i)=>x.T4[i]===undefined?'нет':'T+'+(x.T4[i]-x.T)/M+' / +'+(x.reads[i][1]-x.reads[i][0]);
  console.log((side>0?'лонг ':'шорт ')+name);
  for(const x of rows)console.log('  | '+[(x.T-T)/M,...[0,1,2,3].map(i=>at(x,i)),x.time,x.diff===null?'—':show(x.diff)].join(' | ')+' |');
  console.log('  все '+show(all)+' (n='+full.length+') · вовремя '+show(on)+' (n='+timely.length+')\n  '+s);
});
for(const kind of ['без entryAudit','first = null'])test('время входа лидера неизвестно · '+kind,async()=>{
  const p=await run(1,cases['поздний выход']),db=JSON.parse(p.data.get(key));
  const s0=screen(p)[0];
  const x=db.log.find(x=>x.symbol);
  if(kind==='без entryAudit')delete x.entryAudit;else x.entryAudit.first=null; // повторное чтение остаётся
  const data=new Map(p.data);data.set(key,JSON.stringify(db));
  const q=page(null,last,data,opt),rows=split(files(q));
  A.equal(q.els.altWarning.textContent,'');A.equal(q.els.paperFile.textContent,'Скачать журнал JSON');A.equal(screen(q)[0],s0); // «из них поздних 1», как раньше
  A.deepEqual(rows.map(x=>x.time),['неизвестно','позднее','неполное']);
  A.doesNotMatch(screen(q)[1],/неизвест/);
});
```

## Проверка и ограничения

- Тест: 12 из 12 на исходниках и 12 из 12 на собранном `Enot-Radar.html`, таблицы одинаковы. Штатные тесты `screener/radar`: 348 из 348.
- Net посчитан отдельной формулой. Группы собраны только из двух выгрузок, без внутренних данных страницы.
- Только синтетика: штатный `scan`, но подставные страница, сеть и часы. Настоящий браузер не запускался. Цены подобраны мной под смену знака; n = 2 и n = 1 ничего не говорят о рынке и о преимуществе второго.
- Котировки вне трёх срезов выбора намеренно убраны, чтобы не появлялись лишние планы. Поток свечей и медленный проход (`now` позже минуты в срезе T+5) не проверялись.
- Код проекта, main и чужие ветки не менялись. Остаток лимита отсюда не виден, запроса оплаты не было.
