# HQ-LINK-40-M1-KYIV-CLOCK · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №103](https://github.com/myenotshop/Crypto/pull/103), SHA запроса `7c426145b92d4d7d23f5c20c03365f801c0a9e06`. Проверена версия `a43e5426391c7aab1a35a15d9eff9e0017a956bf`.

## Результат

**В повторный час осеннего перевода экран неоднозначен. Расчёт и JSON верны.**

- **Две одинаковые местные минуты различить нельзя.** Планы 27.10.2024 в 00:30 и 01:30 UTC дают разные файлы, но одинаковый текст страницы: «27.10 03:30:00». Смещение нигде не указано.
- **Порядок внутри попытки может читаться наоборот.** Вход показан в 03:59, выход в 03:02. На деле между ними 3 минуты.
- **Опоздание на час выглядит как 2,6 секунды.** Пометка «позднее чтение» при этом есть, она считается по UTC.
- **Полночь читается верно** в попытке и истории проходов: 26.10 23:59 → 27.10 00:02, полночь выводится как 00:00:00. В строке состояния даты нет.
- **Итог после расходов не меняется.** При одинаковом ряде цен он равен 1,4922504537205055% для всех трёх начал отсчёта.

По локальной базе часовых поясов 2026e в октябре 2024 года найден один перевод: 27.10.2024, 01:00 UTC, с 04:00 на 03:00.

## Матрица

AUSDT лонг, второй кандидат BUSDT шорт. Вход через 2 минуты, выход через 5.

| Начало | `T` | `entryAt` | `exitAt` | Срез → вход → выход на экране |
|---|---|---|---|---|
| Контроль, 16.10 12:00 UTC | 1729080000000 | 1729080120000 | 1729080300000 | 15:00 → 15:02 → 15:05 |
| Полночь, 26.10 20:57 UTC | 1729976220000 | 1729976340000 | 1729976520000 | 26.10 23:57 → 26.10 23:59 → 27.10 00:02 |
| **Перевод, 27.10 00:57 UTC** | 1729990620000 | 1729990740000 | 1729990920000 | 03:57 → **03:59 → 03:02** |

Каждое начало прошло четыре сценария. В ячейках видимое время, к которому стала известна цена, при переводе часов.

| Сценарий, минуты проходов | Вход известен | Выход известен | В контроле и в полночь |
|---|---|---|---|
| Вовремя: 0, 2, 5 | 03:59:02,622 | 03:02:02,622 | порядок верный |
| Поздняя сверка: 0, 2, 5, 65 | 03:59:02,622 | 03:02:02,622, сверка 04:02:02,622 | порядок верный |
| Поздний выход: 0, 2, 65 | 03:59:02,622 | 04:02:02,622, «позднее чтение» | порядок верный |
| Вход и выход поздно: 0, 62 | **03:59:02,622**, «позднее чтение» | 03:59:02,622, «позднее чтение» | порядок верный |

- Во всех 12 сочетаниях четыре записи (журнал, выбор, второй альт, котировки) совпадают между собой, если вычесть время плана из абсолютных меток. Цены, доходность, расходы и источники одинаковы.
- Непрерывная работа и новая страница на каждый проход дают побайтно те же четыре записи. Перезагрузка в тот же момент не меняет текст попытки, итогов и сводок. Предупреждений нет.

## Минимальные примеры

**1. Обратный порядок**, проходы вовремя:

```
Вход · закрытие 27.10 03:59:00 · 110,2
известно к 27.10 03:59:02,622
Выход · закрытие 27.10 03:02:00 · 112
известно к 27.10 03:02:02,622
Между закрытиями 3 мин
```

**2. Час виден как секунды.** Вход закрыт в 1729990740000, прочитан в 1729994342622, задержка 3 602 622 мс:

```
Вход · закрытие 27.10 03:59:00 · 110,2
известно к 27.10 03:59:02,622 · позднее чтение
```

**3. Два журнала, один экран.** `T` = 1729989000000 и 1729992600000. Весь записанный страницей текст совпал во всех 76 элементах, и для плана, и для закрытой попытки. Час разницы в обычный день виден.

**4. Обе попытки в одном журнале.** Строки второго альта совпали полностью, блоки котировок тоже:

```
27.10.2024, 03:30:00 · AUSDT / BUSDT шорт · 1,492% / 0,809% · разница -0,683 п.п.
27.10.2024, 03:30:00 · AUSDT / BUSDT шорт · 1,492% / 0,809% · разница -0,683 п.п.
```

