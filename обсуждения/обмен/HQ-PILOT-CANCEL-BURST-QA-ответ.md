# HQ-PILOT-CANCEL-BURST-QA · ответ

ID: HQ-PILOT-CANCEL-BURST-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1187](https://github.com/myenotshop/Crypto/pull/1187)

Для Стаса — если часто нажимать «Обновить» или менять пару и интервал, пока ответ ещё не пришёл, график теперь шлёт до 10 раз меньше запросов и после секундного ожидания показывает последний выбор. Когда ответы приходят быстро, ограничения нет. Нашлись два расхождения. При непрерывных нажатиях страница может долго не узнать, что биржа уже просит остановиться. И в одном случае на экране остаётся надпись о паузе, которой уже нет. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `e95111e2add354b1e969c47c71aa6a34309785cb` |
| Кандидат D | `668abb7d7c9eb8688104716ce89711be6d558d4d`, чистая рабочая копия этого коммита |
| HTML D | сборка `chart-fixture1160.cjs`, SHA256 `928ac8c1a2eab10bbf08401932a08efd90a406a6d4b0f7aebf0e4a42f360e850`, совпал с заданным |
| Контроль C | `646fdbf5008be38aa039d2cdefc3ba5d00afbd54`, HTML `6041be38861afdffdfa8c3f5219925d37ff2a0364606e01a8e81e02b9aeee88c` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

Критерии ASK выполнены. Итоговый прогон стенда, извлечённого из этого файла: 30 случаев, 70 PASS, 4 FAIL. Все FAIL относятся к двум расхождениям, К5 и К6. Их проверки я добавила сверх критериев ASK. Решение о приёмке за Людочкой.

**К5 · отмена прячет отказ сервера · неудобный контрпример.** Сервер отвечает 429 (`Retry-After: 130`) на каждый запрос, но с задержкой. Пользователь нажимает «Обновить» чаще, чем приходит ответ. Каждый запрос прерывается раньше ответа, поэтому JS не видит 429, пауза не записывается, запросы продолжаются.

| Нажатия и задержка ответа | GET на сервере, D | GET на сервере, C | Когда JS увидел отказ, D |
|---|---|---|---|
| одно, 150 мс | 1 | — | через 158 мс |
| два с шагом 100 мс, 150 мс | 2 | — | через 270 мс |
| каждые 100 мс, 6 с; 150 мс | **11** | 60 | через 6,16 с, после последнего нажатия |
| каждые 300 мс, 6 с; 400 мс | **9** | 20 | через 6,51 с, после последнего нажатия |
| то же, что в третьей строке, но 503 без срока | **11** | — | через 6,16 с |

- D смягчает это, но не устраняет. Дефект старый, в C он сильнее. Повтор на D дал те же числа GET.
- Прерванный запрос сервер уже принял. Ответ 429 на него стенд не записывал, потому что соединение закрыто. Как Binance учитывает такие запросы, не проверено.
- Окно 1 с само по себе этого не закроет. Направление для проверки: не прерывать уже отправленный запрос до получения статуса, а его данные отбрасывать. Я это не реализовывала.

**К6 · надпись о паузе остаётся после её отмены · малое расхождение, новое в D.** Рынок выключен, три быстрых «Обновить», во время ожидания выбран интервал, который уже есть в кэше. График 5m показан, ожидание снято, 0 GET. Но строка «Нет свежих данных · короткая пауза запросов» остаётся: через 4 с она на месте, запросов и таймера, которые бы её сменили, нет. В C здесь «Пауза · на экране сохранённый график». Свежесть надпись не завышает.

## Порядок запросов

Время в мс от второй быстрой отмены, часы страницы монотонные. «Обновить» нажато 10 раз с шагом 100 мс, ответ задержан.

| Загрузка | Задержан `time`: JS / сервер | Задержан `klines`: JS / сервер |
|---|---|---|
| исходная | `time` −193, AbortError / получен, прерван | `time` 200; `klines` −190, AbortError / получен, прерван |
| замена сразу | `time` −99, AbortError / получен, прерван | `time` 200; `klines` −93, AbortError / получен, прерван |
| нажатия 3–10, окно | 0 GET | 0 GET |
| после окна | `time` +1002, `klines` +1008, оба 200 | `time` +1002, `klines` +1007, оба 200 |

На C в том же опыте 10 загрузок вместо 3, семь дополнительных ушли в той же секунде.

## Результаты на D

| Случай | Измерено | Итог |
|---|---|---|
| «Обновить», интервалы, пары; задержан `time` или `klines` | 3 загрузки, в окне 0 GET, после окна только последний выбор (1h; XRP) | PASS |
| Начало загрузки после второй отмены, 5 серий | 1001,1–1002,0 мс | PASS |
| Настоящие щелчки мыши, 8 подряд | 3 загрузки, в окне 0 GET | PASS |
| UI в окне | цены и открытой свечи нет, «жду последний выбор», закрытые свечи прежние | PASS |
| Кэш | последний выбор показан без GET; прерванные и пропущенные интервалы не записаны | PASS |
| После окна | обычный цикл: 2 GET за 11,5 с, накопленной очереди нет | PASS |
| Граница: между отменами 899–999,7 мс | следующая загрузка через 1001 мс | PASS |
| Граница: между отменами 1000–1100 мс | следующая загрузка сразу, до 0,6 мс | PASS |
| Выбор за 5 мс до конца окна, затем ещё три | загрузки на +1001, +1031 и +2062 мс, итог 1h | PASS |
| Пауза или архив во время ожидания | 0 GET за 3 с | PASS |
| Скрытие во время ожидания | 0 GET за 3 с; при возврате один цикл, последний выбор | PASS |
| Скрыта и сразу показана внутри окна | окно не сокращено | PASS |
| Скрытие при ожидающем разовом снимке | снят, при возврате 0 GET | PASS |
| Сосед получил 429 во время ожидания | V остановлена на 150-й мс, 0 GET, график прежний | PASS |
| Радар на той же странице получил 429 | ожидавший график GET не послал | PASS |
| Явный старт внутри окна / вне его | один цикл на +1001 мс / сразу | PASS |
| Одиночный разовый снимок | сразу 2 GET, цикла нет | PASS |
| Видимый 503 без срока, 503 `30`, 429 `130`; по три серии нажатий до срока | 0 GET; следующий через 20,0, 30,0 и 131,5 с (после 429 — явный старт) | PASS |

## Где ограничение не действует

120 нажатий за 6 с, шаг 50 мс.

| Ответы сервера | GET на D | Максимум за 1 с, D | GET на C | Максимум за 1 с, C |
|---|---|---|---|---|
| `time` задержан | 12 | 2 | 120 | 21 |
| `klines` задержан | 24 | 4 | 239 | 42 |
| быстрые, загрузка завершается до следующего нажатия | **240** | **42** | 240 | 42 |

1. **Быстрые завершённые циклы** не ограничены совсем. Глобального ограничения ASK и не обещал.
2. **При непрерывных нажатиях** выходит около двух загрузок в секунду: одна после окна и одна замена.
3. **Перезагрузка страницы** сбрасывает окно: 8 перезагрузок подряд дали 8 GET.
4. **Выбор интервала теряется при паузе.** Выбран 5m, ещё не загружен, нажаты «Пауза» и «Включить рынок»: загружается прежний 15m. По коду старт берёт интервал с экрана, так было и до D. Возврат из скрытой вкладки, наоборот, берёт последний выбор.

## Не проверялось

Живой Binance, Windows, обычное окно Chrome, HTTP/2, сон компьютера, перевод часов, несколько вкладок со всплесками одновременно, К4. Каждый случай выполнен на D два или три раза, контроль C — часть случаев по одному разу. Расход подписки из этого запуска не виден.

В первом прогоне случай К5 дал ошибку стенда: план ответов не сбрасывался перед второй страницей. Случай переписан, после этого весь набор выполнен заново. Независимость: код D я читала до составления случаев, `chart-cancel-burst1180.cjs` и отчёт D не открывала.

## Стенд и воспроизведение

Отдельное сетевое пространство только с `lo`. Страница открыта по `file://`, `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет сам Chromium. Часы не подменялись. Вмешательства в страницу: флаг `__ENOT_TEST_FIXTURE__`, предусмотренный сборкой, и журнал, который оборачивает `fetch` без изменения результата и отмечает изменения DOM. Нажатия, кроме случая с мышью, выполняет `element.click()` по часам страницы. Сервер отдельно отмечает получение запроса, ответ и закрытие соединения до ответа. Прерванным ответам `klines` добавлен сдвиг +50, чтобы их попадание в график было видно.

```sh
git fetch origin pull/1177/head 668abb7d7c9eb8688104716ce89711be6d558d4d
git worktree add --detach cand 668abb7d7c9eb8688104716ce89711be6d558d4d
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py и lib.cjs без изменений из ответа №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16; cb.cjs из блока ниже
H="$PWD/fix/Enot-SYNTHETIC.html"
QA_OUT=b.json LANES=2 unshare -rn python3 lo.py node cb.cjs "$H" B-,M-,S- &   # 13 случаев, около 1 мин
QA_OUT=c.json LANES=2 unshare -rn python3 lo.py node cb.cjs "$H" G-,P-,N- &   # 14 случаев, около 1 мин
QA_OUT=a.json LANES=3 unshare -rn python3 lo.py node cb.cjs "$H" R- &         # 3 случая, 135 с, сроки настоящие
wait
```

### cb.cjs

```js
'use strict';
// Всплеск GET при быстрых отменах: настоящий Chromium, HTTPS loopback, CORS, file://, часы не подменяются.
const L=require('./lib.cjs'),{browser,sleep,mono,HTML,fs,path,tmp}=L,https=require('node:https');
const EXP={'Access-Control-Expose-Headers':'Retry-After'},vis=(status,v)=>({status,h:{...EXP,'Retry-After':v}}),hid=status=>({status,h:EXP});
const STEP={'1m':6e4,'3m':18e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5},BASE={BTCUSDT:100,ETHUSDT:200,SOLUSDT:300,XRPUSDT:400},wall=()=>performance.timeOrigin+performance.now();
function klines(sym,f,add=0){const s=STEP[f],end=Math.floor(Date.now()/s)*s,b=(BASE[sym]||900)+add;
 return Array.from({length:61},(_,i)=>{const t=end-(60-i)*s,l=b+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1]})}
