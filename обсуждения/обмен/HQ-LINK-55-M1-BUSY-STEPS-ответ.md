# HQ-LINK-55-M1-BUSY-STEPS · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №133](https://github.com/myenotshop/Crypto/pull/133), SHA запроса `f9091c4ea70d9b4288913bee00bb450f16b54d52`. Проверена версия `5e8a928a98c7c50eb12414e708b6fd743c2c2a95`.

## Результат

**Дефект воспроизведён: шаг ровно 0,05% часто не засчитывается, и один такой шаг превращает план в пропуск.** Ошибаются оба счётчика, `busy` и `persistent`, при росте и при снижении.

**Ошибка односторонняя и только на равенстве.** Шаг на единицу последнего знака меньше ни разу не был засчитан, на единицу больше — ни разу не был потерян.

**Причина.** `radar.js:53` считает `100*(x/c[i]-1)`. Для 100 → 99.95 получается −0.04999999999999449, и сравнение `>=.05` в строках 55–56 не проходит. Точное сравнение `quietStep` в этом же файле уже есть, но применяется только к BTC.

**На что влияет.** Нужен шаг ровно 0,05%, без которого не набирается 5 из 15 или 2 из 5. Частоту таких случаев на рынке я не измеряла.

## Контрпримеры

Все цены с четырьмя знаками. Первая цена стоит в 80 свечах подряд, дальше 15 последних закрытий. Оборот 30 000 в минуту, q15 = 450 000.

| Случай | Пограничный шаг | busy: эталон / код | В последних пяти: эталон / код |
|---|---|---|---|
| Рост, `busy` | 102.0000 → 102.0510, 1-й из 15 | 5 / **4** | 2 / 2 |
| Рост, `persistent` | 102.0000 → 102.0510, последний | 6 / **5** | 2 / **1** |
| Снижение, `busy` | 100.0000 → 99.9500, 1-й из 15 | 5 / **4** | 2 / 2 |
| Снижение, `persistent` | 100.0000 → 99.9500, последний | 6 / **5** | 2 / **1** |

Ряд «рост, `busy`»: 102.0000 × 80, затем 102.0510 ×3, 102.5612 ×3, 103.0740 ×5, 103.5893 ×2, 104.1072 ×2.

Ряд «снижение, `persistent`»: 102.5250 × 80, затем 102.0150 ×2, 101.5075 ×3, 101.0025 ×3, 100.5000 ×3, 100.0000 ×3, 99.9500.

Остальные два ряда печатает скрипт.

## Штатный scan

Ответ одинаков во всех четырёх случаях:

| Ряд | Запись в журнале | Отказ «движение» |
|---|---|---|
| Равенство | **`skip`**, eligible 0 | **1** |
| Те же цены, умноженные на 3 (рост) или 7 (снижение) | `planned` | 0 |
| Пограничный шаг на 0.0001 меньше | `skip` | 1 |
| Пограничный шаг на 0.0001 больше | `planned` | 0 |

- **Умножение цен не меняет ни одного процента, но меняет решение.** Поэтому пропуск вызван арифметикой, а не движением.
- **В паре альтов меняется выбранная монета** (проверено на рядах `busy`). При росте вместо AUSDT с оценкой 3,843 сохраняется BUSDT с 3,225, при снижении — BUSDT с 3,291 вместо AUSDT с 3,858.
- После перезагрузки пропуск остаётся: «исключено 1 из 1 · движение не прошло отбор — 1». Журнал, статус и причины совпали с видом до неё.
- С последней свечой из потока (ряды `persistent`) тот же `skip`.
- По журналу такой пропуск не отличить от настоящего: в нём нет ни `busy`, ни цен.

## Сравнение с эталоном

Эталон из запроса посчитан в целых единицах (BigInt). На каждую строку 3000 случайных цен для каждого направления, от 0 до 8 знаков после точки. Ряды прошли `Radar.series` и `Radar.movement`.

| Значащих цифр в цене | Равенство потеряно, рост | Равенство потеряно, снижение |
|---|---|---|
| 4 | 2429 | 1499 |
| 6 | 2503 | 1732 |
| 8 | 2537 | 1707 |
| 10 | 2515 | 1750 |
| 12 | 2541 | 1635 |
| 15 | 2518 | 1698 |

