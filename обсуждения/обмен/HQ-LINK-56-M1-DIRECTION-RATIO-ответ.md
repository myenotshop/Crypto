# HQ-LINK-56-M1-DIRECTION-RATIO · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №135](https://github.com/myenotshop/Crypto/pull/135), SHA запроса `ea1a70e1d8467eedf6fbd627650a5c538e9670a2`. Проверена версия `0aaf3a992b4223b723336a9a60945247e94a2128`.

## Результат

**Дефект воспроизведён: при отношении ровно 0,6 код часто ставит `swing` вместо `up` или `down`, и план превращается в пропуск.** Это происходит и при росте, и при снижении.

**Ошибка односторонняя и только на равенстве.** Если сдвинуть последнюю цену или максимум на единицу последнего знака, классификация совпадает с точным расчётом. Лишних направлений и перепутанных сторон не было.

**Причина.** `radar.js:115–116` делит два уже округлённых процента, `drift` и `band`, и сравнивает частное с 0,6. В примере на рост получается 0.599999999999994.

**На что влияет.** Нужно точное равенство в целых единицах. Частоту таких случаев на рынке я не измеряла.

## Контрпримеры

| | Первая | Минимум | Максимум | Последняя | 5·ход·мин = 3·первая·размах | drift / band в коде | Те же цены ×5 |
|---|---|---|---|---|---|---|---|
| Рост | 100.00 | 100.00 | 102.20 | 101.32 | 6 600 000 = 6 600 000 | 0.599999999999994 | 0.6000000000000041 |
| Снижение | 100.00 | 98.00 | 100.45 | 98.50 | 7 350 000 = 7 350 000 | −0.5999999999999973 | −0.6000000000000026 |

Ряд на рост: 100.00 × 80, затем 100.00 ×2, 102.20 ×2, 100.00 ×2, 102.20 ×2, 100.00 ×2, 102.20 ×2, 100.00 ×2, 101.32.

Ряд на снижение: 100.00 × 80, затем 100.45 ×2, 98.00 ×2, 100.45 ×2, 98.00 ×2, 100.45 ×2, 98.00 ×2, 100.45 ×2, 98.50.

Окно из 16 цен — это последняя из 80 и следующие 15. Запас по остальным условиям: размахи за 5, 15 и 60 минут не меньше 2,2%, значимых шагов не меньше 7 из 15, оборот 450 000, спред 0,02%.

## Штатный scan

| Ряд | Рост | Снижение |
|---|---|---|
| Равенство | **`skip`**, «нет направления — 1» | **`skip`**, «нет направления — 1» |
| Те же цены ×5 | `planned`, side 1 | `planned`, side −1 |
| Последняя цена на 0.01 ближе к первой | `skip`, «нет направления — 1» | `skip`, «нет направления — 1» |
| Последняя цена на 0.01 дальше | `planned`, side 1 | `planned`, side −1 |
| Равенство, последняя свеча из потока | **`skip`** | **`skip`** |

- **Умножение цен на 5 не меняет проценты, но меняет решение.** Значит, пропуск вызван арифметикой.
- **В паре альтов меняется выбранная монета.** При росте вместо AUSDT с оценкой 5,700 выбран BUSDT с 3,225, при снижении вместо AUSDT с 6,000 — BUSDT с 3,291. С ценами AUSDT ×5 выбран AUSDT.
- После восстановления страницы из того же хранилища запись, причина, сторона и статус не изменились. Пропуск остаётся: «исключено 1 из 1 · нет направления — 1».

## Сравнение с эталоном

Эталон из запроса посчитан в BigInt. Для каждой длины цены от 4 до 15 значащих цифр взято по 3000 случайных равенств на рост и на снижение, от 0 до 8 знаков после точки, размах 2–8%. Ряды прошли `Radar.series` и `Radar.movement`.

| Проверка | Расхождения |
|---|---|
| Равенство, рост | 1189–1276 из 3000 (40–43%) стали `swing` |
| Равенство, снижение | 1282–1466 из 3000 (43–49%) стали `swing` |
| Соседние значения: последняя цена ±1 и максимум ±1 | 0 примерно из 24 000 на каждую длину |
| Противоположное направление | 0 |