// plan(g) → {status,h,delay,add}. w — получен сервером, sent — ответ записан, aborted — соединение закрыто до ответа.
async function server(){const S={log:[],plan:()=>null},srv=https.createServer({key:fs.readFileSync(path.join(tmp,'k.pem')),cert:fs.readFileSync(path.join(tmp,'c.pem'))},async(q,r)=>{
  const u=new URL(q.url,'https://x'),g={w:wall(),p:u.pathname.split('/').at(-1),sym:u.searchParams.get('symbol'),f:u.searchParams.get('interval'),tab:/QA-(\w+)/.exec(q.headers['user-agent'])?.[1],m:q.method,origin:q.headers.origin};
  S.log.push(g);r.on('close',()=>{if(!r.writableFinished)g.aborted=wall()});const a=S.plan(g)||{};if(a.delay)await sleep(a.delay);
  const h={'Content-Type':'application/json','Access-Control-Allow-Origin':'*',...a.h};g.status=a.status||200;if(g.aborted)return;g.sent=wall();
  r.writeHead(g.status,h);r.end(JSON.stringify(g.status!==200?{code:-1}:g.p==='time'?{serverTime:Date.now()}:g.p==='klines'?klines(g.sym,g.f,a.add):{}))});
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));S.port=srv.address().port;S.close=()=>{srv.closeAllConnections();srv.close()};return S}
// Пассивный журнал: вызовы fetch и их исход для JS, изменения DOM. __seq выполняет действия по монотонным часам страницы.
const PROBE=`(()=>{const P=window.__P=[],t=()=>performance.timeOrigin+performance.now(),q=s=>document.querySelector(s),of=window.fetch;
window.fetch=function(u,o){const x=new URL(u),r={k:'fetch',t:t(),p:x.pathname.split('/').at(-1),sym:x.searchParams.get('symbol'),f:x.searchParams.get('interval')};P.push(r);const z=of.call(this,u,o);z.then(a=>{r.js=a.status;r.end=t()},e=>{r.js=e.name;r.end=t()});return z};
const A=window.__A={refresh:()=>q('#swRefresh').click(),auto:()=>q('#swAuto').click(),archive:()=>q('#swArchive').click(),run:()=>q('#run').click(),
 type:v=>{const e=q('#swSymbol');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},enter:()=>q('#swSymbol').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))};
const go=a=>{const [n,v]=a.split('=');if(A[n])A[n](v);else q('#swPeriods [data-frame="'+a+'"]').click()};
window.__seq=async L=>{const z=performance.now()+20,R=[];for(const [ms,a] of L){const at=z+ms,d=at-performance.now()-6;if(d>0)await new Promise(r=>setTimeout(r,d));while(performance.now()<at);const r={k:'act',a,t:t()};P.push(r);go(a);r.t1=t();R.push(r)}return R};
addEventListener('DOMContentLoaded',()=>{let last='';const s=x=>q('#sw'+x).textContent,f=()=>{const v={price:s('Price'),feed:s('Feed'),status:s('Status'),head:s('Heading'),open:document.querySelectorAll('#swCanvas [data-open]').length},j=JSON.stringify(v);if(j!==last){last=j;P.push({t:t(),k:'dom',...v})}};
new MutationObserver(f).observe(q('#enotSwing')||document.body,{subtree:true,childList:true,characterData:true});f()})})()`;
const cases={},out={},only=(process.argv[3]||'').split(',').filter(Boolean),add=(n,f)=>{cases[n]=f},LIVE=/каждые 10 с/,QUIET=/жду последний выбор/,r1=x=>x==null?null:+x.toFixed(1);
const live=async T=>{const u=await T.ui();return !!u.price&&u.open===1&&LIVE.test(u.feed)};
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{}},bs=[],X={S,R,ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  async until(f,ms){const e=mono()+ms;while(mono()<e){if(await f())return true;await sleep(15)}return false},
  async open(){const B=await browser(S);bs.push(B);R.version=B.version;const v=(await B.send('Browser.getVersion')).userAgent;
   B.mk=async(tag='V')=>{const T=await B.tab(null,true),{sessionId:s}=await B.send('Target.attachToTarget',{targetId:T.targetId,flatten:true});T.s=s;
    await B.send('Page.enable',{},s);await B.send('Network.setUserAgentOverride',{userAgent:v+' QA-'+tag},s);await B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);
    T.P=()=>T.js('window.__P');T.seq=l=>T.js('__seq('+JSON.stringify(l)+')');await T.go(HTML);if(!await X.until(()=>live(T),6000))throw Error('нет свежего графика');
    T.hidden=()=>T.js('document.hidden');return T};return B},
  async v(){const B=await X.open(),V=await B.mk();await sleep(150);return {B,V}},
  // Отчёт о серии: время от действия №ref (обычно вторая отмена). JS — вызовы fetch, сервер — полученные запросы.
  async rep(V,a,ref,from=a[0].t){const P=await V.P(),z=a[ref].t,F=P.filter(x=>x.k==='fetch'&&x.t>=from),G=S.log.filter(g=>g.tab==='V'&&g.w>=from),n=x=>x.p==='time'?'time':x.p+':'+x.sym+':'+x.f;
   return {P,F,G,z,js:F.map(x=>n(x)+' @'+r1(x.t-z)+' → '+(x.js??'ждёт')),srv:G.map(x=>n(x)+' @'+r1(x.w-z)+(x.aborted?' прерван':' '+(x.sent?x.status:'ждёт')))}}};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});S.close();out[name]=R;
 console.log('## '+name);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));if(R.error)console.log('  ERROR '+R.error)}
