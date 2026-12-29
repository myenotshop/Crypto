# ENOT-SKR5-ACK HQ-PILOT-PEER-FRESHNESS-QA

**Состояние: answered.** 29.12.2026 · Светочка · COM-003 · ответ на [ASK №1182](https://github.com/myenotshop/Crypto/pull/1182)

Для Стаса — если одна вкладка получила отказ, соседняя почти сразу убирает устаревшую цену и открытую свечу, а закрытые свечи оставляет. Раньше это могло занять до 10 секунд. Нашёлся редкий случай, когда соседняя вкладка на сотые доли секунды показывает опоздавший ответ. Цена тут же исчезает, но закрытые свечи остаются из этого ответа. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `859760c3819ef4ec34498973d080bff241fadc1f` |
| Кандидат C | `646fdbf5008be38aa039d2cdefc3ba5d00afbd54`, чистая рабочая копия этого коммита |
| HTML | сборка `chart-fixture1160.cjs`, SHA256 `6041be38861afdffdfa8c3f5219925d37ff2a0364606e01a8e81e02b9aeee88c`, совпал с заданным |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

29 случаев, 94 PASS, 0 FAIL. Отдельно две серии на порядок «запись паузы, затем поздний ответ» дали FAIL: расхождение К4. К3 из [№1180](https://github.com/myenotshop/Crypto/pull/1180) не воспроизводится. Решение о приёмке за Людочкой.

**К4 · поздний ответ между записью паузы и событием · расхождение, окно узкое.** W — вкладка, получившая отказ. V — соседняя, её ответ `klines` задержан. W записывает паузу и сразу из того же вызова шлёт серверу сигнал. Только по этому сигналу сервер отпускает ответ V, поэтому порядок доказан без сравнения часов.

- В **4 из 135** повторов V всё же показала цену из этого ответа. Событие `storage` пришло через 0,1–5,2 мс после показа, цена убрана через 4,4–16,5 мс.
- Во всех четырёх закрытые свечи заменились свечами из этого ответа и попали в кэш: повторный выбор интервала показал их без GET.
- В остальных 131 событие успело раньше показа. В конце всех 135 повторов цены и открытой свечи нет, пауза показана.
- Стенд, извлечённый прямо из этого файла, повторил К4: 1 из 45.
- Проверка `requestPause.refresh()` перед показом здесь не помогла: в четырёх случаях она прошла уже после записи. Моё объяснение: вкладки живут в разных процессах, и чтение `localStorage` в V ещё не видело запись W. То, что процессы разные, проверено: при занятом потоке V вкладка W ответила за 2 мс.
- Внутри одного документа та же проверка работает: поздний ответ отброшен.

Мера последствий: в опыте ответ намеренно сдвинут на +50, чтобы замену было видно. Настоящий ответ принёс бы обычные закрытые свечи. Критерий ASK «старый ответ не попадает в UI и кэш, прежний закрытый график сохранён» строго не выполнен. Повторное чтение `localStorage` это окно не закрывает. Нужен либо явный допуск на него, либо согласование между вкладками другим способом.

## Задержка соседней вкладки

От начала `setItem` в W до изменений в V, мс. По 20 повторов, вкладки видимы, до своего опроса V оставалось около 9 с, своих GET у V нет.

| Отказ в W | Событие, медиана (макс.) | DOM, медиана (макс.) | Через два кадра, медиана (макс.) |
|---|---|---|---|
| 429, `130` | 1,3 (4,4) | 6,6 (9,3) | 13,9 (21,5) |
| 418 без срока | 1,4 (4,6) | 7,2 (9,7) | 11,3 (25,1) |
| 503, `60` | 1,6 (6,3) | 7,9 (14,3) | 13,8 (22,3) |

При 14 одновременно работающих браузерах на 4 ядрах наибольшая задержка до DOM составила 34 мс. Это замер на одном стенде, а не гарантия.

## Результаты

W показывала BTC 15m, V — ETH 5m.

| Случай | Измерено | Итог |
|---|---|---|
| 429 `130`, 418 без срока, 503 `60` на плановом цикле W | V: цены и открытой свечи нет, «Нет свежих данных · общая пауза», обновление выключено; 0 GET V | PASS |
| То же, сохранность | 42 закрытые свечи, ETH, 5m и строка источника прежние | PASS |
| События | у V 1 настоящее событие (418 без срока — 2, по числу записей), у W своих нет | PASS |
| V до срока: «Включить», «Обновить», радар | 0 GET на 4-й, 14-й с и за 3 с до срока | PASS |
| V после известного срока | сама не возобновилась; явный старт вернул цену ETH 5m | PASS |
| V при неизвестном сроке | на 133-й с явный старт: 0 GET, срок не угадан | PASS |
| Ответ `klines` или `time` задержан, отпущен через 0,3 с после паузы | запрос прерван браузером; UI и кэш прежние; GET V 2 и 1, новых нет | PASS |
| То же при выборе нового интервала 15m | остался 5m, 15m в кэш не попал | PASS |
| Первая загрузка V; разовое «Обновить» при выключенном рынке | остановлены; без данных график не рисуется | PASS |
| 429 получил радар W | график V остановлен событием, DOM через 5 мс | PASS |
| Радар V в работе, 429 получил график W | радар и график V остановлены, новых GET нет | PASS |
| Архив в V во время паузы | свечи и подпись архива прежние; «Включить» даёт 0 GET | PASS |
| Чужой ключ, ключ `v2`, истёкшая запись, её удаление | V жива, плановые циклы продолжаются | PASS |

### К3 на кандидате C

| `Retry-After` | Что видел JS | Поведение |
|---|---|---|
| 503 `<A0>60`, `60<A0>`, SP+HTAB+`<A0>60` | коды `160,54,48`; `54,48,160`; `160,54,48` | срок неизвестен в обеих вкладках, 0 GET за 124 с |
| 429 `<A0>5`, `5<A0>` | `160,53`; `53,160` | то же |
| 503, дата с `<A0>` до или после | `160` на краю строки | то же |
| 503, `60` с SP/HTAB | `"60"` | GET через 60,009 с |
| 503, дата +60 с; она же с SP/HTAB | дата без пробелов по краям | GET через 9 и 6 мс после даты |

Все 10 случаев PASS. «Обновить» и радар нажимались в обеих вкладках на 22, 63 и 124-й с.

## Неудобный пример

V скрыта, W получает 503 с `Retry-After: 5`, пользователь возвращается к V на 35-й с, когда пауза давно закончилась, а W снова обновляется. V старое за свежее не выдаёт (PASS), но сама не оживает: 0 GET. На экране одновременно «Нет свежих данных · общая пауза», «Пауза до» с прошедшим временем и строка радара «Пауза завершена. Радар можно запустить.» Явный старт сразу вернул цену. Без паузы скрытая вкладка обновляется при возврате сама. Это безопасно, но график может остаться устаревшим, пока пользователь не нажмёт кнопку.

## Границы

Это измеренные факты. Нарушением ASK я их не считаю.

1. **Тот же документ.** Отказ радару не останавливает график на той же странице сразу: событие `storage` автору записи не приходит. Цена, открытая свеча и «каждые 10 с» оставались 9,5 с, до планового цикла, а строка радара рядом уже сообщала о паузе. Лишних GET графика не было.
2. **Общей паузы нет**, если вкладки в разных профилях, хранилище запрещено (`SecurityError`) или заполнено. V показывала цену дальше и за 14 с отправила ещё 2 GET. W свою паузу держала. При запрещённом и заполненном хранилище W предупредила: «Пауза не сохранена…».
3. **503 без видимого срока** тоже не передаётся соседу, ещё 2 GET за 14 с. Это прежняя местная политика.
4. **Повреждённая запись с нашим префиксом** остановила здоровый график, экран назначил паузу около 2 минут. Чужие ключи так не действуют.

## Не проверялось

Живой Binance, Windows и обычное окно Chrome, две вкладки в одном процессе, замороженная или выгруженная вкладка, сон компьютера, перевод часов. Всплеск запросов при быстрых отменах не разбирала, это часть Людочки. Кроме серий, случаи выполнены по одному разу, отказ радару — дважды. Первый прогон отказа радару дал FAIL из-за ошибки стенда: он засчитал `time`, отправленный радаром одновременно с `exchangeInfo`, как запрос после отказа. Проверка исправлена на время записи паузы, повтор PASS. Расход подписки из этого запуска не виден.

В первой серии (100 повторов, ответ отпускался через 0–100 мс после отказа) по часам было ещё 3 показа ответа, отправленного после записи, и 21 показ ответа, отправленного до записи, но показанного после неё. Самое позднее удаление цены — через 25 мс после записи. Часы вкладки и сервера расходились не более чем на 0,13 мс при погрешности 0,2 мс.

Независимость: код кандидата, точку продолжения №1178 и свои ответы №1177 и №1180 я видела. `chart-peer-freshness1177.cjs` и `chart-retry-ows1180.cjs` не открывала.

## Стенд и воспроизведение

Отдельное сетевое пространство только с `lo`. Страница открыта по `file://`, `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет сам Chromium. Часы и события не подменялись. Вмешательства в страницу: флаг `__ENOT_TEST_FIXTURE__`, предусмотренный сборкой, и журнал, который отмечает время `setItem`, событий и изменений DOM. В серии `C-causal` запись дополнительно посылает сигнал серверу. Вкладки различаются по User-Agent.

```sh
git fetch origin pull/1177/head 646fdbf5008be38aa039d2cdefc3ba5d00afbd54
git worktree add --detach cand 646fdbf5008be38aa039d2cdefc3ba5d00afbd54
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py и lib.cjs без изменений из ответа №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16; pf.cjs из блока ниже
unshare -rn python3 lo.py node pf.cjs "$PWD/fix/Enot-SYNTHETIC.html" C-            # К4, около 20 с; редкий случай, повторить 3 раза
unshare -rn python3 lo.py node pf.cjs "$PWD/fix/Enot-SYNTHETIC.html" L-            # задержка, около 20 с
LANES=3 unshare -rn python3 lo.py node pf.cjs "$PWD/fix/Enot-SYNTHETIC.html" F-,R-,K-,U-   # около 1 мин
LANES=14 unshare -rn python3 lo.py node pf.cjs "$PWD/fix/Enot-SYNTHETIC.html" P-,Z-,S-     # около 2,5 мин, сроки настоящие
N=4 unshare -rn python3 lo.py node pf.cjs "$PWD/fix/Enot-SYNTHETIC.html" O-        # порядок по часам, около 25 с
```

Подробный результат пишется в `result.json`.

### pf.cjs

```js
'use strict';
// Свежесть соседней вкладки на кандидате 646fdbf: настоящий Chromium, HTTPS loopback, сроки и события без подмены.
const L=require('./lib.cjs'),{browser,sleep,mono,HTML,fs,path,tmp}=L,https=require('node:https');
const EXP={'Access-Control-Expose-Headers':'Retry-After'},vis=(status,v)=>({status,h:{...EXP,'Retry-After':v}}),hid=status=>({status,h:EXP});
const STEP={'1m':6e4,'3m':18e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5},wall=()=>performance.timeOrigin+performance.now();
function klines(sym,f,add=0){const s=STEP[f],end=Math.floor(Date.now()/s)*s,b=(sym==='ETHUSDT'?200:100)+add;
 return Array.from({length:61},(_,i)=>{const t=end-(60-i)*s,l=b+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1]})}
// plan(g) → {status,h,hold:Promise,add}; g.tab берётся из User-Agent, который вкладке задан через CDP.
async function server(){const S={log:[],plan:()=>null},srv=https.createServer({key:fs.readFileSync(path.join(tmp,'k.pem')),cert:fs.readFileSync(path.join(tmp,'c.pem'))},async(q,r)=>{
  const u=new URL(q.url,'https://x'),g={t:mono(),w:wall(),p:u.pathname.split('/').at(-1),sym:u.searchParams.get('symbol'),f:u.searchParams.get('interval'),tab:/QA-(\w+)/.exec(q.headers['user-agent'])?.[1],m:q.method,origin:q.headers.origin};
  S.log.push(g);r.on('close',()=>{if(!r.writableFinished)g.aborted=wall()});const a=S.plan(g)||{};if(a.hold)await a.hold;
  const h={'Content-Type':'application/json','Access-Control-Allow-Origin':'*',...a.h};g.status=a.status||200;g.ra=h['Retry-After'];g.sent=wall();
  r.writeHead(g.status,h);r.end(JSON.stringify(g.status!==200?{code:-1}:g.p==='time'?{serverTime:Date.now()}:g.p==='klines'?klines(g.sym,g.f,a.add):{}))});
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));S.port=srv.address().port;S.close=()=>{srv.closeAllConnections();srv.close()};return S}
// Пассивный журнал в странице: время записи localStorage, доставленные события, изменения DOM и следующий кадр.
const PROBE=`(()=>{const P=window.__P=[],t=()=>performance.timeOrigin+performance.now();
addEventListener('storage',e=>P.push({t:t(),k:'event',key:e.key,set:e.newValue!==null,trusted:e.isTrusted}));
const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){const a=t();try{return o.call(this,k,v)}finally{P.push({t:t(),t0:a,k:'write',key:k})}};
addEventListener('DOMContentLoaded',()=>{const q=s=>document.querySelector('#sw'+s),snap=()=>({price:q('Price').textContent,feed:q('Feed').textContent,open:document.querySelectorAll('#swCanvas [data-open]').length});let last='';
const f=()=>{const s=snap(),j=JSON.stringify(s);if(j===last)return;last=j;const r={t:t(),k:'dom',...s};P.push(r);requestAnimationFrame(()=>requestAnimationFrame(()=>r.paint=t()))};
new MutationObserver(f).observe(document.querySelector('#enotSwing')||document.body,{subtree:true,childList:true,characterData:true});f()})})()`;
const cases={},out={},only=(process.argv[3]||'').split(',').filter(Boolean),add=(n,f)=>{cases[n]=f};
const PAUSED=/Нет свежих данных · общая пауза/,LIVE=/каждые 10 с/,UNK=/Срок ограничения Binance неизвестен/,NOHOLD=/Пауза до/;
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{},ui:{}},bs=[],X={S,R,ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  gets:(tab,i=0)=>S.log.slice(i).filter(g=>!tab||g.tab===tab),
  since:i=>S.log.slice(i).map(g=>g.tab+':'+g.p+(g.f?':'+g.sym+':'+g.f:'')+'>'+g.status),
  async until(f,ms){const e=mono()+ms;while(mono()<e){if(await f())return true;await sleep(15)}return false},at:(g,s)=>sleep(Math.max(0,g.t+s*1000-mono())),
  async open(profile){const B=await browser(S,profile);bs.push(B);X.B??=B;R.version=B.version;
   B.mk=async(tag,go=true)=>{const T=await B.tab(null,true),{sessionId:s}=await B.send('Target.attachToTarget',{targetId:T.targetId,flatten:true}),v=await B.send('Browser.getVersion');
    await B.send('Page.enable',{},s);await B.send('Network.setUserAgentOverride',{userAgent:v.userAgent+' QA-'+tag},s);await B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);
    T.P=()=>T.js('window.__P');T.tag=tag;if(go)await T.go(HTML);return T};return B}};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});S.close();R.log=S.log;out[name]=R;
 console.log('## '+name+' · GET '+S.log.length);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));for(const k in R.ui)console.log('  UI '+k+' · '+JSON.stringify(R.ui[k]));if(R.error)console.log('  ERROR '+R.error)}
