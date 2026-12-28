# HQ-LINK-46-SKIP-REASONS · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №115](https://github.com/myenotshop/Crypto/pull/115), SHA запроса `ca6aadf9b4e4cd49db64eb306dd3f1077c93234f`. Проверена версия `afae0165a312cb994d4016a2c22a11b44e4ac299`.

## Результат

**При полном охвате после перезагрузки нельзя доказать ни одну из четырёх причин.** Все варианты пропуска с одинаковым числом пар дали побайтно одинаковое хранилище (все ключи) и одинаковую страницу.

Из строки следует только общий вывод: каждая из `checked` пар не прошла хотя бы одно условие из набора «оборот, движение, направление, спред». Какое именно, у скольких пар и у каких — не сохранено.

До перезагрузки причину можно восстановить из CSV радара: там есть `reason`, `regime`, `q15` и `spread` по каждой паре. Сам CSV не сохраняется, его нужно скачать вручную.

## Матрица, одна пара

Все прогоны на одном T, полные 95 свечей M1, свежая котировка, чистое хранилище. «Условия» посчитаны отдельным кодом по порогам из README, без остановки на первом отказе.

| Вход | Не выполнены условия | CSV до перезагрузки: reason / regime / q15 / спред |
|---|---|---|
| нет движения | движение, направление | isolated / swing / 450 000 / 0,02% |
| малый оборот | оборот | low_cash / up / 75 000 / 0,02% |
| без направления | направление | пусто / swing / 450 000 / 0,02% |
| широкий спред | спред | пусто / up / 450 000 / 0,20% |
| нет движения + спред | движение, направление, спред | isolated / swing / 450 000 / 0,20% |
| без направления + спред | направление, спред | пусто / swing / 450 000 / 0,20% |
| малый оборот + спред | оборот, спред | low_cash / up / 75 000 / 0,20% |
| оборот + направление + спред | оборот, направление, спред | low_cash / swing / 75 000 / 0,20% |

Для всех восьми строк сохранено одно и то же:

```json
{"T":1700000040000,"now":1700000042600,"historical":false,"checked":1,"eligible":0,"status":"skip","coverage":{"total":1,"attempts":1,"streamed":0,"errors":0,"usable":1,"quoted":1}}
```

Статус до и после перезагрузки тоже один: «среди проверенных пар с доступными данными нет подходящей · Полный охват · M1 1 из 1».

**Таблица радара до перезагрузки** помогает частично. В виде по умолчанию («Движение», узкий спред) видна только пара без направления, остальные семь вариантов неотличимы. В режиме «Все проверенные» без фильтра спреда видны рост или колебания и спред. Но отсутствие движения и малый оборот подписаны одинаково: «вне отбора».

## Четыре пары

| Набор A ; B ; C ; D | Сумма невыполненных условий | Основные причины: оборот / движение / направление / спред | Итог |
|---|---|---|---|
| четыре без движения | 8 | 0 / 4 / 0 / 0 | skip |
| четыре с малым оборотом | 4 | 4 / 0 / 0 / 0 | skip |
| четыре без направления | 4 | 0 / 0 / 4 / 0 | skip |
| четыре с широким спредом | 4 | 0 / 0 / 0 / 4 | skip |
| по одной каждой причины | 5 | 1 / 1 / 1 / 1 | skip |
| те же в обратном порядке | 5 | 1 / 1 / 1 / 1 | skip |
| четыре пары с пересечениями | **10** | 2 / 1 / 1 / 0 | skip |
| три исключены, D подходит | 4 | 1 / 1 / 1 / 0 | план D, eligible 1 из 4 |

Семь наборов skip дали одинаковые хранилище и страницу после перезагрузки. В плане причины исключения остальных трёх пар тоже не сохраняются, известно только `checked - eligible = 3`.

## Минимальные разные входы

Одна пара, которая проходит в план. Меняется ровно одно число:

| Изменение | Причина | Итог |
|---|---|---|
| без изменений | нет | план |
| оборот одной свечи 460 000 → 10 000 | оборот (q15 150 000) | skip |
| одно закрытие 100 → 109 | направление | skip |
| ask 100,01 → 100,2 | спред 0,21% | skip |

Три skip побайтно одинаковы. Отсутствие движения одним числом не проверялось, оно сравнено в матрице выше.

## Исключение

Если у пары есть всплеск минутного оборота, соседняя «История радара» (`enot-radar-history-1`) может сохранить её свечи и спред. В проверенном примере строки PAPER-01 одинаковы, а история различается, и причину можно пересчитать. Полагаться на это нельзя: туда попадают только пары со всплеском, при включённом фильтре спреда широкие не пишутся, хранится до 120 записей.

## Предлагаемое правило подсчёта

**Одна пара — одна основная причина**, первая по порядку:

1. `conflict` — конфликт котировок
2. `turnover` — `movement.reason === 'low_cash'`
3. `motion` — любой другой непустой `reason`
4. `direction` — движение есть, `regime === 'swing'`
5. `quote` — нет свежей котировки
6. `spread` — спред выше лимита

Порядок повторяет отказы в `Paper.plan` и `Radar.movement`. Проверяемое равенство: **сумма шести счётчиков = `checked - eligible`**. Пары без пригодного ряда сюда не входят, их уже учитывает охват.

- Проверены все 7380 упорядоченных наборов из 1–4 пар по девяти видам входа. Равенство и сверка с отдельным расчётом выполнены везде.
- Простое сложение невыполненных условий завышает число исключённых пар в 7040 из 7380 наборов.
- Одна строка skip на четыре пары скрывает 35 разных раскладов по четырём основным причинам, то есть все возможные.

**Как подписывать.** «Основная причина», а не «единственная»: при наборе с пересечениями спред получает 0, хотя он широкий у всех четырёх пар. Если нужна и эта картина, показывать отдельной строкой «пар с широким спредом: 4» и не складывать её с основными.

**Где хранить.** Лишнее поле в строке skip текущая версия не принимает: журнал после перезагрузки становится недоступен (проверено). Нужна либо отдельная запись по образцу котировок, привязанная к T и now, либо согласованное расширение проверки журнала. Я бы взяла отдельную запись: старые версии продолжат читать журнал. Для старых строк причина остаётся «неизвестна», задним числом её не восстановить.

**Пересечение с вашей правкой.** Счётчик `spread` должен брать то же решение о спреде, что и отбор. Если после исправления границы он продолжит считать `quote > .05`, равенство на точной границе нарушится.

## Ограничения

- Только синтетика через `scan_fixture.js`, браузер имитирован. Настоящий Chrome, Windows и VPS не проверялись.
- Частота причин на реальном рынке не измерялась.
- Из пяти значений `reason` в прогонах были `low_cash` и `isolated`. `cooled`, `quiet` и `short_history` отнесены к «движению» по чтению кода.
- Правило испытано в тесте, в рабочий код не внесено. Код, данные и рабочие ветки не менялись.
- Штатные тесты Node этой версии: 269 из 269. Новые: 8 из 8. Остаток лимита подписки отсюда не виден, признаков расхода от 90% не было.

## Повторить

Сохранить код как `skip_reasons.test.js`, затем `RADAR=<версия>/screener/radar node --test skip_reasons.test.js`, около 3 секунд. SHA-256 `radar.js` `6ce3aac6dfdee5c684d08df01aae1155e38dd6711e8345b3ee5269c5969d660d`, `journal.js` `9e6e989af7cd53aceea45ece03ec913210484086412f36c0c02bf4f0745e2b66`, `view.js` `b7eb974cc1c60ea79f4dd234e5f067c65694f79fd396b7828920fe4797539be1`.

<details><summary>Код проверки</summary>