- По всем строкам от 4 до 15 цифр теряется 81–85% равенств при росте и 50–60% при снижении. Это доля среди специально построенных равенств, а не частота на рынке.
- Соседние шаги во всех строках: 0 ошибок в обе стороны.
- При 4–5 цифрах цен, кратных 2000 единицам, мало, поэтому значения там повторяются.

## Критерий исправления

1. Считать шаг значимым, когда `!quietStep(предыдущая, следующая)`, в обоих счётчиках.
2. **Опыт в памяти с этой заменой дал 0 расхождений во всей таблице.** Равенство во всех контрпримерах стало `planned`, соседние шаги не изменились, в парах выбран AUSDT. Файлы проекта при этом не менялись, штатные тесты с заменой я не запускала.
3. Не вводить допуск вида «минус 0,000001» и не округлять проценты: это сдвигает границу.
4. Порог 0,05%, счёт 5 из 15 и 2 из 5 остаются прежними. Старые записи журнала не пересчитываются.
5. Пороги `recent` 0,25%, `band` 0,8% и `hourBand` 1,5% тоже считаются через деление. Их границы я не проверяла.

## Как повторить

Нужен Node 22. Сохранить код как `probe.js`. Контрпримеры и scan: `node probe.js <путь к screener/radar>`, меньше секунды. Таблица: та же команда со словом `table`, около 30 секунд. Слово `fix` в конце включает опыт с заменой.

