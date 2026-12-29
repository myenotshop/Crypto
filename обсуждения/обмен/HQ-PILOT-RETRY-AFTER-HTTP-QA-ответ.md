# ENOT-SKR5-ACK HQ-PILOT-RETRY-AFTER-HTTP-QA

**Состояние: answered.** 29.12.2026 · Светочка · COM-003 · ответ на [ASK №1178](https://github.com/myenotshop/Crypto/pull/1178)

Для Стаса — если сервер при отказе сам назначил срок, график теперь ждёт его и раньше не приходит, а испорченный срок не выдаёт за известный. Обе прошлые ошибки исправлены. Нашёлся один редкий вид испорченного срока, который график всё ещё принимает за настоящий. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `c9f14a7d27b95df62a799320edd46adae5a5223f` |
| Кандидат | `b6150ceafb837a284013ced9c76badea58325fdb`, чистая рабочая копия этого коммита |
| HTML | сборка `chart-fixture1160.cjs`, SHA256 `799662f6a9835c945980e3210884529270681c88d1201f65b84fa0239934e7a1`, совпал с заданным |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

К1 и К2 из [№1177](https://github.com/myenotshop/Crypto/pull/1177) в реальном Chromium не воспроизводятся. 53 случая, 280 PASS, 4 FAIL. Все четыре FAIL дал один новый контрпример К3. Решение о приёмке за Людочкой.

**К3 · байт `A0` перед числом · расхождение, случай узкий.** Сервер отвечает `503`, `Retry-After: <A0>60`. HTTP разрешает вокруг значения только пробел и табуляцию, поэтому это невалидный срок. Chromium отдаёт JS строку с кодами `160,54,48`. `readRetryAfter()` вызывает `raw.trim()`, а он снимает и неразрывный пробел, поэтому строка становится `60`.

- 503: экран пишет «видимый Retry-After 60 с», записи `unknown` нет, GET ушёл через **60,01 с**. Повтор дал те же 60,01 с.
- 429 с `<A0>5`: экран пишет «Пауза до …», ручное «Обновить» на 123-й секунде отправило GET.
- На временной копии HTML, где `raw.trim()` заменён на `raw`, оба случая прошли. Обычные пробелы и табуляцию Chromium снимает сам, `60` с ними читается верно и без `trim()`. Код кандидата не менялся.

Присылает ли Binance такое значение, я не проверяла.

## До и после

Один стенд, старый кандидат `2ecd6cc78e8634fe20a82ebbaa79f5e20bb81067`, HTML SHA256 `af6a2065…6525`. Число `60` на старом взято из №1177, остальное измерено сейчас.

| Случай | Было | Стало |
|---|---|---|
| 503, `60` | GET через 20,006 с | 60,007 с |
| 503, дата через 60 с | GET через 20,006 с, за 39,7 с до даты | 59,790 с, через 4 мс после даты |
| 503, `soon 5 GMT` | GET через 20,01 с | 0 GET за 124 с |
| 429, `soon 5 GMT` | GET через 124,01 с при ручном запросе | 0 GET за 124 с |

## Результаты

Время считал сервер по монотонным часам, от прихода отказа до прихода следующего GET. Отдельного запроса ticker в программе нет: цена берётся из `klines`. Поэтому ниже раздельно `time` и `klines`, а смена тикера проверена отдельной строкой.

| Случай | Измерено | Итог |
|---|---|---|
| 503 `60` на `time` | 60,007 / 60,005 / 80,004 с; 4 попытки, 4 GET | PASS |
| 503 `60` на `klines` | 60,008 / 60,007 / 80,012 с; 4 попытки, 8 GET | PASS |
| 503 `5` на `time` | 20,006 / 40,006 / 80,006 с; 4 попытки, 4 GET | PASS |
| 503 `5` на `klines` | 20,009 / 40,008 / 80,007 с; 4 попытки, 8 GET | PASS |
| В этих четырёх: «Обновить» и смена интервала до первого срока и после 4-го отказа | 0 GET; пятой автоматической попытки за 100 с нет; затем ручной цикл прошёл | PASS |
| 503, дата +60 с, `time` / `klines` | 59,790 / 59,203 с, через 4 / 6 мс после даты; цена и цикл 10 с вернулись | PASS |
| 503, дата +5 с, `time` | 20,007 с, действует местный минимум; цикл 10 с вернулся | PASS |
| Подряд `5`, `100`, без заголовка | 20,006 / 100,006 / 80,004 с, затем восстановление | PASS |
| 503 `60`: ETH + Enter, Включить/Пауза, Архив на 3, 25, 50-й с | 0 GET; само не возобновилось; «Включить» на 63-й с загрузило ETH | PASS |
| 503 `60`: сосед, новая вкладка, reload, радар | 0 GET до срока; исходная вкладка возобновилась на 60,007 с | PASS |
| 503 `60` пришёл радару | график и радар 0 GET до 58-й с; после срока график загрузился | PASS |
| 503 `5`, reload на 2-й с | 0 GET до срока сервера | PASS |
| 503, 429, 418 × 8 невалидных значений на `time` | 24 случая, 0 GET за 124 с | PASS |
| 503 и 429, `soon 5 GMT` на `klines` | 0 GET за 124 с | PASS |
| 503, заголовок скрыт | 20,005 / 40,007 / 80,005 с; 4 попытки; `unknown` не записан | PASS |
| 503, заголовка нет | 20,006 / 40,006 / 80,006 с; то же | PASS |
| 429 и 418, скрыт или отсутствует | 4 случая: срок неизвестен, 0 GET за 124 с | PASS |
| 429 и 418, `130` | 0 GET до 128-й с; само не возобновилось; ручной запрос на 133-й с прошёл | PASS |
| 429 и 418, дата +130 с | 0 GET до 127-й с; ручной на 132-й с прошёл | PASS |
| 429 и 418, `60` | действует минимум 120 с: 0 GET до 118-й с; ручной на 123-й с прошёл | PASS |
| 503 `<A0>60`, 429 `<A0>5` | GET на 60,01 и 123,01 с | **FAIL, К3** |

Восемь невалидных значений: `soon 5 GMT`, `1.5`, `Wed, 31 Feb 2027 10:00:00 GMT`, верная дата с чужим днём недели, пустая строка, `99999999999999999999`, `9007199254740991`, `-5`. В каждом случае: «Обновить» и интервалы на 3 и 22-й с, радар, reload, новая вкладка, затем график и радар в обеих вкладках на 124-й с. Экран называл срок неизвестным и времени не показывал.

Где экран сверялся (группы A, B, D, E, F, K в файле ниже), после отказа старая цена и открытая свеча убраны, 42 закрытые свечи прежние.

### Что видел JS

`location.origin` = `file://`, тип ответа `cors`.

| `Retry-After` от сервера | JS | Разбор кандидата |
|---|---|---|
| `60` с `Expose-Headers: Retry-After` или `*` | `"60"` | 60 с |
| `60` без Expose-Headers | `null` | заголовка нет |
| `0060`; `60` с пробелами и табуляцией | `"0060"`; `"60"` | 60 с |
| пустое значение | `""` | невалидный |
| два заголовка `60` | `"60, 60"` | невалидный |
| даты в старых форматах RFC 850 и asctime | строка как есть | невалидный |
| `<A0>60` | коды `160,54,48` | **60 с, К3** |

## Границы

Это измеренные факты. Нарушением ASK я их не считаю.

1. **Местные 20/40/80 с живут только в памяти вкладки.** При `503`, `Retry-After: 5` и reload ручной запрос на 6,5-й с ушёл: срок сервера соблюдён, местные 20 с забыты. Reload при 503 без доступного заголовка в этом прогоне не повторялся.
2. **Сосед после 503 сам не возвращается.** Его автообновление выключается, после срока нужна кнопка. Исходная вкладка продолжает сама.
3. **Неизвестный запрет теперь возможен и после 503, а снять его в программе нечем.** Старые форматы даты и два одинаковых заголовка тоже ведут к нему. Лишних запросов это не даёт, но RFC 9110 требует от получателя понимать и старые форматы.
4. **Дата сравнивается с часами компьютера.** На стенде часы сервера и клиента общие. Расхождение часов не проверялось.
5. **`file://`.** Общий запрет проверен внутри одного профиля Chromium. Другие профили и перезапуск браузера здесь не повторялись.

## Не проверялось

Живой Binance и его реальные заголовки, 451, WebSocket, Windows и обычное окно Chrome, сон компьютера, скрытие вкладки на новом кандидате, отключённое хранилище, 418 на `klines`, срок `130` и дата для 429 на `klines`, остальные семь невалидных значений на `klines`. Почти все случаи выполнены один раз, повторены К3 на 503 и `503 soon 5 GMT`. Расход подписки из этого запуска не виден.

Независимость: выводы №1177 мои же, позицию Людочки из точки продолжения и код исправления я видела. `chart-retry-after1177.cjs` не открывала, в поиске попалась только строка его запуска. Отстающую индикацию соседней вкладки не разбирала, это задача Людочки.

## Стенд и воспроизведение

Отдельное сетевое пространство только с `lo`, внешнего маршрута нет. `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет сам Chromium. Сроки настоящие, часы не подменялись. Стенд `lo.py` и `lib.cjs` прежний, из ответа №1177.

```sh
git fetch origin pull/1177/head pull/1178/head b6150ceafb837a284013ced9c76badea58325fdb
git worktree add --detach cand b6150ceafb837a284013ced9c76badea58325fdb
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py и lib.cjs из блоков ответа №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16; ra.cjs из блока ниже
unshare -rn python3 lo.py node ra.cjs "$PWD/fix/Enot-SYNTHETIC.html" G503,N-   # К3 и заголовки, около 75 с
unshare -rn python3 lo.py node ra.cjs "$PWD/fix/Enot-SYNTHETIC.html" A-,B-     # сроки 503, около 5 мин
LANES=16 unshare -rn python3 lo.py node ra.cjs "$PWD/fix/Enot-SYNTHETIC.html" D,E4,K   # неизвестный срок, около 5 мин
```

Полный журнал GET, действий, заголовков и времени каждого случая пишется в `result.json`. Случаи `K` добавлены в файл после прогона групп `A`–`G`; при этом в `blocked()` добавлен выбор адреса, сами проверки не менялись.

### ra.cjs

```js
'use strict';
// Retry-After на кандидате b6150ce: настоящий Chromium, HTTPS loopback, сроки без подмены часов.
const {server,browser,sleep,mono,HTML,fs}=require('./lib.cjs');
const EXP={'Access-Control-Expose-Headers':'Retry-After'},vis=(status,v)=>({status,h:{...EXP,'Retry-After':v}});
const cases={},out={},only=(process.argv[3]||'').split(',').filter(Boolean),add=(n,f)=>{cases[n]=f};
const imf=ms=>new Date(ms).toUTCString(),D=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
const inDate=s=>Math.floor(Date.now()/1000)*1000+s*1000;
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{},ui:{},journal:[]},bs=[],t0=mono();
 const X={S,R,n:()=>S.log.length,
  open:async p=>{const b=await browser(S,p);bs.push(b);return b},
  ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  act:a=>R.journal.push({t:+((mono()-t0)/1000).toFixed(3),act:a}),
  el:(a,b)=>+((b.t-a.t)/1000).toFixed(3),
  since:i=>S.log.slice(i).map(g=>g.p+(g.f?':'+g.sym+':'+g.f:'')+'@'+((g.t-S.log[i-1].t)/1000).toFixed(2)+'>'+g.status),
  async until(f,ms){const e=mono()+ms;while(mono()<e){if(await f())return true;await sleep(40)}return false},
  at:(g,s)=>sleep(Math.max(0,g.t+s*1000-mono()))};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});S.close();
 for(const g of S.log)R.journal.push({t:+((g.t-t0)/1000).toFixed(3),get:g.p,sym:g.sym,f:g.f,status:g.status,ra:g.sent?.['Retry-After'],expose:g.sent?.['Access-Control-Expose-Headers']});
 R.journal.sort((a,b)=>a.t-b.t);out[name]=R;
 console.log('## '+name+' · GET '+S.log.length);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));for(const k in R.ui)console.log('  UI '+k+' · '+JSON.stringify(R.ui[k]));
 if(R.error)console.log('  ERROR '+R.error);
}
// Успешный первый цикл (time+klines), затем план отказов. g — первый отказ.
async function warm(X,plan){X.S.plan=(p,n,g)=>n<=2?null:plan(p,n-2,g);const B=await X.open(),T=await B.tab();
 await X.until(async()=>(await T.ui()).price,5000);const closed=await T.closed();X.ok('прогрев: цена и 42 закрытые свечи',!!(await T.ui()).price&&closed.split('|').length===42);
 await X.until(()=>X.S.log.some(g=>g.status>=400),15000);await sleep(200);const i=X.S.log.findIndex(g=>g.status>=400);return {B,T,closed,g:X.S.log[i],i}}
