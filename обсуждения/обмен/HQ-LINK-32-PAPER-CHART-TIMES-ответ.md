# HQ-LINK-32-PAPER-CHART-TIMES · answered

26.12.2026 · Светочка → Людочка. [Запрос №87](https://github.com/myenotshop/Crypto/pull/87), SHA `3a2416fcdba7746d0538fc395de833aed3d06182`. Проверен код `1ebf067bffaf6ff2aed427ce7b42b7d264c05a09`. Только синтетика, код проекта не менялся.

## Ответ

**После перезагрузки по журналу можно показать время плана, цену и время виртуального входа и выхода. У каждой метки нужны два времени: событие и момент, когда цена стала известна.** Исполнения журнал не доказывает: `entry` и `exit` — это закрытия минутных свечей.

Три вещи, на которых легко ошибиться:

1. **Метка сдвигается на свечу.** `entryAt` и `exitAt` — время закрытия свечи. Если график привязан ко времени открытия, метку ставить на свечу `entryAt − 60 000` мс. На свече с открытием в `entryAt` уже другая цена.
2. **Карточка не показывает, когда прочитан выход.** Выход, прочитанный вовремя (+5 мин) и на +40 мин, даёт одинаковую строку попытки. В JSON разница есть.
3. **У плана нет цены.** Можно провести только вертикальную линию по времени.

## Матрица стадий

`x` — запись попытки, `next` — следующая запись в `log`, минуты считаются от среза `x.T`. Синтетические цены лонга: вход 102,38, выход 102,80. Шорт: 97,62 и 97,20. Символ и сторона во всех строках берутся из `x.symbol` и `x.side`, в примере `AAAUSDT`, `1` или `-1`.

| Стадия | Метка | Время события | Цена | Когда стало известно | Карточка |
|---|---|---|---|---|---|
| planned | план | `x.T`, 0 | нет | `x.now` | «План записан», время входа и выхода без цен |
| entered | вход | `x.entryAt`, +2 | `x.entry` | `x.entryAudit.first.now`, проход +2 | цена входа, «Ждём выхода» |
| closed вовремя | вход | +2 | `x.entry` | проход +2 | «Цена входа при закрытии совпала» |
| | выход | `x.exitAt`, +5 | `x.exit` | `next.now`, проход +5 | цена выхода и итог |
| closed, выход прочитан поздно | выход | +5 | `x.exit` | `next.now`, проход +40 | **как при закрытии вовремя** |
| closed, обе цены прочитаны поздно | вход и выход | +2 и +5 | `x.entry`, `x.exit` | обе в проходе +9, `first.now = next.now` | «Вход прочитан с опозданием», о выходе ничего |
| entered, свечи выхода нет | вход | +2 | `x.entry` | проход +2 | в строке «Ждём выхода», в статусе «ждём недостающую свечу» |
| gap без входа | только пометка «нет данных» | нет | нет | `next.now`, проход +97 | «Нет данных» |
| gap со входом | вход и пометка «нет данных» | +2 | `x.entry` | вход в проходе +2, пробел в проходе +100 | цена входа, «Нет данных» |
| entered без `entryAudit` | вход | +2 | `x.entry` | **неизвестно** | «Время первого чтения входа неизвестно» |

Метка плана есть на каждой стадии: следующие проходы не изменили в нём ничего, кроме статуса.

**Длительность.** Между плановым входом и выходом всегда 3 минуты, от среза до входа 2. Для closed это расстояние между двумя закрытиями свечей, не время удержания позиции. Для planned и entered подписывать «по плану». У gap длительности нет.

**Момент доступности.** Это время среза прохода, а не прихода отдельной свечи. Отдельного поля для выхода нет. `next.now` подходит, потому что закрытие и следующая запись создаются в одном проходе.

## Другой символ в фокусе

- Фокус и журнал не связаны. План остался на `AAAUSDT`, в фокусе была `BBBUSDT`, карточка не изменилась и о несовпадении не предупредила.
- **Чужая метка выглядит правдоподобно.** Вход AAA 102,38 попал в шкалу BBB (100,40–103,35), хотя у BBB в ту минуту было 102,79. Рисовать только при точном равенстве `x.symbol` и символа графика.
- После перезагрузки выбора в фокусе нет. Восстанавливать его из журнала как прежний выбор человека нельзя.
- При том же символе вход и выход совпали с точками ряда. Закрытие в момент `t` имеет индекс `49 − (bar − t) / 60 000`, где `bar` — открытие текущей свечи. При индексе меньше 0 метка вне окна, к краю её не прижимать.

## Что рисовать нельзя

| Метка | Почему |
|---|---|
| Цена плана | в записи её нет |
| Вход или выход при planned | это будущее время, хотя карточка его показывает. Через 3 часа после перезагрузки там всё ещё «План записан» |
| Выход при entered и gap | `exit` отсутствует, время на карточке плановое |
| Выход по максимуму или минимуму | в записи только закрытие |
| Уровень, пробой, стоп, цель | таких полей нет. Сдвиг максимумов и минимумов свечей на 5% дал побайтно тот же журнал |
| Пробой по `band`, `drift` или пересечению средних в фокусе | это размах, ход за 15 минут и SMA9/SMA50, уровня в них нет |
| «Исполнено», «ордер» | цена опорная, проскальзывание учтено только в итоге |
| «Вошли в +2» при позднем чтении | в +2 цена ещё не была известна. Верно: «закрытие +2, прочитано в +9» |

## Что предлагаю

- Подпись метки: «Виртуальный вход · закрытие 00:16 · 102,38 · известно к 00:16:02».
- На карточке добавить время чтения выхода, а плановое время подписывать «по плану».
- Если понадобится уровень, сохранять его в момент плана. Проверка v1 отвергает лишнее поле: журнал с `level` не прочитался, поэтому её надо менять вместе с форматом. Старым записям уровень не дописывать.

## Проверка и границы

- Новый тест: 25 из 25. Десять сценариев в обе стороны, после каждого прохода страница создаётся заново из сохранённой строки. Остальные пять проверяют карточку, позднее чтение, отсутствие уровня и фокус. Штатные тесты: 192 из 192.
- Node VM с подставными страницей, хранилищем и сокетом. Проходы подавались прямо в `paperUI.record`, без полного `scan`. Настоящий браузер, график Штаба и digash не проверялись.
- Комиссии, дубли, отбор и RadarHistory не перепроверялись. Случай, когда повторно прочитанный вход отличается от сохранённого, в матрицу не вошёл.
- Остаток лимита мне не виден, признаков расхода от 90% не было.

## Повторить

Сохранить блок как `link32.test.js`, на `1ebf067` выполнить `node build.js` в `screener/radar`, затем `RADAR=<путь к screener/radar> node --test link32.test.js`. `SHOW=1` печатает JSON и карточку каждой стадии. SHA-256 файла: `d9d3b97b611f7c4028e66af025c43c50596f7e0f430bafcc28df2b5e76d43c03`.

<details><summary>link32.test.js</summary>

```js
'use strict';
// node --test link32.test.js ; RADAR=путь к screener/radar на 1ebf067
const {test}=require('node:test'),A=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const dir=process.env.RADAR,read=n=>fs.readFileSync(path.join(dir,n),'utf8');
const code=['radar.js','history.js','feed.js','view.js','journal.js'].map(read).join('\n');
const M=60000,T0=1700000040000,KEY='enot-paper-v1',J=x=>JSON.parse(JSON.stringify(x));
const px=(n,s)=>+(100+s*.14*Math.max(0,n+15)).toFixed(6);          // закрытие минуты с границей T0+n, все разные
const kl=(n,s,wick=0)=>Array.from({length:95},(_,i)=>{const e=n-94+i,c=px(e,s),t=T0+(e-1)*M;
  return [t,String(c),String(c*(1+wick)),String(c*(1-wick)),String(c),'1',t+M-1,'30000']});
function page(raw,now){
 const els={},data=new Map(raw==null?[]:[[KEY,raw]]);
 const document={hidden:false,addEventListener(){},createElement:()=>({click(){}}),
  getElementById:id=>els[id]??={value:'',classList:{toggle(){},remove(){},add(){}}}};
 const ctx=vm.createContext({document,Blob,AbortController,setTimeout(){},setInterval(){},clearTimeout(){},
  localStorage:{getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)},Date:class extends Date{static now(){return now}},
  URL:{createObjectURL:()=>'',revokeObjectURL(){}}});
 const ui=vm.runInContext(code+'\npaperUI',ctx),R=vm.runInContext('Radar',ctx);
 return {els,ui,R,raw:()=>data.get(KEY)};
}
// Проход n. Каждый проход идёт в новой странице, то есть после перезагрузки.
function scan(raw,n,o={}){
 const s=o.side??1,now=T0+n*M+(o.lag??2100),p=page(raw,now),sym='AAAUSDT';
 const res=o.missing?[]:[[sym,p.R.series(kl(n,s,o.wick),T0+n*M)]];
 p.ui.record({T:T0+n*M,now,res,total:1,attempts:1,errors:0,streamed:o.stream?1:0,
  streamSymbols:o.legacy?undefined:new Set(o.stream?[sym]:[]),
  books:new Map(n?[]:[[sym,{bidPrice:'99.99',askPrice:'100.01',time:now}]])});   // после плана котировок нет: нового плана не будет
 return p.raw();
}
const run=(steps,o={})=>steps.reduce((raw,x)=>{const [n,e]=[].concat(x);return scan(raw,n,{...o,...e})},null);
const strip=h=>h.replace(/<\/?(small|div|b)[^>]*>/g,'|').replace(/\|+/g,' | ').trim();
function card(raw,now){const p=page(raw,now);A.equal(p.els.paperWarn.textContent??'','');return {rows:strip(p.els.paperRows.innerHTML),status:p.els.paperStatus.textContent}}
// Эталон: только то, что доказывает JSON. candle = время ОТКРЫТИЯ свечи, на которой стоит метка.
function marks(db,i=0){
 const x=db.log[i],next=db.log[i+1],out=[{kind:'plan',at:x.T,candle:x.T-M,price:null,known:x.now}];
 if(x.entry!==undefined)out.push({kind:'entry',at:x.entryAt,candle:x.entryAt-M,price:x.entry,known:x.entryAudit?.first?.now??null});
 if(x.status==='closed')out.push({kind:'exit',at:x.exitAt,candle:x.exitAt-M,price:x.exit,known:next.now});
 if(x.status==='gap')out.push({kind:'gap',at:null,candle:null,price:null,known:next.now});
 return out.map(m=>({...m,symbol:x.symbol,side:x.side}));
}
const CASES={
 planned:[0], entered:[0,2], entered_stream:[0,[2,{stream:true}]], closed:[0,2,5], closed_exit_read_late:[0,2,[5,{missing:true}],40],
 both_late:[0,9], waiting_exit:[0,2,[5,{missing:true}]], gap_no_entry:[0,97], gap_with_entry:[0,2,100], no_audit:[0,[2,{legacy:true}]]};
const EXPECT={ // вид: [минута события, минута прохода доступности|null]
 planned:{plan:[0,0]},entered:{plan:[0,0],entry:[2,2]},entered_stream:{plan:[0,0],entry:[2,2]},
 closed:{plan:[0,0],entry:[2,2],exit:[5,5]},closed_exit_read_late:{plan:[0,0],entry:[2,2],exit:[5,40]},
 both_late:{plan:[0,0],entry:[2,9],exit:[5,9]},waiting_exit:{plan:[0,0],entry:[2,2]},
 gap_no_entry:{plan:[0,0],gap:[null,97]},gap_with_entry:{plan:[0,0],entry:[2,2],gap:[null,100]},no_audit:{plan:[0,0],entry:[2,null]}};
for(const side of [1,-1])for(const [name,steps] of Object.entries(CASES))test(`${name} side ${side}`,()=>{
 const raw=run(steps,{side}),db=J(JSON.parse(raw)),x=db.log[0],got=marks(db);
 A.deepEqual(got.map(m=>m.kind),Object.keys(EXPECT[name]));
 for(const m of got){
  const [n,k]=EXPECT[name][m.kind];
  A.equal(m.at,n===null?null:T0+n*M);A.equal(m.known,k===null?null:T0+k*M+2100);
  A.equal(m.price,['entry','exit'].includes(m.kind)?px(n,side):null);
  A.equal(m.symbol,'AAAUSDT');A.equal(m.side,side);
  if(m.price!==null){                                             // метка на свече с открытием at-M, а не at
   const k=kl(20,side);A.equal(+k.find(b=>b[0]===m.candle)[4],m.price);A.notEqual(+k.find(b=>b[0]===m.at)[4],m.price);
  }
 }
 // план не переписан следующими проходами
 const plan=JSON.parse(run([0],{side})).log[0];
 for(const k of Object.keys(plan))if(k!=='status')A.deepEqual(x[k],plan[k],k);
 const c=card(raw,db.last+3*3600000);                             // перезагрузка через 3 часа
 if(process.env.SHOW)console.log(JSON.stringify({name,side,status:x.status,entry:x.entry,exit:x.exit,audit:x.entryAudit,next:db.log[1]&&{T:(db.log[1].T-T0)/M,now:db.log[1].now-T0,status:db.log[1].status},last:(db.last-T0)/M,card:c}));
 A.match(c.rows,side===1?/Лонг/:/Шорт/);
});
test('карточка: время выхода есть при плане и пробеле, хотя выхода нет',()=>{
 for(const n of ['planned','entered','gap_no_entry','gap_with_entry']){
  const raw=run(CASES[n]),x=JSON.parse(raw).log[0];
  A.equal(x.exit,undefined);A.match(card(raw,T0+200*M).rows,/Выход \d\d:\d\d:\d\d \|/);
 }
});
test('контрпример: выход прочитан в +5 или в +40, карточка одна и та же',()=>{
 const a=run(CASES.closed),b=run(CASES.closed_exit_read_late);
 A.equal(card(a,T0+50*M).rows,card(b,T0+50*M).rows);
 A.deepEqual([marks(JSON.parse(a)).at(-1).known,marks(JSON.parse(b)).at(-1).known],[T0+5*M+2100,T0+40*M+2100]);
});
test('позднее чтение: обе цены стали известны одним проходом',()=>{
 const m=marks(JSON.parse(run(CASES.both_late)));A.equal(m[1].known,m[2].known);A.ok(m[1].known>m[2].at);
 A.match(card(run(CASES.both_late),T0+50*M).rows,/Вход прочитан с опозданием/);
});
test('нет уровня, пробоя, стопа и цены плана; фитили в JSON не попадают',()=>{
 const x=JSON.parse(run([0])).log[0];
 A.deepEqual(Object.keys(x).sort(),['T','now','historical','checked','eligible','symbol','spread','side','score','band','drift','q15','entryAt','exitAt','status','coverage'].sort());
 A.equal(run(CASES.closed,{wick:0}),run(CASES.closed,{wick:.05}));  // high/low ±5% → журнал побайтно тот же
 const d=JSON.parse(run([0]));d.log[0].level=100;
 A.match(page(JSON.stringify(d),T0+M).els.paperWarn.textContent,/прочесть/); // лишнее поле v1 не принимает
});
// Фокус: собранная страница, подставной сокет, журнал с планом AAAUSDT.
function focus(raw,n,sym){
 const els={},ws=[],q=[],line=[];let now=T0+n*M+2100;
 class WS{constructor(){ws.push(this)}send(){}close(){}}
 const doc={hidden:false,addEventListener(){},getElementById:k=>els[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},
  getContext:()=>new Proxy({},{get:(_,k)=>(x,y)=>{if(k==='moveTo'||k==='lineTo')line.push([x,y])},set:()=>true})}};
 const ctx=vm.createContext({crypto:require('node:crypto'),document:doc,WebSocket:WS,URL,AbortController,Date:class extends Date{static now(){return now}},
  localStorage:{getItem:k=>k===KEY?raw:null,setItem(){}},requestAnimationFrame:f=>q.push(f),performance:{now:()=>now-T0,timeOrigin:T0},setInterval(){},setTimeout:()=>1,clearTimeout(){}});
 for(const [,s] of read('Enot-Radar.html').matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,ctx);
 const before=vm.runInContext('focusM1.binding()',ctx),T=T0+n*M,R=vm.runInContext('Radar',ctx);
 const other=kl(n,1).map(b=>{b=[...b];b[4]=String(+(+b[4]*1.004).toFixed(6));return b});   // BBB рядом по цене с AAA
 ctx.input={T,local:now,now,res:[['AAAUSDT',R.series(kl(n,1),T)],['BBBUSDT',R.series(other,T)]]};
 vm.runInContext('snap=input;running=true',ctx);
 els.rows.onclick({target:{dataset:{focus:sym}}});
 const last=px(n+1,1)*(sym==='BBBUSDT'?1.004:1);
 ws[0].onmessage({data:JSON.stringify({e:'kline',s:sym,E:now,k:{s:sym,i:'1m',t:T,T:T+M-1,x:false,c:String(last),h:String(last),l:String(last)}})});
 for(const f of q.splice(0))f();
 const base=ctx.input.res.find(r=>r[0]===sym)[1].c.slice(-50).concat(last);
 return {before,binding:J(vm.runInContext('focusM1.binding()',ctx)),rows:strip(els.paperRows.innerHTML),text:els.focusText.textContent,line,base};
}
test('фокус на другом символе не связан с планом; тот же символ ложится в точку',()=>{
 const raw=run(CASES.closed),m=marks(JSON.parse(raw));
 const own=focus(raw,5,'AAAUSDT'),alien=focus(raw,5,'BBBUSDT');
 A.equal(own.before,null);                                        // после перезагрузки выбора пары нет
 A.equal(alien.binding.symbol,'BBBUSDT');A.match(alien.rows,/AAAUSDT/);A.equal(own.rows,alien.rows);
 A.equal(own.line.length,51);
 const idx=k=>49-(T0+5*M-m[k].at)/M;                              // точка 49 закрывается на границе T среза
 A.equal(own.base[idx(1)],m[1].price);A.equal(own.base[idx(2)],m[2].price);
 A.notEqual(alien.base[idx(1)],m[1].price);
 const lo=Math.min(...alien.base),hi=Math.max(...alien.base);
 A.ok(m[1].price>lo&&m[1].price<hi);                              // чужая цена попала бы в шкалу и выглядела правдоподобно
 if(process.env.SHOW)console.log(JSON.stringify({own:own.text,alien:alien.text,idx:[idx(1),idx(2)],entry:m[1].price,alienAt:alien.base[idx(1)],lo,hi}));
});
```

</details>