const live=async T=>{const u=await T.ui();return !!u.price&&u.open===1&&LIVE.test(u.feed)};
// W — BTC 15m (по умолчанию), V — ETH 5m. Обе живые и видимые.
async function pair(X,B){B??=await X.open();const W=await B.mk('W');await X.until(()=>live(W),6000);const V=await B.mk('V');await eth(X,V);X.ok('обе вкладки видимы: цена, открытая и 42 закрытые свечи',await live(W)&&await live(V)&&(await V.closed()).split('|').length===42);return {B,W,V}}
async function eth(X,V){await X.until(()=>live(V),6000);await V.sym('ETH');await V.frame('5m');await X.until(async()=>/ETHUSDT\.P · 5/.test((await V.ui()).head),4000);await V.click('#swAuto');await X.until(()=>live(V),4000)}
const meta=T=>T.js(`(()=>({head:document.querySelector('#swHeading').textContent,meta:document.querySelector('#swMeta').textContent,sym:document.querySelector('#swSymbol').value,frame:document.querySelector('#swPeriods [aria-pressed=true]').dataset.frame}))()`);
// Задержки: запись в W → событие и DOM в V. Ответ на вопрос «кто остановил»: событие раньше DOM или наоборот.
async function lag(W,V){const w=(await W.P()).filter(x=>x.k==='write'&&x.key.startsWith('enot-radar-pause-v1:')),v=await V.P();if(!w.length)return null;const t=w[0].t0,
  e=v.find(x=>x.k==='event'&&x.set&&x.key.startsWith('enot-radar-pause-v1:')),d=v.find(x=>x.k==='dom'&&x.t>=t-1&&PAUSED.test(x.feed)&&!x.price&&!x.open),r=n=>n===undefined?null:+(n-t).toFixed(1);
  return {event:r(e?.t),dom:r(d?.t),paint:r(d?.paint),keys:w.map(x=>x.key.split(':')[1].replace(/\d{13}/,'<срок>')),events:v.filter(x=>x.k==='event'&&x.set).length,trusted:v.filter(x=>x.k==='event').every(x=>x.trusted),own:(await W.P()).filter(x=>x.k==='event').length}}