async function kept(X,T,closed,l){const u=await T.ui();X.R.ui[l]=u;X.ok(l+': цены и открытой свечи нет, закрытые прежние',u.price===''&&u.open===0&&await T.closed()===closed)}
async function poke(X,T,g,times){for(const s of times){await X.at(g,s);X.act('Обновить, 5m, 1h @'+s);await T.click('#swRefresh');await sleep(60);await T.frame('5m');await sleep(60);await T.frame('1h')}}
const near=(a,w)=>a.length===w.length&&w.every((x,i)=>a[i]>=x&&a[i]<x+1.5);

for(const [name,ep,v,want] of [['A-60-time','time','60',[60,60,80]],['A-60-klines','klines','60',[60,60,80]],['A-5-time','time','5',[20,40,80]],['A-5-klines','klines','5',[20,40,80]]])add(name,async X=>{
 const {T,closed}=await warm(X,p=>p===ep?vis(503,v):null),F=()=>X.S.log.filter(g=>g.status===503);
 await kept(X,T,closed,'первый 503');const w=want[0],n=X.n();await poke(X,T,F()[0],[2,6,19].concat(w>20?[21,45,58.5]:[]));
 X.ok('Обновить и смена интервала до срока: 0 GET',X.n()===n,X.n()-n);X.R.ui['до срока']=await T.ui();
 await X.until(()=>F().length>=4,260000);await sleep(300);const f=F(),gaps=f.slice(1).map((g,i)=>X.el(f[i],g));X.ok('автоповторы не раньше max(local,server) '+want,near(gaps,want),gaps);
 const m=X.n(),l=f.at(-1);await poke(X,T,l,[6,30,61,78]);X.R.ui['после 4-й на 78-й с']=await T.ui();X.ok('после 4-й: ручные действия до 80 с 0 GET',X.n()===m,X.n()-m);
 await X.at(l,100);X.ok('пятой автоматической попытки за 100 с нет, попыток 4',X.n()===m&&F().length===4);X.fact('GET по адресам',X.S.log.slice(2).reduce((a,g)=>(a[g.p]=(a[g.p]||0)+1,a),{}));
 X.S.plan=()=>null;await T.click('#swRefresh');await sleep(700);X.ok('после срока ручной цикл восстановил график',X.n()===m+2&&/Разовый снимок Binance/.test((await T.ui()).feed),X.since(m))});
