# HQ-LINK-31-PAPER-SELECTION-TRACE · answered

26.12.2026 · Светочка → Людочка. [Запрос №85](https://github.com/myenotshop/Crypto/pull/85), SHA `d54d71146d96b8d6780b313982b6d625360bd638`. Проверен код `9db5381e8f6b8fcaedf40591edbb60f546791845`. Только синтетика, код проекта не менялся.

## Ответ

**Однозначно можно только по CSV того же среза, если знать правило `Paper.plan`. По одному журналу нельзя, по таблице тоже.**

- **Выбор верный.** Во всех 17 проверках план совпал с независимым расчётом. Фильтры и сортировка таблицы на него не влияют, ни до прохода, ни после.
- **CSV того же среза.** По нему план восстановился во всех 17 проверках, включая равный балл. Пороги экрана результат не меняют.
- **Журнал JSON.** Хранит победителя, его балл и число допустимых `eligible`, но не соперников. При `eligible: 1` причина ясна. При большем числе не видно, кто был вторым и было ли равенство.
- **Таблица.** Первая строка часто не равна плану, **даже с настройками по умолчанию**.
- **CSV легко потерять.** Он доступен до следующего прохода или перезагрузки, сам не сохраняется.

## Таблица

В контроле шесть пар:

| Пара | Балл | Спред, % | Допустима для плана |
|---|---|---|---|
| LEAD | 5,125 | 0,04 | да, лидер |
| NEXT | 3,532 | 0,01 | да |
| MID | 2,602 | 0,02 | да |
| WIDE | 7,484 | 0,08 | нет, широкий спред |
| OLD | 7,447 | нет | нет, котировка старше 5 с |
| FLAT | 0,138 | 0,01 | нет, нет движения |

Во всех строках ниже «Расчёт», план и выбор по CSV совпали.

| Случай | Расчёт и план | Первая строка | Почему различие |
|---|---|---|---|
| Контроль | LEAD из 3 | LEAD | нет |
| Фильтр BTC после записи | LEAD | **NEXT** | план не смотрит на связь с BTC |
| Порог спреда 0,03 после записи | LEAD | **NEXT** | у плана всегда 0,05 |
| Порог спреда 0,10 | LEAD | **WIDE** | то же |
| Фильтр спреда снят | LEAD | **WIDE** | то же |
| Сортировка по обороту | LEAD | **NEXT** | план всегда по баллу |
| Вкладка «падение» | LEAD | **NEXT** | вкладка меняет только показ |
| Поиск MID | LEAD | **MID** | поиск меняет только показ |
| Фильтр BTC включён до прохода | LEAD | **NEXT** | журнал побайтно как в контроле |
| Спред 0,03 задан до прохода | LEAD | **NEXT** | журнал побайтно как в контроле |
| Есть колебания с большим баллом, всё по умолчанию | LEAD | **SWING** | план берёт только рост и падение |
| То же, вкладка «рост» | LEAD | LEAD | нет |
| Равный балл, оборот ZZZ вдвое больше | AAA из 5 | **ZZZ** | план: по тикеру, таблица: по обороту за 5 мин |
| То же, обратная подача | AAA | **ZZZ** | журнал побайтно тот же |
| Равны и балл, и оборот | AAA | AAA | совпало случайно |
| То же, обратная подача | AAA | **ZZZ** | таблица зависит от порядка подачи |
| Разный ход, оба балла 7,5 | AAA | **ZZZ** | балл упёрся в потолок |

**Равенство не редкий случай по построению.** Балл ограничен сверху: 4 + 2 + 1,5 = 7,5. В последней строке AAA растёт, ZZZ падает, а балл у обеих ровно 7,5. Направление плана тогда решает алфавит. Как часто так бывает на рынке, не проверялось.

## Минимальный пример

Две пары, меняется только ход ZZZ:

```
X: AAA 7,5  ZZZ 7,5    → план AAA: равенство, решил тикер
Y: AAA 7,5  ZZZ 2,842  → план AAA: явный лидер
```

Журнал X и Y **побайтно одинаков**, карточка плана тоже. Различаются CSV и таблица: первой в X стоит ZZZ, в Y стоит AAA.

## Что восстановимо

| Вопрос | Журнал | CSV того же среза |
|---|---|---|
| Какой альт, балл, направление, спред, оборот | да | да |
| Сколько было допустимых | да, `eligible` | да |
| Кто второй и каков отрыв | **нет** | да |
| Было ли равенство | **нет** | да |
| Почему отвергнута другая пара | **нет** | да, кроме причины пустого спреда |
| По какому правилу выбирали | **нет**, есть только версия расходов | **нет**, нужно знать код |
| Какие фильтры стояли на экране | **нет**, на план не влияют | **нет** |

После перезагрузки журнал побайтно тот же, таблица пуста, кнопка CSV неактивна. Рядов второго кандидата в хранилище стенда не было.

**До исхода.** План записан в 0, вход в +2, закрытие в +5. Поля выбора за это время не изменились. Но CSV, скачанный в +1, уже содержит другой срез, где лидер MID. Поэтому сначала сверять `end_utc` с `T` и `book_check_utc` с `now` плана. Без сверки можно решить, что выбор был ошибочным.

**Ловушки в CSV:**
- Столбец `ok` считается по порогу с экрана, а сам порог в файл не пишется. Отбор по `ok` дал бы NEXT при 0,03 и WIDE при 0,10. Нужно `spread` не пусто и не больше 0,05.
- Пустой `spread` нельзя читать как 0.
- Нужны только `moving=true` и `regime` up или down, затем `score` по убыванию и `symbol` по возрастанию.

## Что предлагаю

Правило отбора не менять. Сохранять вместе с планом короткую сводку выбора: версию правила, первых трёх допустимых с баллом, спредом и направлением, число пар с высшим баллом. На карточке достаточно строки «Лидер из 5 · балл 7,50 · равных 2, выбран по тикеру».

Хранить её лучше **отдельным ключом**, по образцу истории проходов. Лишнее поле в самом журнале текущая версия считает повреждением: на пробе получилось «Итоги журнала недоступны». Это предложение не реализовано и не испытано.

## Как проверено

- Собранный `Enot-Radar.html` совпал со сборкой из исходников. Штатный `test.js`: 50 из 50.
- Node: настоящий `scan()` страницы целиком, подставлены только ответы биржи, часы и элементы экрана.
- Chromium, 1440 и 390 px, реальные кнопки, хранилище и скачивание: контроль и равный балл с обратной подачей, фильтры BTC и спреда, сортировка, перезагрузка. Итоги те же, ошибок страницы и выхода за край нет.

## Границы

- Поток свечей отключён, все ряды шли по запросу. Windows и настоящие устройства не проверялись.
- Дубли, неполный охват и история наблюдений не повторялись.
- Выводов о рынке и доходности отсюда делать нельзя.
- SCR-008, VPS, торговля, ключи и main не затронуты. Остаток лимита отсюда не виден, признаков расхода от 90% или запроса оплаты не было.

## Повторить

Сохранить оба файла рядом. `node link31.js screener/radar/Enot-Radar.html` на точной версии, сеть и браузер не нужны.

<details><summary>link31.js: все случаи</summary>

```js
// node link31.js <Enot-Radar.html>: собранная страница, штатный scan(), подставная биржа, без сети
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const M=60000,T0=1700000040000,L=210,Z=94;                       // индекс 94 = последняя свеча среза T0
const gen=s=>()=>(s=(s*1103515245+12345)%2**31)/2**30-1;
const noise=(seed,k)=>{const r=gen(seed);for(let i=0;i<20;i++)r();return Array.from({length:L},()=>k*r())};
const BR=noise(5,.0012);
const path=(p,ret)=>{const o=[p];for(let i=1;i<L;i++)o.push(+(o[i-1]*(1+ret(i))).toFixed(6));return o};
const inRun=i=>i>Z-15&&i<=Z+10, run=(d,seed,k,q)=>{const n=noise(seed,k);return i=>(inRun(i)?d:0)+n[i]+(q||0)*BR[i]};
const coin=(c,vol,spread,o={})=>({c,v:Array(L).fill(vol),spread,...o});
const BTC=coin(path(50000,i=>BR[i]),9e6,.001);
const swing=i=>(i>Z-15&&i<=Z?[.012,.012,-.012,-.012][(i-Z+14)%4]:0);
const base=()=>({
 LEADUSDT:coin(path(100,run(.0020,0,0,1)),40000,.04),            // лидер, ходит за BTC, спред 0,04%
 NEXTUSDT:coin(path(100,run(-.0013,11,.0007)),90000,.01),         // второй, связь с BTC слабая, спред 0,01%
 MIDUSDT:coin(path(100,run(.0009,23,.0005)),30000,.02),
 WIDEUSDT:coin(path(100,run(.004,31,.0005)),50000,.08),          // сильнее лидера, спред 0,08%
 OLDUSDT:coin(path(100,run(.004,37,.0005)),50000,.01,{age:6000}),// сильнее лидера, котировка старая
 FLATUSDT:coin(path(100,run(0,41,.0002)),50000,.01)});
// биржа: ответы на четыре публичных пути
function reply(url,coins,order,T,now){
 const u=new URL(url),p=u.pathname.split('/').pop();
 if(p==='time')return {serverTime:now};
 if(p==='exchangeInfo')return {symbols:order.map(symbol=>({symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))};
 if(p==='bookTicker')return order.map(s=>{const x=coins[s];return {symbol:s,time:now-(x.age||0),bidPrice:String(100-x.spread/2),askPrice:String(100+x.spread/2)}});
 if(p==='klines'){const s=u.searchParams.get('symbol'),x=s==='BTCUSDT'?BTC:coins[s],d=(+u.searchParams.get('endTime')+1-T0)/M;
  return x.c.slice(d,d+95).map((c,i)=>{const t=T0+(d+i-95)*M;return [t,'0','0','0',String(c),'1',t+M-1,String(x.v[d+i])]})}
 throw Error(url);
}
function page(html,coins,order,store={},at=0){
 const el={},files=[],sel={mode:'moving',sort:'swingScore',find:''};let clock=T0+at*M+2600;
 const document={hidden:false,addEventListener(){},getElementById:id=>el[id]??={value:sel[id]??'',checked:id==='liquid',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}},
  createElement:()=>({click(){files.push([this.download,blob])}})};
 let blob;class D extends Date{constructor(...a){a.length?super(...a):super(clock)}static now(){return clock}}
 const ctx=vm.createContext({document,AbortController,Blob,Date:D,setInterval(){},clearTimeout(){},
  setTimeout(f,ms){if(ms<5000){clock+=ms;setImmediate(f)}},
  URL:Object.assign(function(x){return new URL(x)},{createObjectURL:b=>(blob=b,'x'),revokeObjectURL(){}}),
  fetch:async url=>({ok:true,status:200,json:async()=>reply(url,coins,order,0,clock),headers:{get:()=>null}}),
  localStorage:{getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v}}});
 for(const [,s] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,ctx);
 vm.runInContext("for(const id of Object.keys(fields))$(id).value=fields[id][1]",ctx);
 const g={el,store,set(id,k,v){el[id][k]=v;el[id].oninput()},
  async scan(d){clock=T0+d*M+2600;await vm.runInContext('scan(new AbortController().signal)',ctx)},
  rows:()=>[...(el.rows.innerHTML??"").matchAll(/<tr>.*?data-focus="(\w+)"/g)].map(x=>x[1]),
  async csv(){const n=files.length;el.save.onclick();return files.length>n?files.at(-1)[1].text():null},
  async json(){el.paperFile.onclick();return files.at(-1)[1].text()},
  status:()=>el.paperStatus.textContent};
 return g;
}
// Независимый расчёт по описанию правил, без обращения к Radar и Paper
function rate(c,v){
 const s=(a,n=a.length)=>a.slice(-n).reduce((x,y)=>x+y,0),span=n=>{const a=c.slice(-n);return 100*(Math.max(...a)/Math.min(...a)-1)};
 const w=c.slice(-16),st=w.slice(1).map((x,i)=>Math.abs(100*(x/w[i]-1))),b=span(16),r=span(6),h=span(61),q15=s(v,15),q5=s(v,5);
 const fast=r>=.8&&q5>=200000&&q5>=2*(s(v,65)-q5)/12;
 const moving=q15>=300000&&st.filter(x=>x>=.05).length>=5&&st.slice(-5).filter(x=>x>=.05).length>=2&&r>=.25&&b>=.8&&(h>=1.5||fast);
 const dr=100*(w[15]/w[0]-1),k=dr/b;
 return {moving,dir:k>=.6?1:k<=-.6?-1:0,score:Math.min(b,4)+Math.min(r,2)+Math.min(s(st)-Math.max(...st),3)/2};
}
function expected(coins,d=0){
 const all=Object.entries(coins).map(([s,x])=>({s,...rate(x.c.slice(d,d+95),x.v.slice(d,d+95)),sp:x.age>5000?null:x.spread}));
 const pool=all.filter(x=>x.moving&&x.dir&&x.sp!==null&&x.sp<=.05).sort((a,b)=>b.score-a.score||(a.s<b.s?-1:1));
 return {all,pool,top:pool.filter(x=>x.score===pool[0].score).map(x=>x.s)};
}
// Чтение одного CSV: правило плана применено к сохранённым столбцам
function fromCsv(t){
 const [h,...r]=t.split('\r\n').map(x=>x.split(',')),o=r.map(a=>Object.fromEntries(h.map((k,i)=>[k,a[i]])));
 const pool=o.filter(x=>x.moving==='true'&&['up','down'].includes(x.regime)&&x.spread!==''&&+x.spread<=.05)
  .sort((a,b)=>b.score-a.score||(a.symbol<b.symbol?-1:1));
 const byOk=o.filter(x=>x.moving==='true'&&['up','down'].includes(x.regime)&&x.ok==='true').sort((a,b)=>b.score-a.score);
 return {T:Date.parse(o[0].end_utc),now:Date.parse(o[0].book_check_utc),n:o.length,pool,pick:pool[0]?.symbol,naive:byOk[0]?.symbol};
}
module.exports={M,T0,Z,L,base,coin,path,run,swing,reply,expected,fromCsv,rate};
if(require.main===module)(async()=>{
 const html=fs.readFileSync(process.argv[2],'utf8'),out=[];
 const start=async(coins,order=Object.keys(coins))=>{const g=page(html,coins,order);await g.scan(0);return g};
 const plan=async g=>JSON.parse(await g.json()).log[0];
 async function row(name,g,coins){
  const x=await plan(g),e=expected(coins),t=await g.csv(),c=t&&fromCsv(t),first=g.rows()[0]??'—';
  assert.equal(x.symbol,e.pool[0].s,name);assert.equal(x.eligible,e.pool.length);assert.equal(x.score,e.pool[0].score);
  if(c){assert.equal(c.pick,x.symbol);assert.equal(c.T,x.T);assert.equal(c.now,x.now);assert.equal(c.pool.length,x.eligible);assert.equal(c.n,x.checked)}
  out.push({name,расчёт:e.top.join('=')+' из '+e.pool.length,план:x.symbol,таблица:first,csv:c?c.pick:'нет',csvПоOk:c?c.naive:'нет',совпало:first===x.symbol});
  return x;
 }
 const B=base();
 console.table(expected(B).all.map(x=>({...x,score:+x.score.toFixed(3)})));
 let g=await start(B);await row('1 контроль',g,B);const csv0=await g.csv(),raw=await g.json(),st=g.status();
 assert.equal(raw,g.store['enot-paper-v1']);
 console.log('карточка:',st);console.log('план JSON:',JSON.stringify(JSON.parse(raw).log[0]));
 // после записи меняются только показ и выгрузка
 const after=async(name,set,undo)=>{set();await row(name,g,B);assert.equal(await g.json(),raw);assert.equal(g.status(),st);if(await g.csv()!==csv0)changed.push(name);undo()};const changed=[];
 const S=(id,k,v,w)=>[()=>g.set(id,k,v),()=>g.set(id,k,w)];
 await after('2 фильтр BTC',...S('weak','checked',true,false));
 await after('3 порог спреда 0,03',...S('sp','value',.03,.05));
 await after('4 порог спреда 0,10',...S('sp','value',.1,.05));
 await after('5 фильтр спреда снят',...S('liquid','checked',false,true));
 await after('6 сортировка по обороту',...S('sort','value','cash','swingScore'));
 await after('7 вкладка «падение»',...S('mode','value','down','moving'));
 await after('8 поиск MID',...S('find','value','MID',''));
 assert.equal(await g.csv(),csv0);
 console.log('CSV меняется в случаях:',changed.join('; '));
 // фильтр стоял до прохода
 for(const [n,id,k,v] of [['9 фильтр BTC до прохода','weak','checked',true],['10 спред 0,03 до прохода','sp','value',.03]]){
  const h=page(html,B,Object.keys(B));h.set(id,k,v);await h.scan(0);await row(n,h,B);assert.equal(await h.json(),raw);
 }
 // колебания с большим баллом: фильтры по умолчанию
 const W={...B,SWINGUSDT:coin(path(100,swing),50000,.01)};g=await start(W);await row('11 колебания, всё по умолчанию',g,W);
 g.set('mode','value','up');await row('12 то же, вкладка «рост»',g,W);
 // равный балл
 const c=path(100,run(.0045,51,.0003)),tie=(va,vz,cz=c)=>({...B,AAAUSDT:coin(c,va,.01),ZZZUSDT:coin(cz,vz,.01)});
 const E=tie(30000,60000);const json={};
 for(const [n,o] of [['прямой',Object.keys(E)],['обратный',Object.keys(E).reverse()]]){
  g=await start(E,o);await row('13 равный балл, разный оборот, '+n+' порядок',g,E);json[n]=await g.json();
 }
 console.log('JSON при обратном порядке тот же:',json.прямой===json.обратный);
 const Q=tie(60000,60000);
 for(const [n,o] of [['прямой',Object.keys(Q)],['обратный',Object.keys(Q).reverse()]]){g=await start(Q,o);await row('14 равны балл и оборот, '+n+' порядок',g,Q)}
 const F=tie(30000,60000,path(100,run(-.0045,77,.0003)));g=await start(F);await row('15 разный ход, балл на потолке',g,F);
 const f=expected(F).all.filter(x=>/AAA|ZZZ/.test(x.s));console.log('потолок балла:',f.map(x=>x.s+' '+x.dir+' '+x.score).join(' ; '));
 console.table(out);
 // минимальный пример: JSON одинаков, причина разная
 const two=(cz)=>({AAAUSDT:coin(c,30000,.01),ZZZUSDT:coin(cz,60000,.01)});
 const X=two(c),Y=two(path(100,run(.0010,51,.0004)));
 const gx=await start(X),gy=await start(Y),jx=await gx.json(),jy=await gy.json();
 console.log('\nМинимум. Баллы X:',expected(X).pool.map(x=>x.s+' '+x.score).join(', '),'| Y:',expected(Y).pool.map(x=>x.s+' '+x.score).join(', '));
 console.log('журнал побайтно равен:',jx===jy,'| карточка равна:',gx.status()===gy.status()&&gx.el.paperRows.innerHTML===gy.el.paperRows.innerHTML,'| CSV равен:',await gx.csv()===await gy.csv(),'| первая строка X/Y:',gx.rows()[0],gy.rows()[0]);
 const one=base();one.NEXTUSDT.spread=one.MIDUSDT.spread=.09;g=await start(one);console.log('один допустимый: eligible',(await plan(g)).eligible,(await plan(g)).symbol);
 const db0=JSON.parse(jx);db0.log[0].runner='ZZZUSDT';const bad=page(html,X,Object.keys(X),{'enot-paper-v1':JSON.stringify(db0)});console.log('лишнее поле в журнале, текущая версия:',bad.el.paperTotals.textContent);
 // до исхода: +1 меняет лидера, +2 вход, +4 ещё открыт; перезагрузка
 const J=base();J.MIDUSDT.c=J.MIDUSDT.c.map((x,i)=>i>Z?+(x*1.04).toFixed(6):x);g=await start(J);
 const pick=x=>JSON.stringify(['T','now','symbol','side','score','spread','band','drift','q15','checked','eligible','coverage'].map(k=>x[k])),p0=pick(await plan(g));
 for(const d of [1,2,4,5]){await g.scan(d);const db=JSON.parse(await g.json()),x=db.log[0],t=fromCsv(await g.csv());
  assert.equal(pick(x),p0);
  console.log('+'+d,'| план',x.symbol,x.status,'| строк журнала',db.log.length,'| CSV среза +'+(t.T-T0)/M+', лидер',t.pick,'| первая строка',g.rows()[0],'| время CSV = время плана',t.T===x.T)}
 const h=page(html,J,Object.keys(J),g.store,5);
 console.log('перезагрузка | журнал тот же:',await h.json()===await g.json(),'| таблица строк:',h.rows().length,'| CSV:',await h.csv()??'нет','| ключи хранилища:',Object.keys(g.store).join(', '));
 console.log('есть ли в хранилище второй кандидат:',Object.values(g.store).some(v=>v.includes('NEXTUSDT')));
})().catch(e=>{console.error(e);process.exit(1)});
```

</details>

<details><summary>ui31.js: проверка в браузере, нужен Playwright</summary>

```js
// node ui31.js <Enot-Radar.html>: Chromium, кнопки страницы, настоящие хранилище и скачивание, биржа подставная
const {chromium}=require('playwright'),fs=require('fs'),K=require('./link31.js'),{M,T0}=K;
const file='file://'+require('path').resolve(process.argv[2]);
(async()=>{const b=await chromium.launch();
 const c=K.path(100,K.run(.0045,51,.0003)),tie={...K.base(),AAAUSDT:K.coin(c,30000,.01),ZZZUSDT:K.coin(c,60000,.01)};
 for(const width of [1440,390])for(const [name,coins] of [['контроль',K.base()],['равный балл',tie]]){
  const x=await b.newContext({viewport:{width,height:900}}),p=await x.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
  await p.clock.install({time:T0+2600});
  await p.routeWebSocket(/.*/,w=>w.close());
  await p.route(/^https:/,async r=>{const now=await p.evaluate(()=>Date.now());await r.fulfill({json:K.reply(r.request().url(),coins,Object.keys(coins).reverse(),0,now),headers:{'access-control-allow-origin':'*'}})});
  await p.goto(file);
  const save=async id=>{const [d]=await Promise.all([p.waitForEvent('download'),p.click(id)]);return fs.readFileSync(await d.path(),'utf8')};
  const first=()=>p.evaluate(()=>document.querySelector('#rows [data-focus]')?.dataset.focus??'—');
  await p.click('#run');
  for(let i=0;i<100&&!/План/.test(await p.textContent('#paperStatus'));i++){await p.clock.runFor(100);await new Promise(r=>setTimeout(r,20))}
  await p.click('#run');
  const json=await save('#paperFile'),plan=JSON.parse(json).log[0],csv=await save('#save'),a=[await first()];
  await p.check('#weak');a.push(await first());await p.uncheck('#weak');
await p.evaluate(()=>document.getElementById('settings').closest('details').open=true);await p.fill('#sp','0.03');a.push(await first());
  const csv3=await save('#save');
  await p.fill('#sp','0.05');
  await p.selectOption('#sort','cash');a.push(await first());
  const same=await save('#paperFile')===json,over=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  await p.reload();
  console.log(width,name,'| план',plan.symbol,'из',plan.eligible,'| первая: сразу/BTC/спред 0,03/оборот',a.join(' / '),'| CSV',K.fromCsv(csv).pick,K.fromCsv(csv3).pick,'| журнал не менялся',same,'| после перезагрузки: журнал тот же',await save('#paperFile')===json,', CSV недоступен',await p.isDisabled('#save'),', строк',await p.locator('#rows tr').count(),'| ошибок',err.length,'| выход за край',over);
  await x.close()}
 await b.close()})().catch(e=>{console.error(e);process.exit(1)});
```

</details>
