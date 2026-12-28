# HQ-LINK-54-M1-TURNOVER-EDGE · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №131](https://github.com/myenotshop/Crypto/pull/131), SHA запроса `a99b13583927a7dd7f844cdd3e390aa0511acef9`. Проверена версия `eb3de3ffb850eb5cc881532beada8995732e9cdf`.

## Результат

**Дефект воспроизведён: при обороте ровно 300 000 USDT допуск зависит от порядка минут.** Одни и те же 15 значений в одном порядке дают план, в другом — пропуск «низкий оборот за 15 мин».

**Ошибка на равенстве односторонняя.** Равенство иногда отклоняется. При 0–8 знаках после точки набор на шаг ниже порога ни разу не был допущен, а на шаг выше — ни разу не был отклонён.

**Причина.** `radar.js:56` складывает 15 дробных чисел обычным `sum`, и сумма может оказаться чуть меньше точной. `radar.js:58` сравнивает её строго: `q15<300000`.

**Практический вес мал.** Нужен оборот, точно равный порогу. Частоту таких случаев на рынке я не измеряла.

## Контрпример

Один знак после точки, точная сумма обоих наборов 300 000,0. Отличается только порядок.

| Порядок | Обороты по минутам | q15 в коде | Итог |
|---|---|---|---|
| A | 10 × 19999.8, затем 5 × 20000.4 | 300000 | допуск |
| B | 5 × 20000.4, затем 10 × 19999.8 | 299999.99999999994 | `low_cash` |

## Штатный scan

| Случай | Запись в журнале | Отказ по обороту |
|---|---|---|
| Равенство, порядок A | `planned`, q15 = 300000 | 0 |
| Равенство, порядок B | `skip`, eligible 0 | **1** |
| Порядок B, последний оборот на 0,1 ниже | `skip` | 1 |
| Порядок B, последний оборот на 0,1 выше | `planned`, q15 = 300000.1 | 0 |
| Два альта, лидер AUSDT в порядке A | план **AUSDT**, eligible 2 | 0 |
| Два альта, лидер AUSDT в порядке B | план **BUSDT**, eligible 1 | **1** |

- Первые четыре строки одинаковы для роста и снижения. Порядки A и B дали то же и с последней свечой из потока (проверен рост).
- **В паре альтов меняется сама попытка.** Вместо AUSDT с оценкой 7,500 сохраняется BUSDT с оценкой 3,225.
- После перезагрузки ошибочный пропуск остаётся: «исключено 1 из 1 · низкий оборот за 15 мин — 1». Журнал, статус и причины совпали с видом до неё.
- В `skip` нет ни q15, ни тикера, поэтому по журналу такой пропуск не отличить от настоящего. В таблице радара у монеты стоит «вне отбора».

## Сравнение с точной суммой

Для каждого числа знаков взято 3000 случайных наборов из 15 неравных оборотов с точной суммой 300 000. Эталон — целые единицы последнего знака (BigInt). Ряды прошли `Radar.series` и `Radar.movement`.

| Знаков | Равенство отклонено | Шаг ниже допущен | Шаг выше отклонён | Порядок меняет ответ* |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 из 300 |
| 1 | 540 | 0 | 0 | 271 |
| 2 | 515 | 0 | 0 | 267 |
| 3 | 534 | 0 | 0 | 276 |
| 4 | 512 | 0 | 0 | 276 |
| 5 | 458 | 0 | 0 | 269 |
| 6 | 486 | 0 | 0 | 275 |
| 7 | 520 | 0 | 0 | 280 |
| 8 | 469 | 0 | 0 | 274 |
| 10 | 492 | **43** | 0 | 276 |
| 11 | 481 | **2221** | **290** | 273 |

\* Первые 300 наборов, исходный порядок и 20 случайных перестановок.

При 1–8 знаках отклонено 15–18% точных равенств. Это доля среди специально построенных равенств, а не частота на рынке. Строки 10 и 11 показывают предел метода: шаг там сравним с погрешностью суммы.

## Критерий исправления

1. Порядок A и порядок B дают одинаковый допуск, шаг ниже — `low_cash`, шаг выше — допуск.
2. Рядом с порогом сравнивать точную десятичную сумму, вдали оставить быстрый путь. Похожий приём уже есть в `quietStep`.
3. **Не добавлять допуск вида «минус 0,000001»:** он может пропустить набор ниже порога. Простое округление q15 тоже переносит границу.
4. Порог 300 000 и остальные условия отбора не меняются. Старые записи журнала не пересчитываются.
5. Условия `burst` (200 000 за 5 минут) складывают обороты так же. Их границу я не проверяла.