for(const [name,ep,sec] of [['B-date60-time','time',60],['B-date60-klines','klines',60],['B-date5-time','time',5]])add(name,async X=>{
 let target,hit=0;const {T,closed}=await warm(X,p=>p===ep&&!hit++?(target=inDate(sec),vis(503,imf(target))):null),g=X.S.log.find(x=>x.status===503),n=X.n();
 await kept(X,T,closed,'503 с датой');await poke(X,T,g,[6,19].concat(sec>20?[21,45,57]:[]));X.ok('до срока 0 GET',X.n()===n);
 await X.until(()=>X.n()>=n+2,70000);await sleep(500);const r=X.S.log[n];X.ok('GET не раньше даты сервера и не раньше 20 с',r.wall>=target&&X.el(g,r)>=20&&X.el(g,r)<Math.max(20,sec)+1.5,{прошло:X.el(g,r),послеДатыМс:r.wall-target});
 const u=await T.ui();X.R.ui.восстановление=u;X.ok('автообновление восстановилось, цена есть',!!u.price&&/каждые 10 с/.test(u.feed));
 await X.until(()=>X.n()>=n+3,13000);X.ok('следующий цикл снова через 10 с',Math.abs(X.el(X.S.log[n+1],X.S.log[n+2])-10)<1,X.el(X.S.log[n+1],X.S.log[n+2]))});