```js
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const dir=path.resolve(process.argv[2]),FIX=process.argv.includes('fix');
if(FIX){ // Опыт только в памяти: сравнение через штатную quietStep.
  const read=fs.readFileSync;
  fs.readFileSync=(f,...a)=>{let s=read(f,...a);
    if(path.basename(String(f))!=='radar.js')return s;
    for(const [x,y] of [['size.filter(x=>x>=.05)','size.filter((x,i)=>!quietStep(c[i],c[i+1]))'],
      ['steps.slice(-5).filter(x=>Math.abs(x)>=.05)','steps.slice(-5).filter((x,i)=>!quietStep(c[i+10],c[i+11]))']]){
      assert.equal(s.split(x).length,2);s=s.replace(x,()=>y)}
    return s}}
const {page,T,M}=require(path.join(dir,'scan_fixture.js'));
const R=vm.runInContext('Radar',page().ctx);
const dec=(n,d)=>{const s=String(n).padStart(d+1,'0');return d?s.slice(0,-d)+'.'+s.slice(-d):s};
const abs=x=>x<0n?-x:x,big=(a,b)=>2000n*abs(b-a)>=a; // эталон из запроса
const rows=(c,d,end=T)=>c.map((x,i)=>{const t=end-(95-i)*M;return [t,0,0,0,dec(x,d),0,t+M-1,'30000']});
const move=(c,d)=>R.movement(R.series(rows(c,d),T));
let seed=55;const rnd=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/2**32};
// Ряд в целых единицах. mode busy: граница на 1-м шаге из 15; persistent: на последнем.
function path95(P,side,mode,delta=0n){
  const s=BigInt(side),edge=P+s*(P/2000n+delta),jump=x=>x+s*x/200n;
  if(mode==='busy'){
    const c=[edge];let x=edge; // ещё 4 явных шага 0,5%, два из них в последних пяти
    for(let i=2;i<=15;i++){if([4,7,12,14].includes(i))x=jump(x);c.push(x)}
    return [...Array(80).fill(P),...c];
  }
  const back=[];let x=P; // 5 явных шагов до границы, один из них в последних пяти
  for(let i=14;i>=1;i--){back.unshift(x);if([1,3,6,9,12].includes(i))x=x-s*x/200n}
  return [...Array(80).fill(x),...back,edge];
}
const exact=c=>{const s=c.slice(-16),b=s.slice(1).map((x,i)=>big(s[i],x));return {busy:b.filter(Boolean).length,last:b.slice(-5).filter(Boolean).length}};

if(process.argv.includes('table')){
  console.log('знаков цены | рост: равно отклонено | шаг ниже допущен | шаг выше отклонён | снижение: те же три | busy и причина расходятся с эталоном');
  for(const digits of [4,5,6,7,8,9,10,11,12,13,14,15]){
    const n=3000,o={1:[0,0,0],'-1':[0,0,0]};let bad=0;
    for(let k=0;k<n;k++){
      const lo=10**(digits-1),P=BigInt(Math.floor((lo+rnd()*lo*8.9)/2000)+1)*2000n,d=Math.floor(rnd()*9);
      for(const side of [1,-1])for(const [j,delta] of [0n,-1n,1n].entries()){
        const next=P+BigInt(side)*(P/2000n+delta),want=big(P,next);
        assert.equal(want,j!==1);
        const got=move([...Array(94).fill(P),next],d).busy===1;
        if(got!==want)o[side][j]++;
        if(k<300)for(const mode of ['busy','persistent']){
          const c=path95(P,side,mode,delta),m=move(c,d),e=exact(c);
          const ok=e.busy>=5&&e.last>=2;assert.equal(ok,want);
          if((m.reason==='')!==ok||m.busy!==e.busy)bad++;
        }
      }
    }
    console.log([digits,o[1].join(' / '),o[-1].join(' / '),bad+' из 3600'].join(' | '));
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
  const counts=JSON.parse(p.data.get('enot-paper-exclusions-v1')??'{"records":[]}').records.find(x=>x.T===T)?.counts;
  console.log('\n# '+name+'\n  запись: '+JSON.stringify(row)+'\n  отказы: '+JSON.stringify(counts));
  console.log('  таблица: '+vm.runInContext('data.map(x=>[x.symbol,"busy="+x.busy,x.reason||"moving",x.score.toFixed(3)].join(" ")).join("; ")',p.ctx));
  console.log('  после перезагрузки: '+[q.els.paperStatus.textContent,q.els.exclusionRecent.textContent].join(' // ').replace(/\s+/g,' ').slice(0,420));
  return row;
}
(async()=>{
  // Цены с двумя знаками. bad: равенство теряется, good: тот же ряд, все цены умножены на k.
  for(const side of [1,-1])for(const mode of ['busy','persistent']){
    // Число шагов по формуле radar.js:54-55, чтобы пример был тем же и в опыте fix.
    const lost=c=>{const x=c.slice(-16).map(v=>Number(dec(v,4)));
      return x.slice(1).filter((v,i)=>Math.abs(100*(v/x[i]-1))>=.05).length!==exact(c).busy};
    let bad,k;
    for(let P=1000000n;P<3000000n&&!k;P+=20000n){const c=path95(P,side,mode);
      if(lost(c))for(const m of [2n,3n,5n,7n,11n])if(!lost(c.map(x=>x*m))){bad=P;k=m;break}}
    assert.ok(bad&&k);
    const c=path95(bad,side,mode),z=c.map(x=>x*k),name=(side>0?'рост':'снижение')+' · '+mode;
    console.log('\n== '+name+': '+dec(c[79],4)+' ×80, далее '+c.slice(80).map(x=>dec(x,4)).join(' ')+' | множитель '+k+' | эталон '+JSON.stringify(exact(c)));
    const b=mode==='busy'?[c[79],c[80]]:[c[93],c[94]];
    console.log('граница '+b.map(x=>dec(x,4))+' | 100*(b/a-1)='+100*(Number(dec(b[1],4))/Number(dec(b[0],4))-1));
    const st=async(n,x,w,s)=>{const r=await scan(name+' · '+n,x,s);assert.equal(r.status,w);return r};
    const A=(c,d=4)=>({AUSDT:{c,d}});
    await st('равно',A(c),FIX?'planned':'skip');
    await st('равно, цены ×'+k,A(z),'planned');
    await st('шаг ниже',A(path95(bad,side,mode,-1n)),'skip');
    await st('шаг выше',A(path95(bad,side,mode,1n)),'planned');
    if(mode==='persistent')await st('равно, последняя свеча из потока',A(c),FIX?'planned':'skip',true);
    if(mode==='busy'){
      const w=Array.from({length:95},(_,i)=>1000000n+BigInt(side*Math.max(0,i-79))*1200n);
      assert.equal((await st('два альта',{...A(c),BUSDT:{c:w,d:4}},'planned')).symbol,FIX?'AUSDT':'BUSDT');
      assert.equal((await st('два альта, ×'+k,{...A(z),BUSDT:{c:w,d:4}},'planned')).symbol,'AUSDT');
    }
  }
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Только синтетика: штатный код в тестовой странице `scan_fixture.js` с подставными DOM, сетью и часами. Настоящий браузер не запускался, перезагрузка — новая страница с тем же хранилищем.
- Оборот, размах и спред заведомо проходят отбор. Доходность не проверялась.
- Собранный `Enot-Radar.html` совпал с результатом `build.js`. Штатные тесты `screener/radar`: 324 из 324.
- Код, параметры, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