- Это доля среди специально построенных равенств, а не частота на рынке.
- При 4–5 цифрах 52 соседних ряда сами оказались точным равенством. Они учтены отдельно, из них потерян 21.
- При 4 цифрах часть рядов повторяется: разных 2949 на рост и 2806 на снижение.

## Критерий исправления

1. Определять направление в целых единицах общего разряда: 5 × |последняя − первая| × минимум ≥ 3 × первая × (максимум − минимум). Сторону брать по знаку разности. При нулевом размахе оставлять `swing`.
2. **Опыт с такой заменой дал 0 расхождений во всей таблице.** Оба равенства стали `planned` с верной стороной, в том числе со свечой из потока, соседние значения не изменились, в паре выбран AUSDT.
3. Штатные тесты с заменой во временной копии: 329 из 329. Границу 0,6 они сейчас не ловят, нужен отдельный тест.
4. Не вводить допуск и не округлять `drift / band`: это сдвигает границу.
5. Порог 0,6, поля `drift` и `band` и старые записи журнала остаются прежними. Отношение сохранённых `drift / band` в новой записи может быть чуть меньше 0,6, поэтому по нему нельзя перепроверять сторону.

## Как повторить

Нужен Node 22. Сохранить код как `probe.js`. Контрпримеры и scan: `node probe.js <путь к screener/radar>`, меньше секунды. Таблица: `node probe.js <путь> table`, около 30 секунд; числа перед `table` ограничивают длины цен. Слово `fix` в конце включает опыт с заменой в памяти.