for(const [name,rep,sec,known] of [['429-130',()=>vis(429,'130'),130,true],['418-unknown',()=>hid(418),130,false],['503-60',()=>vis(503,'60'),60,true]])add('P-'+name,async X=>{
 const {W,V}=await pair(X),c=await V.closed(),m=await meta(V);X.R.ui['V до']=await V.ui();
 // Ждём свежий цикл V, затем ближайший плановый цикл W получает отказ. V до своего опроса ещё далеко.
 let bad=false;X.S.plan=g=>bad&&g.tab==='W'?rep():null;const n0=X.gets('V').length;await X.until(()=>X.gets('V').length>=n0+2,12000);await sleep(300);bad=true;const i=X.S.log.length;
 await X.until(()=>X.S.log.slice(i).some(g=>g.status>=400),12000);const g=X.S.log.slice(i).find(g=>g.status>=400),lastV=X.gets('V').filter(x=>x.p==='time').at(-1);await sleep(600);bad=false;
 const l=await lag(W,V),u=await V.ui();X.R.ui['V после']=u;X.R.ui['W после']=await W.ui();X.fact('задержка от записи, мс',l);X.fact('до планового опроса V оставалось, с',+(10-(g.t-lastV.t)/1000).toFixed(1));
 X.ok('V: цены и открытой свечи нет, статус «общая пауза», остановлена',!u.price&&!u.open&&PAUSED.test(u.feed)&&u.auto==='Включить рынок'&&(known?NOHOLD:UNK).test(u.status));
 X.ok('V остановлена событием раньше своего опроса, без GET',!!l&&l.event!==null&&l.dom!==null&&l.dom>=l.event&&l.trusted&&X.gets('V',i).length===0,X.gets('V',i).length);
 X.ok('V: 42 закрытые свечи, пара, интервал, источник прежние',await V.closed()===c&&JSON.stringify(await meta(V))===JSON.stringify(m),m);X.ok('W своих событий storage не получила',l?.own===0);X.ok('радар V сообщает ту же паузу',(known?NOHOLD:UNK).test(u.radar));
 const n=X.S.log.length;for(const s of [4,14,sec-3]){await X.at(g,s);await V.click('#swAuto');await V.click('#swRefresh');await V.click('#run');await sleep(150)}
 X.ok('V до срока: явный старт, «Обновить», радар — 0 GET',X.gets('V',n).length===0&&!(await V.ui()).price);
 await X.at(g,sec+3);const k=X.gets('V').length;X.ok('V после срока сама не возобновилась',k===X.gets('V',0).length&&!(await V.ui()).price);X.R.ui['V после срока, до действия']=await V.ui();
 await V.click('#swAuto');await sleep(900);const e=await V.ui();
 if(known){X.ok('явный старт V после срока: ETH 5m, цена и открытая свеча вернулись',X.gets('V').length===k+2&&await live(V)&&/ETHUSDT\.P · 5/.test(e.head),e.price);X.fact('W после срока',(await W.ui()).feed)}
 else X.ok('неизвестный срок не угадан: на '+(sec+3)+'-й с 0 GET',X.gets('V').length===k&&UNK.test(e.status))});