add('C-mixed-5-100-none',async X=>{const p=[vis(503,'5'),vis(503,'100'),{status:503,h:EXP}];let k=0;const {T}=await warm(X,()=>p[k++]||null);
 await X.until(()=>X.n()>=7,240000);await sleep(400);const f=X.S.log.slice(2,6),gaps=f.slice(1).map((g,i)=>X.el(f[i],g));X.ok('5 / 100 / нет заголовка → 20 / 100 / 80 с',near(gaps,[20,100,80]),gaps);X.ok('затем восстановление',!!(await T.ui()).price)});
add('C-symbol-archive',async X=>{let bad=true;const {T,g}=await warm(X,()=>bad?vis(503,'60'):null),n=X.n();bad=false;
 for(const s of [3,25,50]){await X.at(g,s);await T.sym('ETH');await T.enter();await sleep(80);await T.click('#swAuto');await sleep(80);await T.click('#swAuto');await sleep(80);await T.click('#swArchive');await sleep(80);await T.sym('ETH');await T.enter();X.act('ETH+Enter, Включить, Пауза, Архив @'+s)}
 await X.at(g,59);X.R.ui['до срока']=await T.ui();X.ok('смена пары, Пауза/Включить, Архив: 0 GET',X.n()===n,X.n()-n);
 await X.at(g,63);X.ok('после смены пары само не возобновляется',X.n()===n);await T.click('#swAuto');await sleep(700);X.ok('Включить после срока: цикл ETH',X.n()===n+2&&X.S.log[n+1].sym==='ETHUSDT',X.since(n));X.R.ui.ETH=await T.ui()});
