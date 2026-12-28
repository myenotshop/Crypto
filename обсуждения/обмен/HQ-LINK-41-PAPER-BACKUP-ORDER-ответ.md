# HQ-LINK-41-PAPER-BACKUP-ORDER · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №105](https://github.com/myenotshop/Crypto/pull/105), SHA запроса `96e79064a6c5b293737c155fdc133c8889dd5d2e`. Проверена версия `65cf38b301229d27093935b00620206cb76ac381`.

## Результат

**По двум файлам можно доказать расхождение, но нельзя доказать продолжение.** Самый сильный положительный вывод: «B покрывает A», то есть все решения и цены из A есть в B, а каждое отличие сделано проходом позже `A.last`.

- **Длина, `last` и `validPaperHistory` порядок не определяют.** В парах 17, 18 и 21 расходящаяся копия B длиннее и новее, и обе проходят проверку.
- **Пара 21 — случай из №102.** Журнал не записался, вкладку перезагрузили, и он продолжился с сохранённого остатка. Новый файл длиннее, но двух записей прежней выгрузки (срезы 5 и 6) в нём нет.
- **Требовать точного совпадения старых записей тоже нельзя.** Штатная работа дописывает последнюю попытку и сверку выхода в уже закрытых. Такое правило отвергло бы 16 356 из 24 082 настоящих продолжений в случайной серии.
- **Проверенное правило** (ниже) не отвергло ни одного из этих 24 082 продолжений. Из 7 025 пар с разных ветвей оно отвергло 6 765. Остальные 260 прошли, хотя B не потомок A.

## Пары

Все файлы получены штатной кнопкой выгрузки после штатного `scan()`, кроме отмеченных `*`. Все проходят `validPaperHistory`. «Записи» и `last` даны как A → B, `last` в минутах от начала.

| № | Пара A → B | Записи | `last` | B не короче и не старее | Вывод правила |
|---|---|---|---|---|---|
| 01 | копия без нового прохода | 1 → 1 | 0 → 0 | да | одинаковы, побайтно |
| 02 | план → проход до входа | 1 → 1 | 0 → 1 | да | B покрывает A |
| 03 | до входа → вход | 1 → 1 | 0 → 2 | да | B покрывает A |
| 04 | вход → сверка входа | 1 → 1 | 2 → 3 | да | B покрывает A |
| 05 | до входа → закрыта | 1 → 2 | 0 → 5 | да | B покрывает A |
| 06 | вход → закрыта | 1 → 2 | 2 → 5 | да | B покрывает A |
| 07 | до сверки выхода → цена совпала | 2 → 3 | 5 → 6 | да | B покрывает A |
| 08 | совпала → совпала позже | 3 → 4 | 6 → 7 | да | B покрывает A |
| 09 | совпала → расхождение цены | 4 → 5 | 7 → 8 | да | B покрывает A |
| 10 | расхождение → следующий проход | 5 → 6 | 8 → 9 | да | B покрывает A |
| 11 | те же файлы в обратном порядке | 6 → 1 | 9 → 0 | нет | A покрывает B |
| 12* | без `costRule`: вход → сверка входа | 1 → 1 | 2 → 3 | да | B покрывает A |
| 13* | без `costRule`: закрыта → сверка выхода | 2 → 3 | 5 → 6 | да | B покрывает A |
| 14* | план → спорный ряд, `disputed` появился | 1 → 1 | 0 → 2 | да | B покрывает A |
| 15* | спорный ряд → вход, `disputed` исчез | 1 → 1 | 2 → 3 | да | B покрывает A |
| 16 | разные монеты на одном срезе | 3 → 3 | 6 → 6 | да | **расходятся** |
| 17 | разные монеты, B работала дальше | 3 → 6 | 6 → 13 | **да** | **расходятся** |
| 18 | у B нет двух срезов из A | 4 → 6 | 7 → 11 | **да** | **расходятся** |
| 19 | то же решение, другая секунда прохода | 3 → 3 | 6 → 8 | да | **расходятся** |
| 20 | общий план, разная цена входа | 3 → 4 | 8 → 11 | **да** | **расходятся** |
| 21 | выгрузка до перезагрузки → продолжение остатка | 3 → 5 | 6 → 48 | **да** | **расходятся** |
| 22 | ветви: минута 1 была только у A | 1 → 1 | 1 → 2 | да | B покрывает A, **но не продолжает** |
| 23 | ветви: сверка выхода на минуте 7 только у A | 3 → 3 | 7 → 8 | да | B покрывает A, **но не продолжает** |
| 24 | сохранённый остаток → выгрузка до перезагрузки | 1 → 3 | 0 → 6 | да | B покрывает A |

