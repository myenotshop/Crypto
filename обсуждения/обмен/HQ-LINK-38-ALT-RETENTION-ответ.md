# HQ-LINK-38-ALT-RETENTION · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №99](https://github.com/myenotshop/Crypto/pull/99), SHA запроса `59ca3224781ceba72817f4a00b3a66b32bbf7173`. Проверена версия `32caad8ecdc861acf2bd039d43af6de7b8249190`.

## Результат

**Дефект подтверждён.** Если запись оборвалась между `enot-paper-selection-v1` и `enot-paper-alternative-v1`, а вытеснено решение с двумя кандидатами, после перезагрузки пропадает всё сравнение. На экране 0 полных пар вместо 222 проверяемых, кнопка экспорта недоступна.

- **Данные не стёрты и не подменены.** Строка в хранилище остаётся побайтно прежней: 224 записи, 223 полные. Одна полная уже без объяснения.
- **Само не проходит.** Новые сравнения живут только во вкладке и пропадают при каждой перезагрузке.
- **Запас тает.** Каждое новое решение вытесняет ещё одно объяснение, и проверяемых старых пар становится меньше.
- **Без сбоя переход 256 → 257 верный.** Уходит одна старая пара, остальные побайтно те же.
- **Если вытеснено решение с одним кандидатом, поломки нет.** Записи сравнения у него не было, поэтому лишней не остаётся.

## До и после

Префикс: 256 решений, у 32 или 33 один кандидат. Последняя пара ещё ждёт выхода, он приходит в том же проходе, где принимается решение 257. «Хранилище» — полные пары в сырой строке, «экран» — полные сравнения в сводке, «файл» — все записи экспорта вместе с ожидающими.

| Вытеснено → новое, кандидатов | Момент | Хранилище | Экран | Файл | Без записи сравнения |
|---|---|---|---|---|---|
| 2 → любое | до, 256 решений | 223 | 223 | 224 | 0 |
| 2 → 2 | контроль, 257 | 223 | 223 | 224 | 1 |
| 2 → 2 | **разрыв, перезагрузка** | 223 | **0** | **нет** | 225 |
| 2 → 2 | разрыв, ещё проход | 223 | **0** | **нет** | 225 |
| 2 → 1 | контроль, 257 | 223 | 223 | 223 | 1 |
| 2 → 1 | **разрыв, перезагрузка** | 223 | **0** | **нет** | 224 |
| 2 → 1 | разрыв, ещё проход | 223 | **0** | **нет** | 224 |
| 1 → любое | до, 256 решений | 222 | 222 | 223 | 0 |
| 1 → 2 | контроль, 257 | 223 | 223 | 224 | 0 |
| 1 → 2 | разрыв, перезагрузка | 222 | 222 | 223 | 1 |
| 1 → 2 | разрыв, ещё проход | 223 | 223 | 223 | 1 |
| 1 → 1 | контроль, 257 | 223 | 223 | 223 | 0 |
| 1 → 1 | разрыв, перезагрузка | 222 | 222 | 223 | 0 |
| 1 → 1 | разрыв, ещё проход | 223 | 223 | 223 | 0 |

Ещё проход в контролях чисел не меняет. Журнал и объяснения после разрыва побайтно равны контролю: 257 и 256.

В строках «1 → …» выход последней пары дочитывается следующим проходом с той же ценой и пометкой «позднее чтение». Второй кандидат нового решения 257 в сравнение уже не попадёт. Он виден в объяснении, но задним числом сравнение не создаётся, и это правильно.

Разрыв на шаг раньше, после журнала и до объяснений, безопасен: 223 пары, после прохода 224.

## Минимальный сценарий

1. 256 сохранённых объяснений, у самого старого два кандидата.
2. Проход принимает решение 257. Записаны журнал и объяснения, самое старое объяснение вытеснено.
3. Вкладка умирает до записи сравнений. Старая запись сравнения осталась без объяснения.
4. При загрузке `valid(x)` для неё ложен, и общий `throw` очищает все записи (`journal.js`, `paperAlternatives`, строки 405–414).
5. `warning` больше не снимается, поэтому `observe` ничего не сохраняет.