```js
'use strict';
// RADAR=<screener/radar of the checked version> node --test skip_reasons.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),vm=require('node:vm');
const dir=path.resolve(process.env.RADAR),{page,T,M,key}=require(path.join(dir,'scan_fixture.js'));
const {Radar,Paper}=vm.runInNewContext(fs.readFileSync(path.join(dir,'radar.js'),'utf8')+';({Radar,Paper})');
const gen=f=>Array.from({length:95},(_,i)=>f(i));
const up=gen(i=>100+.6*Math.max(0,i-79)),still=gen(()=>100),wave=gen(i=>i>79&&(i-79)%3===1?101.6:100);
const cash=gen(()=>30000),poor=gen(()=>5000),near=['99.99','100.01'],far=['99.9','100.1'];
const P=(c,v,q)=>({c,v,q});
const kinds={good:P(up,cash,near),still:P(still,cash,near),poor:P(up,poor,near),wave:P(wave,cash,near),far:P(up,cash,far),
  poorWaveFar:P(wave,poor,far),stillFar:P(still,cash,far),waveFar:P(wave,cash,far),poorFar:P(up,poor,far)};
// Independent control: README thresholds, each condition on its own, no early exit.
function conditions({c,v,q}){
  const w=c.slice(-16),span=a=>100*(Math.max(...a)/Math.min(...a)-1),steps=w.slice(1).map((x,i)=>100*Math.abs(x/w[i]-1));
  const add=a=>a.reduce((x,y)=>x+y,0),v5=add(v.slice(-5)),recent=span(w.slice(-6)),band=span(w);
  const burst=recent>=.8&&v5>=200000&&v5>=2*add(v.slice(-65,-5))/12;
  const motion=steps.filter(x=>x>=.05).length>=5&&steps.slice(-5).filter(x=>x>=.05).length>=2&&
    recent>=.25&&band>=.8&&(span(c.slice(-61))>=1.5||burst);
  const out=[];
  if(add(v.slice(-15))<300000)out.push('turnover');
  if(!motion)out.push('motion');
  if(Math.abs(100*(w[15]/w[0]-1))/Math.max(band,1e-9)<.6)out.push('direction');
  if(200*(q[1]-q[0])/(+q[1]+ +q[0])>.05)out.push('spread');
  return out;
}
// Proposed rule: one primary reason, in the order Paper.plan actually rejects.
const order=['conflict','turnover','motion','direction','quote','spread'];
function count(rows,books,now){
  const n=Object.fromEntries([...order,'eligible'].map(k=>[k,0]));
  for(const [s,a] of rows){
    const b=books.get(s),f=Radar.movement(a),q=Radar.quote(b,now);
    n[b===null?'conflict':f.reason==='low_cash'?'turnover':f.reason?'motion':f.regime==='swing'?'direction':q===null?'quote':q>.05?'spread':'eligible']++;
  }
  return n;
}
function open(store,pairs){
  const p=page(null,T,store),base=p.ctx.fetch;p.csv=[];
  p.ctx.Blob=class{constructor(x){p.csv.push(x.join(''))}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});
  p.ctx.fetch=async url=>{
    const r=await base(url),u=new URL(url),rows=await r.json(),s=u.searchParams.get('symbol');
    if(u.pathname.endsWith('bookTicker'))for(const q of rows)[q.bidPrice,q.askPrice]=pairs[q.symbol].q;
    if(u.pathname.endsWith('klines')&&s!=='BTCUSDT')rows.forEach((k,i)=>{k[4]=String(pairs[s].c[i]);k[7]=String(pairs[s].v[i])});
    return {...r,json:async()=>rows};
  };
  vm.runInContext("$('mode').value='moving';$('sort').value='swingScore';$('liquid').checked=true",p.ctx);
  return p;
}
const dom=p=>Object.fromEntries(Object.entries(p.els).map(([k,e])=>[k,(e.textContent??'')+'|'+(e.innerHTML??'')]));
const stored=p=>Object.fromEntries([...p.data].sort());
const changed=(a,b)=>[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>a[k]!==b[k]);
async function run(pairs){
  const p=open(new Map(),pairs);p.configure(Object.fromEntries(Object.keys(pairs).map(s=>[s,0])));
  await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
  const row=JSON.parse(p.data.get(key)).log.at(-1),live=dom(p);
  vm.runInContext('download()',p.ctx);
  const [head,...body]=p.csv[0].split('\r\n').map(x=>x.split(',')),at=k=>head.indexOf(k);
  const csv=body.map(x=>['symbol','reason','regime','q15','spread'].map(k=>x[at(k)]).join(' '));
  const disk=stored(p),r=open(new Map(p.data),pairs);
  const n=vm.runInContext('snap',p.ctx),primary=count(new Map(n.res),n.books,n.now);
  return {row,live,csv,disk,after:dom(r),diskAfter:stored(r),primary};
}
const set=(...k)=>Object.fromEntries(k.map((x,i)=>['ABCD'[i]+'USDT',kinds[x]]));
const expected=p=>{const n=Object.fromEntries(order.map(k=>[k,0]));let eligible=0;
  for(const x of Object.values(p)){const c=conditions(x);if(c.length)n[c[0]]++;else eligible++}return {...n,eligible}};

test('one pair: four single reasons and overlaps',async()=>{
  const plan=await run(set('good'));A.equal(plan.row.status,'planned');
  let ref;
  for(const k of Object.keys(kinds).slice(1)){
    const v=await run(set(k));ref??=v;
    console.log('ONE',k,conditions(kinds[k]).join('+'),'|',v.csv.join(';'),'| live differs from still:',changed(ref.live,v.live).join()||'none');
    A.deepEqual(v.row,{T,now:T+2600,historical:false,checked:1,eligible:0,status:'skip',coverage:{total:1,attempts:1,streamed:0,errors:0,usable:1,quoted:1}});
    A.deepEqual(v.disk,ref.disk);A.deepEqual(v.after,ref.after);A.deepEqual(v.diskAfter,v.disk);
    A.equal(v.after.paperStatus,v.live.paperStatus);A.equal(v.live.paperStatus,ref.live.paperStatus);
    A.deepEqual(v.primary,expected(set(k)));
  }
  console.log('STATUS',ref.after.paperStatus,'\nTOTALS',ref.after.paperTotals,'\nROW',JSON.stringify(ref.row),'\nKEYS',Object.keys(ref.disk).join());
});
test('four pairs: uniform, one of each, overlapping; order; one good pair',async()=>{
  const sets=[['still','still','still','still'],['poor','poor','poor','poor'],['wave','wave','wave','wave'],['far','far','far','far'],
    ['still','poor','wave','far'],['far','wave','poor','still'],['poorWaveFar','stillFar','waveFar','poorFar'],['still','poor','wave','good']];
  let ref;
  for(const k of sets){
    const pairs=set(...k),v=await run(pairs),own=Object.values(pairs).map(conditions),marks=own.flat().length;ref??=v;
    const sum=order.reduce((n,x)=>n+v.primary[x],0);
    console.log('FOUR',k.join(),'| own',own.map(x=>x.join('+')||'-').join(' ; '),'| marks',marks,'| primary',JSON.stringify(v.primary),'|',v.row.status,v.row.symbol??'',v.row.checked,v.row.eligible);
    A.deepEqual(v.primary,expected(pairs));A.equal(v.primary.eligible,v.row.eligible);A.equal(sum,v.row.checked-v.row.eligible);
    if(k.includes('good')){A.equal(v.row.symbol,'DUSDT');continue}
    A.deepEqual(v.disk,ref.disk);A.deepEqual(v.after,ref.after);
  }
});
test('minimal inputs: the same planned pair, one number changed',async()=>{
  const v=gen(i=>i===80?460000:10000),c=up;
  const base=P(c,v,near),cases={plan:base,'volume of one M1 460000 -> 10000':P(c,gen(()=>10000),near),
    'one close 100 -> 109':P(c.map((x,i)=>i===79?109:x),v,near),'ask 100.01 -> 100.2':P(c,v,['99.99','100.2'])};
  let ref;
  for(const [name,x] of Object.entries(cases)){
    const r=await run({AUSDT:x});console.log('MIN',name,'|',conditions(x).join('+')||'-','|',r.csv[0],'|',r.row.status);
    if(name==='plan'){A.equal(r.row.status,'planned');continue}
    A.equal(conditions(x).length,1);ref??=r;A.equal(r.row.status,'skip');A.deepEqual(r.disk,ref.disk);A.deepEqual(r.after,ref.after);
  }
});
test('screen before reload: default view and all checked pairs',async()=>{
  const p=open(new Map(),set('still','poor','wave','far'));p.configure({AUSDT:0,BUSDT:0,CUSDT:0,DUSDT:0});
  await vm.runInContext('scan(new AbortController().signal)',p.ctx);
  const rows=()=>p.els.rows.innerHTML.split('</tr>').filter(Boolean).map(x=>x.replace(/<svg.*?<\/svg>/g,'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim());
  console.log('DEFAULT',rows());vm.runInContext("$('mode').value='all';$('liquid').checked=false;draw()",p.ctx);console.log('ALL',rows());
});
test('side evidence: a volume burst leaves one raw series in the radar history',async()=>{
  const spike=gen(i=>i===94?200000:30000);
  const a=await run({AUSDT:P(still,spike,near)}),b=await run({AUSDT:P(wave,spike,near)});
  A.equal(a.disk[key],b.disk[key]);A.equal(a.after.paperStatus,b.after.paperStatus);
  console.log('SIDE',changed(a.disk,b.disk).join());
  const h='enot-radar-history-1',items=x=>JSON.parse(x.disk[h]);console.log(Object.keys(items(a)),(items(a).records??items(a).rows)?.length);
  A.deepEqual(changed(a.disk,b.disk),[h]);
});
test('rule: every ordered set of 1..4 pairs through Paper.step',()=>{
  const names=Object.keys(kinds);let n=0,skips=0,double=0;const shapes=new Set();
  const go=list=>{
    if(list.length){
      const pairs=set(...list),res=Object.entries(pairs).map(([s,x])=>[s,{T,c:x.c,v:x.v}]),now=T+2600;
      const books=new Map(Object.entries(pairs).map(([s,x])=>[s,{bidPrice:x.q[0],askPrice:x.q[1],time:now}]));
      const row=Paper.step(Paper.fresh(),{T,now,res,books}).log[0],c=count(new Map(res),books,now);
      A.deepEqual(c,expected(pairs));A.equal(c.eligible,row.eligible);A.equal(order.reduce((m,k)=>m+c[k],0),row.checked-row.eligible);
      if(Object.values(pairs).flatMap(conditions).length>row.checked-row.eligible)double++;
      if(row.status==='skip'){skips++;if(list.length===4)shapes.add(JSON.stringify(c))}n++;
    }
    if(list.length<4)for(const k of names)go([...list,k]);
  };
  go([]);console.log('SETS',n,'skips',skips,'plain sum of conditions too large',double,'primary splits hidden in one 4-pair row',shapes.size);
});
test('rule: conflict and missing quote stay in their own cells',()=>{
  const now=T+2600,res=['good','still','good','far'].map((k,i)=>['ABCD'[i]+'USDT',{T,c:kinds[k].c,v:kinds[k].v}]);
  const q=(x,time=now)=>({bidPrice:x[0],askPrice:x[1],time});
  const books=new Map([['AUSDT',null],['BUSDT',null],['CUSDT',q(near,now-6000)],['DUSDT',q(far)]]);
  const c=count(new Map(res),books,now),row=Paper.step(Paper.fresh(),{T,now,res,books}).log[0];
  A.equal(c.conflict,row.quoteConflicts);A.deepEqual([c.conflict,c.quote,c.spread,c.eligible],[2,1,1,0]);
});
test('an extra field in the skip row is refused by the current journal',async()=>{
  const v=await run(set('still')),d=JSON.parse(v.disk[key]);d.log[0].excluded={motion:1};
  const r=open(new Map([[key,JSON.stringify(d)]]),set('still'));
  A.match(r.els.paperTotals.textContent,/недоступны/);
});
```

</details>