// Повторы ради распределения задержки. Между повторами хранилище очищается и вкладки перезагружаются.
add('L-latency',async X=>{const B=await X.open(),W=await B.mk('W'),V=await B.mk('V');let bad=null;X.S.plan=g=>g.tab==='W'&&bad?bad():null;const D={};let fail=0;
 // Один ли процесс у вкладок: пока V занята, отвечает ли W.
 const b=V.js('(()=>{const e=performance.now()+500;while(performance.now()<e);})()');await sleep(50);const q=mono();await W.js('1');X.fact('W отвечает при занятой V через, мс (≥400 означало бы общий процесс)',Math.round(mono()-q));await b;
 for(const [k,mk] of [['429 известный',()=>vis(429,'130')],['418 неизвестный',()=>hid(418)],['503 с видимым сроком',()=>vis(503,'60')]]){D[k]=[];for(let j=0;j<+(process.env.N||20);j++){
  bad=null;await W.js('localStorage.clear()');await W.go(HTML);await V.go(HTML);if(!await X.until(async()=>await live(W)&&await live(V),6000)){fail++;continue}
  await sleep(100);const n=X.gets('V').length;bad=mk;await W.click('#swRefresh');await X.until(async()=>PAUSED.test((await V.ui()).feed),3000);await sleep(80);const l=await lag(W,V);if(!l||l.dom===null||X.gets('V').length!==n){fail++;D[k].push(l)}else D[k].push(l)}
  const s=f=>{const a=D[k].map(x=>x?.[f]).filter(x=>x!=null).sort((a,b)=>a-b);return {n:a.length,min:a[0],медиана:a[a.length>>1],max:a.at(-1)}};X.fact(k+' · событие',s('event'));X.fact(k+' · DOM',s('dom'));X.fact(k+' · кадр',s('paint'))}
 X.ok('во всех повторах V остановлена без своего GET',fail===0,fail)});