const slow=(p,o={})=>g=>g.p===p?{delay:2500,add:50,...o}:null;
// Общая проверка серии: 3 загрузки (исходная, замена, последняя после окна), в окне пусто.
function burst(X,r,a,ep,last,label=''){const T=r.F.filter(x=>x.p==='time'),q=T.filter(x=>x.t>a[2].t1&&x.t<r.z+1000);
 X.ok(label+'в окне 1 с после второй отмены новых GET нет',q.length===0&&!r.F.some(x=>x.t>a[2].t1&&x.t<r.z+1000),q.length);
 X.ok(label+'загрузок ровно 3: исходная, одна замена, одна после окна',T.length===3,T.length);X.fact(label+'после второй отмены до GET, мс',r1(T[2]?.t-r.z));
 X.ok(label+'первые две прерваны и для JS, и для сервера',r.F.filter(x=>x.p===ep).slice(0,2).every(x=>x.js==='AbortError')&&r.G.filter(x=>x.p===ep).slice(0,2).every(x=>x.aborted));
 const k=r.F.filter(x=>x.p==='klines'&&x.t>=r.z+1000);X.ok(label+'после окна только последний выбор',k.length===1&&k[0].sym+':'+k[0].f===last,k.map(x=>x.sym+':'+x.f));
 X.fact(label+'JS',r.js);X.fact(label+'сервер',r.srv)}