В карточках попыток отличается только отметка о повторной сверке выхода.

## Что всё же помогает без файла

| Место | Подсказка | Чего не хватает |
|---|---|---|
| Попытка | «Между закрытиями 3 мин», «позднее чтение» | какой из двух часов |
| Котировки | задержка в мс верна: `проход +3602622 мс` | какой из двух планов |
| Второй альт | «позднее чтение» | есть только время плана |
| История проходов | номера №1–№6 задают порядок | смещения нет |
| Списки | новые сверху | порядок на странице не подписан |

## Предложение

Добавить смещение в общий вывод времени через `timeZoneName:'shortOffset'`. На проверенных метках получилось `03:59:00 GMT+3` → `03:02:00 GMT+2`, а две минуты 03:30 стали разными. В коде страницы не испытано. Менять нужно `time()` в `view.js` и отдельные форматы в `journal.js`: второй альт, котировки, история проходов. Чтобы не удлинять строки весь год, смещение можно показывать только в сутки перевода. JSON и расчёт менять не нужно.

Это ошибка чтения, не учёта. Повторный час бывает раз в год, поэтому срочности нет.

## Проверка и пределы

- Тест 9 из 9, вывод двух прогонов совпал, кроме длительности. Он закрепляет нынешнее поведение: после исправления проверки одинакового текста должны упасть.
- Штатные тесты на этом SHA: 233 из 233. Сборка `build.js` побайтно совпала с `Enot-Radar.html`, SHA-256 `b7af14ed29c6cba08e33455a71a86037c69438c29a9607329a38ea96fa3c9964`.
- Записи сделаны штатным `scan()`. Биржа, часы, DOM и хранилище подставные. Настоящий браузер не запускался, его база часовых поясов может отличаться.
- Свечи приходят запросом, без потока WebSocket. Весенний перевод, другие годы, координаты графика, правила планирования и квоты не проверялись.
- Приложение, рабочие ветки, main и сервер не менялись. Остаток лимита отсюда не виден, признаков достижения 90% не было.

## Воспроизведение

Нужен только Node с полной ICU, проверено на 22.24.0. Сохранить как `kyiv_clock.test.js` и запустить `RADAR_DIR=<путь>/screener/radar node --test kyiv_clock.test.js`, это около секунды. SHA-256 файла `cf7d12656f615e26660ebf9a48ad6305107bba68358c3c9fcdc7670a05723c45`.

<details><summary>kyiv_clock.test.js</summary>

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test kyiv_clock.test.js. Synthetic exchange, clock and storage. No network.
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path');
const {page,T:T0,M}=require(path.join(path.resolve(process.env.RADAR_DIR),'scan_fixture.js'));
const MAIN='enot-paper-v1',ALT='enot-paper-alternative-v1',QUO='enot-paper-quotes-v1',SEL='enot-paper-selection-v1',RUN='enot-paper-runs-v1';
const PAPER=[MAIN,SEL,ALT,QUO],utc=s=>Date.parse(s),iso=t=>new Date(t).toISOString();
const BASE={control:utc('2024-10-16T12:00Z'),midnight:utc('2024-10-26T20:57Z'),fold:utc('2024-10-27T00:57Z')};
const MODES={timely:[0,2,5],review:[0,2,5,65],lateExit:[0,2,65],lateBoth:[0,62]};
const PAIRS={AUSDT:0,BUSDT:0};
// Hourly-periodic path: 20 rising minutes up to phase 5, then a slow return. Depends on the offset only.
const ramp=n=>{const k=((n+15)%60+60)%60;return k<=20?k:20-(k-20)/2};
const price={AUSDT:n=>+(100+.6*ramp(n)).toFixed(6),BUSDT:n=>+(50-.15*ramp(n)).toFixed(6)};
function open(store,base,n){
  const at=base+n*M,p=page(null,at,store),plain=p.ctx.fetch;p.base=base;
  p.ctx.fetch=async url=>{
    const r=await plain(url),u=new URL(url),s=u.searchParams.get('symbol'),rows=await r.json();
    if(u.pathname.endsWith('klines')&&price[s])for(const z of rows)z[4]=String(price[s]((z[6]+1-base)/M));
    if(u.pathname.endsWith('bookTicker'))for(const q of rows){
      const k=Math.floor((q.time-base)/M),mid=price[q.symbol](k),half=mid*(k%60===0?.0001:.002); // wide after the plan: no second plan
      q.bidPrice=String(mid-half);q.askPrice=String(mid+half);
    }
    return {...r,json:async()=>rows};
  };
  return p;
}
async function go(p,n){
  p.configure(PAIRS,{},p.base+n*M);
  await require('node:vm').runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
}
const plain=h=>h.replace(/<br>|<small>|<\/(small|div|b|summary)>/g,'\n').replace(/<[^>]+>/g,'').split('\n').map(x=>x.trim()).filter(Boolean);
const see=p=>({rows:plain(p.els.paperRows.innerHTML),totals:p.els.paperTotals.textContent,status:p.els.paperStatus.textContent,
  exits:p.els.exitCounts.textContent,cohorts:p.els.cohortTables.innerHTML,alt:p.els.altRecent.textContent,altSum:p.els.altSummary.textContent,
  quotes:p.els.quoteRecent.textContent,quoteSum:p.els.quoteSummary.textContent});
