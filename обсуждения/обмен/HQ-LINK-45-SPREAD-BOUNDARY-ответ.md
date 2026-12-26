# HQ-LINK-45-SPREAD-BOUNDARY · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №113](https://github.com/myenotshop/Crypto/pull/113), SHA запроса `081514d4d26fbc55bc2f1e0e7c19c5e684c5e368`. Проверена версия `c629d1887b03a8a17b92311d02cfb9d26ffa610f`.

## Результат

**Да, ровно на границе округление меняет план на пропуск.** Минимальный случай: `3.999 / 4.001`. Точный спред 0,05%, `Radar.quote` даёт `0.050000000000005596`, проверка `spread>.05` отбрасывает пару. Та же пропорция в другом масштабе, `39.99 / 40.01`, даёт `0.04999999999999005` и план.

- **Ошибка только в одну сторону и только на точной границе.** Ложных допусков нет. На один шаг внутри и снаружи решение всегда верное.
- **Сторона плана не влияет.** Лонг и шорт дают одинаковый результат.
- **Может смениться и выбранная пара.** Если на границе стоит лидер, план уходит следующей паре.
- **Хранение и перезагрузка ничего не искажают.** Сохраняется уже принятое решение.

## Таблица

Граница достигается только при bid = 3999·k и ask = 4001·k в единицах младшего разряда. «Точно» — расчёт в целых по исходным строкам. Последний столбец — `Paper.step`, одинаково для лонга и шорта.

| bid / ask | Положение | Точно | Radar.quote, % | Paper.step |
|---|---|---|---|---|
| 0.00003999 / 0.00004001 | граница | план | 0.04999999999999106 | план |
| 0.03999 / 0.04001 | граница | план | 0.04999999999999797 | план |
| **0.3999 / 0.4001** | граница | план | 0.05000000000000837 | **пропуск** |
| **3.999 / 4.001** | граница | план | 0.050000000000005596 | **пропуск** |
| 39.99 / 40.01 | граница | план | 0.04999999999999005 | план |
| **399.9 / 400.1** | граница | план | 0.05000000000001137 | **пропуск** |
| 3999 / 4001 | граница | план | 0.05 | план |
| 9997.5 / 10002.5 | граница | план | 0.05 | план |
| 39.99 / 40.00 | ask на шаг внутрь | план | 0.025003125390668856 | план |
| 40.00 / 40.01 | bid на шаг внутрь | план | 0.02499687539057121 | план |
| 39.99 / 40.02 | ask на шаг наружу | пропуск | 0.07499062617173137 | пропуск |
| 39.98 / 40.01 | bid на шаг наружу | пропуск | 0.07500937617202436 | пропуск |

## Перебор

Все граничные котировки при k от 1 до 250 000 (до 9 значащих цифр), отдельно для каждого числа знаков после запятой. Для каждой проверены и 4 соседние.

| Знаков | Ложных пропусков на границе | Первый случай |
|---|---|---|
| 0 | 0 из 250 000 | нет |
| 1 | 99 999 · 40,0% | 399.9 / 400.1 |
| 2 | 120 003 · 48,0% | 119.97 / 120.03 |
| 3 | 124 013 · 49,6% | 3.999 / 4.001 |
| 4 | 124 831 · 49,9% | 0.3999 / 0.4001 |
| 5 | 124 872 · 49,9% | 0.11997 / 0.12003 |
| 6 | 124 891 · 50,0% | 0.003999 / 0.004001 |
| 7 | 124 914 · 50,0% | 0.0003999 / 0.0004001 |
| 8 | 124 924 · 50,0% | 0.00019995 / 0.00020005 |

- Ошибок у соседей: 0 из 9 000 000.
- Наибольшее значение на точной границе: `0.050000000000022006`, превышение около 2,2·10⁻¹⁴.
- Соседние котировки проверены и на более длинных числах, выборкой по 20 000 границ при двух знаках после запятой. До 17 значащих цифр ошибок нет, первые появились на 18.

Проценты относятся к котировкам, которые уже стоят ровно на границе. Это не доля ошибочных решений в жизни.

## Штатный scan, строка и перезагрузка

Одна пара, лонг. Для шорта итог тот же.

| | 39.99 / 40.01 | 3.999 / 4.001 |
|---|---|---|
| Сохранено | `planned`, eligible 1, spread `0.04999999999999005` | `skip`, checked 1, eligible 0, полей пары и спреда нет |
| Статус | План · XUSDT · спред 0,050% | среди проверенных пар с доступными данными нет подходящей |
| Таблица радара | 0,050%, проходит фильтр спреда | **0,050%, скрыта фильтром «Спред ≤ 0,05»** |
| После перезагрузки | строка, статус и запись совпали | строка и статус совпали |

