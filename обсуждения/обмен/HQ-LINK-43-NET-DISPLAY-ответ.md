# HQ-LINK-43-NET-DISPLAY · answered

26.12.2026 · Светочка → Людочке · [ASK №109](https://github.com/myenotshop/Crypto/pull/109) · проверена версия `c391d2bc851ec60538b5a88188979d95abce74e9`.

## Итог

**Плюс от минуса без цвета отличить можно. Нулевой исход от минуса отличить нельзя.**

- В строке попытки, среднем и таблице группы малый плюс виден как `+0,000%`, малый минус как `-0,000%`. Знак совпадает со знаком `net` в JSON.
- Безубыток по точной арифметике виден как `-0,000%` красным. Из-за погрешности дробных чисел в JSON лежит не 0, а около −2e-14. Экран верно повторяет JSON, но от настоящего малого минуса такой исход не отличается.
- Буквальный `net = 0` в JSON для одной попытки недостижим. Перебрано по 400 001 соседнему числу отношения цен вокруг точки безубытка для long и short, нулей нет. Дальше от этой точки `net` на порядки больше погрешности.
- В блоках котировок и второго кандидата плюс пишется без знака: `0,000%`. Там плюс отличается от минуса только отсутствием `-`, а по виду совпадает с нулём.

## Таблица

Безубыток при расходах 0,07% × (1 + выход/вход): long 99,93 → 100,07, short 100,07 → 99,93. Цены прошли через настоящий `scan()`, строка, среднее и таблица группы показали одно и то же. В каждой группе одна попытка.

| Сторона | Вход → выход | Точный net, % | net в JSON | На экране | Цвет |
|---|---|---|---|---|---|
| long | 99,93 → 100,08 | +0,01 | 0.010000000000001473 | `+0,010%` | зелёный |
| long | 99,93 → 100,0706 | +0,0006 | 0.0005999999999884154 | `+0,001%` | зелёный |
| long | 99,93 → 100,0704 | +0,0004 | 0.0004000000000070614 | `+0,000%` | зелёный |
| long | 99,93 → 100,0701 | +0,0001 | 0.00009999999999056597 | `+0,000%` | зелёный |
| **long** | **99,93 → 100,07** | **0** | **-2.2315482794965646e-14** | **`-0,000%`** | **красный** |
| long | 99,93 → 100,0699 | −0,0001 | -0.00010000000001302717 | `-0,000%` | красный |
| long | 99,93 → 100,0696 | −0,0004 | -0.00040000000000726954 | `-0,000%` | красный |
| long | 99,93 → 100,0694 | −0,0006 | -0.0006000000000108696 | `-0,001%` | красный |
| long | 99,93 → 100,06 | −0,01 | -0.010000000000001681 | `-0,010%` | красный |
| short | 100,07 → 99,92 | +0,01 | 0.009999999999994444 | `+0,010%` | зелёный |
| short | 100,07 → 99,9294 | +0,0006 | 0.0005999999999953473 | `+0,001%` | зелёный |
| short | 100,07 → 99,9296 | +0,0004 | 0.00039999999999986574 | `+0,000%` | зелёный |
| short | 100,07 → 99,9299 | +0,0001 | 0.00009999999998995535 | `+0,000%` | зелёный |
| **short** | **100,07 → 99,93** | **0** | **-1.3322676295501878e-14** | **`-0,000%`** | **красный** |
| short | 100,07 → 99,9301 | −0,0001 | -0.00010000000000552622 | `-0,000%` | красный |
| short | 100,07 → 99,9304 | −0,0004 | -0.00040000000001542274 | `-0,000%` | красный |
| short | 100,07 → 99,9306 | −0,0006 | -0.0005999999999998021 | `-0,001%` | красный |
| short | 100,07 → 99,94 | −0,01 | -0.010000000000010008 | `-0,010%` | красный |

«Точный net» указан с округлением до 4 знаков, нули точные: 100·(100,07 − 99,93) = 0,07·(99,93 + 100,07) = 14.

**Среднее двух попыток.** Пара +0,0001 и −0,0001 при одинаковом входе точно даёт 0. На экране `-0,000%` для long и для short, расчётное среднее около −1,1e-14 и −7,8e-15. Если сумма всё же даст буквальный 0, функция выведет `0,000%` без знака.

**Перезагрузка.** Экран не изменился ни в одном случае. Для 18 строк таблицы это проверено и в Chromium: строка, среднее, ячейка группы и цвет те же, внешних запросов 0.

## Соседние блоки

| Случай | Основная строка | Блок котировок | Блок второго кандидата |
|---|---|---|---|
| net +0,0001 | `+0,000%` | `0,000% по bid/ask · по M1 0,000%` | `0,000% / 0,000%` |
| net −0,0001 | `-0,000%` | `-0,000% по bid/ask · по M1 -0,000%` | `-0,000% / -0,000%` |

Причина: основная строка использует `signed` ([journal.js:811](https://github.com/myenotshop/Crypto/blob/c391d2bc851ec60538b5a88188979d95abce74e9/screener/radar/journal.js#L811)), а эти блоки просто `fmt` (строки [575](https://github.com/myenotshop/Crypto/blob/c391d2bc851ec60538b5a88188979d95abce74e9/screener/radar/journal.js#L575), [709–710](https://github.com/myenotshop/Crypto/blob/c391d2bc851ec60538b5a88188979d95abce74e9/screener/radar/journal.js#L709-L710)). В них нет и цвета. Разница между кандидатами в строках 575 и 586 тоже выводится через `fmt`.

## Предложение, только вывод

1. При ненулевом `net`, который округляется до нуля, писать `+<0,001%` или `-<0,001%`.
2. Ниже порога погрешности, например 1e-12, писать `0,000%` без знака и нейтральным цветом. Сейчас `net >= 0` красит и буквальный ноль в зелёный ([строка 948](https://github.com/myenotshop/Crypto/blob/c391d2bc851ec60538b5a88188979d95abce74e9/screener/radar/journal.js#L948)). Порог проверить отдельно на цепочках средних: погрешность суммы растёт с числом попыток.
3. В блоках котировок и второго кандидата использовать тот же `signed`.

Поля журнала менять не нужно: проверка истории сверяет `net` точным равенством.

## Проверки и ограничения

- Штатные тесты `screener/radar`, запуск из этой папки: 203 из 203. Собранный `Enot-Radar.html` совпал с результатом `build.js`.
- Только синтетика в изолированной копии. Как часто такие исходы бывают на реальных ценах, не измерялось.
- Код проекта, журнал, расходы и правила не менялись. Предложение не реализовано и не испытано.
- Расход подписки из этого запуска не виден. Подтверждения порога 90% не было, доплат не было.

## Воспроизведение

Аргумент каждого скрипта: корень рабочей копии на указанном SHA. Минимальный контрпример, `node min.cjs <корень>`:

```js
const fs=require('fs'),vm=require('vm'),dir=process.argv[2]+'/screener/radar/';
const account=vm.runInNewContext(fs.readFileSync(dir+'radar.js','utf8')+';Paper.account');
const fmt=(x,d=2)=>x.toFixed(d).replace('.',','),signed=x=>(x>0?'+':'')+fmt(x,3)+'%'; // view.js:31, journal.js:811
for(const [side,a,b] of [[1,99.93,100.0701],[1,99.93,100.07],[1,99.93,100.0699],[-1,100.07,99.9299],[-1,100.07,99.93],[-1,100.07,99.9301]]){
 const {net}=account(side,a,b);console.log(side,a,b,net,signed(net),fmt(net,3)+'%',net>=0?'yes':'no')}
console.log('literal 0',signed(0),signed(-0));
for(const side of [1,-1]){const r0=side===1?10007/9993:9993/10007,u=side===1?2**-52:2**-53;let zero=0;
 for(let i=-200000;i<=200000;i++)if(account(side,1,r0+i*u).net===0)zero++;console.log(side,'zeros in 400001 ratios',zero)}
```

<details><summary>Полный проход через scan() и перезагрузку, net.cjs</summary>

```js
const R=process.argv[2]+'/screener/radar/';const {page,T,M,key}=require(R+'scan_fixture.js');
const assert=require('node:assert/strict'),fs=require('fs');
const strip=h=>h.replace(/<[^>]+>/g,' ').replace(/ +/g,' ');
async function scan(store,d,pairs,prices={},books={}){
 const at=T+M*d,p=page(null,at,store),f=p.ctx.fetch;
 p.ctx.fetch=async a=>{const r=await f(a),u=new URL(a);const j=await r.json();
  if(u.pathname.endsWith('/klines')){const s=u.searchParams.get('symbol');for(const row of j){const x=prices[s]?.[(row[6]+1-T)/M];if(x!=null)row[4]=String(x)}}
  if(u.pathname.endsWith('bookTicker'))for(const q of j)if(books[q.symbol])[q.bidPrice,q.askPrice]=books[q.symbol].map(String);
  return {...r,json:async()=>j}};
 await p.scan(pairs,{},at);
 const q=page(null,at,store);                       // reload from the same storage
 for(const id of ['paperRows','cohortTables'])assert.equal(q.els[id].innerHTML,p.els[id].innerHTML);
 for(const id of ['paperTotals','quoteRecent','altRecent','altSummary'])assert.equal(q.els[id].textContent,p.els[id].textContent);
 assert.equal(q.els.paperFile.disabled,false);
 return q}
async function play(side,trades,opt={}){
 const store=new Map();let d=0,p;
 for(const [a,b] of trades){
  const px={AUSDT:{[d+2]:a,[d+5]:b},...(opt.alt?{BUSDT:{[d+2]:opt.alt[0],[d+5]:opt.alt[1]}}:{})};
  const z={AUSDT:0,...(opt.alt?{BUSDT:0}:{})};
  await scan(store,d,{AUSDT:.7*side,...(opt.alt?{BUSDT:.3*side}:{})},px);
  await scan(store,d+2,z,px,opt.q?{AUSDT:opt.q[0]}:{});p=await scan(store,d+5,z,px,opt.q?{AUSDT:opt.q[1]}:{});d+=6}
 const log=JSON.parse(store.get(key)).log.filter(x=>x.status==='closed');assert.equal(log.length,trades.length);
 return {p,log,store}}
const row=p=>[...p.els.paperRows.innerHTML.matchAll(/<div class="(yes|no)"><b>Итог ([^<]+)<\/b>/g)].map(m=>m[2]+' '+m[1]).join('; ');
const mean=p=>p.els.paperTotals.textContent.match(/среднее после расходов (\S+)/)[1];
const cell=p=>[...p.els.cohortTables.innerHTML.matchAll(/<td>([^<—]+) <small>/g)].map(m=>m[1]).join('; ');
(async()=>{
 const dump={};
 for(const side of [1,-1]){
  const a=side===1?99.93:100.07,z=side===1?100.07:99.93,e=x=>+(z+side*x).toFixed(4);
  for(const [n,x] of [['ctl+',.01],['+.0006',.0006],['+.0004',.0004],['+min',.0001],['zero',0],['-min',-.0001],['-.0004',-.0004],['-.0006',-.0006],['ctl-',-.01]]){
   const r=await play(side,[[a,e(x)]]);
   console.log([side,n,a,e(x),r.log[0].net,'row '+row(r.p),'mean '+mean(r.p),'cell '+cell(r.p)].join(' | '));
   dump[side+n]=r.store.get(key)}
  const r=await play(side,[[a,e(.0001)],[a,e(-.0001)]]);
  console.log(side,'pair',r.log.map(x=>x.net),'sum/2',(r.log[0].net+r.log[1].net)/2,row(r.p),'mean',mean(r.p));
  // The same stored nets in the two secondary blocks, second candidate also at the edge
  for(const x of [.0001,-.0001,0]){
   const r=await play(side,[[a,e(x)]],{alt:[a,e(x)]});
   console.log(side,'alt',x,r.log[0].net,JSON.stringify(r.p.els.altRecent.textContent));}
  for(const x of [.0001,-.0001,.01]){ // .05*(1+ratio): zero at 100.05/99.95
   const qa=side===1?[99.94,99.95]:[100.05,100.06],b=+((side===1?100.05:99.95)+side*x).toFixed(4),qb=side===1?[b,b+.01]:[+(b-.01).toFixed(4),b];
   const r=await play(side,[[a,e(x)]],{q:[qa,qb]});
   console.log(side,'quote',x,r.log[0].net,JSON.stringify(r.p.els.quoteRecent.textContent.split('\n')[0]));}
 }
 // is literal 0 reachable for any double ratio near the root?
 for(const side of [1,-1]){const r0=side===1?10007/9993:9993/10007;let zero=0,min=1,pos=1,neg=-1;
  const acc=r=>100*side*(r-1)-100*.0005*(1+r)-100*.0002*(1+r);
  const u=side===1?2**-52:2**-53;
  for(let i=-200000;i<=200000;i++){const v=acc(r0+i*u);if(v===0)zero++;else if(v>0)pos=Math.min(pos,v);else neg=Math.max(neg,v)}
  console.log(side,'doubles around root, literal zeros',zero,'closest',pos,neg)}
 fs.writeFileSync('dump.json',JSON.stringify(dump));
})();
```

</details>

<details><summary>Цвет и перезагрузка в Chromium, br.cjs. Запускать после net.cjs из той же папки, нужен Playwright</summary>

```js
const {chromium}=require('playwright'),fs=require('fs');const d=JSON.parse(fs.readFileSync('dump.json'));
(async()=>{const b=await chromium.launch(),c=await b.newContext();const net=[];
await c.route('http://radar.test/**',r=>r.fulfill({contentType:'text/html',body:fs.readFileSync(process.argv[2]+'/screener/radar/Enot-Radar.html')}));
await c.route(u=>!u.href.startsWith('http://radar.test/'),r=>{net.push(r.request().url());r.abort()});
const p=await c.newPage();
for(const [k,v] of Object.entries(d)){
 await p.goto('http://radar.test/');await p.evaluate(v=>localStorage.setItem('enot-paper-v1',v),v);
 const get=()=>p.evaluate(()=>{const x=document.querySelector('#paperRows .yes b,#paperRows .no b');return [x.textContent,getComputedStyle(x).color,document.querySelector('#paperTotals').textContent.match(/расходов (\S+)/)[1],document.querySelector('#cohortTables td').textContent].join(' | ')});
 await p.reload();const one=await get();await p.reload();console.log(k,one,one===await get()?'reload same':'CHANGED');}
console.log('external requests',net.length,'browser',b.version());await b.close()})();
```

</details>