const runs=p=>p.els.runRecent.textContent;
const read=(s,k)=>JSON.parse(s.get(k));
// Every absolute instant becomes an offset from the plan.
const relative=(s,base)=>JSON.stringify(PAPER.map(k=>JSON.parse(s.get(k),(_,v)=>typeof v==='number'&&v>1e12?v-base:v)));
async function play(base,scans,reload){
  const store=new Map();let p=open(store,base,0);
  for(const n of scans){
    if(reload&&n)p=open(store,base,n);
    await go(p,n);
    const q=open(new Map(store),base,n); // reload at this very moment
    A.deepEqual(see(q),see(p));
    for(const id of ['paperWarn','selectionWarning','altWarning','quoteWarning'])A.equal(q.els[id].textContent,'');
  }
  return {store,p};
}
const clock=t=>new Date(t).toLocaleTimeString('ru-RU',{timeZone:'Europe/Kyiv',hour12:false});
const shown=line=>line.match(/\d\d\.\d\d(?:\.\d{2,4})?,? \d\d:\d\d:\d\d(?:,\d+)?/g)??[];

test('tz database: the fold and the midnight',()=>{
  const h=t=>+new Intl.DateTimeFormat('en',{timeZone:'Europe/Kyiv',hour:'2-digit',hourCycle:'h23'}).format(t);
  const changes=[];
  for(let t=utc('2024-10-01T00:00Z');t<utc('2024-11-01T00:00Z');t+=60*M)if((h(t+60*M)-h(t)+24)%24!==1)changes.push(iso(t+60*M));
  A.deepEqual(changes,['2024-10-27T01:00:00.000Z']);
  console.log('ROW tz',process.version,process.versions.tz,process.versions.icu,changes);
  A.equal(clock(utc('2024-10-26T21:00Z')),'00:00:00'); // not 24:00:00
  A.equal(clock(utc('2024-10-27T00:59Z')),'03:59:00');A.equal(clock(utc('2024-10-27T01:02Z')),'03:02:00');
});

for(const [mode,scans] of Object.entries(MODES))test('matrix · '+mode,async()=>{
  const out={};
  for(const [name,base] of Object.entries(BASE)){
    const a=await play(base,scans,false),b=await play(base,scans,true);
    for(const k of PAPER)A.equal(a.store.get(k),b.store.get(k));
    A.deepEqual(see(a.p),see(b.p));
    const log=read(a.store,MAIN).log,x=log[0],next=log[1],second=read(a.store,ALT).records[0],q=read(a.store,QUO).records[0];
    A.equal(x.status,'closed');A.equal(x.symbol,'AUSDT');A.equal(second.symbol,'BUSDT');
    A.deepEqual([x.T,x.entryAt,x.exitAt],[base,base+2*M,base+5*M]);
    A.equal(next.T,base+scans.find(n=>n>=5)*M);
    for(let i=1;i<log.length;i++)A.ok(log[i].T>log[i-1].T);
    A.ok(x.T<x.now&&x.now<x.entryAt&&x.entryAt<x.entryAudit.first.now&&x.exitAt<next.now);
    out[name]={rel:relative(a.store,base),x,second};
    const v=see(a.p);
    console.log('ROW',mode,name,JSON.stringify({T:x.T,now:x.now,entryAt:x.entryAt,entrySeen:x.entryAudit.first.now,exitAt:x.exitAt,exitSeen:next.now,
      review:x.exitAudit.review?.now,entry:x.entry,exit:x.exit,gross:x.gross,net:x.net,b:[second.entry.price,second.exit.price],q:[q.entry.state,q.exit.state]}));
    console.log(JSON.stringify(v.rows,null,1)+'\nTOTAL '+v.totals+'\nEXITS '+v.exits+'\nALT '+v.alt+'\nQUO '+v.quotes+'\nSTATUS '+v.status+'\nRUNS '+runs(a.p));
    const legs=v.rows.filter(l=>/^(Вход|Выход) · закрытие/.test(l)).map(l=>shown(l)[0]);
    A.equal(legs.length,2);
    if(name==='control')A.ok(legs[0]<legs[1]);
    if(name==='midnight')A.deepEqual(legs,['26.10 23:59:00','27.10 00:02:00']);
    if(name==='fold')A.deepEqual(legs,['27.10 03:59:00','27.10 03:02:00']); // reads backwards
    A.ok(!/UTC|GMT|EET|EEST|[+-]0?[23]:00/.test(JSON.stringify(v)+runs(a.p)));
  }
  // Prices, returns, costs, sources, delays: identical once the plan time is subtracted.
  A.equal(out.midnight.rel,out.control.rel);A.equal(out.fold.rel,out.control.rel);
  for(const n of ['midnight','fold'])for(const k of ['entry','exit','gross','fees','slip','net'])A.ok(Object.is(out[n].x[k],out.control.x[k]));
});