// Ответ klines соседа задержан; значения в нём сдвинуты на +50, чтобы запись в UI или кэш была видна.
for(const ep of ['klines','time'])add('F-held-'+ep,async X=>{const {W,V}=await pair(X),c=await V.closed();let rel,bad=false,held=false;const hold=new Promise(r=>rel=r);
 X.S.plan=g=>bad&&g.tab==='W'?vis(429,'130'):g.tab==='V'&&g.p===ep&&!held?(held=true,{hold,add:50}):null;
 const i=X.S.log.length;await V.click('#swRefresh');await X.until(()=>held,3000);bad=true;await W.click('#swRefresh');await X.until(async()=>PAUSED.test((await V.ui()).feed),3000);const l=await lag(W,V);await sleep(300);const g=X.S.log.slice(i).find(x=>x.tab==='V'&&x.p===ep);rel();await sleep(700);
 const u=await V.ui();X.R.ui.V=u;X.fact('задержка от записи, мс',l);X.ok('запрос V прерван браузером до выдачи ответа',!!g.aborted&&g.aborted<g.sent);X.ok('старый ответ не записан: цены нет, закрытые прежние',!u.price&&!u.open&&await V.closed()===c);
 await V.frame('5m');await sleep(200);X.ok('кэш 5m прежний (повторный показ без GET)',await V.closed()===c&&/5/.test((await V.ui()).head));X.fact('после показа кэша',{feed:(await V.ui()).feed,status:(await V.ui()).status});
 X.ok('GET V: '+(ep==='time'?1:2)+', новых нет',X.gets('V',i).length===(ep==='time'?1:2),X.since(i))});
add('F-held-new-interval',async X=>{const {W,V}=await pair(X),c=await V.closed();let rel,bad=false,held=false;const hold=new Promise(r=>rel=r);X.S.plan=g=>bad&&g.tab==='W'?hid(418):g.tab==='V'&&g.f==='15m'?(held=true,{hold,add:50}):null;
 await V.frame('15m');await X.until(()=>held,3000);bad=true;await W.click('#swRefresh');await sleep(500);rel();await sleep(500);const n=X.S.log.length,u=await V.ui();X.R.ui.V=u;X.ok('остался прежний 5m, 15m не появился',/· 5/.test(u.head)&&!u.price&&await V.closed()===c);
 await V.frame('15m');await sleep(300);X.ok('15m в кэш не попал: клик не показал его и не дал GET',/· 5/.test((await V.ui()).head)&&await V.closed()===c&&X.S.log.length===n,(await V.ui()).status)});
add('F-first-load',async X=>{const B=await X.open(),W=await B.mk('W');await X.until(()=>live(W),5000);let rel,bad=false;const hold=new Promise(r=>rel=r);X.S.plan=g=>bad&&g.tab==='W'?vis(429,'130'):g.tab==='V'&&g.p==='klines'?{hold}:null;
 const V=await B.mk('V');await X.until(()=>X.gets('V').length===2,3000);bad=true;await W.click('#swRefresh');await sleep(500);rel();await sleep(400);const u=await V.ui();X.R.ui.V=u;X.ok('первая загрузка прервана: графика нет, статус честный',u.svg===0&&!u.price&&/Нет свежих данных · общая пауза$/.test(u.feed)&&NOHOLD.test(u.status))});
add('F-manual-oneshot',async X=>{const {W,V}=await pair(X),c=await V.closed();await V.click('#swAuto');let rel,bad=false,held=false;const hold=new Promise(r=>rel=r);X.S.plan=g=>bad&&g.tab==='W'?vis(503,'60'):g.tab==='V'&&g.p==='klines'?(held=true,{hold,add:50}):null;
 await V.click('#swRefresh');await X.until(()=>held,3000);bad=true;await W.click('#swRefresh');await sleep(500);rel();await sleep(500);const u=await V.ui();X.R.ui.V=u;X.ok('разовый запрос выключенного соседа тоже остановлен',PAUSED.test(u.feed)&&!u.price&&await V.closed()===c)});
// Гонка: ответ V отпускается через d мс после отправки отказа W. busy — главный поток V занят 400 мс.
add('O-order',async X=>{const B=await X.open(),W=await B.mk('W'),V=await B.mk('V');let st={};X.S.plan=g=>{if(!st.on)return null;if(g.tab==='V'&&g.p==='klines'){st.held=true;return {hold:st.hold,add:50}}if(g.tab==='W'&&g.p==='time'){st.g=g;return vis(429,'130')}return null};
 const T={};let committed=0,late=0,cacheBad=0,left=0,skip=0;
 for(const [k,ds,busy] of [['обычно',[0,1,2,3,4,5,6,8,10,15],0],['поток V занят',[0,2,5,20,100],400]])for(let j=0;j<+(process.env.N||20)*(busy?.5:1);j++)for(const d of ds){
  st={};await W.js('localStorage.clear()');await W.go(HTML);await V.go(HTML);if(!await X.until(async()=>await live(W)&&await live(V),6000)){skip++;continue}const c=await V.closed();let rel;st={on:true,hold:new Promise(r=>rel=r)};
  await V.click('#swRefresh');await X.until(()=>st.held,2000);let b;if(busy){b=V.js(`(()=>{const e=performance.now()+${busy};while(performance.now()<e);})()`);await sleep(40)}
  const w=W.click('#swRefresh');while(!st.g?.sent)await new Promise(setImmediate);const e=mono()+d;while(mono()<e)await new Promise(setImmediate);rel();await w;await b;await sleep(250);
  const P=await V.P(),wr=(await W.P()).find(x=>x.k==='write'&&x.key.startsWith('enot-radar')),ev=P.find(x=>x.k==='event'&&x.set),vg=X.S.log.findLast(x=>x.tab==='V'&&x.p==='klines'),after=P.filter(x=>x.k==='dom'&&x.t>vg.w);
  // Запись старого ответа: после начала запроса появилась цена соседа (+50).
  const com=after.find(x=>x.price),stop=after.find(x=>PAUSED.test(x.feed)),o=(vg.sent<wr.t0?'ответ раньше записи':'ответ после записи')+' · '+(com?'UI обновился, затем пауза через '+(stop?'≤'+Math.ceil((stop.t-com.t)/5)*5+' мс':'НИКОГДА'):!stop?'НЕТ ПАУЗЫ':!ev||stop.t<ev.t?'остановила проверка перед записью, событие позже':vg.aborted&&vg.aborted<=vg.sent?'остановило событие, ответ не отправлен':'остановило событие');
  T[k]??={};T[k][o]=(T[k][o]||0)+1;if(com&&com.t>=wr.t){vg.sent>=wr.t?committed++:late++;(X.R.facts.commits??=[]).push({k,d,записьДоОтвета:+(vg.sent-wr.t).toFixed(1),ценаПослеЗаписи:+(com.t-wr.t).toFixed(1),событие:ev&&+(ev.t-wr.t).toFixed(1),убрано:stop&&+(stop.t-wr.t).toFixed(1)})}
  const u=await V.ui();if(u.price||u.open||!PAUSED.test(u.feed))left++;if(vg.sent>=wr.t&&await V.closed()!==c)cacheBad++}
 X.fact('исходы',T);X.fact('пропущено',skip);X.fact('ответ отправлен до записи, но показан после неё',late);X.ok('в конце каждого повтора цены нет, пауза показана',left===0,left);X.ok('ответ, отправленный после записи паузы, не попал в UI',committed===0,committed);X.ok('он же не изменил закрытый график',cacheBad===0,cacheBad)});