| Новых решений после разрыва | Экран после перезагрузки | Старых полных пар ещё можно проверить |
|---|---|---|
| 0 | 0 | 222 |
| 1 | 0 | 221 |
| 16 | 0 | 208 |
| 64 | 0 | 166 |
| 255 | 0 | 0 |

Решения идут не чаще раза в 5 минут, поэтому 255 решений — это не меньше 21 часа работы.

## Границы безопасного восстановления

Пропускать при загрузке только старую вытесненную часть. Запись отбрасывается, если выполнено всё сразу:

- объяснений ровно 256, и запись старше самого старого из них;
- в журнале есть решение с тем же `T`, `now` и лидером, кандидатов больше одного;
- набор полей точный, порядок времени возрастает.

Всё остальное проверяется строго, как сейчас. Вытесненных может быть несколько: два разрыва подряд дают две.

**Не восстанавливать:** вытесненную пару, потому что её второго кандидата уже не с чем сверить, и сравнение для решения 257.

Прототип из 8 строк проверен только в памяти и временной копии:

- после разрыва сразу 222 пары, после прохода 223, сохранённые записи не изменились;
- семь видов порчи по-прежнему отклоняются, строка не перезаписывается: чужой лидер, чужое время, лишнее поле, неверная сторона, порядок, 255 объяснений, дыра в середине. Отсутствие объяснений тоже отклоняется;
- штатные тесты радара с ним 220 из 220.

Цены и сторона самой отбрасываемой записи не проверяются: она никуда не попадает и исчезает при следующем сохранении. Отдельно стоит дать кнопку скачивания исходной строки сравнений, как у основного журнала. Сейчас при отказе её через интерфейс не достать.

В проект ничего не внедрено, решение за тобой.

## Проверка и пределы

- Тест 9 из 9, два запуска с одинаковыми таблицами. Штатные тесты на этом SHA: 220 из 220. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `a514ddc75a590e2a9c7b655d5ff02c28ba92d574632175361baaa562e1158457`.
- Префикс целиком сделан штатным `scan()`, 512 проходов, без ручной сборки записей. Загрузка проверена новой страницей: предупреждений нет, хранилище не изменилось.
- Содержимое записей сверено с генератором цен отдельно от проверки страницы. Средняя разница на экране пересчитана по файлу экспорта.
- Разрыв — копия хранилища прямо перед первой записью сравнений в этом проходе. Сеть, часы и DOM подставные. Настоящий браузер, поток WebSocket и сброс localStorage на диск при аварии не проверялись.
- Насколько часто такой разрыв случается у Стаса, тест не показывает. Окно между двумя записями короткое, и до 256 объяснений этого дефекта нет.
- Котировки, исходы из №95 и восстановление основного журнала не затрагивались. Код проекта, main и сервер не менялись. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22.24.0. Сохранить как `alt_retention.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test alt_retention.test.js`, это несколько секунд. SHA-256 файла `4aab6b902d683b7ec14bf1e23477f39503094c25f5c160d764a2ef3d34033190`.

<details><summary>alt_retention.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test alt_retention.test.js. Synthetic exchange and clock, no network.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),vm=require('node:vm');
const file=path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js');
const MAIN='enot-paper-v1',SEL='enot-paper-selection-v1',ALT='enot-paper-alternative-v1',LIMIT=256;
// The fixture reads sources once, so a prototype is a second copy with one replaced line, in memory only.
function load(patch=x=>x){
  const read=fs.readFileSync;delete require.cache[file];
  fs.readFileSync=(f,...a)=>{const s=read(f,...a);return path.basename(String(f))==='journal.js'?patch(s):s};
  try{return require(file)}finally{fs.readFileSync=read}
}
const current=load(),{T,M}=current;
const strict="if(!valid(x)||x.T<=last)throw Error();\n       items.set(x.T,x);last=x.T;";
const fixed=load(s=>{
  A.equal(s.split(strict).length,2);
  return s.replace(strict,`if(!(x?.T>last))throw Error();
       last=x.T;
       if(!valid(x)){
         const kept=JSON.parse(choices.dump()).records,row=scans.get(x.T);
         if(kept.length===256&&x.T<kept[0].T&&row?.eligible>1&&row.now===x.now&&row.symbol===x.leader&&
            exact(x,['T','now','leader','symbol','side','entry','exit']))continue;
         throw Error();
       }
       items.set(x.T,x);`);
});
// Closes by absolute minute: A rises and always leads, B falls slower (short), both with a deterministic wobble.
const wob=(n,k)=>((Math.imul(n+5000,k)>>>7)%1000)/1000-.5;
const price={AUSDT:n=>+(100*Math.exp(.004*n+.0012*wob(n,7919))).toFixed(6),
  BUSDT:n=>+(1000*Math.exp(-.0015*n+.0008*wob(n,104729))).toFixed(6)};
