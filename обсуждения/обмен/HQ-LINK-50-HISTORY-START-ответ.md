# HQ-LINK-50-HISTORY-START · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №123](https://github.com/myenotshop/Crypto/pull/123), SHA запроса `4d9275688a070275c2a48e60dfa7d6a4dde2f858`. Проверена версия `aebfabe644b0e3f60f44379b6f0f490ee0666490`.

## Результат

**По одному основному ключу потерю начала обнаружить нельзя.** Журнал без первых 6 строк и журнал, честно начатый на этом месте, совпали побайтно. Так же вышло на всех 15 возможных срезах.

- **Несовпадение доказывает** дополнительный ключ, в котором есть и решения раньше первой строки журнала, и решения, совпавшие с оставшимися строками.
- **Только ранние решения**, без совпавших, говорят о расхождении ключей. Старая сессия это или потеря, по ним не решить.
- **Ранний проход `accepted`** в истории проходов лишь предполагает пропуск. Экран сейчас о нём молчит.
- **После вытеснения** потеря не видна ни по одному ключу. На 400 решениях это потеря от 1 до 115 первых строк.

## Матрица после открытия

Ряд: 8 попыток, после каждой пропуск, всего 16 строк. Потеряны первые 6 строк (3 закрытые попытки), `last` прежний. Во всех случаях с 10 строками экран пишет «Закрыто 5».

| Хранилище | Предупреждение на экране | Вывод по критерию |
|---|---|---|
| Поздний старт, все ключи | нет | нет признаков |
| Потеря, все ключи | состав, второй кандидат, его сверка, котировки, исключения, сопровождение | **несовпадение** |
| Потеря, остался любой один из этих шести ключей | у этого ключа | **несовпадение** |
| Потеря, осталась история проходов | **нет** | возможен пропуск, 10 ранних проходов |
| Потеря, остался флаг записи или `enot-radar-history-1` | нет | нет признаков |
| Потеря, только основной ключ | нет | нет признаков |
| Старый журнал убран целиком, начат новый, остальные ключи прежние | те же шесть и «Возможны пропуски записей» | происхождение неизвестно |
| Первые попытки не записались из-за квоты, затем новый старт | «Возможны пропуски записей» | возможен пропуск |
| Начало на месте, испорчен балл в составе | состав, второй кандидат, его сверка | нет признаков потери |

**Текст на экране причину не называет.** При испорченном балле и при потере начала строка о составе одна и та же: «Не удалось сверить объяснения с журналом». Второй кандидат предупреждает и при целом журнале, если рядом нет ключа состава.

## Что доказывает запись

| Запись | Сила | Почему |
|---|---|---|
| Решение раньше начала и совпавшее решение в одном ключе | несовпадение | ключ пишется целиком из одной проверенной памяти. Новая сессия с чужими ранними записями его больше не дополняет |
| `followRank` у первой строки журнала | несовпадение | поле ставится только после закрытой попытки той же пары, а её в журнале нет |
| Только ранние решения | расхождение, происхождение неизвестно | такое же состояние даёт старая сессия |
| `accepted` раньше начала | предположение | проход записывается, даже если основной журнал сохранить не удалось |
| Флаг `1` или `2` | предположение | был сбой записи или неясность, место не указано |
| Счётчик `through`, ошибки и паузы до начала | не доказательство | они бывают и без единого решения |

«Несовпадение» значит, что ключи одной вкладки противоречат друг другу. Кто и как убрал строки, по нему не узнать.

## Минимальные неразличимые состояния

Каждая пара получена двумя разными историями и совпала побайтно.

1. **Основной ключ.** Поздний старт и потеря начала.
2. **Журнал и проходы.** Несохранённая из-за квоты ранняя сессия и потеря начала. Различает только флаг: `2` против `0`.
3. **Журнал, состав и флаг.** Старая сессия, от которой остался состав, и потеря начала в журнале, где состав перестал сохраняться раньше среза. Это прямой пример, почему старые записи не равны доказанному удалению.
4. **Все 9 ключей после вытеснения.** Поздний старт после 30 ручных пауз и потеря 30 первых строк из 400.