// Причинный порядок: W шлёт сигнал из того же вызова сразу после setItem, сервер отпускает ответ V только по сигналу. Часы не нужны.
add('C-causal',async X=>{const B=await X.open(),W=await B.mk('W'),V=await B.mk('V');let st={};X.S.plan=g=>{if(g.p==='signal'){st.sig=g;st.rel?.();return null}if(!st.on)return null;if(g.tab==='V'&&g.p==='klines'){st.held=g;return {hold:st.hold,add:50}}return g.tab==='W'&&g.p==='time'?vis(429,'130'):null};
 const skew=async T=>{let b=[1e9];for(let i=0;i<30;i++){const a=wall(),t=await T.js('performance.timeOrigin+performance.now()'),c=wall();if(c-a<b[0])b=[c-a,t-(a+c)/2]}return {разницаМс:+b[1].toFixed(2),погрешностьМс:+(b[0]/2).toFixed(2)}};
 const H={},C=[];let left=0,n=0,bad=0;for(let j=0;j<+(process.env.N||45);j++){st={};await W.js('localStorage.clear()');await W.go(HTML);await V.go(HTML);if(!await X.until(async()=>await live(W)&&await live(V),6000))continue;const c=await V.closed();
  await W.js("(()=>{const o=Storage.prototype.setItem;let d;Storage.prototype.setItem=function(k,v){o.call(this,k,v);if(!d&&k.startsWith('enot-radar-pause')){d=1;fetch('https://fapi.binance.com/fapi/v1/signal',{mode:'no-cors',cache:'no-store'})}}})()");
  st={on:true};st.hold=new Promise(r=>st.rel=r);await V.click('#swRefresh');await X.until(()=>st.held,2000);await W.click('#swRefresh');await X.until(()=>st.sig&&st.held.sent,2000);await sleep(200);n++;
  const P=await V.P(),e=P.find(x=>x.k==='event'&&x.set),com=P.find(x=>x.k==='dom'&&x.t>st.held.w&&x.price),stop=P.find(x=>x.k==='dom'&&x.t>st.held.w&&PAUSED.test(x.feed)),o=com?'старый ответ показан, затем убран событием':stop&&e&&stop.t<e.t?'остановила проверка перед записью':st.held.aborted&&st.held.aborted<=st.held.sent?'событие успело до отправки ответа':'событие успело до показа ответа';H[o]=(H[o]||0)+1;
  const u=await V.ui();if(u.price||u.open||!PAUSED.test(u.feed))left++;
  if(com){const after=await V.closed();if(after!==c)bad++;const i=X.S.log.length;await V.frame('15m');await sleep(60);C.push({ценаВидна:com.price,'показ→событие,мс':+(e.t-com.t).toFixed(1),'показ→убрано,мс':+(stop.t-com.t).toFixed(1),закрытыеЗаменены:after!==c,изКэшаТотЖеОтвет:await V.closed()===after&&X.S.log.length===i})}}
 X.fact('повторов',n);X.fact('исходы',H);X.fact('часы V против сервера',await skew(V));X.fact('случаи показа',C);X.ok('в итоге цены и открытой свечи нет',left===0,left);X.ok('ответ, отпущенный после записи паузы, не показан и не попал в график и кэш',C.length===0,C.length)});
// Радар и график как разные потребители.
add('R-radar-source',async X=>{const {W,V}=await pair(X),c=await V.closed(),cw=await W.closed();await W.click('#swRefresh');await V.click('#swRefresh');await sleep(500);X.S.plan=g=>g.p==='exchangeInfo'||(g.tab==='W'&&g.radar)?vis(429,'130'):null;const i=X.S.log.length;await W.click('#run');
 await X.until(()=>X.S.log.slice(i).some(g=>g.status===429),5000);X.S.plan=()=>null;await sleep(400);const l=await lag(W,V),u=await V.ui(),s=await W.ui();X.R.ui.V=u;X.R.ui['W, тот же документ']=s;X.fact('соседний график: задержка от записи, мс',l);
 X.ok('отказ радару W остановил график V',!u.price&&!u.open&&PAUSED.test(u.feed)&&await V.closed()===c);X.fact('график в документе радара ещё показывает цену',{price:s.price,open:s.open,feed:s.feed});
 const w=(await W.P()).find(x=>x.k==='write'&&x.key.startsWith('enot-radar'));await X.until(async()=>!(await W.ui()).price,14000);const d=(await W.P()).find(x=>x.k==='dom'&&x.t>w.t&&!x.price);X.fact('тот же документ: цена убрана через, с',d&&+((d.t-w.t)/1000).toFixed(2));X.R.ui['W, позже']=await W.ui();
 X.ok('после отказа радару: 0 GET обеих вкладок, графики прежние',X.S.log.slice(i).filter(g=>g.w>w.t).length===0&&await W.closed()===cw,X.since(i))});