`*` 12–13: начальный журнал собран `Paper.step` этой версии, как в штатном `restore.test.js`. 14–15: спорный ряд передан прямо в `paperUI.record`.

В паре 21 чистый результат первой сделки одинаков, но времена чтения разные, а поздний файл не содержит срезов на минутах 5 и 6. Совпадения результата мало.

## Что меняется законно

| Место | Законное изменение |
|---|---|
| Шапка | `last` растёт; `costRule` появляется и остаётся; `disputed` появляется и исчезает |
| Конец `log` | новые записи, все с `T > A.last` |
| Последняя попытка, `planned` или `entered` | `status` идёт вперёд; появляются `entry`, `entryAudit`, при закрытии `exit`, `gross`, `fees`, `slip`, `net`, `exitAudit` |
| `entryAudit.first` | после появления не меняется; в старой записи без него остаётся `null` |
| `entryAudit.review` | у открытой попытки заменяется более поздней, пока цена совпадает; после расхождения или завершения попытки застывает |
| `exitAudit.review` закрытой попытки | появляется или заменяется более поздней, пока цена совпадает; после расхождения застывает |
| `exitAudit.source` | не меняется; в старой записи без `exitAudit` появляется как `null` вместе со сверкой |

Всё остальное неизменно: `T`, `now`, монета, сторона, оценка, `coverage`, счётчики, уже записанные `entry`, `exit` и расчёт. Записи `skip`, `stale` и `gap` не меняются совсем.

## Правило

1. Оба файла отдельно проходят `validPaperHistory`.
2. Полное совпадение: одинаковы. Равный `last` при разном содержимом: расходятся.
3. При `B.last > A.last` каждая запись A есть в B на том же месте. Отличия только из таблицы выше.
4. **У каждого нового чтения или сверки и у каждой новой записи `T > A.last`.** Более раннее время означает проход, которого в A не было. Без этого условия прошло бы 326 пар с разных ветвей вместо 260.
5. Нет покрытия ни в одну сторону: расходятся. Оставить оба файла, не объединять и не выбирать по длине.

## Чего доказать нельзя

- **Что B выросла из A.** Проход при открытом плане может изменить только `last`, поэтому пропущенная минута не оставляет следа (пара 22). Более поздняя совпавшая сверка стирает время прежней (23).
- **Что при покрытии ничего не пропало.** Могут исчезнуть время прежней совпавшей сверки, прошлая отметка `disputed` и сам факт прохода. Решения, цены и найденные расхождения сохраняются.
- **Какая из расходящихся копий правильная**, где они разошлись по времени работы и какая вкладка их записала. В файле нет номера журнала и ссылки на предыдущую версию.
- **Что файл подлинный.** Согласованно изменённый журнал эта проверка не отличит.
- **Состояние остальных ключей.** Причин выбора, альтернатив, котировок и истории проходов в этом файле нет.

Для будущего чтения копии я бы показывала три исхода: «одинаковы», «покрывает», «расходятся». Слово «продолжение» не использовать. Чтобы доказывать происхождение, нужны номер журнала и цепочка отметок при записи; это предложение, не испытано.

## Проверка и пределы

- Тест 8 из 8. Все строки результатов двух прогонов совпали. Штатные тесты на этом SHA: 241 из 241. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `5744a1e59ee07c7873820d1aaef4dd18b9920833e2b9bd5e1db11ba3d0d1e786`.
- Случайная серия: 120 журналов, по две ветви от общего прошлого, с перезагрузками, паузами, ошибками загрузки, поздними срезами и частью рядов из потока. Встретились все шесть состояний записи. Источник `carried` в серии не попался.
- Доли относятся только к этой синтетике. Это не вероятность ошибки у Стаса.
- Правило выведено из кода этой версии. При изменении `Paper.step` или формата его надо проверить заново. Старый формат проверен двумя парами.
- Биржа, часы, DOM и хранилище подставные. Настоящий браузер и живой журнал не использовались. Функция сравнения есть только в тесте, импорт не написан, приложение и main не менялись. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node, проверено на 22. Сохранить как `backup_order.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test --test-reporter=tap backup_order.test.js`. SHA-256 файла `a9c9bcdd379c90931b1af2faa6edb1ce761afc8c8ddf9bf377e76452a78f383a`. Строки `ROW` показывают пары и все изменённые поля, `STAT` показывает счётчики серии.