## Контроль с вытеснением

400 решений через 5 минут, каждое десятое — пропуск.

| Ключ | Записей | Самое раннее решение |
|---|---|---|
| Состав, второй кандидат, котировки | 256 | №116 |
| Сверка второго кандидата | 255 | №116 |
| История проходов | 256 | №145 |
| Исключения | 128 | №273 |

- Потеря 1–115 строк: нет ни предупреждения, ни признаков. Потеря 116–399 строк: несовпадение найдено в 284 случаях из 284.
- Граница 115 относится к этому ряду. Чем больше пропусков, тем дальше в прошлое достаёт состав, потому что он хранит только планы.

## Критерий предупреждения

В проект не внедрён. Формат и сохранённые данные не меняет, только читает.

1. Взять `T` первой строки действительного журнала.
2. В шести ключах решений искать записи с меньшим `T`. Если в том же ключе есть совпавшая по `T`, `now` и паре запись: «Начало журнала не совпадает с ключом …, решений раньше начала N».
3. Если совпавших нет: «Есть записи другой или более ранней сессии, происхождение неизвестно».
4. `followRank` у первой строки приравнять к пункту 2.
5. Если есть только ранний `accepted`: «Возможен пропуск в начале».
6. Иначе молчать. Нельзя писать «журнал полный».

Цены, итоги и число попыток не восстанавливать. Ключ, который не прошёл проверку по другой причине, потерей начала не называть.

**Проверка критерия.** Найдены все 15 срезов короткого ряда. На 15 поздних стартах ложных тревог нет. Старая сессия и сбой квоты несовпадением не названы.

**Сохранность.** Открытие не изменило ни одного байта ни в одном случае. После потери и ещё трёх проходов шесть спорных ключей остались прежними, но новые наблюдения в них уже не пишутся. Основной журнал и история проходов продолжаются.

## Воспроизводимый тест

Сохранить как `start.js` вне репозитория, запустить `node start.js <каталог с версией aebfabe>`. Около 12 секунд. SHA-256 файла `7a0c86174189f55034d4b0763fde38f108dc7d6b7df2d1769ab7d3d73a2a9f99`.