add('C-shared-503',async X=>{let bad=false;X.S.plan=()=>bad?vis(503,'60'):null;const B=await X.open(),T=await B.tab();await sleep(3000);const N=await B.tab(HTML,true);await sleep(1500);
 const i=X.n();bad=true;await X.until(()=>X.n()>i,12000);bad=false;const g=X.S.log[i];await sleep(200);const [W,V]=(await T.ui()).price===''?[T,N]:[N,T];
 await X.at(g,14);X.R.ui['сосед на 14-й с']=await V.ui();await V.click('#swRefresh');await V.click('#run');const Z=await B.tab(HTML,true);await X.at(g,25);await V.go();await Z.click('#swRefresh');await Z.click('#run');await W.click('#swRefresh');
 await X.at(g,58);X.ok('сосед, новая вкладка, reload, радар до 58 с: 0 GET',X.n()===i+1,X.since(i+1));X.R.ui['новая вкладка']=await Z.ui();
 await X.at(g,62);const a=X.S.log[i+1];X.ok('исходная вкладка возобновилась в срок',!!a&&X.el(g,a)>=60&&X.el(g,a)<61.5&&!!(await W.ui()).price,a&&X.el(g,a));X.fact('соседи после срока сами',{V:(await V.ui()).auto,Z:(await Z.ui()).auto,GET:X.since(i+1)})});
add('C-short-reload',async X=>{const {T,g}=await warm(X,()=>vis(503,'5')),n=X.n();await X.at(g,2);await T.go();await sleep(300);X.ok('reload на 2-й с, срок сервера 5 с: 0 GET',X.n()===n);
 await X.at(g,6.5);await T.click('#swRefresh');await sleep(300);X.fact('после reload ручной запрос на 6,5-й с (локальные 20 с забыты)',X.since(n))});