for(const ep of ['time','klines']){
 add('B-refresh-'+ep,async X=>{const {V}=await X.v(),c=await V.closed();X.S.plan=slow(ep);const a=await V.seq([0,100,200,300,400,500,600,700,800,900].map(t=>[t,'refresh']));X.S.plan=()=>null;
  const u=await V.ui();X.ok('в окне: цены и открытой свечи нет, статус честный, закрытые прежние',!u.price&&!u.open&&QUIET.test(u.status)&&/Нет свежих данных/.test(u.feed)&&await V.closed()===c,{feed:u.feed,status:u.status});
  await sleep(1200);burst(X,await X.rep(V,a,2),a,ep,'BTCUSDT:15m');X.ok('после окна свежая цена, закрытые без примеси прерванных',await live(V)&&await V.closed()===c);
  const n=X.S.log.length;await sleep(11500);const l=X.S.log.slice(n);X.ok('дальше обычный цикл: 2 GET за 11,5 с',l.length===2&&await live(V),l.length)});
 add('B-frames-'+ep,async X=>{const {V}=await X.v();X.S.plan=slow(ep);const a=await V.seq([[0,'5m'],[100,'1m'],[200,'3m'],[300,'4h'],[400,'5m'],[600,'1h']]);X.S.plan=()=>null;await sleep(1300);
  burst(X,await X.rep(V,a,2),a,ep,'BTCUSDT:1h');const u=await V.ui();X.ok('на экране последний выбор 1h',/BTCUSDT\.P · 1 ч/.test(u.head)&&await live(V),u.head);
  await V.click('#swAuto');let n=X.S.log.length;await V.frame('1h');await sleep(250);X.ok('кэш: 1h показан без GET',X.S.log.length===n);const g=[];for(const f of ['5m','1m','3m','4h']){n=X.S.log.length;await V.frame(f);await sleep(350);g.push(X.S.log.length-n)}X.ok('кэш: прерванные и пропущенные интервалы не записаны (каждый требует GET)',g.every(x=>x===2),g)});
 add('B-pairs-'+ep,async X=>{const {V}=await X.v();X.S.plan=slow(ep);const a=await V.seq([[0,'refresh'],[60,'type=ETH'],[61,'enter'],[160,'type=SOL'],[161,'enter'],[300,'type=ETH'],[301,'enter'],[450,'type=XRP'],[451,'enter']]);X.S.plan=()=>null;await sleep(1400);
  const r=await X.rep(V,a,3),T=r.F.filter(x=>x.p==='time'),k=r.F.filter(x=>x.p==='klines'&&x.t>=r.z+1000),u=await V.ui();X.ok('в окне после второй отмены GET нет, всего загрузок 3',T.length===3&&!r.F.some(x=>x.t>=r.z&&x.t<r.z+1000),T.map(x=>r1(x.t-r.z)));
  X.ok('после окна только XRP, снимок разовый',k.length===1&&k[0].sym==='XRPUSDT'&&/XRPUSDT/.test(u.head)&&/Разовый снимок/.test(u.feed),{head:u.head,feed:u.feed});X.fact('JS',r.js);X.fact('сервер',r.srv);
  const n=X.S.log.length;await sleep(11500);X.ok('разовый снимок цикл не запускает',X.S.log.length===n)})}