```js
// node start.js <каталог checkout> [файл для хранилищ]
const {page,T,M,key}=require(process.argv[2]+'/screener/radar/scan_fixture.js');
const vm=require('node:vm'),assert=require('node:assert/strict');
const K={selection:'enot-paper-selection-v1',alternative:'enot-paper-alternative-v1',quotes:'enot-paper-quotes-v1',
 exclusions:'enot-paper-exclusions-v1',tracking:'enot-paper-tracking-v1',
 review:'enot-paper-alt-review-v1'},RUNS='enot-paper-runs-v1',FLAG='enot-paper-write-v1';
const at=n=>T+n*M,json=(d,k)=>d.has(k)?JSON.parse(d.get(k)):null;
const quota=()=>{throw Object.assign(Error('q'),{name:'QuotaExceededError'})};
// Проходы через настоящий scan() одной вкладки. fail(key, минута) — какие записи не удаются.
async function play(steps,{data=new Map(),fail,pauses=0}={}){
  const p=page(null,at(steps[0].n),data);let n=0;
  p.ctx.localStorage.setItem=(k,v)=>{if(fail?.(k,n))quota();data.set(k,v)};
  for(let i=0;i<pauses;i++)vm.runInContext("runHistory.stop('user')",p.ctx);
  for(const s of steps){
    n=s.n;p.configure(s.pairs,s.opt??{},at(n));
    await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
  }
  return data;
}
const lead=['AUSDT','BUSDT','CUSDT'],zero={AUSDT:0,BUSDT:0,CUSDT:0};
const pick=i=>({...zero,[lead[i%3]]:i%2?-.16:.16,[lead[(i+1)%3]]:.12});
// Короткий ряд. План, вход, закрытие + пропуск. У попыток 0 и 5 в минуту входа ошибка ряда.
const short=[];
for(let i=0,n=0;i<8;i++,n+=6){
  short.push({n,pairs:pick(i)});
  if(i%5===0)short.push({n:n+2,pairs:{...zero,[lead[i%3]]:'error'}});
  short.push({n:n+3,pairs:zero},{n:n+5,pairs:zero});
}
// Длинный ряд. Каждые 5 минут закрытие и новое решение, каждое десятое решение — пропуск.
const long=n=>Array.from({length:n},(_,i)=>({n:5*i,pairs:i%10===9?zero:pick(i)}));
const cut=(d,k,keep)=>{ // потеря k первых строк, last прежний
  const out=new Map(d),db=json(d,key);db.log=db.log.slice(k);out.set(key,JSON.stringify(db));
  if(keep)for(const x of out.keys())if(x!==key&&!keep.includes(x))out.delete(x);
  return out;
};
const only=(d,keys)=>new Map(keys.filter(k=>d.has(k)).map(k=>[k,d.get(k)]));
const same=(a,b)=>JSON.stringify([...a].sort())===JSON.stringify([...b].sort());
function open(d,n){ // только открытие, хранилище не должно измениться
  const before=new Map(d),p=page(null,at(n),d),t=x=>p.els[x]?.textContent??'';
  assert.ok(same(before,d),'открытие изменило хранилище');
  const w={selection:t('selectionWarning'),alternative:t('altWarning'),quotes:t('quoteWarning'),exclusions:t('exclusionWarning'),tracking:t('trackingWarning'),review:t('altReviewWarning'),runs:t('runWarning'),paper:t('paperWarn').replace(/Расхождений цены (входа|выхода) — .*$/,'').trim()}; // цены синтетики между проходами не согласованы
  return {total:t('paperTotals').split(' · ')[0],warn:Object.keys(w).filter(k=>w[k]),w,p};
}
// Предлагаемый критерий. Только чтение, без восстановления и записи.
function judge(d){
  const log=json(d,key).log,start=log[0].T,rows=new Map(log.map(x=>[x.T,x])),mismatch=[],origin=[],hint=[];
  for(const [name,k] of Object.entries(K)){
    const r=json(d,k)?.records??[],early=r.filter(x=>x.T<start).length;
    const own=x=>{const y=rows.get(x.T),name=x.symbol===null?null:x.leader??x.symbol??x.top[0].symbol;
      return y&&y.now===x.now&&(y.symbol??null)===name};
    const common=r.some(own); // тот же ключ знает и оставшиеся решения
    if(early)(common?mismatch:origin).push(name+':'+early);
    if(name==='selection'&&r.some(x=>x.T===start&&'followRank' in x))mismatch.push('followRank');
  }
  const old=(json(d,RUNS)?.events??[]).filter(e=>e.outcome==='accepted'&&e.T<start).length;
  if(old)hint.push('runs:'+old);
  return {level:mismatch.length?'НЕСОВПАДЕНИЕ':origin.length?'ЧУЖОЕ ИЛИ ПОТЕРЯ':hint.length?'ВОЗМОЖЕН ПРОПУСК':'нет признаков',why:[...mismatch,...origin,...hint].join(' ')};
}
const show=(name,d,n)=>{const o=open(d,n),j=judge(d);
  console.log([name,'строк '+json(d,key).log.length,o.total,'предупреждают: '+(o.warn.join(',')||'—'),j.level,j.why].join(' | '));return {o,j}};
(async()=>{
  const end=short.at(-1).n,full=await play(short),rows=json(full,key).log;
  console.log('ключи:',[...full.keys()].map(k=>k+'='+(json(full,k)?.records??json(full,k)?.events??json(full,k)?.log??json(full,k)?.rows??[full.get(k)]).length).join(' '));
  console.log('строки:',rows.map(x=>x.status).join(' '));
  assert.ok(rows.length===16);
  console.log('\n— 1. Все ключи');
  assert.equal(show('полный',full,end).j.level,'нет признаков');
  const idx=short.findIndex(s=>s.n===18),late=await play(short.slice(idx)),k=rows.findIndex(x=>x.T===at(18));
  const L=show('поздний старт',late,end);assert.equal(L.j.level,'нет признаков');assert.deepEqual(L.o.warn,[]);
  const C=show('потеря '+k+' строк',cut(full,k),end);assert.equal(C.j.level,'НЕСОВПАДЕНИЕ');
  console.log('  тексты:',JSON.stringify(C.o.w));
  console.log('\n— 2. По одному дополнительному ключу');
  for(const [name,x] of [...Object.entries(K),['runs',RUNS],['флаг',FLAG],['история радара','enot-radar-history-1']])
    show(name+(full.has(x)?'':' (ключа нет)'),cut(full,k,[x]),end);
  console.log('\n— 3. Только основной ключ');
  const lone=open(only(full,[key,K.alternative]),end);assert.deepEqual(lone.warn,['alternative']);
  console.log('  целый журнал + только alternative: предупреждение есть, хотя начало на месте');
  const m1=cut(full,k,[]),m2=only(late,[key]);show('потеря',m1,end);
  assert.ok(same(m1,m2));console.log('поздний старт и потеря: основной ключ одинаков побайтно, символов',m1.get(key).length);
  console.log('\n— 4. Все срезы начала и все поздние старты');
  const seen={};let silentUI=0;
  for(let i=1;i<rows.length;i++){
    const d=cut(full,i),j=judge(d),o=open(d,end);assert.equal(j.level,'НЕСОВПАДЕНИЕ');
    if(!o.warn.length)silentUI++;
    for(const n of o.warn)seen[n]=(seen[n]??0)+1;
    const s=short.findIndex(x=>at(x.n)===rows[i].T),g=await play(short.slice(s)),b=only(g,[key]);
    // Старт с решения i. Для пропуска это проход закрытия предыдущей попытки.
    const og=open(g,end);assert.deepEqual(og.warn,[]);assert.equal(judge(g).level,'нет признаков');
    assert.ok(same(b,cut(full,i,[])));
  }
  console.log('срезов',rows.length-1,'| без предупреждения экрана',silentUI,'| по ключам',JSON.stringify(seen),'| ложных тревог 0 из',rows.length-1);
  console.log('\n— 5. Старая сессия, не удаление начала');
  // а) основной журнал первых попыток не сохранился, проходы записаны.
  const n0=18,a=await play(short.slice(0,idx),{fail:x=>x===key});
  console.log('после сбоя: ключи',[...a.keys()].join(' '),'флаг',a.get(FLAG));
  await play(short.slice(idx),{data:a});assert.equal(show('а) сбой записи, новый старт',a,end).j.level,'ВОЗМОЖЕН ПРОПУСК');
  const pa=only(a,[key,RUNS]),pc=cut(full,k,[RUNS]);
  assert.ok(same(pa,pc));console.log('  журнал+проходы одинаковы побайтно с потерей начала; флаг',a.get(FLAG),'против',full.get(FLAG));
  // б) весь старый журнал убран, остальные ключи остались, начат новый.
  const b=await play(short.slice(0,idx));b.delete(key);await play(short.slice(idx),{data:b});assert.equal(show('б) журнал убран целиком, новый старт',b,end).j.level,'ЧУЖОЕ ИЛИ ПОТЕРЯ');
  // в) один журнал, запись состава перестала удаваться, затем потеряно начало.
  const c=await play(short,{fail:(x,n)=>x===K.selection&&n>=n0});
  const v1=cut(c,k,[K.selection]),v2=only(b,[key,K.selection]);show('в) потеря, состав остановлен раньше',v1,end);
  assert.ok(same(v1,v2));console.log('  журнал+состав в (б) и (в) одинаковы побайтно; флаг',b.get(FLAG),'против',c.get(FLAG));
  const b2=await play(short.slice(0,idx));b2.delete(key);b2.delete(RUNS);await play(short.slice(idx),{data:b2});
  assert.ok(same(only(b2,[key,K.selection,FLAG]),only(cut(c,k),[key,K.selection,FLAG])));
  console.log('  если в (б) убраны и проходы, совпадает и флаг',b2.get(FLAG));
  if(process.argv[3])require('node:fs').writeFileSync(process.argv[3],JSON.stringify({end:at(end),late:[...late],cutAll:[...cut(full,k)],cutMain:[...m1],a:[...a],b:[...b]}));
  console.log('\n— 6. Повреждён сам дополнительный ключ, начало на месте');
  const bad=new Map(full),s=json(full,K.selection);s.records[3].top[0].score+=.1;bad.set(K.selection,JSON.stringify(s));
  const B=show('балл в составе',bad,end);assert.equal(B.o.w.selection,C.o.w.selection);console.log('  текст экрана тот же, что при потере начала');
  console.log('\n— 7. Продолжение после потери');
  const go=cut(full,k),was=new Map(go);await play([{n:end+1,pairs:pick(0)},{n:end+4,pairs:zero},{n:end+6,pairs:zero}],{data:go});
  console.log('изменились:',[...go.keys()].filter(x=>go.get(x)!==was.get(x)).join(' '),'| прежние байты:',[...go.keys()].filter(x=>go.get(x)===was.get(x)).join(' '));
  show('после ещё трёх проходов',go,end+6);
  console.log('\n— 8. Окна вытеснены, 400 решений');
  const N=400,ls=long(N),big=await play(ls),be=ls.at(-1).n,bl=json(big,key).log;assert.equal(bl.length,N);
  for(const [name,x] of [...Object.entries(K),['runs',RUNS]]){const d=json(big,x),r=d?.records??d?.events;
    console.log('  '+name,r?r.length+' записей, начало с решения '+(1+bl.findIndex(y=>y.T===(r[0].T))):'ключа нет')}
  show('полный',big,be);
  const lev={};
  for(let i=1;i<N;i++){const j=judge(cut(big,i));(lev[j.level]??=[]).push(i)}
  for(const [l,v] of Object.entries(lev))console.log('  '+l+': потеря',v[0]+'…'+v.at(-1),'строк, случаев',v.length);
  const q=lev['нет признаков'].at(-1);
  for(const i of [30,q,q+1,lev['НЕСОВПАДЕНИЕ'][0]])show('потеря '+i,cut(big,i),be);
  const g=await play(ls.slice(30),{pauses:30}),z=cut(big,30);
  const diff=[...new Set([...g.keys(),...z.keys()])].filter(x=>g.get(x)!==z.get(x));
  console.log('поздний старт после 30 пауз против потери 30 строк, различаются ключи:',diff.join(' ')||'нет','| всего ключей',z.size);
  assert.equal(diff.length,0);
  console.log('\n— 9. Повтор той же пары при нехватке запросов');
  const st=[0,2,5,7,10].map(n=>({n,pairs:{AUSDT:.16,BUSDT:.16,CUSDT:.16},opt:{budget:25}}));
  const f=await play(st),fr=json(f,K.selection).records;console.log('followRank:',fr.map(x=>x.followRank??'—').join(' '));
  const fc=cut(f,1);const sel=json(f,K.selection);sel.records=sel.records.slice(1);fc.set(K.selection,JSON.stringify(sel));
  for(const x of fc.keys())if(![key,K.selection].includes(x))fc.delete(x);
  show('ранних записей нет, место в очереди осталось',fc,10);
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Три запуска дали одинаковый вывод. Штатные тесты `screener/radar`: 296 из 296.
- Пять состояний короткого ряда открыты в Chromium 159 с отключённой сетью: поздний старт, потеря со всеми ключами, потеря с одним основным, старая сессия, сбой квоты. Предупреждения те же, хранилище не изменилось. Остальное проверено на Node 22 с имитацией страницы.
- Потерю я делала правкой копии хранилища. Как она могла бы случиться в жизни и насколько часто, тест не говорит.
- Случай с `followRank` без ранних записей собран вручную: из состава убрана первая запись.
- Цены синтетики между проходами не согласованы, поэтому предупреждения о расхождении цен входа и выхода из сравнения исключены. На начало журнала они не влияют.
- Проверен только срез начала. Пропуск в середине, две вкладки и сравнение двух копий не проверялись.
- Рабочий код, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