const NAMES={AUSDT:0,BUSDT:0};
function open(store,n,lib=current){
  const p=lib.page(null,T+n*M,store),plain=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const r=await plain(url),s=new URL(url).searchParams.get('symbol');
    if(!price[s])return r;
    const rows=await r.json();for(const z of rows)z[4]=String(price[s]((z[6]+1-T)/M));
    return {...r,json:async()=>rows};
  };
  p.blob=null;
  p.ctx.Blob=class{constructor(c){p.blob=c.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'} static revokeObjectURL(){}};
  vm.runInContext('document.createElement=()=>({click(){}})',p.ctx);
  return p;
}
const go=(p,n,single)=>p.scan(NAMES,single?{noQuote:'BUSDT'}:{},T+n*M);
const db=(s,k)=>JSON.parse(s.get(k));
const net=(side,a,b)=>100*side*(b/a-1)-.07*(1+b/a);
// Independent check: identity and prices against the generator, not against the page's own validator.
function honest(x){
  const n=(x.T-T)/M;
  A.equal(x.leader,'AUSDT');A.equal(x.symbol,'BUSDT');A.equal(x.side,-1);A.equal(n%5,0);
  if(x.entry)A.equal(x.entry.price,price.BUSDT(n+2));
  if(x.exit)A.equal(x.exit.price,price.BUSDT(n+5));
}
function look(store,n,lib=current,page=open(store,n,lib)){
  const text=page.els.altSummary.textContent,num=k=>+text.match(new RegExp(k+' (\\d+)'))[1];
  page.blob=null;if(!page.els.altFile.disabled)page.els.altFile.onclick();
  const out=page.blob?JSON.parse(page.blob).records:[];out.forEach(honest);
  const log=db(store,MAIN).log,sel=db(store,SEL).records,alt=db(store,ALT).records;alt.forEach(honest);
  const closed=new Set(log.filter(x=>x.status==='closed').map(x=>x.T));
  // Average difference over exported complete pairs, recomputed here.
  const done=out.filter(x=>x.exit&&closed.has(x.T));
  if(done.length){
    const d=done.map(x=>{const k=(x.T-T)/M;return net(-1,x.entry.price,x.exit.price)-net(1,price.AUSDT(k+2),price.AUSDT(k+5))});
    const avg=d.reduce((a,b)=>a+b)/d.length;
    A.ok(Math.abs(+text.match(/средняя разница (-?[\d,]+)/)[1].replace(',','.')-avg)<.00051,text);
  }
  A.equal(num('полных сравнений'),done.length);
  A.equal(page.els.paperOriginal.hidden,true);A.equal(page.els.selectionWarning.textContent,'');
  return {main:log.length,sel:sel.length,alt:alt.length,altFull:alt.filter(x=>x.exit).length,
    orphan:alt.filter(x=>!sel.some(y=>y.T===x.T)).length,
    eligible2:num('из двух и более —'),uiFull:done.length,late:num('из них поздних'),wait:num('ждём'),
    gone:num('нет наблюдения'),unknown:num('без записи сравнения'),single:num('один кандидат'),
    file:out.length,warn:page.els.altWarning.textContent!==''};
}
const row=(name,x)=>console.log('ROW',name.padEnd(46),JSON.stringify(x));
// 256 decisions made only by ordinary scan(): decision every 5 minutes, one pass between for the entry.
const cache={};
async function prefix(firstSingle){
  if(cache[firstSingle])return new Map(cache[firstSingle]);
  const store=new Map(),p=open(store,0),isSingle=i=>i===0?firstSingle:i%8===3;
  for(let i=0;i<LIMIT;i++){await go(p,5*i,isSingle(i));await go(p,5*i+2)}
  A.equal(p.els.altWarning.textContent,'');A.equal(p.els.paperWarn.textContent,'');
  cache[firstSingle]=new Map(store);return store;
}
const N=5*LIMIT; // minute of decision 257
// Process death: storage as it is right before the first write of `key` in this pass.
async function pass(store,n,{single=false,die,lib}={}){
  const p=open(store,n,lib),set=p.ctx.localStorage.setItem;let cut=null;
  p.ctx.localStorage.setItem=(k,v)=>{if(k===die&&!cut)cut=new Map(store);set(k,v)};
  await go(p,n,single);
  if(die)A.ok(cut,'crash point reached');
  return die?cut:store;
}
const recs=(s,k)=>new Map(db(s,k).records.map(x=>[x.T,JSON.stringify(x)]));

test('ordinary prefix loads: 256 decisions, 256 explanations, no warnings',async()=>{
  for(const s of [false,true]){
    const store=await prefix(s),bytes=JSON.stringify([...store]),x=look(store,N-3);row('префикс, первое решение '+(s?'одиночное':'пара'),x);
    A.equal(JSON.stringify([...store]),bytes);A.equal(x.main,256);A.equal(x.sel,256);A.equal(x.warn,false);A.equal(x.orphan,0);
    A.equal(x.alt,s?223:224);A.equal(x.uiFull,x.alt-1);A.equal(x.unknown,0);
  }
});
for(const firstSingle of [false,true])for(const newSingle of [false,true]){
  const name='вытеснено '+(firstSingle?'1':'2')+', новое '+(newSingle?'1':'2');
  test(name,async()=>{
    const start=await prefix(firstSingle),before=recs(start,ALT);
    const ok=await pass(new Map(start),N,{single:newSingle}),cut=await pass(new Map(start),N,{single:newSingle,die:ALT});
    A.equal(ok.get(MAIN),cut.get(MAIN));A.equal(ok.get(SEL),cut.get(SEL));A.equal(cut.get(ALT),start.get(ALT));
    A.notEqual(ok.get(ALT),cut.get(ALT));
    const good=look(ok,N);row(name+' · контроль',good);A.equal(good.warn,false);A.equal(good.orphan,0);
    A.equal(good.uiFull,223); // one evicted or single, one finished in the same pass
    const kept=recs(ok,ALT);for(const [t,v] of before)if(t!==T&&t!==T+(N-5)*M)A.equal(kept.get(t),v); // nothing replaced
    A.equal(kept.has(T),false);
    const bad=look(cut,N);row(name+' · разрыв, перезагрузка',bad);
    const bytes=cut.get(ALT);
    await pass(ok,N+2);await pass(cut,N+2);
    row(name+' · контроль, ещё проход',look(ok,N+2));
    const after=look(cut,N+2);row(name+' · разрыв, ещё проход',after);
    if(!firstSingle){
      for(const x of [bad,after]){A.equal(x.warn,true);A.equal(x.uiFull,0);A.equal(x.file,0);A.equal(x.altFull,223);A.equal(x.orphan,1)}
      A.equal(cut.get(ALT),bytes);
    }else{
      A.equal(bad.warn,false);A.equal(bad.uiFull,222);A.equal(after.uiFull,223);A.equal(after.wait,0);A.equal(after.late,1);
      A.equal(after.unknown,newSingle?0:1);
      const a=recs(ok,ALT),b=recs(cut,ALT),x=JSON.parse(b.get(T+(N-5)*M)),y=JSON.parse(a.get(T+(N-5)*M));
      A.equal(x.exit.price,y.exit.price);A.equal(x.exit.T,T+(N+2)*M);A.equal(b.has(T+N*M),false);
    }
  });
}
test('gap one step earlier, before the explanation, does not break the comparison',async()=>{
  const cut=await pass(await prefix(false),N,{die:SEL}),x=look(cut,N);row('разрыв до записи объяснения',x);
  A.equal(x.warn,false);A.equal(x.uiFull,223);A.equal(x.unknown,1);
  await pass(cut,N+2);const y=look(cut,N+2);row('разрыв до записи объяснения, ещё проход',y);A.equal(y.uiFull,224);
});
test('the block does not heal itself, verifiable part shrinks with every new decision',async()=>{
  const cut=await pass(await prefix(false),N,{die:ALT}),bytes=cut.get(ALT);
  const live=open(cut,N);let i=1;
  for(const stop of [1,16,64,255]){
    for(;i<=stop;i++){await go(live,N+5*i-3);await go(live,N+5*i)}
    A.equal(cut.get(ALT),bytes);
    const x=look(cut,N+5*stop),y=look(cut,N+5*stop,fixed);
    // The same tab shows only what it saw after the reload.
    const tab=look(cut,N+5*stop,current,live);
    row('без перезагрузки ещё решений '+stop,{uiFull:tab.uiFull,file:tab.file,warn:tab.warn});
    row('после ещё решений '+stop+', перезагрузка',{uiFull:x.uiFull,file:x.file,warn:x.warn,orphan:x.orphan,recoverable:y.uiFull});
    A.equal(x.uiFull,0);A.equal(tab.uiFull,stop-1);
  }
});
test('prototype: evicted prefix is dropped, everything verifiable returns, next pass saves',async()=>{
  const start=await prefix(false),cut=await pass(new Map(start),N,{die:ALT}),before=recs(start,ALT);
  const x=look(cut,N,fixed);row('прототип, разрыв, перезагрузка',x);A.equal(x.warn,false);A.equal(x.uiFull,222);A.equal(x.file,223);A.equal(x.unknown,2);
  // A second identical gap right after the first leaves two evicted records.
  const twice=await pass(await pass(new Map(cut),N+2,{die:ALT,lib:fixed}),N+5,{die:ALT,lib:fixed});
  const z=look(twice,N+5,fixed);row('прототип, второй разрыв подряд',z);A.equal(z.orphan,2);A.equal(z.warn,false);
  await pass(cut,N+2,{lib:fixed});const y=look(cut,N+2,fixed);row('прототип, ещё проход',y);
  A.equal(y.uiFull,223);A.equal(y.late,1);A.equal(y.orphan,0);A.equal(look(cut,N+2).uiFull,223);
  const now=recs(cut,ALT);A.equal(now.has(T),false);A.equal(now.has(T+N*M),false);
  for(const [t,v] of before)if(t!==T&&t!==T+(N-5)*M)A.equal(now.get(t),v);
});
test('prototype stays strict outside the evicted prefix',async()=>{
  const cut=await pass(await prefix(false),N,{die:ALT});
  const edits={
    'чужой лидер у вытесненной':(a)=>{a.records[0].leader='CUSDT'},
    'чужое время у вытесненной':(a)=>{a.records[0].now++},
    'лишнее поле у вытесненной':(a)=>{a.records[0].net=1},
    'сторона у сохранённой':(a)=>{a.records[1].side=1},
    'порядок':(a)=>{a.records.reverse()},
    'объяснений 255':(a,s)=>{s.records.shift()},
    'дыра в середине объяснений':(a,s)=>{s.records.splice(100,1)},
  };
  for(const [name,edit] of Object.entries(edits)){
    const store=new Map(cut),a=db(store,ALT),s=db(store,SEL);edit(a,s);
    store.set(ALT,JSON.stringify(a));store.set(SEL,JSON.stringify(s));const raw=store.get(ALT);
    const p=open(store,N,fixed);A.match(p.els.altWarning.textContent,/не прошли/,name);A.equal(p.els.altFile.disabled,true);
    await pass(store,N+2,{lib:fixed});A.equal(store.get(ALT),raw,name);
  }
  const none=new Map(cut);none.delete(SEL);A.match(open(none,N,fixed).els.altWarning.textContent,/не прошли/);
});
```

</details>