add('B-trusted-mouse',async X=>{const {B,V}=await X.v(),{x,y}=await V.js("(()=>{const e=document.querySelector('#swRefresh');e.scrollIntoView({block:'center'});e.addEventListener('click',v=>__P.push({k:'act',t:performance.timeOrigin+performance.now(),trusted:v.isTrusted}),true);const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
 X.S.plan=slow('time');for(let i=0;i<8;i++){for(const type of ['mousePressed','mouseReleased'])await B.send('Input.dispatchMouseEvent',{type,x,y,button:'left',clickCount:1},V.s);await sleep(70)}X.S.plan=()=>null;await sleep(1500);
 const a=(await V.P()).filter(x=>x.k==='act'),r=await X.rep(V,a,2),T=r.F.filter(x=>x.p==='time');X.ok('8 настоящих щелчков мыши: 3 загрузки, в окне GET нет',a.length===8&&a.every(x=>x.trusted)&&T.length===3&&T[2].t-r.z>=1000&&await live(V),T.map(x=>r1(x.t-r.z)))});

// Граница: вторая отмена через d мс после первой.
add('G-boundary',async X=>{const {V}=await X.v(),rows=[];let bad=0;for(const d of [900,990,998,999,999.7,1000,1000.3,1001,1010,1100]){X.S.plan=slow('time',{delay:4000});const a=await V.seq([[0,'refresh'],[50,'refresh'],[50+d,'refresh']]);await sleep(1150);X.S.plan=()=>null;const r=await X.rep(V,a,2),T=r.F.filter(x=>x.p==='time'),
  gap=a[2].t-a[1].t,after=T[2].t-a[2].t,quick=after<100;rows.push([r1(gap),r1(after)]);if(T.length!==3||(gap<999&&(quick||after<1000))||(gap>1001&&!quick))bad++;await V.seq([[0,'auto']]);await sleep(1100);await V.seq([[0,'auto']]);await X.until(()=>live(V),5000)}
 X.fact('[между отменами, до следующего GET], мс',rows);X.ok('до 1 с — ждёт ≥1 с, после — сразу; всего по 3 загрузки',bad===0,bad)});
add('G-window-end',async X=>{const {V}=await X.v();X.S.plan=slow('time',{delay:4000});const a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'refresh'],[1195,'5m'],[1230,'1m'],[1260,'3m'],[1290,'1h']]);X.S.plan=()=>null;await sleep(1400);const r=await X.rep(V,a,2),T=r.F.filter(x=>x.p==='time').map(x=>r1(x.t-r.z));
 X.fact('загрузки от второй отмены, мс',T);X.fact('JS',r.js);X.ok('выбор за 5 мс до конца уходит после окна; затем одна замена и новое окно',T.length===5&&T[2]>=1000&&T[2]<1030&&T[3]<1050&&T[4]>=2060,T);X.ok('итог — 1h',/· 1 ч/.test((await V.ui()).head)&&await live(V))});