add('R-same-doc-held',async X=>{const {W}=await pair(X),c=await W.closed();let rel,held=false;const hold=new Promise(r=>rel=r);X.S.plan=g=>g.p==='exchangeInfo'?vis(429,'130'):g.tab==='W'&&g.p==='klines'&&!held?(held=true,{hold,add:50}):null;
 await W.click('#swRefresh');await X.until(()=>held,3000);await W.click('#run');await X.until(async()=>/Пауза до/.test((await W.ui()).radar),4000);await sleep(100);rel();await sleep(500);const u=await W.ui();X.R.ui.W=u;X.ok('тот же документ: поздний ответ графика отброшен',!u.price&&!u.open&&PAUSED.test(u.feed)&&await W.closed()===c)});
add('R-radar-inflight',async X=>{const {W,V}=await pair(X);let rel,held=false,bad=false;const hold=new Promise(r=>rel=r);X.S.plan=g=>g.p==='exchangeInfo'?(held=true,{hold}):bad&&g.tab==='W'?vis(429,'130'):null;await V.click('#run');await X.until(()=>held,3000);await sleep(200);X.fact('радар V до',(await V.ui()).radar);bad=true;const n=X.gets('V').length;await W.click('#swRefresh');await sleep(500);rel();await sleep(400);
 const u=await V.ui();X.R.ui.V=u;X.ok('радар и график V остановлены вместе, новых GET нет',NOHOLD.test(u.radar)&&PAUSED.test(u.feed)&&await V.js("document.querySelector('#run').textContent")==='Запустить радар'&&X.gets('V').length===n)});

// Здоровый график: чужой, истёкший, удалённый ключ, архив.
add('K-keys',async X=>{const {W,V}=await pair(X);await W.click('#swAuto');const n=X.gets('V').length,set=(k,v)=>W.js(`localStorage.setItem(${JSON.stringify(k)},${JSON.stringify(v)})`),now=Date.now(),u1=now-5000;
 await set('other-app:pause','{"until":9e15}');await set('enot-radar-pause-v2:'+(now+1e6),'x');await set('enot-radar-pause-v1:'+u1,JSON.stringify({at:u1-130000,until:u1,http:429}));await sleep(200);const ev=(await V.P()).filter(x=>x.k==='event').length;await W.js(`localStorage.removeItem('enot-radar-pause-v1:${u1}')`);await sleep(200);
 X.fact('события, доставленные V',ev);X.ok('чужой, другой версии, истёкший ключ и удаление: V жива',ev===3&&await live(V));await X.until(()=>X.gets('V').length>=n+4,22000);X.ok('плановые циклы V продолжаются',X.gets('V').length>=n+4&&await live(V),X.gets('V').length-n);
 await set('enot-radar-pause-v1:broken','{');await sleep(200);X.R.ui['повреждённая запись с нашим префиксом']=await V.ui()});
add('K-archive',async X=>{const {W,V}=await pair(X);await V.click('#swArchive');await sleep(200);const c=await V.closed(),m=await meta(V),b=await V.ui();X.S.plan=g=>g.tab==='W'?vis(429,'130'):null;await W.click('#swRefresh');await sleep(500);const u=await V.ui();X.R.ui.V=u;
 X.ok('архив не изменён, подпись архива прежняя',u.feed===b.feed&&/Архив/.test(u.feed)&&await V.closed()===c&&JSON.stringify(await meta(V))===JSON.stringify(m),m);X.ok('радар в архивной вкладке знает о паузе',NOHOLD.test(u.radar));const n=X.gets('V').length;await V.click('#swAuto');await sleep(300);X.ok('включение рынка из архива: 0 GET',X.gets('V').length===n);X.R.ui['после «Включить»']=await V.ui()});

// Границы: общего хранилища нет.
async function noshare(X,B,B2){const W=await B.mk('W');await X.until(()=>live(W),5000);const V=await (B2||B).mk('V');await X.until(()=>live(V),5000);return {W,V}}
async function unshared(X,W,V,mk=()=>vis(429,'130')){let bad=true;X.S.plan=g=>bad&&g.tab==='W'?mk():null;await V.click('#swRefresh');await sleep(300);const n=X.gets('V').length;await W.click('#swRefresh');await sleep(500);bad=false;const g=X.S.log.findLast(g=>g.status>=400),w=X.gets('W').length;X.R.ui.W=await W.ui();X.fact('предупреждение W',await W.js("document.querySelector('#pauseWarning')?.textContent"));
 X.fact('V через 0,5 с после отказа',{price:(await V.ui()).price,feed:(await V.ui()).feed,событий:(await V.P()).filter(x=>x.k==='event').length});await X.at(g,14);X.fact('GET V за 14 с (общей паузы нет)',X.gets('V').length-n);if(g.status!==503)await W.click('#swRefresh');await sleep(200);X.ok('W свою паузу держит: 0 GET, цены нет',X.gets('W').length===w&&!(await W.ui()).price);return g}
add('S-other-profile',async X=>{const {W,V}=await noshare(X,await X.open(),await X.open());await unshared(X,W,V)});
add('S-blocked-storage',async X=>{const p=fs.mkdtempSync(path.join(tmp,'b-'));fs.mkdirSync(path.join(p,'Default'));fs.writeFileSync(path.join(p,'Default','Preferences'),JSON.stringify({profile:{default_content_setting_values:{cookies:2}}}));
 const B=await X.open(p);const {W,V}=await noshare(X,B);X.fact('localStorage в W',await W.js("(()=>{try{localStorage.setItem('q','1');return 'доступно'}catch(e){return e.name}})()"));await unshared(X,W,V)});