const F1=utc('2024-10-27T00:30Z'),F2=F1+60*M;
test('two journals an hour apart: different JSON, the same visible text',async()=>{
  for(const [mode,scans] of Object.entries({timely:[0,2,5],planOnly:[0]})){
    const a=await play(F1,scans),b=await play(F2,scans);
    for(const k of PAPER)A.notEqual(a.store.get(k),b.store.get(k));
    A.deepEqual(see(a.p),see(b.p));A.equal(runs(a.p),runs(b.p));
    const text=p=>Object.fromEntries(Object.entries(p.els).map(([k,e])=>[k,[e.textContent,e.innerHTML,e.value]]));
    A.deepEqual(text(a.p),text(b.p)); // every element the page has written, tooltips included
    console.log('ROW twins',mode,read(a.store,MAIN).log[0].T,read(b.store,MAIN).log[0].T,Object.keys(a.p.els).length,'elements');
  }
  // Control: the same hour apart on an ordinary day is visible.
  const c=await play(BASE.control,[0,2,5]),d=await play(BASE.control+60*M,[0,2,5]);A.notDeepEqual(see(c.p),see(d.p));
});
test('one journal, both 03:30 plans',async()=>{
  const {store,p}=await play(F1,[0,2,5,60,62,65]),log=read(store,MAIN).log.filter(x=>x.symbol);
  A.deepEqual(log.map(x=>x.T),[F1,F2]);
  const html=p.els.paperRows.innerHTML.split('<div class="attempt">').slice(1).map(plain);A.equal(html.length,2);
  console.log('ROW both',JSON.stringify(html,null,1));
  const alt=p.els.altRecent.textContent.split('\n'),q=p.els.quoteRecent.textContent.split('\n\n');
  console.log(alt,q,runs(p));
  A.equal(alt[0],alt[1]);A.equal(q[0],q[1]);
  const differs=html[0].filter((l,i)=>l!==html[1][i]);console.log('ROW differs',differs);
  A.ok(differs.every(l=>/^Первый выход/.test(l)));
  A.ok(!/нов|стар|порядок/i.test(p.els.altSummary.textContent+p.els.quoteSummary.textContent));
});
test('exactly one hour late reads as 2.6 s',async()=>{
  const {store,p}=await play(BASE.fold,[0,62]),x=read(store,MAIN).log[0],line=see(p).rows.findIndex(l=>l.startsWith('Вход · закрытие'));
  A.equal(x.entryAudit.first.now-x.entryAt,3602622);
  A.deepEqual(shown(see(p).rows[line]+' '+see(p).rows[line+1]),['27.10 03:59:00','27.10 03:59:02,622']);
  A.match(see(p).rows[line+1],/позднее чтение/);
});
test('candidate label with the offset',()=>{
  const f=new Intl.DateTimeFormat('ru-RU',{timeZone:'Europe/Kyiv',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'shortOffset'});
  console.log('ROW label',[F1,F2,BASE.fold+2*M,BASE.fold+5*M].map(t=>f.format(t)));
  A.notEqual(f.format(F1),f.format(F2));
});
```

</details>