```js
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const dir=path.resolve(process.argv[2]),FIX=process.argv.includes('fix');
if(FIX){ // Опыт только в памяти: точное сравнение через штатную decimal.
  const read=fs.readFileSync;
  fs.readFileSync=(f,...a)=>{let s=read(f,...a);
    if(path.basename(String(f))!=='radar.js')return s;
    for(const [x,y] of [["const regime=trend>=.6?'up':trend<=-.6?'down':'swing';",'const regime=regimeOf(c);'],
      ['  function quietStep(prev,next){',`  function regimeOf(c){
    const p=c.map(decimal),b=Math.min(...p.map(x=>x[1])),u=p.map(([n,e])=>n*10n**BigInt(e-b));
    let lo=u[0],hi=u[0];for(const x of u){if(x<lo)lo=x;if(x>hi)hi=x}
    const move=5n*(u.at(-1)-u[0])*lo,edge=3n*u[0]*(hi-lo);
    return hi===lo?'swing':move>=edge?'up':move<=-edge?'down':'swing';
  }
  function quietStep(prev,next){`]]){
      assert.equal(s.split(x).length,2);s=s.replace(x,()=>y)}
    return s}}
const {page,T,M}=require(path.join(dir,'scan_fixture.js'));
const R=vm.runInContext('Radar',page().ctx);
const dec=(n,d)=>{const s=String(n).padStart(d+1,'0');return d?s.slice(0,-d)+'.'+s.slice(-d):s};
const rows=(c,d,end=T)=>c.map((x,i)=>{const t=end-(95-i)*M;return [t,0,0,0,dec(x,d),0,t+M-1,'30000']});
const move=(c,d)=>R.movement(R.series(rows(c,d),T));
let seed=56;const rnd=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/2**32};
const gcd=(a,b)=>b?gcd(b,a%b):a;
// Эталон из запроса, целые единицы: 5|L-F|*min >= 3*F*(max-min) на 16 ценах.
function exact(c){const s=c.slice(-16),F=s[0],D=s[15]-F,a=D<0n?-D:D;
  let lo=F,hi=F;for(const x of s){if(x<lo)lo=x;if(x>hi)hi=x}
  const z=5n*a*lo-3n*F*(hi-lo);return {dir:z<0n?'swing':D>0n?'up':'down',z}}
// F ×80 (последняя из них первая в окне), 14 колебаний между min и max, затем L.
// Порядок зависит от стороны: минутой раньше направления ещё нет, план не занят.
const line=({F,m,H,L,side})=>[...Array(80).fill(F),...Array.from({length:14},(_,i)=>(i>>1&1)===(side>0?1:0)?H:m),L];
// Точное равенство: F=g*f, min=g*u, |L-F|=3f*j/G, max-min=5u*j/G.
function equal(side,f,u,g,j){const G=gcd(5*u,3*f),B=BigInt,F=B(f)*g,m=B(u)*g,D=B(3*f/G)*j,H=m+B(5*u/G)*j,L=F+B(side)*D;
  return H<F||L<m||L>H||1000n*(H-m)<20n*m||1000n*(H-m)>80n*m?null:{F,m,H,L,side}}
function random(side,digits){for(;;){
  const u=20+Math.floor(rnd()*180),f=side>0&&rnd()<.3?u:u+Math.floor(rnd()*u*.07),lo=10**(digits-1);
  const P=lo+rnd()*lo*8.8,g=BigInt(Math.floor(P/f)),G=gcd(5*u,3*f);
  if(!g)continue;
  const K=(.02+rnd()*.06)*u*Number(g),j=BigInt(Math.floor(K/(5*u/G)));
  const q=j>0n&&equal(side,f,u,g,j);if(q&&String(q.F).length===digits)return q}}
const NEAR=[['L',1n],['L',-1n],['H',1n],['H',-1n]];

if(process.argv.includes('table')){
  const only=process.argv.slice(3).map(Number).filter(Boolean);
  console.log('цифр | равенство → swing: рост, снижение | соседние: направление потеряно, лишнее, всего | соседние, снова равенство: потеряно, всего | разных рядов рост/снижение | противоположное направление');
  for(const digits of only.length?only:[4,5,6,7,8,9,10,11,12,13,14,15]){
    seed=56+digits;
    const n=3000,eq={1:0,'-1':0},uniq={1:new Set(),'-1':new Set()};let lost=0,extra=0,wrong=0,near=0,again=0,againLost=0;
    for(let k=0;k<n;k++)for(const side of [1,-1]){
      const q=random(side,digits),d=Math.floor(rnd()*9),want=side>0?'up':'down';
      uniq[side].add([q.F,q.m,q.H,q.L].join());
      const check=(c,cb)=>{const m=move(c,d),e=exact(c).dir;assert.equal(m.reason,'');assert.ok(m.busy>=7&&m.band>1.9&&m.recent>1.9&&m.hourBand>1.9);
        if(m.regime!==e){if(m.regime!=='swing'&&e!=='swing')wrong++;else cb(e)}};
      const c=line(q);assert.equal(exact(c).z,0n);assert.equal(exact(c).dir,want);check(c,()=>eq[side]++);
      for(const [key,dx] of NEAR){const x=line({...q,[key]:q[key]+dx});
        if(exact(x).z===0n){again++;check(x,()=>againLost++)}
        else{near++;check(x,e=>e==='swing'?extra++:lost++)}}
    }
    console.log([digits,eq[1]+', '+eq[-1],lost+', '+extra+', '+near,againLost+', '+again,uniq[1].size+'/'+uniq[-1].size,wrong].join(' | '));
  }
  process.exit(0);
}
async function scan(name,sets,stream=false){
  const start=stream?T-M:T,p=page(null,start,new Map()),base=p.ctx.fetch;let socket;
  if(stream)p.ctx.WebSocket=class{constructor(){socket=this;this.readyState=1}send(){}close(){}};
  p.ctx.fetch=async url=>{
    const u=new URL(url),r=await base(url),s=u.searchParams.get('symbol');
    if(!u.pathname.endsWith('klines')||!sets[s])return r;
    const end=+u.searchParams.get('endTime')+1,off=(T-end)/M,{c,d}=sets[s];
    return {...r,json:async()=>rows([...Array(off).fill(c[0]),...c].slice(0,95),d,end)};
  };
  p.els.mode.value='all';
  const pairs=Object.fromEntries(Object.keys(sets).map(s=>[s,0]));
  if(stream){
    await p.scan(pairs,{},T-M);
    for(const s in sets)socket.onmessage({data:JSON.stringify({e:'kline',s,k:{s,t:T-M,T:T-1,x:true,i:'1m',c:dec(sets[s].c[94],sets[s].d),q:'30000'}})});
  }
  const row=await p.scan(pairs,{},T),q=page(null,T,new Map(p.data));
  for(const id of ['paperRows','paperStatus','exclusionRecent'])for(const f of ['innerHTML','textContent'])assert.equal(q.els[id][f]??'',p.els[id][f]??'');
  assert.deepEqual(q.data,p.data);
  const saved=JSON.parse(q.data.get('enot-paper-v1')).log.at(-1);assert.deepEqual(saved,row);
  const counts=JSON.parse(p.data.get('enot-paper-exclusions-v1')??'{"records":[]}').records.find(x=>x.T===T)?.counts;
  console.log('  '+name+': '+[row.status,row.symbol??'-','side='+(row.side??'-'),'eligible='+row.eligible,'direction='+counts?.direction,'прочие отказы='+(counts?Object.entries(counts).filter(x=>x[0]!=='direction').reduce((a,x)=>a+x[1],0):'?')].join(' ')+
    ' | '+vm.runInContext('data.map(x=>[x.symbol,x.regime,x.reason||"moving",x.score.toFixed(3)].join(" ")).join("; ")',p.ctx));
  console.log('    после восстановления: '+[q.els.paperStatus.textContent,q.els.exclusionRecent.textContent].join(' // ').replace(/\s+/g,' ').slice(0,300));
  return row;
}
(async()=>{
  for(const side of [1,-1]){
    const want=side>0?'up':'down',raw=c=>{const x=c.slice(-16).map(v=>Number(dec(v,2)));
      const t=100*(x[15]/x[0]-1)/(100*(Math.max(...x)/Math.min(...x)-1));return {t,ok:side*t>=.6}};
    let q,k;const [f,u]=side>0?[1,1]:[50,49];
    for(let g=side>0?10000n:200n;!k;g+=side>0?100n:2n)for(let j=1n;j<400n&&!k;j++){
      const e=equal(side,f,u,g,j);if(!e||raw(line(e)).ok)continue;
      for(const m of [2n,3n,5n,7n])if(raw(line(e).map(x=>x*m)).ok){q=e;k=m;break}}
    const c=line(q),z=c.map(x=>x*k);
    console.log('\n== '+(side>0?'рост':'снижение')+' | первая, min, max, последняя: '+[q.F,q.m,q.H,q.L].map(x=>dec(x,2)).join(' ')+' | '+
      5n*(q.L>q.F?q.L-q.F:q.F-q.L)*q.m+' = '+3n*q.F*(q.H-q.m)+' | drift/band='+raw(c).t+' | ×'+k+': '+raw(z).t);
    console.log('  ряд: '+dec(c[79],2)+' ×80, '+c.slice(80).map(x=>dec(x,2)).join(' '));
    const st=async(n,x,ok,s)=>{const r=await scan(n,x,s);assert.equal(r.status,ok?'planned':'skip');if(ok)assert.equal(r.side,side);return r};
    const A=c=>({AUSDT:{c,d:2}}),near=dx=>line({...q,L:q.L+BigInt(side)*dx});
    assert.equal(exact(near(-1n)).dir,'swing');assert.equal(exact(near(1n)).dir,want);
    await st('равно',A(c),FIX);
    await st('равно ×'+k,A(z),true);
    await st('на 0.01 ближе к первой',A(near(-1n)),false);
    await st('на 0.01 дальше',A(near(1n)),true);
    await st('равно, последняя свеча из потока',A(c),FIX,true);
    const w=Array.from({length:95},(_,i)=>1000000n+BigInt(side*Math.max(0,i-79))*1200n),B={BUSDT:{c:w,d:4}};
    assert.equal((await st('два альта',{...A(c),...B},true)).symbol,FIX?'AUSDT':'BUSDT');
    assert.equal((await st('два альта ×'+k,{...A(z),...B},true)).symbol,'AUSDT');
  }
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Только синтетика: штатный код в тестовой странице `scan_fixture.js` с подставными DOM, сетью и часами. Настоящий браузер не запускался, восстановление — новая страница с тем же хранилищем.
- Больше 15 значащих цифр не оценивалось: обычное число JavaScript такую цену точно не хранит.
- Доходность не проверялась. Размахи, счётчики шагов, оборот, спред и тишина BTC не перепроверялись.
- Штатные тесты `screener/radar` на проверенной версии: 329 из 329. Собранный `Enot-Radar.html` совпал с результатом `build.js`.
- Код, параметры, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