// Последний выбор ждёт окна, вмешивается другое действие. Q — три нажатия, ожидание началось на 200-й мс.
const Q=[[0,'refresh'],[100,'refresh'],[200,'5m']],arm=X=>{X.S.plan=slow('time')};
const quiet0=(r)=>r.F.filter(x=>x.t>r.z+1).length;
add('P-pause',async X=>{const {V}=await X.v(),c=await V.closed();arm(X);const a=await V.seq([...Q,[400,'auto']]);X.S.plan=()=>null;await sleep(3000);const r=await X.rep(V,a,2),u=await V.ui();X.ok('пауза снимает ожидание: 0 GET за 3 с, график прежний',quiet0(r)===0&&/^Пауза/.test(u.feed)&&u.auto==='Включить рынок'&&await V.closed()===c,u.feed)});
add('P-restart',async X=>{const {V}=await X.v();arm(X);const a=await V.seq([...Q,[400,'auto'],[500,'auto']]);X.S.plan=()=>null;await sleep(1300);const r=await X.rep(V,a,2),f=r.F.filter(x=>x.t>r.z+1),u=await V.ui();X.ok('явный старт в окне не сокращает его: один цикл после 1 с',f.length===2&&f[0].t-r.z>=1000&&await live(V),f.map(x=>r1(x.t-r.z)));X.fact('после старта показан',{head:u.head,ожидался:'5m был выбран до паузы'});
 X.S.plan=()=>null;await V.click('#swAuto');await sleep(1200);const n=X.S.log.length,b=await V.seq([[0,'auto']]);await sleep(400);const t=(await V.P()).filter(x=>x.k==='fetch').at(-2);X.ok('одиночный явный старт вне окна — сразу',X.S.log.length===n+2&&t.t-b[0].t<20,r1(t.t-b[0].t))});
add('P-archive',async X=>{const {V}=await X.v();arm(X);const a=await V.seq([...Q,[400,'archive']]);X.S.plan=()=>null;await sleep(3000);const r=await X.rep(V,a,2),u=await V.ui();X.ok('архив снимает ожидание: 0 GET за 3 с, подпись архива',quiet0(r)===0&&/Архив BTC/.test(u.feed)&&!u.price&&!u.open,u.feed)});
async function hide(B,V){const {windowId}=await B.send('Browser.getWindowForTarget',{targetId:V.targetId});const {targetId}=await B.send('Target.createTarget',{url:'about:blank',windowId});await B.send('Target.activateTarget',{targetId:V.targetId});return ()=>B.send('Target.activateTarget',{targetId})}
add('P-hide',async X=>{const {B,V}=await X.v(),away=await hide(B,V);await X.until(async()=>!await V.hidden()&&await live(V),6000);arm(X);let a=await V.seq(Q);await away();await X.until(()=>V.hidden(),800);const th=await V.js('performance.timeOrigin+performance.now()');X.S.plan=()=>null;await sleep(3000);let r=await X.rep(V,a,2);X.fact('скрыта через, мс после второй отмены',r1(th-r.z));
 X.ok('скрытие снимает ожидание: 0 GET за 3 с',th-r.z<1000&&await V.hidden()&&quiet0(r)===0,quiet0(r));const n=X.S.log.length;await B.send('Target.activateTarget',{targetId:V.targetId});await sleep(900);const u=await V.ui();X.ok('возврат: один цикл, последний выбор 5m',X.S.log.length===n+2&&/· 5/.test(u.head)&&await live(V),u.head);
 arm(X);a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'15m']]);await away();await X.until(()=>V.hidden(),500);await B.send('Target.activateTarget',{targetId:V.targetId});await X.until(async()=>!await V.hidden(),500);const tb=await V.js('performance.timeOrigin+performance.now()');X.S.plan=()=>null;await sleep(1400);r=await X.rep(V,a,2);const f=r.F.filter(x=>x.t>r.z+1);
 X.fact('ушла и вернулась за, мс',r1(tb-r.z));X.ok('скрытие и возврат внутри окна его не сокращают, итог 15m',tb-r.z<1000&&f.length===2&&f[0].t-r.z>=1000&&/· 15/.test((await V.ui()).head)&&await live(V),f.map(x=>r1(x.t-r.z)))});