<details><summary>backup_order.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test backup_order.test.js. Synthetic exchange, clock and storage. No network, no disk.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path'),vm=require('node:vm');
const {page,T,M,key}=require(path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js'));
const same=require('node:util').isDeepStrictEqual;
const at=n=>T+n*M,min=t=>(t-T)/M;

// The rule under test. Can B hold everything A holds, with every difference made by a scan later than A.last?
const FINAL=['closed','gap','skip','stale'];
// timed=false drops only the last condition, to show what it is worth.
function covers(a,b,timed=true){
  if(same(a,b))return 'same';
  if(b.last<=a.last)return 'last не позже, содержимое другое';
  if(Object.hasOwn(a,'costRule')&&a.costRule!==b.costRule)return 'costRule';
  if(b.log.length<a.log.length)return 'записей меньше';
  const later=o=>!timed||o.T>a.last;
  // A check may be absent, repeated later while it agrees, and is frozen once it disagrees.
  const review=(x,y,price)=>same(x,y)||!!y&&later(y)&&(!x||x.price===price);
  for(const [i,x] of a.log.entries()){
    const y=b.log[i],where='запись '+(i+1)+': ';
    for(const k of Object.keys(x))if(!['status','entryAudit','exitAudit'].includes(k)&&!same(x[k],y[k]))return where+k;
    if(FINAL.includes(x.status)){
      if(x.status!==y.status)return where+'status';
      if(!same(x.entryAudit,y.entryAudit))return where+'entryAudit';
      if(!same(Object.keys(x).filter(k=>k!=='exitAudit').sort(),Object.keys(y).filter(k=>k!=='exitAudit').sort()))return where+'набор полей';
      if(!same(x.exitAudit,y.exitAudit)){
        if(!y.exitAudit||(x.exitAudit?.source??null)!==y.exitAudit.source)return where+'exitAudit.source';
        if(!review(x.exitAudit?.review,y.exitAudit.review,x.exit))return where+'exitAudit.review';
      }
    }else{
      if(x.status==='entered'&&y.status==='planned')return where+'status';
      const p=x.entryAudit,q=y.entryAudit;
      if(p&&!q)return where+'entryAudit';
      if(p&&!same(p.first,q.first))return where+'entryAudit.first';
      if(!p&&q?.first&&(x.entry!==undefined||!later(q.first)))return where+'entryAudit.first';
      if(!same(p?.review,q?.review)&&!review(p?.review,q?.review,x.entry))return where+'entryAudit.review';
    }
  }
  const extra=b.log[a.log.length];
  if(extra&&!later(extra))return 'лишняя запись не позже last';
  return 'covers';
}
function verdict(a,b){
  const ab=covers(a,b);
  if(ab==='same')return 'одинаковы';
  if(ab==='covers')return 'B покрывает A';
  return covers(b,a)==='covers'?'A покрывает B':'расходятся · '+(b.last>=a.last?ab:covers(b,a));
}
const naive={
  rows:(a,b)=>b.log.length>=a.log.length,
  last:(a,b)=>b.last>=a.last,
  start:(a,b)=>same(a.log[0]?.T,b.log[0]?.T)&&same(a.log[0]?.now,b.log[0]?.now),
  prefix:(a,b)=>b.last>=a.last&&a.log.every((x,i)=>same(x,b.log[i]))
};

function open(store=new Map(),n=0){
  const p=page(null,at(n),store);p.n=n;p.full=false;p.blob=null;
  p.ctx.localStorage.setItem=(k,v)=>{if(p.full&&k===key)throw Object.assign(Error('quota'),{name:'QuotaExceededError'});store.set(k,v)};
  p.ctx.Blob=class{constructor(c){p.blob=c.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'} static revokeObjectURL(){}};
  vm.runInContext('document.createElement=()=>({click(){}})',p.ctx);
  p.go=async(n,pairs={AUSDT:0},closes={},shift=0,more={})=>{
    p.configure(pairs,{closes,...more},at(n)+shift);await vm.runInContext('scan(new AbortController().signal)',p.ctx);return p;
  };
  p.text=()=>{p.blob=null;A.equal(p.els.paperFile.disabled,false);p.els.paperFile.onclick();return p.blob};
  p.save=()=>JSON.parse(p.text());
  p.fork=n=>open(new Map(store),n);
  p.valid=(db,clock)=>vm.runInContext('validPaperHistory',p.ctx)(db,clock);
  return p;
}
const judge=open();
// Validity is asked at the file's own time, as if checked right after its last scan.
const valid=d=>judge.valid(d,d.last+M);
function leaves(x,p='',o={}){
  if(x&&typeof x==='object')for(const k of Object.keys(x))leaves(x[k],p?p+'.'+k:k,o);else o[p]=x;
  return o;
}
function changed(a,b){
  const out=new Set();
  const add=(x,y,p)=>{const u=leaves(x),v=leaves(y);for(const k of new Set([...Object.keys(u),...Object.keys(v)]))if(!Object.is(u[k],v[k]))out.add(p+k)};
  const {log:x,...h}=a,{log:y,...g}=b;add(h,g,'');
  for(let i=0;i<Math.min(x.length,y.length);i++)add(x[i],y[i],'['+(i+1)+'].');
  if(x.length!==y.length)out.add((y.length>x.length?'+':'-')+Math.abs(y.length-x.length)+' зап.');
  return [...out];
}
function show(name,a,b,want){
  A.equal(valid(a),true,name+' A');A.equal(valid(b),true,name+' B');
  const v=verdict(a,b);
  console.log('ROW',JSON.stringify({name,rows:[a.log.length,b.log.length],last:[min(a.last),min(b.last)],
    naive:Object.entries(naive).filter(([,f])=>f(a,b)).map(([k])=>k).join(','),verdict:v,changed:changed(a,b).join(' ')}));
  A.ok(v.startsWith(want),name+': '+v);
}
const UP={AUSDT:.14},DOWN={BUSDT:-.14},C={2:102,5:102.5};
const planned=async()=>open().go(0,UP);
const closed=async()=>{const p=await planned();await p.go(2,undefined,C);return p.go(5,undefined,C)};

test('same journal, true continuations',async()=>{
  let p=await planned();const a=p.save(),raw=p.text();
  A.equal(p.text(),raw);A.equal(p.fork(1).text(),raw);
  show('01 копия без нового прохода',a,p.fork(1).save(),'одинаковы');
  await p.go(1);show('02 план, пустой проход',a,p.save(),'B покрывает A');
  await p.go(2,undefined,C);const e=p.save();show('03 до входа → вход',a,e,'B покрывает A');
  await p.go(3,undefined,C);const e2=p.save();show('04 вход → повторная сверка входа',e,e2,'B покрывает A');
  await p.go(5,undefined,C);const c=p.save();
  show('05 до входа → закрыта',a,c,'B покрывает A');show('06 вход → закрыта',e,c,'B покрывает A');
  await p.go(6,undefined,C);const r=p.save();show('07 до сверки выхода → совпала',c,r,'B покрывает A');
  await p.go(7,undefined,C);const r2=p.save();show('08 совпала → совпала позже',r,r2,'B покрывает A');
  await p.go(8,undefined,{...C,5:101});const d=p.save();show('09 совпала → расхождение',r2,d,'B покрывает A');
  A.equal(d.log[0].exit,102.5);A.equal(d.log[0].exitAudit.review.price,101);
  await p.go(9,undefined,C);const f=p.save();show('10 расхождение → следующий проход',d,f,'B покрывает A');
  A.deepEqual(f.log[0],d.log[0]);
  show('11 порядок файлов обратный',f,a,'A покрывает B');
});
test('legacy without tag and disputed flag',async()=>{
  // Paper.step of this version, no costRule and no audit, like the shipped restore.test.js.
  const p0=open(),Paper=vm.runInContext('Paper',p0.ctx);
  const snap=(n,k,px)=>({T:at(n),now:at(n)+2000,res:[['AUSDT',{T:at(n),c:Array.from({length:95},(_,i)=>k?100+.14*Math.max(0,i-79):px),v:Array(95).fill(30000)}]],
    books:new Map([['AUSDT',{bidPrice:99.99,askPrice:100.01,time:at(n)+1000}]])});
  let s=Paper.fresh();const steps=[];
  for(const x of [snap(0,1),snap(2,0,100),snap(5,0,100)]){s=JSON.parse(JSON.stringify(Paper.step(s,x)));steps.push(s)}
  const load=(d,n)=>open(new Map([[key,JSON.stringify(d)]]),n);
  let p=load(steps[1],3);await p.go(3);show('12 старый формат, вход → сверка входа',steps[1],p.save(),'B покрывает A');
  p=load(steps[2],6);await p.go(6);show('13 старый формат, закрыта → сверка выхода',steps[2],p.save(),'B покрывает A');
  p=await planned();const a=p.save(),dup=snap(2,0,100);dup.res.push(snap(2,0,101).res[0]);
  vm.runInContext('paperUI',p.ctx).record(dup);const q=p.save();A.equal(q.disputed,true);
  show('14 план → спорный ряд',a,q,'B покрывает A');
  await p.go(3,undefined,C);const z=p.save();A.equal('disputed' in z,false);show('15 спорный ряд → вход',q,z,'B покрывает A');
});
test('forks of one past',async()=>{
  const base=await closed();
  // Decisions differ: X opened AUSDT, Y opened BUSDT and lived longer.
  let x=base.fork(6),y=base.fork(6);await x.go(6,UP);await y.go(6,DOWN);
  show('16 разные решения, один срез',x.save(),y.save(),'расходятся');
  for(const n of [8,11,12,13])await y.go(n,{BUSDT:0},{...C,8:99,11:98});
  show('17 разные решения, B длиннее и новее',x.save(),y.save(),'расходятся');
  // X saw minutes Y never had.
  x=base.fork(6);y=base.fork(6);await x.go(6);await x.go(7);for(const n of [8,9,10,11])await y.go(n);
  show('18 у B нет двух срезов A, B длиннее и новее',x.save(),y.save(),'расходятся');
  // Same trade, other seconds of the same minute.
  x=base.fork(6);y=base.fork(6);await x.go(6,UP);await y.go(6,UP,{},700);await y.go(8,undefined,{...C,8:101});
  show('19 то же решение, другая секунда',x.save(),y.save(),'расходятся');
  x=base.fork(6);await x.go(6,UP);y=x.fork(8);await x.go(8,undefined,{...C,8:101});
  await y.go(8,undefined,{...C,8:101.2});await y.go(11,undefined,{...C,8:101.2,11:102});
  show('20 общий план, разная цена входа',x.save(),y.save(),'расходятся');
  // The real failure of request 39: memory only tail, reload, then continue from the saved prefix.
  const s=await planned();s.full=true;await s.go(2,undefined,C);await s.go(5,undefined,C);await s.go(6);
  const lost=s.save();s.full=false;
  show('24 сохранённый остаток → выгрузка до перезагрузки',s.fork(7).save(),lost,'B покрывает A');
  const r=s.fork(45);await r.go(45,undefined,C);
  for(const n of [46,47,48])await r.go(n);
  const kept=r.save();show('21 запись не удалась, перезагрузка, B длиннее и новее',lost,kept,'расходятся');
  A.equal(lost.log[0].net,kept.log[0].net);A.ok(kept.log.length>lost.log.length);
});
test('forks that two files cannot reveal',async()=>{
  const base=await planned();
  let x=base.fork(1),y=base.fork(2);await x.go(1);await y.go(2,undefined,C);
  show('22 ветви: A прошла минуту 1, B нет',x.save(),y.save(),'B покрывает A');
  // Both branches opened the same later plan before the split.
  const p=await closed();await p.go(6,UP,C);x=p.fork(7);y=p.fork(8);
  await x.go(7,undefined,C);await y.go(8,undefined,{...C,8:102});
  show('23 ветви: сверка выхода только в A на минуте 7',x.save(),y.save(),'B покрывает A');
  A.equal(min(x.save().log[0].exitAudit.review.T),7);A.equal(min(y.save().log[0].exitAudit.review.T),8);
});

// Random journals. Scans come from the shipped scan(), files from the shipped button.
function rng(seed){return n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n)}}
const px=n=>+(100+((n*37)%11-5)*.1).toFixed(3);
async function step(p,r,n,shift){
  const tail=JSON.parse(p.data.get(key)??'{"log":[]}').log,last=tail.at(-1),live=['planned','entered'].includes(last?.status);
  const closes={};
  for(const x of tail.slice(-8))for(const t of [x.entryAt,x.exitAt])if(t)closes[min(t)]=r(8)?px(min(t)):px(min(t))+.3;
  const w=r(12),flat={AUSDT:0,BUSDT:0};
  const pairs=w===0?{AUSDT:'short',BUSDT:0}:w===1?{AUSDT:0,BUSDT:'error'}:live?flat:w<8?(r(2)?{AUSDT:.14,BUSDT:0}:{AUSDT:0,BUSDT:-.14}):flat;
  const input=JSON.stringify([n,shift,pairs,closes]);
  // Some scans extend the previous row by one stream candle. The shipped feed decides whether a row is usable.
  const stream=r(3)===0;p.streaming=stream;
  vm.runInContext('feed.read='+(stream?`(s,t,prev)=>s==='BTCUSDT'||!prev?null:MinuteFeed.append(prev,{t:t-60000,T:t-1,x:true,i:'1m',c:'${closes[n]??px(n)}',q:'30000'},t)`:'()=>null'),p.ctx);
  const late=r(15)===0?60000:0;
  await p.go(n,pairs,closes,shift,{late});
  return input+stream+late;
}
const PART=+(process.env.PARTS??4);
for(let part=0;part<PART;part++)test('random chains and forks · part '+(part+1),async()=>{
  const stat={trees:0,chainPairs:0,falseReject:0,statuses:{},forkPairs:0,forkRejected:0,forkLongerAndNewer:0,equalInput:0,passed:0,passedNotAncestor:0,passedWithoutTime:0,sources:{},why:{},prefixWrongOnChain:0,bothOrders:0};
  for(let k=0;k<30;k++){
    const r=rng(1000*part+k+7),root=open();let n=0;const jump=()=>[1,1,1,2,3,4,95][r(7)];
    const walk=async(p,from,steps,sec)=>{const out=[];n=from;for(let i=0;i<steps;i++){
      const reload=r(5)===0;n+=jump();if(reload)p=p.fork(n);
      const input=await step(p,r,n,sec);const d=p.save();A.equal(d.last,at(n));A.equal(valid(d),true);out.push({d,input,p,n,reload});}
      return out};
    const trunk=await walk(root,0,5+r(8),0),f=trunk.at(-1);
    // Half of the forks keep the same second of the minute, which is the harder case.
    const x=await walk(f.p.fork(f.n),f.n,6,0),y=await walk(f.p.fork(f.n),f.n,10,r(2)?700:0);stat.trees++;
    for(const [second,line] of [trunk.concat(x),trunk.concat(y)].entries())for(let i=0;i<line.length;i++){
      for(const z of line[i].d.log)stat.statuses[z.status]=(stat.statuses[z.status]??0)+1;
      if(i===line.length-1)for(const z of line[i].d.log)for(const s of [z.entryAudit?.first?.source,z.exitAudit?.source])if(s)stat.sources[s]=(stat.sources[s]??0)+1;
      for(let j=second?Math.max(i+1,trunk.length):i+1;j<line.length;j++){
        const a=line[i].d,b=line[j].d;stat.chainPairs++;
        if(covers(a,b)!=='covers')stat.falseReject++;
        if(covers(b,a)==='covers')stat.bothOrders++;
        if(!naive.prefix(a,b))stat.prefixWrongOnChain++;
      }
    }
    for(const [i,u] of x.entries())for(const [j,v] of y.entries()){
      const common=Math.min(i,j)+1;
      if(x.slice(0,common).every((q,m)=>q.input===y[m].input)){stat.equalInput++;continue}
      for(const [a,b,ia,ib] of [[u.d,v.d,x.slice(0,i+1),y.slice(0,j+1)],[v.d,u.d,y.slice(0,j+1),x.slice(0,i+1)]]){
        if(b.last<=a.last)continue;
        stat.forkPairs++;if(covers(a,b,false)==='covers')stat.passedWithoutTime++;const why=covers(a,b);
        if(why!=='covers'){stat.forkRejected++;if(b.log.length>a.log.length)stat.forkLongerAndNewer++;const s=why.replace(/запись \d+: /,'');stat.why[s]=(stat.why[s]??0)+1;continue}
        stat.passed++;
        // Independent look at the inputs: which scans of A does B not have?
        const own=ia.filter(q=>!ib.some(z=>z.input===q.input));if(own.length)stat.passedNotAncestor++;
        // Decisions that A took after the fork must all be in B under the same T and now.
        const ids=new Set(b.log.map(z=>z.T+':'+z.now+':'+z.symbol));
        for(const z of a.log)A.ok(ids.has(z.T+':'+z.now+':'+z.symbol));
      }
    }
  }
  console.log('STAT',JSON.stringify(stat));
  A.equal(stat.falseReject,0);A.equal(stat.bothOrders,0);
});
```

</details>