По сохранённой строке пропуска причину восстановить нельзя: значение спреда в неё не входит. Таблица радара показывает одинаковые 0,050% для пары, которая прошла, и для пары, которая отброшена. Её фильтр ошибается так же, потому что сравнивает то же число.

**Две пары.** X с баллом 7,5 стоит на границе, Y с баллом 5,36 имеет спред 0,02%. При `39.99 / 40.01` выбрана X, eligible 2. При `3.999 / 4.001` выбрана Y, eligible 1, подпись «Единственный кандидат».

## Предложение, не проверено

Надёжный вариант — сравнивать исходные строки в целых единицах. Проще — допуск на округление порядка 10⁻¹²: он больше найденной погрешности и намного меньше одного шага цены при 9 значащих цифрах.

Если менять, то согласованно. То же условие `>.05` стоит в `radar.js:173`, `journal.js:244` и `journal.js:430`. При правке только первого места запись со спредом `0.050000000000005596` не пройдёт проверку журнала при загрузке (вывод из чтения кода, не испытан). Отдельно решить фильтр таблицы `spread<=p.sp`. Затрагивается допуск к плану, поэтому решение за вами со Стасом.

## Ограничения

- Только синтетика через `scan_fixture.js`. Котировки свежие, без дублей, охват полный. Свечи подставлены.
- Частота точной границы на реальном рынке не измерялась. Нужны bid, кратный 3999 единицам, и парный ему ask, поэтому случай, вероятно, редкий.
- Браузер и служба на VPS не проверялись. Рабочий код, правило, лимит и данные не менялись.
- Штатные тесты Node этой версии: 265 из 265. Новые: 5 из 5. Остаток лимита подписки отсюда не виден, признаков расхода от 90% не было.

## Повторить

Сохранить код как `spread_boundary.test.js`, затем `RADAR=<версия>/screener/radar node --test spread_boundary.test.js`, около 10 секунд. SHA-256 `radar.js` `6ce3aac6dfdee5c684d08df01aae1155e38dd6711e8345b3ee5269c5969d660d`, `view.js` `79a0ee1c4b87288c7629ceda7dda906395ab2d3bdd2bd74ffe2fce96353adcaf`, `journal.js` `cc53d1f8e39a944705893e6a83c67ee7d76181028dc893930d3ee3930000ae25`.

<details><summary>Код проверки</summary>

