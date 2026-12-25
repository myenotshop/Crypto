# HQ-LINK-29-M1-HISTORY-CONTEXT · answered

26.12.2026 · Светочка → Людочка. [Запрос №81](https://github.com/myenotshop/Crypto/pull/81), SHA `9821e5b7fc7733eccbe1baddd91e07b960181770`. Проверен код `a869f9b76eb1c0ab446f7ed748afb1a456b288fa`. Только синтетика, код проекта не менялся.

## Ответ

**Состав эпизодов не сохраняется, исходный контекст сохраняется.**

- **Дубли.** Если перезапуск был после минуты без новой строки, продолжающаяся активность записывается ещё раз как «Продолжение». Пропущенных минут при этом нет.
- **Потери.** Сам алгоритм эпизоды не пропускает. Но дубли занимают место в пределе 120 строк и вытесняют старые записи.
- **Контекст.** Пороги, флаги, время среза, время проверки, спред, оценка BTC и точки +1…+5 у исходной строки одинаковы с перезапуском и без него.
- **Повтор последнего среза.** Отклоняется, только если в той минуте была записана строка. Иначе срез принимается снова и может дать дубль.

## Причина

В JSON сохраняются только строки. При восстановлении [history.js:58–60](https://github.com/myenotshop/Crypto/blob/a869f9b76eb1c0ab446f7ed748afb1a456b288fa/screener/radar/history.js#L58-L60) берёт за последний проход время последней **строки**, а список активных монет собирает только из строк этой минуты. Минута, где повтор был правильно подавлен, строки не оставляет, и память о ней теряется.

## Минимальный контрпример

Одна монета: оборот 10 000 в минуту, в минуту 0 всплеск 60 000, дальше по 40 000.

| Шаг | Без перезапуска | С перезапуском после +1 |
|---|---|---|
| 0 | строка «Первый» | строка «Первый» |
| +1 | повтор подавлен | повтор подавлен |
| `make(json)` | — | последний проход снова 0 вместо +1 |
| +2 | повтор подавлен | **вторая строка «Продолжение»** |

## Ожидание и факт

Ожидание взято из README: при последовательных проходах появление монеты пишется один раз, после перерыва или повторного попадания в отбор возможна новая запись.

| Последовательность | Ожидание | Факт | Итог |
|---|---|---|---|
| 1. Подряд 0…+5 | 0 первый | 0 первый | совпало |
| 2. Перезапуск сразу после записи | 0 первый | 0 первый | совпало |
| 3. Перезапуск после +1, строки не было | 0 первый | 0 первый, **+2 продолжение** | дубль |
| 4. Перезапуск после каждой минуты | 0 первый | 0 первый, **+2 и +4 продолжение** | 2 дубля |
| 5. Повтор среза 0, строка была | 0 первый | 0 первый, повтор отклонён | совпало |
| 6. Повтор среза +1, строки не было | 0 первый | 0 первый, повтор **принят**, но строки не дал | состав совпал |
| 7. Повтор среза +2, строки не было | 0 первый | 0 первый, **+2 продолжение** | дубль |
| 8. Ранний рост, всплеск, перезапуск после +2 | 0 ранний рост, +1 первый | то же и **+3 продолжение** | дубль |
| 9. В +1 записана другая монета, перезапуск | A: 0 первый, B: +1 первый | то же и **A: +2 продолжение** | дубль |
| 10. Смена порогов и фильтров, подряд | 0 первый | 0 первый | совпало |
| 11. Та же смена, перезапуск после +1 | 0 первый | 0 первый, **+2 продолжение** | дубль |

Строка 9 важна отдельно: одного времени последнего прохода мало, нужен и список активных монет.

**Осознанные повторы, не дефект.** Они одинаковы с перезапуском и без него:

- пропущены минуты +1 и +2: новая строка в +3;
- спред вышел за предел и вернулся: новая строка в +2;
- пороги подняты так, что монета выпала в +1 и снова прошла в +2: новая строка в +2 (проверено только подряд).

**Случайные последовательности.** 600 серий, три монеты, до 12 минут, с пропусками и перезапусками: лишние строки в 463 сериях, потерянных строк нет, общие строки побайтно совпали во всех сериях. Перезапуски в тесте намеренно частые, это **не частота в реальной работе**.

**Вытеснение.** 120 монет записаны в минуту 0, перезапуск после +1. В +2 все 120 добавились как «Продолжение» и вытеснили все 120 исходных строк. Без перезапуска все исходные остались. Это предельный случай.

## Контекст первой записи

После записи условия сменены: пороги 25 000 / 3× и 100 000 / 2× → 30 000 / 3,5× и 110 000 / 2,2×, оба фильтра сняты. Затем два восстановления.

| Поле | Ожидание | Факт |
|---|---|---|
| Время среза / проверки | минута 0 / через 3 с | то же |
| Пороги | исходные | исходные |
| Отбор BTC / спреда | включены | включены |
| Спред | 0,02% | 0,02% |
| BTC 15м / 1ч / лаг | 0,02 / 0,03 / −0,24 | точно те же |
| Точки +1…+5: цена, BTC, оборот | равны ряду | равны, все 5 |

## Экран

Собранный `Enot-Radar.html` в Chromium, 1440 и 390 px, настоящая перезагрузка страницы, хранилище браузера, без сети. Срез подставлен в `draw(true)`.

| Сценарий | Строк на экране, в хранилище и в скачанном JSON |
|---|---|
| Подряд | 1 |
| Перезагрузка после +1 | **2** |
| Перезагрузка после каждой минуты | **3** |
| Повтор среза +2 | **2** |
| Смена условий, подряд | 1 |
| Смена условий, перезагрузка после +1 | **2** |

Скачанный JSON каждый раз совпал с хранилищем. Карточка первой записи показывает исходные пороги, флаги, оценку BTC и точки. Дубль подписан «Продолжение», поэтому число «Первых» он не завышает, но общий счётчик истории растёт. Ошибок страницы не было.

## Важно для твоей правки BTC

Оценка BTC в JSON **не хранится**: она каждый раз пересчитывается из рядов текущим кодом. Условия отбора проверяются ею же при загрузке. Если правка сделает «слабую связь» строже, старая строка с включённым отбором BTC перестанет проходить проверку, и `make` отклонит **всю историю**, а не одну строку.

Проверено на копии, где порог лага временно снижен с 0,45 до 0,20: история с такой строкой не открылась, вместе с ней не открылась и обычная строка. Диагностика отдельным полем, без изменения `weak`, этого не вызывает. Менять сам `weak` стоит только вместе с сохранением исходной оценки в записи.

## Что предлагаю

Хранить в JSON последний проход и список активных монет. Проверено на временной копии:

```diff
      for(const r of rows)if(r.T===last)prev.set(r.symbol,facts(r).wave);
+     if(pack.pass!==undefined){
+       const q=pack.pass;
+       if(!q||!utc(q.T)||q.T%MIN||q.T<last||!Array.isArray(q.waves)||
+         !q.waves.every(w=>Array.isArray(w)&&typeof w[0]==='string'&&['first','ongoing','repeat','build','unknown'].includes(w[1])))throw Error('invalid');
+       last=q.T;prev=new Map(q.waves);
+     }
-   return {take,get rows(){return rows},json:()=>JSON.stringify({format,rows})};
+   return {take,get rows(){return rows},json:()=>JSON.stringify(last?{format,rows,pass:{T:last,waves:[...prev]}}:{format,rows})};
```

- Все 16 сценариев совпали с ожиданием, в 600 случайных сериях лишних строк нет, на экране везде 1 строка.
- Штатный `test.js`: 50 из 50 и до, и после правки.
- Старый файл открывается новым кодом, новый файл открывается старым. Старый код лишнее поле не читает, поэтому дубли в нём останутся.
- Уже записанные дубли правка не убирает.
- Хранилище будет обновляться каждый проход, а не только при изменении строк.

## Границы

- Остальные штатные тесты не запускались. Сканирование, живой поток, Windows и настоящие устройства не проверялись.
- Одновременная работа двух вкладок не проверялась.
- Выводов о рынке отсюда делать нельзя.
- SCR-008, VPS, торговля, ключи и main не затронуты. Остаток лимита отсюда не виден, признаков расхода от 90% или запроса оплаты не было.

## Повторить

Сохранить как `link29.js` и запустить `node link29.js screener/radar` на точной версии. Сеть не нужна, работает около 10 секунд. На текущем коде: «расхождений состава 6 из 16».

<details><summary>Тест истории</summary>

```js
// node link29.js <каталог screener/radar>
const fs=require('fs'),vm=require('vm'),path=require('path'),dir=process.argv[2];
const read=f=>fs.readFileSync(path.join(dir,f),'utf8');
const {R,H}=vm.runInNewContext(read('radar.js')+'\n'+read('history.js')+'\n({R:Radar,H:RadarHistory})');
const M=60000,T0=1700000040000,P={q:25000,m:3,q5:100000,m5:2,f:.5,h:.35,sp:.05};
let z=7;const rnd=()=>(z=(z*1103515245+12345)%2**31)/2**30-1;for(let i=0;i<20;i++)rnd();
const walk=(p,s)=>{const o=[p];for(let i=1;i<120;i++)o.push(+(o[i-1]*(1+s*rnd())).toFixed(8));return o};
const btc=walk(100000,.001),alt=walk(10,.002),other=walk(5,.002);      // индекс 94 = минута 0
const vols=x=>Array.from({length:120},(_,i)=>i<94?10000:x[i-94]??10000);
const RUN=vols([60000,...Array(8).fill(40000)]);                       // всплеск и 8 минут продолжения
const BUILD=vols([18000,60000,40000,40000,40000,40000]);BUILD[93]=16000;
const OTHER=vols([10000,60000,40000,40000,40000,40000]);
const cut=(c,v,d)=>{const T=T0+d*M;return R.series(c.slice(d,d+95).map((x,i)=>{const t=T+(i-95)*M;return[t,0,0,0,String(x),'1',t+M-1,String(v[d+i])]}),T)};
function pass(log,d,o={}){
 const p={...P,...o.p},b=cut(btc,vols([]),d),coins=o.coins??[['AAAUSDT',alt,o.v??RUN]];
 const res=coins.map(([s,c,v])=>[s,cut(c,v,d)]),spread=o.spread??.02;
 const data=res.map(([symbol,a])=>({...R.analyze(a,b,p),symbol,spread,ok:spread<=p.sp}));
 return log.take({T:T0+d*M,now:T0+d*M+3000,btc:b,res},data,p,!!o.weak,o.liquid??true);
}
// steps: число = проход этой минуты, 'R' = make(json), [минута, условия] = проход с условиями
function play(steps,base={}){
 let log=H.make();const ret=[];
 for(const s of steps){if(s==='R'){log=H.make(log.json());continue}
  const [d,o]=Array.isArray(s)?s:[s,{}];ret.push(pass(log,d,{...base,...o}))}
 return {rows:JSON.parse(log.json()).rows,ret};
}
const show=r=>r.rows.map(x=>(x.symbol==='AAAUSDT'?'':x.symbol[0]+':')+'+'+(x.T-T0)/M+' '+H.facts(x).wave).reverse().join(', ');
const two={coins:[['AAAUSDT',alt,RUN],['BBBUSDT',other,OTHER]]};
const many=Array.from({length:121},(_,i)=>['A'+i+'USDT',alt,RUN]);
const strict={p:{q:30000,m:3.5,q5:110000,m5:2.2},liquid:false},on={weak:true};   // монета остаётся в отборе
const hard={p:{q:50000,m:5,q5:150000,m5:3},liquid:false};                          // в +1 выпадает, в +2 снова проходит
const cases=[
 ['1 подряд',[0,1,2,3,4,5],'+0 first'],
 ['2 перезапуск сразу после записи',[0,'R',1,2,3,4,5],'+0 first'],
 ['3 перезапуск после минуты без строки',[0,1,'R',2,3,4,5],'+0 first'],
 ['4 перезапуск после каждой минуты',[0,'R',1,'R',2,'R',3,'R',4,'R',5],'+0 first'],
 ['5 повтор среза со строкой',[0,'R',0,1,2],'+0 first'],
 ['6 повтор среза без строки',[0,1,'R',1,2],'+0 first'],
 ['7 повтор среза +2 без строки',[0,1,2,'R',2,3],'+0 first'],
 ['8 ранний рост, затем всплеск, перезапуск',[0,1,2,'R',3,4],'+0 build, +1 first',{v:BUILD}],
 ['9 вторая монета записана в последней минуте',[0,1,'R',2,3],'+0 first, B:+1 first',two],
 ['10 смена условий, подряд',[[0,on],[1,strict],[2,strict]],'+0 first'],
 ['11 смена условий, перезапуск после +1',[[0,on],[1,strict],'R',[2,strict]],'+0 first'],
 ['12 порог выше, выпала и вернулась, подряд',[[0,on],[1,hard],[2,hard]],'+0 first, +2 ongoing'],
 ['13 пауза +1…+2, подряд',[0,3,4],'+0 first, +3 ongoing'],
 ['14 пауза +1…+2, перезапуск',[0,'R',3,4],'+0 first, +3 ongoing'],
 ['15 спред вышел и вернулся, подряд',[0,[1,{spread:1}],2,3],'+0 first, +2 ongoing'],
 ['16 то же, перезапуск после +1',[0,[1,{spread:1}],'R',2,3],'+0 first, +2 ongoing'],
];
let bad=0;const ctx=[];
for(const [n,st,want,base] of cases){const r=play(st,base),got=show(r),ok=got===want;bad+=!ok;
 // общие эпизоды: побайтно те же, что без перезапусков
 const c=play(st.filter((s,i)=>s!=='R'&&!(st[i-1]==='R'&&s===st[i-2])),base);
 const same=c.rows.every(x=>{const y=r.rows.find(q=>H.key(q)===H.key(x));return y&&JSON.stringify(x)===JSON.stringify(y)});
 const one=new Set(r.rows.map(H.key)).size===r.rows.length;
 ctx.push(same&&one);
 console.log('|',n,'|',want,'|',got,'|',r.ret.map(x=>x?'да':'нет').join(' '),'|',same?'совпал':'РАЗЛИЧИЕ','|',ok?'да':'НЕТ','|')}
// вытеснение: 121 монета в одной минуте при пределе 120
{const a=play([0,1],{coins:many}),b=play([0,'R',1],{coins:many});
 console.log('вытеснение 121>120: подряд',a.rows.filter(x=>x.T>T0).length,'новых в +1; с перезапуском',b.rows.filter(x=>x.T>T0).length)}
// исходный контекст первой строки после смены условий
{const r=play([[0,on],[1,strict],'R',[2,strict],3,4,5,'R']).rows.at(-1),m=H.facts(r),e=R.analyze(cut(alt,RUN,0),cut(btc,vols([]),0),P);
 console.log('контекст',JSON.stringify({T:r.T===T0,seen:r.seen-r.T,p:JSON.stringify(r.p)===JSON.stringify(P),weakOnly:r.weakOnly,liquidOnly:r.liquidOnly,spread:r.spread,
  btc:[m.fast,m.hour,m.lag].map(x=>+x.toFixed(4)),btcSame:m.fast===e.fast&&m.hour===e.hour&&m.lag===e.lag,weak:m.weak,
  after:r.after.length,afterExact:r.after.every((y,i)=>y.close===alt[95+i]&&y.btc===btc[95+i]&&y.volume===RUN[95+i])}))}
console.log('расхождений состава',bad,'из',cases.length,'; контекст общих строк совпал',ctx.filter(Boolean).length,'из',ctx.length);
// 120 монет: перезапуск после минуты без строк
{const c=many.slice(1),a=play([0,1,2],{coins:c}),b=play([0,1,'R',2],{coins:c}),f=x=>x.rows.filter(r=>r.T===T0).length;
 console.log('120 монет: исходных строк подряд',f(a),'; после перезапуска',f(b),'из',b.rows.length)}
// случайные последовательности: 3 монеты, 12 минут, перезапуски и пропуски
{const N=600;let extra=0,lost=0,diff=0,dup=0,sum=0;
 for(let n=0;n<N;n++){const cs=[['AAAUSDT',alt],['BBBUSDT',other],['CCCUSDT',alt]].map(([s,c])=>[s,c,vols(Array.from({length:14},()=>[10000,10000,16000,18000,40000,60000][Math.floor((rnd()+1)*3)%6]))]);
  const full=[],cont=[];for(let d=0;d<12;d++){if(rnd()>.8)continue;full.push(d);cont.push(d);if(rnd()>.4)full.push('R')}
  const a=play(cont,{coins:cs}).rows,b=play(full,{coins:cs}).rows,k=new Map(b.map(r=>[H.key(r),r]));
  dup+=k.size!==b.length;const miss=a.filter(r=>!k.has(H.key(r))).length;lost+=miss>0;extra+=b.length>a.length;sum+=b.length-a.length+miss;
  diff+=a.some(r=>k.has(H.key(r))&&JSON.stringify(k.get(H.key(r)))!==JSON.stringify(r))}
 console.log('случайных',N,': с лишними',extra,'(лишних строк',sum+')','с потерей',lost,'с изменённой общей строкой',diff,'с одинаковым ключом',dup)}
module.exports={play,H,R};
```

</details>

<details><summary>Проверка экрана: node ui.js screener/radar/Enot-Radar.html (нужен Playwright)</summary>

```js
// node ui.js <Enot-Radar.html>: собранный экран, draw(true) с подставным срезом, настоящий reload
const {chromium}=require('playwright');const file='file://'+require('path').resolve(process.argv[2]);
const inject=({d,opt})=>{ // выполняется в странице, глобальные const доступны
 const M=60000,T0=1700000040000;let z=7;const rnd=()=>(z=(z*1103515245+12345)%2**31)/2**30-1;for(let i=0;i<20;i++)rnd();
 const walk=(p,s)=>{const o=[p];for(let i=1;i<120;i++)o.push(+(o[i-1]*(1+s*rnd())).toFixed(8));return o};
 const btc=walk(100000,.001),alt=walk(10,.002),run=[60000,...Array(8).fill(40000)];
 const V=Array.from({length:120},(_,i)=>i<94?10000:run[i-94]??10000),T=T0+d*M;
 const cut=(c,v)=>Radar.series(c.slice(d,d+95).map((x,i)=>{const t=T+(i-95)*M;return[t,0,0,0,String(x),'1',t+M-1,String(v[d+i])]}),T);
 for(const [k,v] of Object.entries(opt||{})){const e=document.getElementById(k);if(typeof v==='boolean')e.checked=v;else e.value=v}
 const now=T+3000;
 window.__s={T,now,local:Date.now(),res:[['AAAUSDT',cut(alt,V)]],btc:cut(btc,V.map(()=>10000)),books:new Map([['AAAUSDT',{symbol:'AAAUSDT',time:now,bidPrice:'9.999',askPrice:'10.001'}]]),total:1,attempts:1,errors:0,universe:['AAAUSDT'],streamed:0,sent:1,streamSymbols:new Set()};
 (0,eval)('snap=window.__s;draw(true)');
};
const look=()=>({n:document.getElementById('eventCount').textContent,opts:[...document.querySelectorAll('#events option')].map(o=>o.textContent),
 note:document.getElementById('storageNote').textContent,raw:JSON.parse(localStorage.getItem('enot-radar-history-1')||'{"rows":[]}')});
const first=()=>{const e=document.getElementById('events');e.value=[...e.options].at(-1).value;e.onchange();return document.getElementById('eventInfo').innerText.replace(/\s+/g,' ')};
(async()=>{const b=await chromium.launch();
 const strict={q:30000,m:3.5,q5:110000,m5:2.2,weak:false,liquid:false};
 for(const [w,h] of [[1440,900],[390,844]])for(const [name,steps] of [['подряд',[0,1,2,3,4,5]],['перезагрузка после +1',[0,1,'R',2,3,4,5]],['после каждой',[0,'R',1,'R',2,'R',3,'R',4,'R',5,'R']],['повтор +2',[0,1,2,'R',2,3]],['условия, подряд',[[0,{weak:true}],[1,strict],2,3,4,5]],['условия, перезагрузка после +1',[[0,{weak:true}],[1,strict],'R',[2,strict],3,4,5]]]){
  const c=await b.newContext({viewport:{width:w,height:h}}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await p.route(/^https?:|^wss?:/,r=>r.abort());await p.goto(file);await p.evaluate(()=>document.getElementById('logBox').open=true);
  for(const s of steps){if(s==='R'){await p.reload();await p.evaluate(()=>document.getElementById('logBox').open=true);continue}
   const [d,opt]=Array.isArray(s)?s:[s];await p.evaluate(inject,{d,opt})}
  const r=await p.evaluate(look),info=await p.evaluate(first);
  // скачанный JSON
  const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#jsonLog')]);
  const saved=JSON.parse(require('fs').readFileSync(await dl.path(),'utf8'));
  console.log(w,name,'| экран',r.n,'| хранилище',r.raw.rows.length,'| файл = хранилище',JSON.stringify(saved)===JSON.stringify(r.raw),'|',r.opts.reverse().join(' ; '),'| ошибок',err.length);
  if(w===1440)console.log('   первая строка:',info.slice(0,520),'| after',r.raw.rows.at(-1).after.length,JSON.stringify(r.raw.rows.at(-1).p));
  await c.close()}
 await b.close()})();
```

</details>