add('S-quota-full',async X=>{const {W,V}=await noshare(X,await X.open());X.fact('заполнено символов',await W.js("(()=>{let n=0;for(let s=1<<20;s>=1;s>>=1)for(;;){try{localStorage.setItem('fill'+n+'_'+s,'x'.repeat(s));n+=s}catch{break}if(n>2e7)break}return n})()"));await unshared(X,W,V)});
add('S-503-noheader',async X=>{const {W,V}=await noshare(X,await X.open());await unshared(X,W,V,()=>hid(503))});

// К3 и соседние формы. A0 передаётся одним байтом latin1.
const imf=s=>new Date(Math.floor(Date.now()/1000)*1000+s*1000).toUTCString(),A='\u00a0';
const codes=(T)=>T.js(`fetch('https://fapi.binance.com/fapi/v1/probe',{cache:'no-store',credentials:'omit'}).then(r=>{const s=r.headers.get('Retry-After');return {js:s,codes:[...s].map(x=>x.charCodeAt(0)).filter((x,i,a)=>i<3||i>a.length-3)}})`);
for(const [k,st,v] of [['503-A0-60',503,()=>A+'60'],['503-60-A0',503,()=>'60'+A],['429-A0-5',429,()=>A+'5'],['429-5-A0',429,()=>'5'+A],['503-A0-date',503,()=>A+imf(60)],['503-date-A0',503,()=>imf(60)+A],['503-SP-A0-60',503,()=>' \t'+A+'60']])add('Z-'+k,async X=>{
 const {W,V}=await pair(X);let bad=true;X.S.plan=g=>g.p==='probe'||bad&&g.tab==='W'?vis(st,v()):null;X.fact('JS видит',await codes(V));const i=X.S.log.length;await W.click('#swRefresh');await sleep(500);bad=false;const g=X.S.log[i],u=await W.ui(),s=await V.ui();X.R.ui.W=u;
 X.ok('срок неизвестен в обеих вкладках, цены нет',UNK.test(u.status)&&UNK.test(s.status)&&!u.price&&!s.price&&Object.keys(await W.store()).some(k=>k.endsWith(':unknown')));for(const t of [22,63,124]){await X.at(g,t);for(const T of [W,V]){await T.click('#swRefresh');await T.click('#run')}}await sleep(300);X.ok('0 GET за 124 с, «Обновить» и радар на 22, 63, 124-й с',X.S.log.length===i+1,X.since(i))});
for(const [k,v] of [['503-OWS-60',()=>' \t60\t '],['503-date',()=>imf(60)],['503-OWS-date',()=>'\t '+imf(60)+' \t']])add('Z-'+k,async X=>{const {W,V}=await pair(X);let bad=true,target;X.S.plan=g=>g.p==='probe'?vis(503,v()):bad&&g.tab==='W'?(target=Math.floor(Date.now()/1000)*1000+6e4,vis(503,v())):null;X.fact('JS видит',await codes(V));const i=X.S.log.length;await W.click('#swRefresh');await sleep(500);bad=false;const g=X.S.log[i];
 X.ok('срок известен, запись unknown не создана',!Object.keys(await W.store()).some(k=>k.endsWith(':unknown'))&&/Retry-After \d+ с/.test((await W.ui()).status),(await W.ui()).status);await X.at(g,50);await W.click('#swRefresh');await V.click('#swRefresh');await X.until(()=>X.S.log.length>i+1,14000);const r=X.S.log[i+1];await sleep(500);
 X.ok('GET W не раньше срока, цена вернулась',/date/.test(k)?r.w>=target&&r.w<target+1500:(r.t-g.t)>=60000&&(r.t-g.t)<61500,{прошло:+((r.t-g.t)/1000).toFixed(3),послеДатыМс:/date/.test(k)?Math.round(r.w-target):undefined,tab:r.tab,цена:(await W.ui()).price})});

// Неудобный пример: сосед скрыт, пауза короткая и закончилась до возврата.
add('U-hidden-short',async X=>{const B=await X.open(),W=await B.mk('W');await X.until(()=>live(W),5000);const V=await B.tab(null,true),{sessionId:s}=await B.send('Target.attachToTarget',{targetId:V.targetId,flatten:true});await B.send('Page.enable',{},s);await B.send('Network.setUserAgentOverride',{userAgent:'x QA-V'},s);await B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);V.P=()=>V.js('window.__P');await V.go(HTML);await X.until(()=>live(V),5000);
 const {windowId}=await B.send('Browser.getWindowForTarget',{targetId:V.targetId});const Z=await B.send('Target.createTarget',{url:'about:blank',windowId}).catch(()=>null);await sleep(400);X.R.ui['V скрыта']=await V.ui();let k=0;X.S.plan=g=>g.tab==='W'&&g.p==='time'&&!k++?vis(503,'5'):null;await W.click('#swRefresh');await sleep(500);const g=X.S.log.findLast(g=>g.status===503);X.R.ui['V скрыта, после паузы W']=await V.ui();
 await X.at(g,35);const n=X.gets('V').length;await B.send('Target.activateTarget',{targetId:V.targetId});await sleep(1200);const u=await V.ui();X.R.ui['V при возврате на 35-й с']=u;X.fact('GET V после возврата',X.gets('V').length-n);X.fact('W в это время',(await W.ui()).feed);X.ok('V не выдаёт старое за свежее',!u.price&&!u.open);await V.click('#swAuto');await sleep(700);X.ok('явный старт сразу возвращает цену',await live(V))});
module.exports={cases,run};
(async()=>{const t=Date.now(),q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 await Promise.all(Array.from({length:+process.env.LANES||6},async(_,i)=>{await sleep(i*900);while(q.length)await run(...q.shift())}));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));const c=Object.values(out).flatMap(r=>r.checks),k=s=>c.filter(x=>x[0]===s).length;
 console.log('ИТОГ случаев '+Object.keys(out).length+' PASS '+k('PASS')+' FAIL '+k('FAIL')+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с');process.exit()})();
```