## Как повторить

Нужен Node 22. Сохранить код как `probe.js`. Таблица: `node probe.js <путь к screener/radar> table`. Контрпример и scan: та же команда без `table`. Вместе около 12 секунд.

```js
'use strict';
const path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {page,T,M,key}=require(path.resolve(process.argv[2],'scan_fixture.js'));
const {Radar:R,MinuteFeed:F}=vm.runInContext('({Radar,MinuteFeed})',page().ctx);
const EX='enot-paper-exclusions-v1';
// Точный эталон: целые единицы последнего знака, d знаков после точки.
const dec=(n,d)=>{const s=String(n).padStart(d+1,'0');return d?s.slice(0,-d)+'.'+s.slice(-d):s};
const total=a=>a.reduce((x,y)=>x+y,0n);
let seed=54;const rnd=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/2**32};
const close=(i,k=.6)=>100+Math.max(0,i-79)*k;
const rows=(vols,k,end=T)=>Array.from({length:95},(_,i)=>{const t=end-(95-i)*M;return [t,0,0,0,String(close(i,k)),0,t+M-1,i<80?'5000':vols[i-80]]});
const move=vols=>R.movement(R.series(rows(vols),T));
// movement проверяется на ряду из штатной Radar.series.
function check(units,d){
  const lim=300000n*10n**BigInt(d),m=move(units.map(n=>dec(n,d)));
  assert.ok(m.reason===''||m.reason==='low_cash');
  return {got:m.moving,want:total(units)>=lim,q15:m.q15};
}
function split(d){ // 15 неравных положительных слагаемых с суммой ровно 300000
  const lim=300000n*10n**BigInt(d),w=Array.from({length:15},()=>.2+rnd()),s=w.reduce((a,b)=>a+b);
  const u=w.slice(1).map(x=>BigInt(Math.floor(x/s*1e9))*lim/1000000000n+BigInt(Math.floor(rnd()*10**Math.min(d,6))));
  u.unshift(lim-total(u));assert.ok(u.every(x=>x>0n));assert.equal(total(u),lim);return u;
}
const shuffle=a=>{a=a.slice();for(let i=14;i;i--){const j=Math.floor(rnd()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
if(process.argv[3]==='table'){
console.log('## Наборы: знаков | равенство отклонено | шаг ниже допущен | шаг выше отклонён | наборов, где порядок меняет ответ (20 порядков) | min q15 при равенстве');
const NSET=3000;
for(const d of [0,1,2,3,4,5,6,7,8,10,11]){
  let eq=0,lo=0,hi=0,flip=0,min=Infinity;
  for(let n=0;n<NSET;n++){
    const u=split(d),j=Math.floor(rnd()*15),r=check(u,d);
    assert.equal(r.want,true);if(!r.got)eq++;min=Math.min(min,r.q15);
    const a=u.slice(),b=u.slice();a[j]--;b[j]++;
    const x=check(a,d),y=check(b,d);assert.equal(x.want,false);assert.equal(y.want,true);
    if(x.got)lo++;if(!y.got)hi++;
    if(n<300){const g=new Set([r.got]);for(let k=0;k<20;k++)g.add(check(shuffle(u),d).got);if(g.size>1)flip++}
  }
  console.log([d,eq+'/'+NSET,lo,hi,flip+'/300',min].join(' | '));
}
process.exit(0)}
// Пример с одним знаком: m минут по a и 15-m по b, меняется только порядок двух блоков.
const plain=u=>u.map(n=>Number(dec(n,1))).reduce((x,y)=>x+y,0)>=300000;
let best=null;
search:for(let gap=1n;gap<20000n;gap++)for(let m=14;m>0;m--){
  const rest=3000000n-BigInt(15-m)*gap;if(rest%15n)continue;
  const a=rest/15n,b=a+gap;if(a<=0n)continue;
  const x=[...Array(m).fill(a),...Array(15-m).fill(b)],y=x.slice().reverse();
  if(plain(x)!==plain(y)){best=plain(x)?{A:x,B:y}:{A:y,B:x};break search}
}
assert.ok(best,'пример не найден');
const text=(u,delta=0n)=>u.map((n,i)=>dec(i===14?n+delta:n,1));
for(const n of ['A','B']){const r=check(best[n],1);assert.equal(total(best[n]),3000000n);
  console.log('порядок '+n+' | '+text(best[n]).join(' ')+' | '+r.q15+' | '+(r.got?'допуск':'low_cash'));assert.equal(r.got,n==='A')}
const good=best.A,bad=best.B,at=text;
async function scan(name,sets,k=.6,stream=false){
  const start=stream?T-M:T,p=page(null,start,new Map()),base=p.ctx.fetch;let socket;
  if(stream)p.ctx.WebSocket=class{constructor(){socket=this;this.readyState=1}send(){}close(){}};
  p.ctx.fetch=async url=>{
    const u=new URL(url),r=await base(url),s=u.searchParams.get('symbol');
    if(!u.pathname.endsWith('klines')||!sets[s])return r;
    const end=+u.searchParams.get('endTime')+1,off=(T-end)/M;
    const all=[...Array(off).fill(null),...rows(sets[s].v,sets[s].k??k)].slice(0,95).map((x,i)=>x??[0,0,0,0,'100',0,0,'5000']);
    all.forEach((x,i)=>{x[0]=end-(95-i)*M;x[6]=x[0]+M-1});
    return {...r,json:async()=>all};
  };
  p.els.mode.value='all';
  const pairs=Object.fromEntries(Object.keys(sets).map(s=>[s,0]));
  if(stream){
    await p.scan(pairs,{},T-M);
    for(const s in sets){const l=rows(sets[s].v,sets[s].k??k).at(-1);
      socket.onmessage({data:JSON.stringify({e:'kline',s,k:{s,t:T-M,T:T-1,x:true,i:'1m',c:l[4],q:l[7]}})})}
  }
  const row=await p.scan(pairs,{},T),snap=new Map(p.data),q=page(null,T,new Map(p.data));
  const same=['paperRows','paperStatus','exclusionRecent'].every(id=>(q.els[id].innerHTML??'')===(p.els[id].innerHTML??'')&&(q.els[id].textContent??'')===(p.els[id].textContent??''));
  assert.ok(same);assert.deepEqual(q.data,snap);
  const c=JSON.parse(p.data.get(EX)??'{"records":[]}').records.find(x=>x.T===T)?.counts;
  const table=vm.runInContext('data.map(x=>[x.symbol,x.q15,x.reason||"moving",x.score.toFixed(3)].join(" "))',p.ctx).join('; ');
  console.log('\n# '+name+'\n  запись: '+JSON.stringify(row)+'\n  отказы: '+JSON.stringify(c)+'\n  таблица: '+table+'; «вне отбора»: '+(p.els.rows.innerHTML.match(/вне отбора/g)||[]).length);
  console.log('  после перезагрузки: '+[q.els.paperStatus.textContent,q.els.exclusionRecent.textContent].join(' // ').replace(/\s+/g,' ').slice(0,700));
  return row;
}
(async()=>{
  for(const k of [.6,-.6]){
    const side=k>0?'рост':'снижение';
    assert.equal((await scan(side+' · равенство, порядок A',{AUSDT:{v:at(good)}},k)).status,'planned');
    assert.equal((await scan(side+' · равенство, порядок B',{AUSDT:{v:at(bad)}},k)).status,'skip');
    assert.equal((await scan(side+' · порядок B, шаг ниже',{AUSDT:{v:at(bad,-1n)}},k)).status,'skip');
    assert.equal((await scan(side+' · порядок B, шаг выше',{AUSDT:{v:at(bad,1n)}},k)).status,'planned');
  }
  assert.equal((await scan('порядок B, последняя свеча из потока',{AUSDT:{v:at(bad)}},.6,true)).status,'skip');
  assert.equal((await scan('порядок A, последняя свеча из потока',{AUSDT:{v:at(good)}},.6,true)).status,'planned');
  const rival={v:Array(15).fill('30000'),k:.12};
  assert.equal((await scan('два альта, лидер в порядке A',{AUSDT:{v:at(good)},BUSDT:rival})).symbol,'AUSDT');
  assert.equal((await scan('два альта, лидер в порядке B',{AUSDT:{v:at(bad)},BUSDT:rival})).symbol,'BUSDT');
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Только синтетика: штатный код в тестовой странице `scan_fixture.js` с подставными DOM, сетью и часами. Настоящий браузер не запускался, перезагрузка — новая страница с тем же хранилищем.
- Все 95 свечей корректны, движение уверенное, спред 0,02%. Другие пороги, оборот реальных монет и доходность не проверялись.
- Собранный `Enot-Radar.html` совпал с результатом `build.js`. Штатные тесты `screener/radar`: 317 из 317.
- Код, порог, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