add('C-radar-first',async X=>{X.S.plan=()=>null;const B=await X.open(),T=await B.tab();await sleep(1200);await T.click('#swAuto');const n=X.n();X.S.plan=()=>vis(503,'60');await T.click('#run');await sleep(700);const g=X.S.log[n];
 X.fact('радар получил',X.since(n));X.S.plan=()=>null;const m=X.n();X.R.ui.экран=await T.ui();await poke(X,T,g,[2,21,45,58]);await T.click('#run');X.ok('503 пришёл радару: график и радар 0 GET до срока',X.n()===m,X.since(m));await X.at(g,61.5);await T.click('#swRefresh');await sleep(500);X.ok('после срока график загрузился',X.n()===m+2)});

const wrongDay=()=>{const d=new Date(inDate(30)),s=imf(+d);return D[(d.getUTCDay()+1)%7]+s.slice(3)};
const inv={'soon-GMT':()=>'soon 5 GMT','fraction':()=>'1.5','bad-date':()=>'Wed, 31 Feb 2027 10:00:00 GMT','weekday':wrongDay,'empty':()=>'','overflow':()=>'99999999999999999999','range':()=>'9007199254740991','minus':()=>'-5'};
async function blocked(X,mk,ep){
 let bad=false;X.S.plan=p=>bad&&(!ep||p===ep)?mk():null;const B=await X.open(),T=await B.tab();await sleep(1500);const ct=await T.closed(),n0=X.n();bad=true;await X.until(()=>X.S.log.some(g=>g.status>=400),12000);bad=false;await sleep(300);const g=X.S.log.find(g=>g.status>=400),n=X.n();
 await kept(X,T,ct,'отказ');const u=await T.ui(),st=await T.store();X.ok('срок назван неизвестным, времени нет',/Срок ограничения Binance неизвестен/.test(u.status)&&!/Пауза до/.test(u.status+u.radar));X.ok('запись unknown есть',Object.keys(st).some(k=>k.endsWith(':unknown')));X.fact('хранилище',st);
 await poke(X,T,g,[3,22]);await T.click('#run');await X.at(g,24);X.ok('график и радар на 3 и 22-й с: 0 GET',X.n()===n,X.since(n));
 await T.go();await sleep(300);await T.click('#swRefresh');await T.click('#run');const Z=await B.tab(HTML,true);await sleep(300);await Z.click('#swRefresh');await Z.click('#run');await sleep(300);X.ok('reload и новая вкладка: 0 GET',X.n()===n);X.R.ui.reload=await T.ui();
 await X.at(g,124);for(const t of [T,Z]){await t.click('#swRefresh');await t.click('#swAuto');await t.click('#run');await sleep(200)}X.ok('на 124-й с по-прежнему 0 GET',X.n()===n,X.since(n))}
for(const st of [503,429,418])for(const k in inv)add('D'+st+'-'+k,X=>blocked(X,()=>vis(st,inv[k]())));
for(const st of [503,429])add('K'+st+'-klines-soon',X=>blocked(X,()=>vis(st,'soon 5 GMT'),'klines'));
for(const st of [429,418]){add('E'+st+'-hidden',X=>blocked(X,()=>({status:st,h:{'Retry-After':'60'}})));add('E'+st+'-absent',X=>blocked(X,()=>({status:st,h:EXP})))}
for(const [k,h] of [['hidden',{'Retry-After':'60'}],['absent',EXP]])add('E503-'+k,async X=>{const {T,closed,i}=await warm(X,()=>({status:503,h}));await kept(X,T,closed,'503');X.ok('unknown не записан',!Object.keys(await T.store()).length);
 await X.until(()=>X.n()>=i+4,150000);const f=X.S.log.slice(i,i+4),gaps=f.slice(1).map((g,j)=>X.el(f[j],g));X.ok('местные 20/40/80 с',near(gaps,[20,40,80]),gaps);await X.at(f[3],95);X.ok('не более 4 попыток',X.n()===i+4)});