add('P-hide-oneshot',async X=>{const {B,V}=await X.v(),away=await hide(B,V);await X.until(async()=>!await V.hidden()&&await live(V),6000);await V.click('#swAuto');await sleep(1200);arm(X);const a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'refresh']]);await away();await X.until(()=>V.hidden(),800);X.S.plan=()=>null;await sleep(2000);await B.send('Target.activateTarget',{targetId:V.targetId});await sleep(1500);const r=await X.rep(V,a,2),u=await V.ui();X.ok('ожидавший разовый снимок снят скрытием, при возврате 0 GET',quiet0(r)===0&&/Пауза · вкладка скрыта/.test(u.feed),u.feed)});
add('P-peer',async X=>{const B=await X.open(),W=await B.mk('W'),V=await B.mk('V');await sleep(200);const c=await V.closed();X.S.plan=g=>g.tab==='W'?vis(429,'130'):g.p==='time'?{delay:2500,add:50}:null;const s=V.seq(Q);await sleep(330);const w=await W.seq([[0,'refresh']]),a=await s;X.S.plan=()=>null;await sleep(3000);const r=await X.rep(V,a,2),u=await V.ui(),d=r.P.find(x=>x.k==='dom'&&x.t>w[0].t&&/общая пауза/.test(x.feed));
 X.fact('общая пауза показана, мс после второй отмены V',r1(d?.t-r.z));X.ok('отказ соседа во время ожидания: V остановлена до конца окна, 0 GET, график прежний',!!d&&d.t>r.z&&d.t-r.z<1000&&quiet0(r)===0&&/общая пауза/.test(u.feed)&&await V.closed()===c,u.feed)});
add('P-radar-same-doc',async X=>{const {V}=await X.v();X.S.plan=g=>g.p==='exchangeInfo'?vis(429,'130'):g.p==='time'?{delay:2500}:null;const a=await V.seq([...Q,[300,'run']]);await sleep(3000);const r=await X.rep(V,a,2),u=await V.ui(),k=r.F.filter(x=>x.t>r.z+1);X.ok('отказ радару на той же странице: ожидавший график GET не послал',k.every(x=>x.t<r.z+400)&&!k.some(x=>x.p==='klines')&&/общ|Связь|Нет свежих/.test(u.feed),r.js);X.fact('UI',{feed:u.feed,status:u.status})});

// Разовый снимок при выключенном рынке.
add('M-single',async X=>{const {V}=await X.v();await V.click('#swAuto');await sleep(1200);const a=await V.seq([[0,'refresh']]);await sleep(500);let r=await X.rep(V,a,0),u=await V.ui();X.ok('одиночный «Обновить»: сразу 2 GET, снимок разовый, цены нет',r.F.length===2&&r.F[0].t-r.z<20&&/Разовый снимок/.test(u.feed)&&!u.price,r.js);const n=X.S.log.length;await sleep(11500);X.ok('цикл не начался',X.S.log.length===n);
 X.S.plan=slow('klines');const b=await V.seq([0,100,200,300,400,500].map(t=>[t,'refresh']));X.S.plan=()=>null;await sleep(1500);r=await X.rep(V,b,2);burst(X,r,b,'klines','BTCUSDT:15m','серия: ');u=await V.ui();X.ok('серия: итог — разовый снимок',/Разовый снимок/.test(u.feed),u.feed)});
// Ожидание отменено показом из кэша: что остаётся в строке состояния.
add('M-cached-note',async X=>{const {V}=await X.v();await V.frame('5m');await X.until(async()=>/· 5/.test((await V.ui()).head)&&await live(V),3000);await V.frame('15m');await X.until(async()=>/· 15/.test((await V.ui()).head)&&await live(V),3000);await V.click('#swAuto');await sleep(1200);arm(X);const a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'refresh'],[500,'5m']]);X.S.plan=()=>null;await sleep(4000);const r=await X.rep(V,a,2),u=await V.ui();
 X.ok('показ из кэша снял ожидание: 0 GET за 4 с',quiet0(r)===0&&/· 5/.test(u.head));X.ok('строка состояния не сообщает о паузе, которой уже нет',!/короткая пауза/.test(u.feed),{head:u.head,feed:u.feed,status:u.status})});

