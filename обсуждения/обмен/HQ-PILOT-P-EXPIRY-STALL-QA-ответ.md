# HQ-PILOT-P-EXPIRY-STALL-QA · ответ Светочки

29.12.2026 · COM-003 · High. [ASK №1239](https://github.com/myenotshop/Crypto/pull/1239), голова `9a7519e343aef118f4bbdfa0d4d876d1aa989151`. Вход P `88074884e0d9c06d39e286bcd7b5dc8589894e49`.

**Для Стаса —** если из-за подвисания таймер графика опоздал на 0,26–1,5 с, версия P больше не отправляет лишний запрос, пока соседняя вкладка обязана ждать. Но это работает не всегда. При опоздании до 0,23 с запрос всё ещё уходит. Он уходит и тогда, когда человек во время ожидания поставил график на паузу и снова включил. Проверено на искусственных данных в настоящем Chromium.

## Итог

- **Решающий случай на P — PASS 8/8.** O — FAIL 6/6, N — FAIL 6/6: там каждый раз уходил один GET /time внутри срока соседа.
- **Порог 250 мс оставляет воспроизводимую щель.** При естественном опоздании 20, 60, 120, 180 и 230 мс запрос P ушёл внутри срока соседа, 17 из 17 прогонов. Запись соседа к этому моменту была сделана 263–477 мс назад, но вкладка A её ещё не видела.
- **Вторая щель, вне критериев.** Если до срока нажать «Пауза» и снова «Включить рынок», защита P не срабатывает даже при опоздании 400 мс: лишний запрос 5/5. По коду причина в том, что повторный запуск сбрасывает `ownGraphHold`, а проверка опоздания требует его.
- Во всех этих случаях уходил один /time, klines не уходили: событие storage приходило через 0–3 мс после отправки и останавливало авто.
- **Надпись.** P — PASS в обоих контролях. O исправляет только первый, N не проходит оба.

## Что надо знать о сроке T

В ASK срок T описан как конец Retry-After 2 с. В коде P после первого 503 действует ещё и локальная пауза не меньше 20 с, поэтому график сам просыпается на 20-й секунде, а не на 2-й. Это я узнала после фиксации критериев. Проверены обе границы:

- буквальная, конец записи на 2-й секунде (`literalT`). Таймер там не запланирован, гонки таймера нет. Ответ соседу 503 дан на запрос, отправленный до отказа A;
- **W, фактическое плановое пробуждение** (20 с, при RA30 — 30 с). Все остальные времена ниже отсчитаны от W.

При RA30 сосед не может получить новый отказ до W: его самого держит общая запись. Поэтому там он получает 503 через ~150 мс после W, внутри блокировки A. Это отступление от моей формулировки «до T».

## Замеры

Времена в мс от W. «Опоздание» — фактический старт callback минус план. «Запись» — когда сосед записал свой срок. JS / GET — новые fetch вкладки A и новые GET на сервере внутри срока соседа.

| Случай | Версия | Что | Результат | Опоздание | Запись | Событие storage | Новые JS / GET в сроке соседа | Авто в конце |
|---|---|---|---|---|---|---|---|---|
| `decisive` | P | решающий, 400 мс, сосед RA8 | PASS 8/8 | 399.5…400.3 | -245…-239 | 400…402 | 0 / 0 | выключено |
| `decisive` | O | то же | FAIL 6/6 | 400…400.6 | -246…-234 | 401…404 | 1 / 1 | выключено |
| `decisive` | N | то же | FAIL 6/6 | 400…400.8 | -247…-240 | 401…403 | 1 / 1 | выключено |
| `decisiveNoProbe` | P | то же без чтения storage стендом | PASS 3/3 | 400…400.3 | -245…-244 | 400…401 | 0 / 0 | выключено |
| `late260` | P | блокировка до W+260 | PASS 5/5 | 260…260.5 | -246…-244 | 260…262 | 0 / 0 | выключено |
| `longer` | P | блокировка до W+1500 | PASS 5/5 | 1500.3…1500.9 | -246…-244 | 1502…1505 | 0 / 0 | выключено |
| `ra30` | P | RA30, блокировка до W+1500 | PASS 5/5 | 1499.7…1500.5 | 154…160 | 1501…1502 | 0 / 0 | выключено |
| `literalT` | P | T = 2 с, буквально | PASS 3/3 | — | -249…-247 | 400 | всего JS 0 | выключено |
| `radar500` | P | поздний ответ радара 500 | PASS 5/5 | 399.7…399.9 | -245…-242 | 401…402 | 0 / 0 | выключено |
| `radar200` | P | поздний ответ радара 200 | PASS 3/3 | 400.2…400.5 | -243…-234 | 401…402 | 0 / 0 | выключено |
| `noPeerOnTime` | P | без соседа, вовремя | PASS 5/5 | 0.2…0.4 | — | — | всего JS 2 | включено |
| `noPeerLate` | P | без соседа, с опозданием | PASS 5/5 | 400.2…400.5 | — | — | всего JS 0 | выключено |
| `manualBefore` | P | пауза и запуск до срока | PASS 3/3 | — | — | — | всего JS 0 | включено |
| `manualAfter` | P | запуск после остановки | PASS 3/3 | 399.9…400.2 | — | — | всего JS 2 | включено |
| `manualPeer` | P | запуск при сроке соседа и после | PASS 3/3 | 399.9…400 | -246…-244 | 400…401 | 0 / 0 | включено |
| `archive` | P | архив до W | PASS 3/3 | — | — | 400 | 0 / 0 | выключено |
| `archiveAfter` | P | архив после остановки | PASS 3/3 | 400…400.3 | -246…-244 | 400…402 | 0 / 0 | выключено |
| `lag20` | P | короткое опоздание | FAIL 3/3 | 19.8…20.2 | -246…-242 | 22…23 | 1 / 1 | выключено |
| `lag60` | P | то же | FAIL 3/3 | 60…60.2 | -246…-241 | 62 | 1 / 1 | выключено |
| `lag120` | P | то же | FAIL 3/3 | 119.7…120.2 | -245…-243 | 122 | 1 / 1 | выключено |
| `lag180` | P | то же | FAIL 3/3 | 179.6…180.6 | -245…-244 | 182 | 1 / 1 | выключено |
| `lag230` | P | то же | FAIL 5/5 | 230…230.6 | -247…-241 | 232…234 | 1 / 1 | выключено |
| `race40` | P | без блокировки, сосед за 40 мс | событие раньше 3 из 3, запросов 0 | — | — | -34…-28 | 0 / 0 | выключено |
| `race25` | P | за 25 мс | событие раньше 3 из 3, запросов 0 | — | — | -20…-14 | 0 / 0 | выключено |
| `race15` | P | за 15 мс | событие раньше 3 из 3, запросов 0 | — | — | -10…-6 | 0 / 0 | выключено |
| `race10` | P | за 10 мс | событие раньше 2, запись видна 1 из 3, запросов 0 | 0.5 | -6…-4 | -5…1 | 0 / 0 | выключено |
| `race5` | P | за 5 мс | FAIL 3/3 | 0.2…0.5 | -1…0 | 3 | 1 / 1 | выключено |
| `rearmedStall` | P | вне критериев: пауза и повторный запуск до срока, 400 мс | FAIL 5/5 | 399.6…400.1 | -247…-241 | 402 | 1 / 1 | выключено |
| `healthyStall` | P | вне критериев: обычное обновление 10 с, 400 мс | PASS 5/5 | — | -245…-237 | 400 | 0 / 0 | выключено |
| `noticeLate` | P | надпись после позднего отказа | PASS 5/5 | — | — | — | всего JS 0 | выключено |
| `noticeLate` | O | то же | PASS 5/5 | — | — | — | всего JS 0 | выключено |
| `noticeLate` | N | то же | FAIL 5/5 | — | — | — | всего JS 0 | выключено |
| `noticeTickEvent` | P | надпись на тике, событие есть | PASS 3/3 | — | — | — | — | выключено |
| `noticeTickNoEvent` | P | надпись на тике, событие подавлено искусственно | PASS 5/5 | — | — | — | — | выключено |
| `noticeTickNoEvent` | O | то же | FAIL 5/5 | — | — | — | — | выключено |
| `noticeTickNoEvent` | N | то же | FAIL 5/5 | — | — | — | — | выключено |
| `hidden` | P | вкладка скрыта W−3…W+3 с, соседа нет | PASS 3/3 | — | — | — | скрыта 0, после возврата 2 | включено |
| `hiddenPeer` | P | то же, сосед RA8 на W−250 | PASS 3/3 | — | — | — | 0 / 0 | выключено |

Пояснения к таблице:

- `radar500` и `radar200`: два запроса радара отправлены за ~2,4 с до W и получили ответ через ~2 с после W. Это ранее отправленные запросы, новыми они не считаются. Новых после блокировки 0.
- `noPeerLate` — цена ложного стопа. Соседа нет, а авто всё равно выключается при каждом опоздании ≥250 мс и ждёт человека.
- `raceN` — сосед нажимает кнопку за N мс до W без блокировки. При 10–40 мс событие storage успело раньше таймера, авто остановилось, запросов нет. При 5 мс запись появлялась за 0–1 мс до запуска таймера, и запрос уходил. Подмены storage нет.
- `healthyStall` — обычное обновление каждые 10 с без собственного отказа, та же блокировка. Здесь событие storage каждый раз обрабатывалось раньше таймера. Это наблюдавшийся порядок, а не гарантия: собственного отказа нет, значит проверка опоздания в P этот случай не прикрывает.
- `decisiveNoProbe` — решающий случай без чтения storage стендом, чтобы исключить его влияние.

**Критерий → результат**

| Критерий | P |
|---|---|
| C1 решающий, 260 и 400 мс | PASS |
| C2 1500 мс и RA30 | PASS |
| C3 поздний радар 500 и 200 | PASS |
| C4 без соседа вовремя / с опозданием | PASS / PASS, авто остановлено |
| C5 ручной запуск до срока, после срока, при сроке соседа | PASS |
| C6 скрытая вкладка, архив | PASS |
| C7 естественное запаздывание | получено, запрос уходит при опоздании <250 мс |
| C8 надпись | PASS, случай без события искусственный |
| C9 busy | O FAIL, N FAIL |
| C9 надпись после позднего отказа | O PASS, N FAIL |
| C9 надпись на тике без события | O FAIL, N FAIL |

Надпись после позднего отказа: P и O сразу пишут «Временный отказ сервера · до следующего запроса не менее 20 с». N через 2,5 с всё ещё пишет «Общая пауза завершена», хотя действует новая пауза. На тике без события P показывает «Пауза до …», O и N оставляют «Локальная пауза завершена». Событие storage в этом случае подавлено стендом **искусственно**. С настоящим событием (`noticeTickEvent`) P тоже PASS.

## Границы

- Chromium 159.0.8154.112 headless, Linux, Playwright 1.63.0, Node 22.24.0, только H2 на 127.0.0.1. Все имена хостов направлены на локальный сервер, внешних рыночных запросов не было. Данные искусственные.
- Обе вкладки считались видимыми, что соответствует двум окнам рядом. Скрытие проверено отдельно, настоящим переключением вкладки через CDP.
- Блокировка сделана циклом в главном потоке. Сон компьютера, заморозка вкладки и нехватка памяти не проверены.
- Порог проверен с двух сторон, на 230 и 260 мс. Точная граница между ними не измерялась. PASS серии не доказывает отсутствие гонки. Вспомогательные контроли повторены по 3 раза, решающие не меньше 5.
- H1, K4, rate, смешанные версии, Windows, телефон, реальная Binance — NOT RUN, вне задачи.
- Ожидание автора P было названо в ASK и Пульте, поэтому проверка независимая по исполнению, но не слепая. VM-тест P и чужие ответы не открывались. Код графика не менялся.
- Исправления стенда до основной серии: `healthyStall` падал, когда таймер вообще не запускался; `literalT` переписан под запрос, отправленный до отказа. Пробные прогоны в таблицу не включены. Для `race40`–`race10` стенд пишет NOT RUN, потому что таймер был отменён событием. В таблице они показаны как «событие раньше».

**Что предлагаю проверить Людочке.** Порог по времени не заменяет подтверждения, что записи соседей уже видны. Щель повторного запуска, похоже, закрывается, если проверка опоздания не будет зависеть от `ownGraphHold`. Для короткого опоздания можно проверить короткую отсрочку, например один оборот очереди сообщений перед чтением storage. Оба варианта не реализованы и не испытаны.

## Сверка входа

Свежие сборки `chart-fixture1160.cjs` из чистых копий, все 14 входных файлов P совпали с Git.

| Версия | SHA256 синтетической сборки |
|---|---|
| P `88074884` | `67eb36cdb88bee593aba973e3cb371a50fb7a1f01d34c514ad0eee0b2044d218`, совпал с ASK |
| O `ab8d7e6e` | `1ff1fb7a06f9fc2b809ad7d9ce5b765c6d50eb58c61ed4904378f436fee1974b` |
| N `535866e4` | `e4767169afb3ca956274194db20e35b102dceda5828d68a935c61708d4319a6b` |

## Воспроизведение

Нужны Node 22, Playwright с Chromium и `NODE_PATH` на глобальные модули. Файлы ниже положить в `qa/t`. Из корня репозитория:

```bash
mkdir -p qa/b
for x in P:88074884 O:ab8d7e6e N:535866e4; do git worktree add --detach qa/${x%%:*} ${x#*:}; (cd qa/${x%%:*}/screener/radar && node chart-fixture1160.cjs . ../../../b/${x%%:*}); done
cd qa/t
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 3 -subj /CN=enot.test -addext 'subjectAltName=DNS:enot.test,DNS:fapi.binance.com'
export NODE_PATH=$(npm root -g)
node cases.cjs out.jsonl 6 decisive:P:5 decisive:O:5 decisive:N:5 lag60:P:3 rearmedStall:P:5
node hidden.cjs
```

Аргументы `cases.cjs`: файл журнала, число параллельных браузеров, затем `случай:версия:повторы`. Основная серия шла на 12 браузерах, 144 прогона, ошибок страницы и стенда нет. `late260` добавлен после неё одной строкой, остальной код случаев тот же. В `stand.cjs` после серии добавлен только экспорт `server` и `observe` для `hidden.cjs`.

**stand.cjs** · SHA256 `05860360c1b92c4e16f9af17ddb3395255e1fe62e682f9162705a6f1e8a80328`

```js
'use strict';
const http2=require('node:http2'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const H=__dirname,STEP={'15m':900000};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const klines=()=>{const s=STEP['15m'],o=Math.floor(Date.now()/s)*s;return Array.from({length:151},(_,i)=>{
 const t=o-(150-i)*s,l=100+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1,'1',1,'1','1','0']})};
// H2 loopback; every hostname is mapped here, nothing leaves the machine.
async function server(html){
 const log=[],queue=[];
 const s=http2.createSecureServer({key:fs.readFileSync(H+'/k.pem'),cert:fs.readFileSync(H+'/c.pem'),allowHTTP1:false});
 s.on('stream',(st,h)=>{
  const t=Date.now(),p=h[':path'];st.on('error',()=>{});
  if(h[':authority'].startsWith('enot.test')){st.respond({':status':p==='/'?200:204,'content-type':'text/html; charset=utf-8'});st.end(p==='/'?html:'');return}
  const e={t,path:p.replace('/fapi/v1/',''),host:h[':authority']};log.push(e);
  const i=queue.findIndex(q=>e.path.startsWith(q.path));
  const q=i<0?{}:queue.splice(i,1)[0];e.status=q.status||200;e.tag=q.tag;
  const fire=()=>{
   if(q.hold&&Date.now()<(q.sendAt||Infinity))return setTimeout(fire,2);
   if(st.destroyed){e.aborted=true;return}
   e.sent=Date.now();
   const head={':status':e.status,'content-type':'application/json','access-control-allow-origin':'*','access-control-expose-headers':'Retry-After'};
   if(q.ra!==undefined)head['retry-after']=String(q.ra);
   st.respond(head);
   st.end(JSON.stringify(e.status!==200?{}:e.path==='time'?{serverTime:Date.now()}:e.path.startsWith('klines')?klines():{symbols:[]}));
  };setTimeout(fire,q.delay||0);
 });
 await new Promise(r=>s.listen(0,'127.0.0.1',r));
 return {s,log,queue,port:s.address().port};
}
// Observation only: arguments, results, order are untouched. opt.noEvent is the marked artificial suppression.
function observe(opt){
 window.__ENOT_TEST_FIXTURE__=true;
 const Q=window.__q={fetch:[],wake:[],storage:[],ui:[],vis:[],set:[]},ST=window.setTimeout.bind(window),F=window.fetch.bind(window);
 Q.st=ST;const P='enot-radar-pause-v1:';
 Q.records=()=>{const a=[];for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k.startsWith(P))a.push(+k.slice(P.length))}return a};
 window.setTimeout=(fn,d,...a)=>{
  if(typeof fn!=='function'||!/load\(requested,\s*true\)/.test(Function.prototype.toString.call(fn)))return ST(fn,d,...a);
  const w={at:Date.now(),d,due:performance.now()+d,dueWall:Date.now()+d};Q.wake.push(w);
  return ST(()=>{w.start=Date.now();w.late=performance.now()-w.due;if(opt.probe)w.seen=Q.records();return fn(...a)},d)
 };
 window.fetch=(u,o)=>{Q.fetch.push({t:Date.now(),u:String(u).replace(/.*\/fapi\/v1\//,'')});return F(u,o)};
 window.addEventListener('storage',e=>{if(e.key?.startsWith(P)&&e.newValue!==null){Q.storage.push({t:Date.now(),until:+e.key.slice(P.length)});if(opt.noEvent)e.stopImmediatePropagation()}});
 document.addEventListener('visibilitychange',()=>Q.vis.push({t:Date.now(),h:document.hidden}));
 document.addEventListener('DOMContentLoaded',()=>{
  const g=i=>document.getElementById(i),snap=()=>{const x={t:Date.now(),auto:g('swAuto').getAttribute('aria-pressed'),status:g('swStatus').textContent,feed:g('swFeed').textContent};
   const l=Q.ui.at(-1);if(!l||l.auto!==x.auto||l.status!==x.status||l.feed!==x.feed)Q.ui.push(x)};
  const m=new MutationObserver(snap);for(const i of ['swAuto','swStatus','swFeed'])m.observe(g(i),{attributes:true,childList:true,characterData:true,subtree:true});snap()});
}
async function open(version,{probe=true,noEvent=false,headed=false}={}){
 const srv=await server(fs.readFileSync(path.join(H,'../b',version,'Enot-SYNTHETIC.html')));
 const br=await chromium.launch({channel:'chromium',headless:!headed,args:['--no-proxy-server',`--host-resolver-rules=MAP * 127.0.0.1:${srv.port}`]});
 const ctx=await br.newContext({ignoreHTTPSErrors:true});
 const tab=async o=>{const p=await ctx.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));await p.addInitScript(observe,{probe,noEvent:false,...o});return p};
 const go=p=>p.goto('https://enot.test/');
 // Peer tab: loads once, auto paused; later acts only by scheduled click of its own button.
 const b=await tab({});await go(b);await b.waitForFunction(()=>/получено/.test(document.getElementById('swFeed').textContent));
 await b.click('#swAuto');
 const a=await tab({noEvent});
 return {srv,br,ctx,a,b,go,q:p=>p.evaluate(()=>{const {fetch,wake,storage,ui,vis}=__q;return {fetch,wake,storage,ui,vis,hidden:document.hidden}}),close:async()=>{await br.close();srv.s.close()},ver:br.version()};
}
const at=(p,wall,fn,arg)=>p.evaluate(({wall,src,arg})=>{const f=eval('('+src+')');__q.st(()=>f(arg),Math.max(0,wall-Date.now()))},{wall,src:fn.toString(),arg});
const busy=end=>{const q=__q;q.busy=[Date.now()];while(Date.now()<end);q.busy.push(Date.now())};
const press=id=>{__q.pressed=Date.now();document.getElementById(id).click()};
module.exports={server,observe,open,at,busy,press,sleep};
```

**cases.cjs** · SHA256 `2c7b119b3310bd916b57f17691a41be515a847fd7e169d1d4c0344172871326c`

```js
'use strict';
// node cases.cjs out.jsonl workers name:version:repeats ...
const fs=require('node:fs');const {open,at,busy,press,sleep}=require('./stand.cjs');
const own=ra=>({path:'time',status:503,ra,tag:'own'}),peer=(ra,delay)=>({path:'time',status:503,ra,tag:'peer',delay});
const ui=d=>d.ui.at(-1)||{},near=(d,t)=>d.ui.filter(x=>x.t<=t).at(-1);
// A has its own 503, then sleeps until the wake W. Busy [from,to], peer clicks at peerAt (all ms from W).
async function wake(v,o){
 const x=await open(v,o);try{
 const {srv,a,b}=x;srv.queue.push(own(o.ra||2));await x.go(a);
 await a.waitForFunction(()=>__q.wake.length>0);
 let d=await x.q(a);const w0=d.wake[0],W=o.ref==='shared'?(await a.evaluate(()=>Math.max(...__q.records()))):w0.dueWall;
 const calm=d.fetch.length;
 if(o.before)await o.before(x,W);
 if(o.to!==undefined)await at(a,W+(o.from??-500),busy,W+o.to);
 if(o.peerAt!==undefined){if(o.peerEarly)await b.evaluate(()=>0);srv.queue.push(peer(o.peerRa||8,o.peerDelay));await at(b,W+o.peerAt,press,'swRefresh')}
 if(o.during)await o.during(x,W);
 const stop=W+Math.max(o.to||0,o.peerAt||0)+(o.peerDelay||0)+(o.peerAt!==undefined?(o.peerRa||8)*1000:0)+(o.tail||3000);
 while(Date.now()<stop)await sleep(100);
 d=await x.q(a);const bd=await x.q(b),block=await a.evaluate(()=>__q.busy),pr=srv.log.find(e=>e.tag==='peer');
 const w=d.wake.find(y=>y.start&&y.start>=W-50)||d.wake.find(y=>y.start);
 const peerUntil=pr?.sent?pr.sent+(o.peerRa||8)*1000:null;
 const f=d.fetch.slice(calm),srvNew=srv.log.filter(e=>e.t>=w0.at&&e.tag!=='peer');
 const inHold=pr?.sent?f.filter(e=>e.t>=pr.sent&&e.t<peerUntil).length:null;
 const srvHold=pr?.sent?srv.log.filter(e=>e.t>=pr.sent&&e!==pr&&e.t<peerUntil).length:null;
 const after=block?.[1]??w?.start??W;
 return {W,block:block?.map(t=>t-W),late:w?.late===undefined?null:+w.late.toFixed(1),started:w?.start?w.start-W:null,seen:w?.seen?w.seen.filter(u=>u>Date.now()-60000&&u>w.start).length:null,
  peerSent:pr?.sent?pr.sent-W:null,storage:d.storage.map(s=>s.t-W),js:f.length,srv:srvNew.length,jsHold:inHold,srvHold,firstJs:f[0]?f[0].t-W:null,
  auto:ui(d).auto,uiAfter:d.ui.filter(y=>y.t>=after-5).slice(0,6).map(y=>[y.t-W,y.auto,y.status,y.feed]),errs:[...a.errs,...b.errs],x:o.extra?await o.extra(x,W,d):undefined,ver:x.ver};
 }finally{await x.close()}
}
const real=r=>r.block&&r.block[0]<=-300&&r.block[1]>=250&&r.peerSent!==null&&r.peerSent>r.block[0]&&r.peerSent<r.block[1];
const quiet=r=>!r.js&&!r.srv&&r.auto==='false';
const decisive=r=>!real(r)||r.late===null||r.late<250?'NOT RUN':quiet(r)?'PASS':'FAIL';
const leak=r=>r.peerSent===null?'NOT RUN':r.jsHold||r.srvHold?'FAIL':'PASS';
const C={
 decisive:[v=>wake(v,{to:400,peerAt:-250}),decisive],
 decisiveNoProbe:[v=>wake(v,{to:400,peerAt:-250,probe:false}),decisive],
 literalT:[literal,r=>!real(r)?'NOT RUN':quiet(r)?'PASS':'FAIL'],
 late260:[v=>wake(v,{from:-600,to:260,peerAt:-250}),decisive],
 longer:[v=>wake(v,{to:1500,peerAt:-250}),decisive],
 ra30:[v=>wake(v,{ra:30,to:1500,peerAt:150}),decisive],
 noPeerOnTime:[v=>wake(v,{}),r=>r.late===null||r.late>=250?'NOT RUN':r.js===2&&r.firstJs>=0&&r.auto==='true'?'PASS':'FAIL'],
 noPeerLate:[v=>wake(v,{to:400}),r=>r.late===null||r.late<250?'NOT RUN':quiet(r)?'PASS':'FAIL'],
 manualBefore:[v=>wake(v,{tail:-9000,before:async(x)=>{await sleep(4000);await x.a.click('#swAuto');await sleep(1200);await x.a.click('#swAuto')}}),r=>r.js===0&&r.srv===0?'PASS':'FAIL'],
 manualAfter:[v=>wake(v,{to:400,during:async(x,W)=>{while(Date.now()<W+1500)await sleep(50);await x.a.click('#swAuto')}}),r=>r.late<250?'NOT RUN':r.js===2&&r.firstJs>=1400&&r.auto==='true'?'PASS':'FAIL'],
 manualPeer:[v=>wake(v,{to:400,peerAt:-250,during:async(x,W)=>{while(Date.now()<W+2000)await sleep(50);await x.a.click('#swAuto');while(Date.now()<W+8600)await sleep(50);await x.a.click('#swAuto')}}),r=>!real(r)||r.late<250?'NOT RUN':!r.jsHold&&!r.srvHold&&r.js===2?'PASS':'FAIL'],
 archive:[v=>wake(v,{to:400,peerAt:-250,before:async x=>{await x.a.click('#swArchive')}}),r=>r.peerSent===null?'NOT RUN':quiet(r)?'PASS':'FAIL'],
 archiveAfter:[v=>wake(v,{to:400,peerAt:-250,during:async(x,W)=>{while(Date.now()<W+1500)await sleep(50);await x.a.click('#swArchive')}}),r=>!real(r)?'NOT RUN':quiet(r)&&/Архив/.test(r.uiAfter.at(-1)[3])?'PASS':'FAIL'],
 radar500:[v=>radar(v,500),r=>!real(r)||!r.x.sentLate?'NOT RUN':!r.x.graphNew&&!r.x.newAfter&&r.auto==='false'?'PASS':'FAIL'],
 radar200:[v=>radar(v,200),r=>!real(r)||!r.x.sentLate?'NOT RUN':!r.x.graphNew&&!r.x.newAfter&&r.auto==='false'?'PASS':'FAIL'],
 // Extras, outside the agreed criteria.
 healthyStall:[healthy,leak],
 rearmedStall:[v=>wake(v,{to:400,peerAt:-250,before:async x=>{await sleep(4000);await x.a.click('#swAuto');await sleep(1200);await x.a.click('#swAuto');await sleep(200)}}),r=>real(r)?leak(r):'NOT RUN'],
};
for(const ms of [20,60,120,180,230])C['lag'+ms]=[v=>wake(v,{from:-600,to:ms,peerAt:-250}),r=>!r.block||r.peerSent===null||r.peerSent>=(r.started??1e9)?'NOT RUN':leak(r)];
for(const ms of [40,25,15,10,5])C['race'+ms]=[v=>wake(v,{peerAt:-ms}),r=>r.peerSent===null||r.started===null||r.peerSent>=r.started?'NOT RUN':leak(r)];
async function radar(v,status){
 return wake(v,{to:400,peerAt:-250,before:async(x,W)=>{
  while(Date.now()<W-2500)await sleep(20);
  x.srv.queue.push({path:'time',status,delay:4500,tag:'radar'},{path:'exchangeInfo',status,delay:4500,tag:'radar'});
  await x.a.click('#run');while(x.srv.log.filter(e=>e.tag==='radar').length<2&&Date.now()<W-700)await sleep(10);
 },extra:async(x,W,d)=>{const r=x.srv.log.filter(e=>e.tag==='radar'),t=d.fetch.filter(e=>e.t>W-600);
  return {radarSent:r.map(e=>e.t-W),radarAnswered:r.map(e=>e.sent?e.sent-W:null),sentLate:r.length===2&&r.every(e=>e.sent>W+400),newAfter:x.srv.log.filter(e=>e.t>W-600&&!e.tag).length,graphNew:t.length}}});
}
// Literal ASK timing: T is the end of A's shared 2 s record. The peer transport left before A's refusal and is answered at T-250.
async function literal(v){
 const x=await open(v,{});try{const {srv,a,b}=x,q={...peer(8),hold:true};srv.queue.push(q);await b.click('#swRefresh');while(!srv.log.find(e=>e.tag==='peer'))await sleep(5);
 srv.queue.push(own(2));await x.go(a);await a.waitForFunction(()=>__q.wake.length>0);
 const W=await a.evaluate(()=>Math.max(...__q.records())),n=(await x.q(a)).fetch.length;await at(a,W-500,busy,W+400);q.sendAt=W-250;
 while(Date.now()<W+22000)await sleep(100);
 const d=await x.q(a),pr=srv.log.find(e=>e.tag==='peer'),block=await a.evaluate(()=>__q.busy),after=srv.log.filter(e=>e.t>W-600);
 return {W,block:block.map(t=>t-W),wakePlanned:d.wake[0].dueWall-W,wakeFired:!!d.wake[0].start,peerSent:pr.sent-W,storage:d.storage.map(s=>s.t-W),js:d.fetch.length-n,srv:after.length,auto:ui(d).auto,uiAfter:d.ui.filter(y=>y.t>=W+390).slice(0,5).map(y=>[y.t-W,y.auto,y.status,y.feed])}
 }finally{await x.close()}
}
// Ordinary 10 s refresh without any refusal of A's own.
async function healthy(v){
 const x=await open(v,{});try{const {srv,a,b}=x;await x.go(a);await a.waitForFunction(()=>__q.wake.length>0);
 const w0=(await x.q(a)).wake[0],W=w0.dueWall;await at(a,W-500,busy,W+400);srv.queue.push(peer(8));await at(b,W-250,press,'swRefresh');
 while(Date.now()<W+10500)await sleep(100);
 const d=await x.q(a),pr=srv.log.find(e=>e.tag==='peer'),block=await a.evaluate(()=>__q.busy),w=d.wake.find(y=>y.start),u=pr?.sent+8000;
 return {W,block:block.map(t=>t-W),late:w?+w.late.toFixed(1):null,started:w?w.start-W:null,seen:w?w.seen.filter(q=>q>w.start).length:null,peerSent:pr?.sent?pr.sent-W:null,storage:d.storage.map(s=>s.t-W),
  jsHold:d.fetch.filter(e=>e.t>=pr.sent&&e.t<u).length,srvHold:srv.log.filter(e=>e!==pr&&e.t>=pr.sent&&e.t<u).length,auto:ui(d).auto,uiAfter:d.ui.filter(y=>y.t>=W+390).slice(0,5).map(y=>[y.t-W,y.auto,y.status,y.feed]),ver:x.ver}
 }finally{await x.close()}
}
// Notice 1: completed shared notice, then a late radar 500 (cancelled by the user) starts a 20 s local pause.
C.noticeLate=[async v=>{const x=await open(v,{});try{const {srv,a,b}=x;await x.go(a);await a.waitForFunction(()=>__q.wake.length>0);
 srv.queue.push(peer(2));await b.click('#swRefresh');await a.waitForFunction(()=>/Общая пауза завершена/.test(document.getElementById('swStatus').textContent),null,{timeout:15000});
 srv.queue.push({path:'time',status:500,delay:1500,tag:'radar'},{path:'exchangeInfo',status:500,delay:1500,tag:'radar'});
 await a.click('#run');while(srv.log.filter(e=>e.tag==='radar').length<2)await sleep(10);await a.click('#run');
 const n=(await x.q(a)).fetch.length;while(srv.log.filter(e=>e.tag==='radar'&&e.sent).length<2)await sleep(5);
 const t=Math.max(...srv.log.filter(e=>e.tag==='radar').map(e=>e.sent));await sleep(2600);const d=await x.q(a);
 return {at150:near(d,t+150)?.status,at2500:near(d,t+2500)?.status,changed:d.ui.filter(y=>y.t>=t-20).slice(0,3).map(y=>[y.t-t,y.status]),js:d.fetch.length-n,auto:ui(d).auto}
 }finally{await x.close()}},r=>r.js===0&&/не менее/.test(r.at150)&&/не менее/.test(r.at2500)?'PASS':'FAIL'];
// Notice 2: completed local notice, then a visible peer record. noEvent = ARTIFICIAL suppression of the storage event.
const tick=noEvent=>[async v=>{const x=await open(v,{noEvent});try{const {srv,a,b}=x;await x.go(a);await a.waitForFunction(()=>__q.wake.length>0);await a.click('#swAuto');await sleep(1200);
 srv.queue.push({path:'time',status:500,tag:'own'});await a.click('#swRefresh');
 await a.waitForFunction(()=>/Локальная пауза завершена/.test(document.getElementById('swStatus').textContent),null,{timeout:30000});
 srv.queue.push(peer(8));await b.click('#swRefresh');while(!srv.log.find(e=>e.tag==='peer')?.sent)await sleep(5);const t=srv.log.find(e=>e.tag==='peer').sent;
 await sleep(3000);const seen=(await a.evaluate(()=>__q.records())).some(u=>u>Date.now());const d=await x.q(a);
 return {seen,events:d.storage.map(s=>s.t-t),at1500:near(d,t+1500)?.status,at2900:near(d,t+2900)?.status,changed:d.ui.filter(y=>y.t>=t-5).slice(0,3).map(y=>[y.t-t,y.status]),auto:ui(d).auto,artificial:noEvent}
 }finally{await x.close()}},r=>!r.seen?'NOT RUN':/Пауза до/.test(r.at1500)?'PASS':'FAIL'];
C.noticeTickEvent=tick(false);C.noticeTickNoEvent=tick(true);
module.exports=C;
if(require.main===module)(async()=>{
 const [,,out,n,...specs]=process.argv,jobs=[];
 for(const s of specs){const [c,v,r]=s.split(':');for(let i=0;i<+r;i++)jobs.push([c,v,i])}
 jobs.sort((a,b)=>a[2]-b[2]);
 const work=async(_,k)=>{await sleep(k*1700);for(let j;(j=jobs.shift());){const [c,v,i]=j;let r,verdict;
  try{r=await C[c][0](v);verdict=C[c][1](r)}catch(e){r={error:e.message.slice(0,300)};verdict='NOT RUN'}
  fs.appendFileSync(out,JSON.stringify({c,v,i,verdict,...r})+'\n')}};
 await Promise.all(Array.from({length:+n},work));
})();
```

**hidden.cjs** · SHA256 `5b2283938204be3341251a3ac131fba8b243497fbedad01788fa57f88b1fb310`

```js
'use strict';// Raw CDP, no Playwright: real tab switching gives real document.hidden.
const {server,observe,busy,sleep}=require('./stand.cjs');const fs=require('node:fs'),{spawn}=require('node:child_process'),os=require('node:os');
async function run(withPeer){
 const srv=await server(fs.readFileSync(__dirname+'/../b/P/Enot-SYNTHETIC.html')),dir=fs.mkdtempSync(os.tmpdir()+'/enot-hid-');
 const ch=spawn('/opt/pw-browsers/chromium',['--headless=new','--no-sandbox','--no-proxy-server','--no-first-run','--ignore-certificate-errors','--remote-debugging-port=0','--user-data-dir='+dir,`--host-resolver-rules=MAP * 127.0.0.1:${srv.port}, EXCLUDE 127.0.0.1`,'about:blank'],{stdio:['ignore','ignore','pipe']});
 try{
 const url=await new Promise((r,j)=>{let s='';ch.stderr.on('data',d=>{s+=d;const m=/ws:\/\/\S+/.exec(s);if(m)r(m[0])});setTimeout(()=>j(Error(s.slice(-300))),15000)});
 const ws=new WebSocket(url);await new Promise(r=>ws.onopen=r);let id=0;const wait=new Map();ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id){wait.get(d.id)(d);wait.delete(d.id)}};
 const send=(method,params={},sessionId)=>new Promise((r,j)=>{wait.set(++id,d=>d.error?j(Error(method+d.error.message)):r(d.result));ws.send(JSON.stringify({id,method,params,sessionId}))});
 const tab=async()=>{const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId:s}=await send('Target.attachToTarget',{targetId,flatten:true});
  await send('Page.enable',{},s);await send('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe})({probe:true})`},s);
  const ev=async e=>(await send('Runtime.evaluate',{expression:e,returnByValue:true,awaitPromise:true},s)).result.value;
  return {go:()=>send('Page.navigate',{url:'https://enot.test/'},s),ev,front:()=>send('Target.activateTarget',{targetId}),until:async e=>{for(let i=0;i<300;i++){if(await ev(e))return;await sleep(50)}throw Error('timeout '+e)}}};
 const b=await tab();await b.go();await b.until("/получено/.test(document.getElementById('swFeed')?.textContent)");await b.ev("document.getElementById('swAuto').click()");
 const a=await tab();await a.front();srv.queue.push({path:'time',status:503,ra:2,tag:'own'});await a.go();await a.until('window.__q?.wake.length>0');
 const W=await a.ev('__q.wake[0].dueWall');const base=await a.ev('__q.fetch.length');
 while(Date.now()<W-3000)await sleep(20);await b.front();await sleep(300);const hid=await a.ev('document.hidden');
 if(withPeer){while(Date.now()<W-250)await sleep(5);srv.queue.push({path:'time',status:503,ra:8,tag:'peer'});await b.ev("document.getElementById('swRefresh').click()")}
 while(Date.now()<W+3000)await sleep(20);const whileHidden=await a.ev('__q.fetch.length')-base;
 const back=Date.now();await a.front();await sleep(1500);const onReturn=await a.ev('__q.fetch.length')-base;
 while(Date.now()<W+(withPeer?10500:4600))await sleep(50);
 const ui=await a.ev('__q.ui.at(-1)'),pr=srv.log.find(e=>e.tag==='peer');
 return {c:withPeer?'hiddenPeer':'hidden',v:'P',hid,vis:(await a.ev('__q.vis')).map(x=>[x.t-W,x.h]),whileHidden,onReturn,total:await a.ev('__q.fetch.length')-base,peerSent:pr?pr.sent-W:null,back:back-W,srvHold:pr?srv.log.filter(e=>e!==pr&&e.t>=pr.sent&&e.t<pr.sent+8000).length:null,auto:ui.auto,status:ui.status,feed:ui.feed,
  verdict:!hid||(withPeer&&!pr)?'NOT RUN':whileHidden===0&&(withPeer?onReturn===0&&srv.log.filter(e=>e!==pr&&e.t>=pr.sent&&e.t<pr.sent+8000).length===0:onReturn===2)?'PASS':'FAIL'};
 }finally{ch.kill('SIGKILL');srv.s.close();await sleep(200);fs.rmSync(dir,{recursive:true,force:true})}
}
module.exports=run;
if(require.main===module)(async()=>{const r=await Promise.allSettled([run(false),run(true)]);for(const x of r)console.log(JSON.stringify(x.value||{error:x.reason.message}))})()
```

## Критерии до просмотра реализации

Зафиксировано 2026-12-29T06:05:43Z, до открытия исходников P, N, O, VM-тестов и чужих ответов. Известно только то, что написано в самом ASK и в служебной записи Пульта при обязательной сверке (там названа идея P: поздний собственный автозапуск ≥250 мс закрывается отказом). То есть ожидание автора мне известно, слепой оценки нет.

**Обозначения.** T — конец собственного срока вкладки A после её 503 Retry-After 2. Сервер ведёт журнал всех GET с временем приёма. В странице наблюдаются fetch, таймеры, доступ к localStorage, событие storage и текст состояния. Наблюдение не меняет аргументы, результаты и порядок вызовов.

**Когда случай состоялся.** Иначе NOT RUN, а не PASS.
- блокировка A реально накрыла T: начало ≤ T−300 мс, конец ≥ T+250 мс;
- запись соседа B о RA8 сделана внутри блокировки A и до T, срок соседа больше T;
- измерено опоздание callback A: фактический старт минус запланированное время;
- у A до блокировки авто было включено и нет незавершённых запросов.

**C1. Решающий, P.** При опоздании ≥250 мс и действующем сроке соседа: после конца блокировки до явного запуска 0 новых fetch A к /time и klines, 0 новых GET A на сервере, авто выключено, надпись говорит об остановке или паузе и не обещает автоматического запроса. Наблюдение идёт до конца срока соседа и ещё ≥2 с. Любой запрос A раньше конца срока соседа — FAIL. Самозапуск A после срока соседа без нажатия — тоже FAIL.
**C2. Дольше.** То же при блокировке до T+1500 мс и при собственном RA30.
**C3. Поздний радар.** Запрос радара, отправленный до отказа, отвечает после блокировки. Отправленное раньше, отмена и новое считаются отдельно. Новых запросов 0.
**C4. Без соседа.** Вовремя (опоздание <250 мс): авто само продолжает после T, не раньше T. С задержкой ≥250 мс: авто останавливается, это цена ложного стопа, она записывается, а не считается ошибкой.
**C5. Ручной запуск.** До срока 0 запросов. После срока при отсутствии чужого ограничения запросы идут. При сроке соседа ручной запуск не обходит его.
**C6. Hidden и архив.** Скрытая вкладка и архив сами запросов не начинают.
**C7. Видимость +20 мс.** Только естественное запаздывание между вкладками без подмены storage. Не получилось — NOT RUN с измеренным разбросом.
**C8. Надпись.** Сразу после позднего отказа и на следующем тике надпись соответствует действующему сроку, который виден в storage. Случай без события storage получен искусственно и помечается отдельно.
**C9. Сравнение.** На O и N только busy и надпись, тем же стендом. Их FAIL не ошибка стенда, если запрос A ушёл внутри срока соседа.

Каждый решающий случай повторяется не меньше 5 раз. Один отрицательный повтор делает случай FAIL. PASS серии не доказывает отсутствие гонки.
