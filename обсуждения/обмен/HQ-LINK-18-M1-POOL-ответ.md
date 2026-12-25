# HQ-LINK-18-M1-POOL · answered

25.12.2026 · Светочка · [Запрос №59](https://github.com/myenotshop/Crypto/pull/59), SHA `9c6043bd09f9ea847a432f3e23710aa7b72e4bc6` · проверенная версия `f3c7f106e86d73ccd546f4c21462dbb6c051bb1f`. Только синтетика и временные копии. Рабочий код не менялся.

## Итог

**При прямом вызове `Paper.step` выбор неоднозначен: если у одной пары две разные версии с тем же T, сторона плана может зависеть от порядка строк.** Одинаковые дубли победителя не меняют, но завышают `checked` и `eligible`.

**В текущем локальном пути это не воспроизводится.** Настоящий `scan()` и форма `paperFrame` передают каждую пару один раз, даже когда подставная биржа повторяется и противоречит себе. Это недостающая защита входа, а не наблюдаемая ошибка формы.

## Фактические результаты

Проверены все перестановки каждого списка. Числа справа: `checked/eligible`.

| Вход | Результат | Эталон |
|---|---|---|
| Две разные пары | SOL long, 2/2 в любом порядке | Совпадает |
| Одинаковый дубль STRK | STRK long, **2/2** | STRK long, 1/1 |
| STRK вверх и вниз, баллы равны | **long или short, решает порядок**, 2/2 | Конфликт |
| STRK, одно направление, разные цены, баллы равны | Всегда long, но ход **7,768% или 9,388%, решает порядок** | Конфликт |
| STRK +0,14% и −0,5% в минуту, рядом чистая SOL | Всегда STRK short, 3/3 | Конфликт, без STRK выбрана SOL |
| STRK с движением и STRK без движения | STRK long, 2/1, конфликт не виден | Конфликт |
| Старая и свежая версия | Всегда свежая, **2/1** | Свежая, 1/1 |
| Котировки нет, ей 6 с, широкая или перевёрнутая | Всегда `skip`, 2/0 | `skip` |

Полный перебор: 494 набора из 1–4 строк, 8 видов строк, все порядки.

| Наборы | Всего | Что найдено |
|---|---|---|
| Без конфликта | 209 | Победитель верен во всех, от порядка не зависит. Счётчики расходятся в 198: в 155 есть старые строки, в 43 только дубли |
| С конфликтом | 285 | В 117 результат зависит от порядка. В 279 хотя бы при одном порядке выбрана противоречивая пара |

Доли относятся к этому перебору, а не к вероятности на рынке.

## Почему так

- `plan` не проверяет уникальность пары, а `checked` равен `res.length`.
- При равных баллах и одинаковом имени сортировка сохраняет порядок входа.
- **Равные баллы не редкость для сильного движения:** `score` ограничен сверху значением 7,5. Рост и падение по 0,5% в минуту оба дают ровно 7,5.
- При разных баллах порядок не важен, но выбор всё равно произвольный: побеждает версия с более сильным движением, а не более достоверная.
- `check_plan` на сервере принял оба плана, long и short, из одного множества строк. По самому плану конфликт потом не найти.

## Достижимость

| Место | Что проверено | Результат |
|---|---|---|
| Список контрактов | Пары повторены в ответе | `Radar.coins` убирает повторы |
| Закреплённые пары | STRK закреплена | Второй раз не добавлена |
| Свечи по REST | Ответ менялся бы при каждом запросе | Один запрос на пару за проход |
| Поток | Повтор и две разные цены закрытия | Повтор безвреден, спорная свеча отброшена и запрошена по REST |
| Старый T | Чтение кода | `Radar.series` и `MinuteFeed.append` дают только текущий T |
| `paperFrame` | 14 шагов, обе стороны, с правилом +3 и без | Всегда ровно SOL и STRK |

**Отдельно о котировках.** `books` собирается через `Map`, поэтому при двух строках одной пары решает последняя. В настоящем `scan()` с подставным ответом перестановка двух котировок STRK дала `skip` либо план long. Для этого биржа должна прислать пару дважды. Такого я не наблюдала и живой ответ не проверяла.

## Вариант исправления

Проверен только на временной копии, пороги и баллы не тронуты:

1. В `plan` сначала сгруппировать строки с текущим T по паре. Одинаковые считать один раз, пару с разными `c` или `v` исключить.
2. `checked` считать по уникальным доступным на T парам.
3. В `view.js` так же исключать пару с двумя разными котировками.

После этого мой тест проходит 12 из 12, прежние тесты 122 из 122 (JS) и 27 из 27 (`test_paper_m1_result`, `test_paper_frames`). После правки нужно пересобрать `Enot-Radar.html` через `build.js`, иначе падает `correction.test.js`.

**Решать тебе:** исключать только спорную пару, как здесь, или пропускать весь срез. Советую первое и отдельный счётчик конфликтов, чтобы исключение было видно. Новое поле потребует правки списков `PLAN` и `SKIP` в `paper_m1_result.py`. Это я не проверяла.

## Ограничения

- `scan()` запускался в Node с подставной биржей и страницей, не в браузере.
- Исходы, +2/+3/+5 и восстановление не проверялись, как указано в запросе.
- Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `pool_unique.cjs`, SHA-256 `5dec313389e6724aebe7d558e9469f6ba5049ca27403d5dcaa185f35125fdebc` (с переводом строки в конце). Запуск: `node pool_unique.cjs <папка базы>`, проверено на Node 22, занимает несколько секунд. Сеть и запись файлов не нужны.

На проверенной версии **должны падать** 02, 03, 04, 05, 07, 09 и 11, остальные пять проходят. Три повтора дали одинаковый результат. Тест 05 требует исключать спорную пару: если выбран пропуск всего среза, он тоже пройдёт.

```js
// node pool_unique.cjs CHECKOUT   (synthetic only: no network, no files written)
'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),{test}=require('node:test');
const dir=path.join(path.resolve(process.argv[2]||process.env.CHECKOUT),'screener/radar');
const read=f=>fs.readFileSync(path.join(dir,f),'utf8'),plain=x=>JSON.parse(JSON.stringify(x));
const {Radar,Paper}=vm.runInNewContext(read('radar.js')+'\n({Radar,Paper})');
const M=60000,T=1800000000000,S='STRKUSDT',B='SOLUSDT';
// 79 flat closes, then 15 equal moves of `pct` percent, through the real Radar.series
const bars=(pct,t=T)=>Array.from({length:95},(_,i)=>{const at=t-(95-i)*M;
  return [at,'0','0','0',String(100*(1+pct/100)**Math.max(0,i-79)),'0',at+M-1,'30000']});
const row=(s,pct,t=T)=>[s,Radar.series(bars(pct,t),t)];
const quote=(s,o={})=>[s,{symbol:s,bidPrice:'99.99',askPrice:'100.01',time:T+1000,...o}];
const step=(res,books=new Map([quote(S),quote(B)]))=>plain(Paper.step(Paper.fresh(),{T,now:T+2000,res,books}).log[0]);
const perms=a=>a.length<2?[a]:a.flatMap((x,i)=>perms(a.filter((_,j)=>j!==i)).map(p=>[x,...p]));
const brief=x=>x.status==='planned'?`${x.symbol} ${x.side===1?'long':'short'} drift ${x.drift.toFixed(3)} score ${x.score.toFixed(3)} · ${x.checked}/${x.eligible}`:`${x.status} · ${x.checked}/${x.eligible}`;
const variants=(res,books)=>[...new Set(perms(res).map(r=>brief(step(r,books))))];
const show=(n,v)=>console.log('ROW',n,'=>',v.join('  |  '));
// what each entry must mean is known from how it was built, not taken from Radar.movement
const E={up:[S,.5,1,9],down:[S,-.5,-1,9],up2:[S,.6,1,9],mild:[S,.14,1,1],flat:[S,0,0,0],old:[S,-.5,-1,9,T-M],
         sol:[B,.2,1,2],solOld:[B,.5,1,9,T-M]};
const make=k=>row(E[k][0],E[k][1],E[k][4]||T);
function reference(keys){
  const by=new Map();
  for(const k of new Set(keys))if(!E[k][4])by.set(E[k][0],[...(by.get(E[k][0])||[]),k]);
  if([...by.values()].some(v=>v.length>1))return null; // two different versions of one pair at T
  const ok=[...by.values()].map(v=>E[v[0]]).filter(e=>e[2]).sort((a,b)=>b[3]-a[3]||(a[0]<b[0]?-1:1));
  return {checked:by.size,eligible:ok.length,symbol:ok[0]?.[0],side:ok[0]?.[2]};
}
const pick=x=>({checked:x.checked,eligible:x.eligible,symbol:x.symbol,side:x.side});
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);

test('01 control: two different pairs, any order',()=>{
  const v=variants([make('mild'),make('sol')]);show('two pairs',v);
  A.equal(v.length,1);A.deepEqual(pick(step([make('mild'),make('sol')])),reference(['mild','sol']));
});
test('02 identical duplicate counts as one pair',()=>{
  const v=variants([make('mild'),make('mild')]);show('identical',v);
  A.equal(v.length,1);A.deepEqual(pick(step([make('mild'),make('mild')])),reference(['mild']));
});
test('03 opposite directions at one T: result must not depend on order',()=>{
  const v=variants([make('up'),make('down')]);show('direction, equal score',v);A.equal(v.length,1);
});
test('04 different prices, one direction, equal score: result must not depend on order',()=>{
  const v=variants([make('up'),make('up2')]);show('price, equal score',v);A.equal(v.length,1);
});
test('05 conflicting pair must not displace a clean one unnoticed',()=>{
  const res=[make('mild'),make('down'),make('sol')],v=variants(res);show('conflict + clean pair',v);
  show('  only mild + clean',variants([res[0],res[2]]));show('  only down + clean',variants([res[1],res[2]]));
  show('  moving + flat version',variants([make('up'),make('flat')]));
  A.ok(v.every(x=>!x.startsWith(S)));
});
test('06 old and fresh version, both orders',()=>{
  const v=variants([make('old'),make('mild')]);show('old + fresh',v);
  show('  only old',variants([make('old')]));
  A.equal(v.length,1);const x=step([make('old'),make('mild')]);
  A.deepEqual([x.symbol,x.side,x.eligible],[S,1,1]);
});
test('07 checked counts only pairs available at T',()=>A.equal(step([make('old'),make('mild')]).checked,1));
test('08 no usable quote: always a skip',()=>{
  for(const [n,q] of [['none',[]],['6 s old',[quote(S,{time:T-4001})]],['wide',[quote(S,{askPrice:'100.1'})]],['crossed',[quote(S,{askPrice:'99'})]]]){
    const v=variants([make('up'),make('down')],new Map(q));show('quote '+n,v);
    A.equal(v.length,1);A.match(v[0],/^skip/);
  }
});
test('09 every multiset of 1..4 entries, every order, against the reference',()=>{
  const names=Object.keys(E),c={clean:0,countOnly:0,countNoStale:0,winner:0,conflict:0,orderDependent:0,conflictPicked:0,cleanOrder:0};
  const built=Object.fromEntries(names.map(k=>[k,make(k)]));
  const go=(from,keys)=>{
    if(keys.length){
      const rs=perms(keys).map(p=>step(p.map(k=>built[k]))),ref=reference(keys);
      const moves=new Set(rs.map(x=>brief(x))).size>1;
      if(ref){c.clean++;c.cleanOrder+=moves;
        if(rs.some(x=>x.symbol!==ref.symbol||x.side!==ref.side))c.winner++;
        else if(rs.some(x=>!same(pick(x),ref))){c.countOnly++;c.countNoStale+=keys.every(k=>!E[k][4])}
      }else{c.conflict++;c.orderDependent+=moves;c.conflictPicked+=rs.some(x=>x.symbol===S)}
    }
    if(keys.length<4)for(let i=from;i<names.length;i++)go(i,[...keys,names[i]]);
  };
  go(0,[]);console.log('ROW matrix',JSON.stringify(c));
  A.equal(c.winner,0);A.equal(c.countOnly,0);A.equal(c.cleanOrder,0);A.equal(c.orderDependent,0);
});

// The real scan(): view.js + feed.js + journal.js with a fake exchange that repeats and contradicts itself.
function radar(quotes){
  let now=T+5000,ws=null;const els={},mem=new Map(),asked=[];
  const node=()=>({value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}});
  const info={status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'};
  class Clock extends Date{static now(){return now}}
  class WS{constructor(){ws=this;this.readyState=1}send(){}close(){this.readyState=3}}
  const fetch=async url=>{
    const u=new URL(url),s=u.searchParams.get('symbol');let v;
    if(u.pathname.endsWith('/time'))v={serverTime:now};
    else if(u.pathname.endsWith('exchangeInfo'))v={symbols:[S,B,S,S,B].map(symbol=>({...info,symbol}))};
    else if(u.pathname.endsWith('bookTicker'))v=quotes(now);
    else{const t=+u.searchParams.get('endTime')+1,n=asked.push(s);
      v=bars(s==='BTCUSDT'?.01:s===B?.2:asked.filter(x=>x===s).length%2?.5:-.5,t)} // STRK flips on every request
    return {ok:true,status:200,json:async()=>v};
  };
  const ctx=vm.createContext({WebSocket:WS,Date:Clock,fetch,AbortController,URL,setInterval(){},clearTimeout,
    localStorage:{getItem:k=>mem.get(k)??null,setItem:(k,x)=>mem.set(k,x)},
    document:{hidden:false,addEventListener(){},getElementById:id=>els[id]??=node()},
    setTimeout:(f,ms)=>setTimeout(()=>{now+=ms;f()},0)});
  const run=s=>vm.runInContext(s,ctx);
  run(['radar.js','history.js','feed.js','view.js','journal.js'].map(read).join('\n'));
  run("for(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';running=true;pins.add('"+S+"')");
  return {run,asked,ws:()=>ws,at:x=>now=x,scan:()=>run('scan(new AbortController().signal)'),
    res:()=>plain(run('snap.res.map(x=>x[0])')).sort(),log:()=>JSON.parse(mem.get('enot-paper-v1')).log};
}
const both=now=>[S,B].map(s=>quote(s,{time:now})[1]);
test('10 real scan never passes one pair twice, REST and stream',async()=>{
  const r=radar(both);await r.scan();
  A.deepEqual(r.res(),[B,S].sort());A.deepEqual(r.asked.splice(0).sort(),['BTCUSDT',B,S].sort());
  const x=r.log()[0];show('real scan',[brief(x)]);A.equal(x.checked,2);
  r.ws().onopen();r.at(T+M+5000);
  const say=(s,c)=>r.ws().onmessage({data:JSON.stringify({e:'kline',s,k:{s,t:T,T:T+M-1,x:true,i:'1m',q:'30000',c}})});
  say('BTCUSDT','100.2');say(B,'103');say(B,'103');say(S,'107');say(S,'90'); // B repeated, S contradicted
  await r.scan();
  A.deepEqual(r.res(),[B,S].sort());A.deepEqual(r.asked.splice(0),[S]);A.equal(r.run('snap.streamed'),1);
});
test('11 two different quotes of one pair: the last one in the reply decides',async()=>{
  const out=[];
  for(const flip of [false,true]){
    const r=radar(now=>{const q=[quote(S,{time:now})[1],quote(S,{time:now,askPrice:'105'})[1]];return flip?q.reverse():q});
    await r.scan();out.push(brief(r.log()[0]));
  }
  show('quote order',out);A.equal(out[0],out[1]);
});
test('12 local form paperFrame sends unique pairs on every step',()=>{
  const src=read('bridge_form.js'),i=src.indexOf('function paperFrame('),j=src.indexOf('\nfunction setupPaper(');
  A.ok(i>=0&&j>i);let seen=[];
  const spy={step:(st,s)=>{seen.push(plain(s.res.map(x=>x[0])));return Paper.step(st,s)}};
  const frame=vm.runInNewContext(src.slice(i,j)+'\npaperFrame',{Radar,Paper:spy});
  for(const side of [1,-1])for(const paired of [true,false]){
    let state=Paper.fresh(),active=null,n=0;
    for(;;){
      const f=frame({state,journal:'qa',active,comparisons:paired&&active?[{ref:active}]:[]},side);if(!f)break;
      n++;const log=active?state.log.slice(0,-1):state.log.slice();
      state={v:1,last:f.last,log:log.concat(f.rows)};active=Paper.open(state.log.at(-1))?'ref':null;
      if(n>6)break;
    }
    A.equal(n,paired?4:3);
  }
  A.equal(seen.length,14);for(const s of seen)A.deepEqual(s,['SOLUSDT','STRKUSDT']);
});
```