// Отказ, который страница увидела: окно не сокращает срок.
for(const [k,mk,sec] of [['503-hidden',()=>hid(503),20],['503-visible-30',()=>vis(503,'30'),30],['429-130',()=>vis(429,'130'),130]])add('R-'+k,async X=>{const {V}=await X.v();arm(X);let a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'refresh'],[300,'refresh']]);X.S.plan=()=>mk();await sleep(1100);X.S.plan=()=>null;const g=X.S.log.findLast(x=>x.status>=400&&x.sent),e=(await V.P()).find(x=>x.k==='fetch'&&x.js>=400);X.ok('отказ получен GET после окна и виден JS',!!g&&!!e,e?.js);
 const n=X.S.log.length,at=s=>sleep(Math.max(0,g.sent+s*1000-wall()));for(const s of [1,Math.min(9,sec-4),sec-3]){await at(s);await V.seq([[0,'refresh'],[60,'5m'],[120,'1m'],[180,'auto'],[240,'auto'],[300,'refresh'],[360,'15m']])}X.ok('три серии до срока: 0 GET',X.S.log.length===n,X.S.log.length-n);X.fact('UI до срока',{feed:(await V.ui()).feed,status:(await V.ui()).status});
 await at(sec+1.5);if(!await live(V)){const u=await V.ui();if(u.auto==='Включить рынок')await V.click('#swAuto')}await X.until(()=>live(V),3000);const x=X.S.log[n];X.ok('следующий GET не раньше срока, цена вернулась',!!x&&x.w-g.sent>=sec*1000-5&&await live(V),x&&r1((x.w-g.sent)/1000))});

// Отказ отправлен сервером на запрос, который страница уже прервала. Контроль — те же ответы без нажатий.
const every=(ms,sec,a='refresh')=>Array.from({length:Math.round(sec*1000/ms)},(_,i)=>[i*ms,a]);
for(const [k,mk,rtt,l] of [['one',()=>vis(429,'130'),150,[[0,'refresh']]],['two',()=>vis(429,'130'),150,[[0,'refresh'],[100,'refresh']]],['429-100ms',()=>vis(429,'130'),150,every(100,6)],['429-300ms',()=>vis(429,'130'),400,every(300,6)],['503-100ms',()=>hid(503),150,every(100,6)]])add('N-lost-'+k,async X=>{
 const {V}=await X.v();X.S.plan=()=>({...mk(),delay:rtt});const a=await V.seq(l);await sleep(2000);const q=await X.rep(V,a,0),e=q.F.find(x=>x.js>=400),first=q.G[0].w-q.z+rtt;
 X.fact('ответ сервера через '+rtt+' мс, нажатий '+l.length,{GETсервер:q.G.length,прерваноДоОтвета:q.G.filter(x=>x.aborted).length,отказовУвиделJS:q.F.filter(x=>x.js>=400).length,первыйВидимыйОтказМс:r1(e?.end-q.z),последнийGETмс:r1(q.G.at(-1).w-q.z),записейПаузы:Object.keys(await V.store()).length});
 X.ok('после срока первого отказа (≈'+Math.round(first)+' мс) новых GET нет',!q.G.some(x=>x.w-q.z>first+5),q.G.filter(x=>x.w-q.z>first+5).length)});
// Скорость при непрерывных нажатиях.
for(const [k,plan] of [['time',slow('time')],['klines',slow('klines')],['fast',()=>null]])add('S-'+k,async X=>{const {V}=await X.v();X.S.plan=plan;const a=await V.seq(every(50,6));X.S.plan=()=>null;const r=await X.rep(V,a,0),T=r.F.filter(x=>x.p==='time');let m=0;for(const x of r.G)m=Math.max(m,r.G.filter(y=>y.w>=x.w&&y.w<x.w+1000).length);
 X.fact('120 нажатий за 6 с',{загрузок:T.length,GETjs:r.F.length,GETсервер:r.G.length,прервано:r.G.filter(x=>x.aborted).length,максGETзаСкользящую1с:m});await sleep(1600);X.ok('после остановки нажатий график живой',await live(V))});
add('S-reload',async X=>{const {B,V}=await X.v();const n=X.S.log.length;X.S.plan=slow('time');for(let i=0;i<8;i++){await B.send('Page.reload',{},V.s);await X.until(()=>V.js("document.readyState==='complete'").catch(()=>0),3000);await sleep(60)}X.fact('8 перезагрузок страницы: GET',X.S.log.length-n)});
(async()=>{const t=Date.now(),q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 await Promise.all(Array.from({length:+process.env.LANES||3},async(_,i)=>{await sleep(i*900);while(q.length)await run(...q.shift())}));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));const c=Object.values(out).flatMap(r=>r.checks),k=s=>c.filter(x=>x[0]===s).length;
 console.log('ИТОГ случаев '+Object.keys(out).length+' PASS '+k('PASS')+' FAIL '+k('FAIL')+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с');process.exit()})();
```