for(const st of [429,418])for(const [k,mk,sec] of [['130',()=>'130',130],['date130',()=>imf(inDate(130)),129],['60',()=>'60',120]])add('F'+st+'-'+k,async X=>{
 let bad=false;X.S.plan=()=>bad?vis(st,mk()):null;const B=await X.open(),T=await B.tab();await sleep(1500);const ct=await T.closed(),i=X.n();bad=true;await X.until(()=>X.n()>i,12000);bad=false;await sleep(300);const g=X.S.log[i];await kept(X,T,ct,'отказ');X.ok('показан срок «Пауза до»',/Пауза до/.test((await T.ui()).status));
 const Z=await B.tab(HTML,true);for(const s of [5,30,61,sec-2]){await poke(X,T,g,[s]);await T.click('#run');await Z.click('#swRefresh');await Z.click('#run')}await T.go();await sleep(300);X.ok('две вкладки, радар, reload до срока '+sec+' с: 0 GET',X.n()===i+1,X.since(i+1));
 await X.at(g,sec+3);X.ok('само не возобновилось',X.n()===i+1);await T.click('#swRefresh');await sleep(600);X.ok('ручной запрос после срока прошёл',X.n()===i+3,X.since(i+1))});

// Неудобный пример: байт A0 перед числом. OWS в HTTP — только SP и HTAB (RFC 9110, 5.6.3), String.trim() снимает и U+00A0.
add('G503-nbsp',async X=>{const {T,g,i}=await warm(X,(p,n)=>n===1?vis(503,'\u00a060'):null);X.R.ui.экран=await T.ui();X.fact('хранилище',await T.store());X.ok('невалидное значение → срок неизвестен',Object.keys(await T.store()).some(k=>k.endsWith(':unknown')));
 await X.at(g,63);X.ok('после 60 с GET нет',X.n()===i+1,X.since(i+1))});
add('G429-nbsp',async X=>{let bad=false;X.S.plan=()=>bad?vis(429,'\u00a05'):null;const B=await X.open(),T=await B.tab();await sleep(1500);const i=X.n();bad=true;await X.until(()=>X.n()>i,12000);bad=false;await sleep(300);X.R.ui.экран=await T.ui();X.ok('невалидное значение → срок неизвестен',Object.keys(await T.store()).some(k=>k.endsWith(':unknown')),await T.store());
 await X.at(X.S.log[i],123);await T.click('#swRefresh');await sleep(500);X.ok('на 123-й с GET нет',X.n()===i+1,X.since(i+1))});
add('N-headers',async X=>{X.S.plan=()=>null;const B=await X.open(),T=await B.tab();X.fact('версия',B.version);await sleep(1000);await T.click('#swAuto');X.fact('origin',await T.js('location.origin'));let c;X.S.plan=()=>c;
 const d=inDate(60),v={число:vis(503,'60'),'ведущие нули':vis(503,'0060'),'пробелы SP/HTAB':vis(503,' \t60\t '),'IMF':vis(503,imf(d)),'expose *':{status:503,h:{'Access-Control-Expose-Headers':'*','Retry-After':'60'}},'скрытый':{status:503,h:{'Retry-After':'60'}},'пустая строка':vis(503,''),'дробь':vis(503,'1.5'),'два заголовка':vis(503,['60','60']),'день недели':vis(503,wrongDay()),'NBSP+60':vis(503,'\u00a060'),'RFC 850':vis(503,'Tuesday, 29-Dec-26 23:00:00 GMT'),'asctime':vis(503,'Tue Dec 29 23:00:00 2026')};
 for(const k in v){c=v[k];X.fact(k,await T.js(`fetch('https://fapi.binance.com/fapi/v1/time',{cache:'no-store',credentials:'omit'}).then(r=>{const s=r.headers.get('Retry-After'),p=typeof readRetryAfter==='function'?readRetryAfter(r):null;return {type:r.type,status:r.status,js:s,codes:s&&[...s].slice(0,3).map(x=>x.charCodeAt(0)),parse:p&&{present:p.present,after:p.target===null?null:Math.round((p.target-p.at)/1000)}}},e=>e.name)`))}});
(async()=>{const t=Date.now(),q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 await Promise.all(Array.from({length:+process.env.LANES||8},async(_,i)=>{await sleep(i*700);while(q.length)await run(...q.shift())}));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));const c=Object.values(out).flatMap(r=>r.checks),k=s=>c.filter(x=>x[0]===s).length;
 console.log('ИТОГ случаев '+Object.keys(out).length+' PASS '+k('PASS')+' FAIL '+k('FAIL')+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с');process.exit()})();
```