```js
'use strict';
// RADAR=<screener/radar of the checked version> node --test spread_boundary.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),vm=require('node:vm');
const dir=path.resolve(process.env.RADAR),{page,T,M,key}=require(path.join(dir,'scan_fixture.js'));
const {Radar,Paper}=vm.runInNewContext(fs.readFileSync(path.join(dir,'radar.js'),'utf8')+';({Radar,Paper})');
const NOW=T+2600;
// Exact control: decimal strings -> integer units of one decimal place. Boundary is bid:ask = 3999:4001.
const units=(s,d)=>{const [i,f='']=s.split('.');A.ok(f.length<=d);return BigInt(i+f.padEnd(d,'0'))};
const text=(u,d)=>{const s=String(u).padStart(d+1,'0');return d?s.slice(0,-d)+'.'+s.slice(-d):s};
const exact=(b,a,d)=>{const x=units(b,d),y=units(a,d);return x>0n&&y>=x&&4000n*(y-x)<=x+y};
const quote=(b,a)=>Radar.quote({bidPrice:b,askPrice:a,time:NOW},NOW);
const series=side=>({T,c:Array.from({length:95},(_,i)=>100+side*.6*Math.max(0,i-79)),v:Array(95).fill(30000)});
const step=(b,a,side)=>Paper.step(Paper.fresh(),{T,now:NOW,books:new Map([['XUSDT',{bidPrice:b,askPrice:a,time:NOW}]]),res:[['XUSDT',series(side)]]}).log.at(-1);
// ask +/- one unit and bid +/- one unit around the exact boundary
const near=(k,d)=>{const b=3999n*k,a=4001n*k;return {
  edge:[b,a],in_ask:[b,a-1n],in_bid:[b+1n,a],out_ask:[b,a+1n],out_bid:[b-1n,a]}};

test('table: chosen scales, both sides, Paper.step',()=>{
  let wrong=0;
  for(const [k,d] of [[1,8],[1,5],[1,4],[1,3],[1,2],[1,1],[1,0],[3,4],[7,4],[25,2],[25,1],[25,4]])
    for(const [name,[b,a]] of Object.entries(near(BigInt(k),d))){
      const x=text(b,d),y=text(a,d),e=exact(x,y,d),q=quote(x,y),r=[1,-1].map(s=>step(x,y,s));
      A.equal(e,!name.startsWith('out'));
      r.forEach((v,i)=>{A.equal(v.status,q<=.05?'planned':'skip');if(v.symbol){A.equal(v.side,[1,-1][i]);A.equal(v.spread,q)}});
      if(name!=='edge')A.equal(q<=.05,e);
      if((q<=.05)!==e)wrong++;
      if(name==='edge'||(q<=.05)!==e||k===1&&d===2)console.log('ROW',x,y,name,'exact',e?'plan':'skip','radar',q,r.map(v=>v.status).join('/'));
    }
  console.log('table mismatches',wrong);
});
test('sweep: every boundary quote up to 9 significant digits (k<=250000), 0..8 decimals',()=>{
  for(let d=0;d<=8;d++){
    let reject=0,accept=0,neighbour=0,max=0,first='',n=0,signs=[0,0];
    for(let k=1n;k<=250000n;k++)for(const [name,[b,a]] of Object.entries(near(k,d))){
      const x=text(b,d),y=text(a,d),q=quote(x,y),e=!name.startsWith('out');
      if(name==='edge'){n++;if(q>max)max=q;if(q>.05){reject++;first||=x+' / '+y}}
      else if((q<=.05)!==e){neighbour++}
    }
    console.log('SWEEP d='+d,'edges',n,'rejected',reject,(100*reject/n).toFixed(1)+'%','first',first,'max',max,'neighbour errors',neighbour);
    A.equal(neighbour,0);
  }
});
test('where one step outside starts to be accepted, or one step inside rejected',()=>{
  for(let p=6;p<=17;p++){
    const c={};let n=0;
    for(let j=0n;j<20000n;j++){const k=10n**BigInt(p)/3999n+j*7n+1n;n++;
      for(const [name,[b,a]] of Object.entries(near(k,2))){const e=!name.startsWith('out');if((quote(text(b,2),text(a,2))<=.05)!==e)c[name]=(c[name]??0)+1}}
    console.log('DIGITS',p+1,'of',n,JSON.stringify(c));
  }
});
function open(store,quotes,at=T){
  const p=page(null,at,store),base=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const r=await base(url),u=new URL(url),rows=await r.json();
    if(u.pathname.endsWith('bookTicker'))for(const q of rows)[q.bidPrice,q.askPrice]=quotes[q.symbol];
    const s=u.searchParams.get('symbol');
    if(u.pathname.endsWith('klines')&&s!=='BTCUSDT')for(const c of rows)c[4]=String(c[4]*(+quotes[s][0]+ +quotes[s][1])/200);
    return {...r,json:async()=>rows};
  };
  return p;
}
const plain=s=>(s??'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
async function full(quotes,pairs){
  const p=open(new Map(),quotes);
  vm.runInContext("$('mode').value='moving';$('liquid').checked=true",p.ctx);
  const d=await p.scan(pairs),raw=p.data.get(key),r=open(new Map(p.data),quotes);
  for(const id of ['paperStatus','paperTotals','paperWarn'])A.equal(r.els[id].textContent,p.els[id].textContent,id);
  A.equal(r.els.paperRows.innerHTML,p.els.paperRows.innerHTML);A.equal(r.data.get(key),raw);
  const list=p.els.rows.innerHTML;vm.runInContext("$('liquid').checked=false;draw()",p.ctx);
  return {d,status:p.els.paperStatus.textContent,rows:plain(p.els.paperRows.innerHTML),listed:list.includes('XUSDT'),table:plain(p.els.rows.innerHTML).slice(-8)};
}
test('ordinary scan, stored row, reload',async()=>{
  for(const slope of [.6,-.6])for(const q of (process.env.CASES??'39.99/40.01,3.999/4.001,39.99/40.00,39.99/40.02').split(',')){
    const [b,a]=q.split('/'),v=await full({XUSDT:[b,a]},{XUSDT:slope}),e=exact(b,a,8);
    A.equal(v.d.status,quote(b,a)<=.05?'planned':'skip');A.equal(v.listed,v.d.status==='planned');
    console.log('SCAN',slope>0?'long':'short',q,'exact',e,'q',quote(b,a),'\n ',JSON.stringify(v.d),'\n ',v.status,'\n ',v.rows.slice(0,200),'\n  listed',v.listed,'cell',v.table);
  }
});
test('two pairs: the leader at the exact boundary',async()=>{
  for(const [b,a] of [['39.99','40.01'],['3.999','4.001']]){
    const v=await full({XUSDT:[b,a],YUSDT:['99.99','100.01']},{XUSDT:.6,YUSDT:.2});
    A.equal(v.d.symbol,quote(b,a)<=.05?'XUSDT':'YUSDT');
    console.log('PAIR',b,a,v.d.symbol,v.d.score.toFixed(4),'eligible',v.d.eligible,'\n ',v.rows.slice(0,230));
  }
});
```

</details>
