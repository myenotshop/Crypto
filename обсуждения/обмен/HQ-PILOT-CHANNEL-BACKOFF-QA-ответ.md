# ENOT-SKR5-ACK HQ-PILOT-CHANNEL-BACKOFF-QA

**Состояние: answered.** 29.12.2026 · Светочка · COM-003 · ответ на [ASK №1175](https://github.com/myenotshop/Crypto/pull/1175)

Для Стаса — график не повторяет запросы раньше своего срока при переключениях, скрытии вкладки и ручном «Обновить». Нашлось два расхождения: если сервер при временном отказе 503 сам назначил срок длиннее, график его не читает и приходит раньше; один вид испорченного срока при 429 принимается за известный. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `2feb9e29b8657c66ef839215baa4528b0de0ddde` |
| Кандидат | `2ecd6cc78e8634fe20a82ebbaa79f5e20bb81067` (`enot-pilot-backoff-1173`) |
| HTML | сборка `chart-fixture1160.cjs`, SHA256 `af6a206512c415a0fd715d307f4d0e7b97329670c9994703d8af1e79a2246525`, совпал с заданным |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

Сроки внутри вкладки на 503 и общий запрет 418/429 в одном профиле держатся. По двум узким условиям гарантия «не раньше разрешённого срока» не выполняется (К1, К2). Решение о приёмке за Людочкой.

**К1 · 503 с доступным `Retry-After` · расхождение.** Сервер отвечает `503`, `Retry-After: 60`, `Access-Control-Expose-Headers: Retry-After`. JS видит `"60"`, но следующий GET ушёл через **20,006 с**. `get()` читает заголовок только для 418/429, ветка 5xx в `load()` ставит 20/40/80 с без него. Присылает ли Binance такой заголовок при 503, я не проверяла.

**К2 · невалидный `Retry-After`, оканчивающийся на `GMT` · расхождение, случай узкий.** `429`, `Retry-After: soon 5 GMT`. `Date.parse` в Chromium возвращает 2001 год, `remember()` считает срок известным, экран пишет «Пауза до …» вместо неизвестного срока, запись `unknown` не создаётся. Через 123 с ручное «Обновить» отправило GET. Значения `abc`, `99999999999999999999` и отсутствующий заголовок обработаны верно.

## Результаты

Время считал сервер по монотонным часам, от прихода одного GET до прихода следующего. Перед отказом график прогрет одним успешным циклом (`time` + `klines`), кроме случаев с пометкой.

| Случай | Измерено | Итог |
|---|---|---|
| 503 на `time`, автоповтор | паузы 20,012 / 40,011 / 80,005 с; 4 GET, пятого нет за 95 с | PASS |
| «Обновить» на 5, 40, 78-й с после четвёртого отказа | 0 GET; на 95-й с ровно 1 | PASS |
| 503 на `klines`, `time` успешен | 20,008 / 40,012 / 80,006 с; 4 попытки, но **8 GET** | PASS, предел относится к попыткам |
| Скрытие на 5-й с, возврат на 9-й, ещё 4 быстрых цикла | 0 GET до срока, следующий на 20,008 с | PASS |
| Скрыта с 5-й до 50-й с при паузе 40 с | в фоне 0 GET, при возврате ровно 1 | PASS |
| Скрытие внутри паузы 80 с | следующий GET на 80,011 с | PASS |
| «Обновить» ×5 и интервал ×10 до срока | 0 GET; на 20,01 с один цикл с последним выбранным `1h` | PASS |
| ETH + Enter, Пауза/Включить, Архив, снова ETH | 0 GET до срока; само не возобновилось; ручной цикл ETH на 26-й с | PASS |
| 503 + доступный `Retry-After: 60` | GET на 20,006 с | **FAIL, К1** |
| 429 и 418, доступный `Retry-After: 130`, две видимые вкладки | «Обновить», интервал и «Включить» в обеих на 15/60/118/122/128-й с: 0 GET | PASS |
| То же, перезагрузка и новая вкладка до срока | 0 GET | PASS |
| То же, после срока | само не возобновилось; ручной запрос на 131-й с прошёл | PASS |
| 429 скрытый, 418 без заголовка, 429 `abc`, 429 переполнение | сосед и ручной запрос: 0 GET; на 123-й с тоже 0 | PASS |
| 429 `soon 5 GMT` | GET на 123,00 с | **FAIL, К2** |
| 429 скрытый: перезагрузка, копия файла по другому пути, новый процесс с тем же профилем | 0 GET во всех трёх | PASS |

Итог по автоматическим проверкам: 85 PASS, 2 FAIL (К1 и К2), ошибок стенда нет.

### Что видел JS

Отдельная страница `file://`, `location.origin` = `file://`, сервер получил `Origin: null`.

| Ответ сервера | JS |
|---|---|
| 429, `Retry-After: 130`, Expose-Headers | `cors`, 429, `"130"` |
| 429, `Retry-After: 130`, без Expose-Headers | `cors`, 429, `null` |
| 418, без `Retry-After` | `cors`, 418, `null` |
| 429, `abc` / `soon 5 GMT`, Expose-Headers | `cors`, 429, строка как есть |
| 503, `Retry-After: 60`, Expose-Headers | `cors`, 503, `"60"` |
| 429 без `Access-Control-Allow-Origin` | `TypeError`, статус и заголовки недоступны |

### Что на экране

- В получившей отказ вкладке старая цена убрана, рамки открытой свечи нет. 42 закрытые свечи совпали с набором до отказа посвечно по подписям OHLC везде, где это сверялось: 503, известный и неизвестный срок, непрозрачный отказ.
- 503: «Нет свежих данных · повтор через 20 с», ниже «Binance · HTTP 503 Остался прежний график.» При действии до срока: «Временный отказ сервера · до следующего запроса не менее 19 с.»
- Известный срок: «Пауза до 29.12.2026 03:11:14,717 UTC+02:00 по Киеву.»
- Неизвестный срок назван прямо: «Срок ограничения Binance неизвестен: Retry-After недоступен или некорректен. Запросы остановлены до подтверждения разрешённого срока; локальный таймер не снимает запрет.»
- Видимый сосед не шлёт GET, но до своей очередной проверки показывает прежнюю цену, открытую свечу и «Binance · получено на …». В замере это длилось 4,1 с, по коду до 10 с. Строка радара в той же вкладке уже сообщает о паузе.
- После перезагрузки под запретом графика нет, только сообщение. Закрытые свечи хранятся в памяти вкладки.

## Границы, которые не являются гарантией внутри вкладки

Это измеренные факты. Нарушением ASK я их не считаю.

1. **503 живёт только в памяти вкладки.** Перезагрузка на 3-й с дала GET на 3,02 с, новая вкладка ещё один через 0,62 с.
2. **Срок 503 не действует на радар.** Ручной запуск радара на 2-й с отправил `exchangeInfo` и `time`. Для 418/429 запрет общий.
3. **Ответ в пути теряется при переключении.** Сервер отвечал через 1,5 с, интервал меняли каждые 0,5 с: на 5 переключений ушло 5 дополнительных GET, одинаково для 429 и 503. Три последних, начиная с 1,55 с, пришли на сервер уже после отправки первого отказа. Когда отказ дошёл до JS, запросы прекратились.
4. **429 без CORS-заголовка неотличим от обрыва сети.** Автоповтора за 30 с нет, но запрет не сохраняется: «Обновить» и перезагрузка сразу отправляют GET. Экран честно пишет, что код HTTP неизвестен.
5. **`file://` и хранилище.** В одном профиле запрет общий для копий файла и переживает штатный перезапуск. В чистый профиль он не переносится. При SIGKILL через 0,3 с после отказа запись потерялась и новый процесс отправил GET; через 10 с запись сохранилась. Оба случая SIGKILL без прогрева, по одному прогону.
6. **Неизвестный запрет нечем снять.** Экран требует подтвердить срок, но кнопки для этого в коде нет. Остаётся очистка хранилища вручную.

## Не проверялось

Живой Binance, его реальные заголовки, WS, 451, Windows и обычное окно Chrome, сон компьютера, перевод часов, переполненное или отключённое хранилище. Каждый случай выполнен один раз. К1, переключения при 503 и таблица заголовков повторены пробником, извлечённым из этого файла, результат тот же (К1 — 20,008 с). Расход подписки из этого запуска не виден.

Независимость: `chart-backoff1173.cjs`, `CHART.md` и выводы №1173 до фиксации результатов не открывала. Видела код кандидата с комментариями и заголовки коммитов. Код программы не менялся.

## Стенд и воспроизведение

- Отдельное сетевое пространство (`unshare -rn`), поднят только `lo`. Внешнего маршрута нет: проверочный `fetch` на посторонний адрес отклонён.
- Страница открыта по `file://`. `fapi.binance.com` направлен на HTTPS `127.0.0.1` через `--host-resolver-rules`, сертификат одноразовый, доверие только его SPKI. CORS проверяет сам Chromium, перехвата запросов нет.
- `--ip-address-space-overrides` помечает адрес стенда публичным, как у настоящего сервера. Проверка доступа к локальной сети этим не испытывалась.
- Скрытие настоящее: переключение вкладок одного окна, `document.hidden === true`. Флаги, отключающие замедление фоновых таймеров, не ставились.
- В страницу внесён один флаг `__ENOT_TEST_FIXTURE__`, который предусмотрела сама сборка. Кнопки нажимались через `element.click()`.

```sh
git worktree add --detach cand 2ecd6cc78e8634fe20a82ebbaa79f5e20bb81067
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py, lib.cjs, cases.cjs из блоков ниже положить в одну папку
unshare -rn python3 lo.py node cases.cjs "$PWD/fix/Enot-SYNTHETIC.html"          # все случаи
unshare -rn python3 lo.py node cases.cjs "$PWD/fix/Enot-SYNTHETIC.html" D503     # только К1, около 30 с
unshare -rn python3 lo.py node cases.cjs "$PWD/fix/Enot-SYNTHETIC.html" H429-invalid-GMT  # только К2, около 2 мин
```

Нужны Chromium по пути `/opt/pw-browsers/chromium` (константа `CHROME`), `openssl`, Python 3. Подробный результат пишется в `result.json`. Самый долгий случай идёт около 4 минут, сроки настоящие, часы не подменялись.

### lo.py

```python
import fcntl,socket,struct,os,sys
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
fcntl.ioctl(s,0x8914,struct.pack('16sH14s',b'lo',0x1|0x40,b''))
os.execvp(sys.argv[1],sys.argv[1:])
```

### lib.cjs

```js
'use strict';
// Общая часть пробника: HTTPS loopback с настоящим CORS + настоящий Chromium по сырому CDP.
const https=require('node:https'),fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {spawn,execFileSync}=require('node:child_process'),{pathToFileURL}=require('node:url');
const CHROME='/opt/pw-browsers/chromium',HTML=path.resolve(process.argv[2]);
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),mono=()=>performance.now();
const tmp=fs.mkdtempSync(path.join(process.env.QA_TMP||os.tmpdir(),'qa-'));
execFileSync('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=fapi.binance.com','-addext','subjectAltName=DNS:fapi.binance.com',
 '-keyout',path.join(tmp,'k.pem'),'-out',path.join(tmp,'c.pem')],{stdio:'ignore'});
const key=fs.readFileSync(path.join(tmp,'k.pem')),cert=fs.readFileSync(path.join(tmp,'c.pem'));
const spki=crypto.createHash('sha256').update(new crypto.X509Certificate(cert).publicKey.export({type:'spki',format:'der'})).digest('base64');
const STEP={'1m':6e4,'3m':18e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5};
// Искусственные свечи: 60 закрытых + одна открытая. Не рынок.
function klines(sym,f){const s=STEP[f],end=Math.floor(Date.now()/s)*s,b=sym==='ETHUSDT'?200:100;
 return Array.from({length:61},(_,i)=>{const t=end-(60-i)*s,l=b+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1]})}
async function server(){
 const S={log:[],plan:()=>null};
 const srv=https.createServer({key,cert},async(q,r)=>{
  const u=new URL(q.url,'https://fapi.binance.com'),p=u.pathname.split('/').at(-1);
  const g={t:mono(),wall:Date.now(),m:q.method,host:q.headers.host,origin:q.headers.origin,p,sym:u.searchParams.get('symbol'),f:u.searchParams.get('interval')};
  S.log.push(g);
  const a=S.plan(p,S.log.length,g)||{};                       // {status,h,delay}
  if(a.delay)await sleep(a.delay);
  const h={'Content-Type':'application/json','Access-Control-Allow-Origin':'*',...a.h};
  for(const k in h)if(h[k]===null)delete h[k];
  g.status=a.status||200;g.sent=h;
  const body=g.status!==200?{code:-1,msg:'synthetic'}:p==='time'?{serverTime:Date.now()}:p==='klines'?klines(g.sym,g.f):{};
  r.writeHead(g.status,h);r.end(JSON.stringify(body));
 });
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));
 S.port=srv.address().port;S.close=()=>{srv.closeAllConnections();srv.close()};return S;
}
async function browser(S,profile=fs.mkdtempSync(path.join(tmp,'p-'))){
 const args=['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync',
  '--remote-debugging-port=0','--user-data-dir='+profile,'--window-size=1280,1000',
  '--host-resolver-rules=MAP fapi.binance.com 127.0.0.1:'+S.port+', MAP * ~NOTFOUND','--ignore-certificate-errors-spki-list='+spki,
  '--ip-address-space-overrides=127.0.0.1:'+S.port+'=public','about:blank'];
 const pf=path.join(profile,'DevToolsActivePort');fs.rmSync(pf,{force:true});
 const c=spawn(CHROME,args,{stdio:'ignore',env:{PATH:process.env.PATH,HOME:tmp}});
 const exit=new Promise(r=>c.on('exit',r));
 let port;for(let i=0;i<200&&!port;i++){await sleep(100);try{port=fs.readFileSync(pf,'utf8').split('\n')}catch{}}
 const ws=new WebSocket('ws://127.0.0.1:'+port[0]+port[1]);await new Promise((a,b)=>{ws.onopen=a;ws.onerror=b});
 let id=0;const wait=new Map();
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const w=wait.get(m.id);wait.delete(m.id);m.error?w[1](Error(m.error.message)):w[0](m.result)}};
 const send=(method,params={},sessionId)=>new Promise((a,b)=>{wait.set(++id,[a,b]);ws.send(JSON.stringify({id,method,params,sessionId}))});
 const B={profile,send,version:(await send('Browser.getVersion')).product,
  async tab(file=HTML,newWindow=false){
   const {targetId}=await send('Target.createTarget',{url:'about:blank',newWindow});
   const {sessionId:s}=await send('Target.attachToTarget',{targetId,flatten:true});
   await send('Page.enable',{},s);
   // Единственное вмешательство: разрешающий флаг, предусмотренный самой искусственной сборкой.
   await send('Page.addScriptToEvaluateOnNewDocument',{source:'window.__ENOT_TEST_FIXTURE__=true'},s);
   const T={targetId,
    async js(x){const r=await send('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true,userGesture:true},s);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value},
    async go(f=file){await send('Page.navigate',{url:pathToFileURL(f).href},s);for(let i=0;i<100;i++){await sleep(50);if(await T.js("document.readyState==='complete'&&(!document.querySelector('#enotSwing')||!!document.querySelector('#swPeriods button'))&&location.protocol==='file:'").catch(()=>0))return}},
    front:()=>send('Target.activateTarget',{targetId}),close:()=>send('Target.closeTarget',{targetId}),
    click:sel=>T.js(`document.querySelector(${JSON.stringify(sel)}).click()`),
    frame:f=>T.click(`#swPeriods [data-frame="${f}"]`),
    async sym(v){await T.js(`(()=>{const e=document.querySelector('#swSymbol');e.focus();e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}))})()`);},
    enter:()=>T.js(`document.querySelector('#swSymbol').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`),
    ui:()=>T.js(`(()=>{const q=s=>document.querySelector('#sw'+s).textContent;return {hidden:document.hidden,auto:q('Auto'),head:q('Heading'),feed:q('Feed'),status:q('Status'),price:q('Price'),open:document.querySelectorAll('#swCanvas [data-open]').length,svg:document.querySelectorAll('#swCanvas svg').length,radar:document.querySelector('#msg').textContent}})()`),
    closed:()=>T.js(`[...document.querySelectorAll('#swCanvas svg g title')].map(x=>x.textContent).filter(x=>x.includes(' O ')).slice(0,42).join('|')`),
    store:()=>T.js(`Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('enot-radar-pause')))`)};
   await T.front();if(file)await T.go(file);return T},
  async quit(){await send('Browser.close').catch(()=>{});await exit},async kill(){c.kill('SIGKILL');await exit}};
 return B;
}
module.exports={server,browser,sleep,mono,tmp,HTML,fs,path};
```

### cases.cjs

```js
'use strict';
const {server,browser,sleep,mono,tmp,HTML,fs,path}=require('./lib.cjs');
const bad=(status,h={},delay=0)=>({status,h,delay});
const EXP={'Access-Control-Expose-Headers':'Retry-After'};
const cases={},out={};
const only=(process.argv[3]||'').split(',').filter(Boolean);
function add(name,fn){cases[name]=fn}
// Каждый случай: свой сервер, свой процесс Chromium, свой профиль. R.ok — проверка, R.fact — факт без оценки.
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{},ui:{}},bs=[];
 const X={S,R,open:async p=>{const b=await browser(S,p);bs.push(b);return b},
  ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  n:()=>S.log.length,
  since:i=>S.log.slice(i).map(g=>g.p+(g.f?':'+g.sym+':'+g.f:'')+'@'+((g.t-S.log[i-1].t)/1000).toFixed(2)+'>'+g.status),
  gaps:(i=0)=>S.log.slice(i).map((g,k,a)=>k?+((g.t-a[k-1].t)/1000).toFixed(3):0).slice(1),
  async until(fn,ms){const e=mono()+ms;while(mono()<e){if(await fn())return true;await sleep(50)}return false},
  at:async(g,s)=>sleep(Math.max(0,g.t+s*1000-mono()))};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});
 S.close();R.total=S.log.length;out[name]=R;
 console.log('## '+name+' · GET всего '+R.total);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));for(const k in R.ui)console.log('  UI '+k+' · '+JSON.stringify(R.ui[k]));
 if(R.error)console.log('  ERROR '+R.error);
}
// Прогрев: первый цикл успешен (time+klines), затем сервер отвечает по plan. Возвращает индекс первого отказа.
async function warm(X,plan){X.S.plan=(p,n,g)=>n<=2?null:plan(p,n-2,g);const B=await X.open(),T=await B.tab();
 await X.until(async()=>(await T.ui()).price,5000);X.R.ui.живой=await T.ui();const closed=await T.closed();
 X.ok('до отказа есть цена, открытая и 42 закрытые свечи',X.R.ui.живой.open===1&&closed.split('|').length===42);
 await X.until(()=>X.n()>=3&&X.S.log[2].status,15000);await sleep(150);return {B,T,closed,g:X.S.log[2]}}
async function stale(X,T,closed,label){const u=await T.ui();X.R.ui[label]=u;X.ok(label+': старой цены нет, открытой свечи нет',u.price===''&&u.open===0);X.ok(label+': 42 закрытые свечи не изменились',await T.closed()===closed);return u}

add('A503-auto',async X=>{
 const {T,closed}=await warm(X,()=>bad(503));await stale(X,T,closed,'после первого 503');
 await X.until(()=>X.n()>=6,150000);await sleep(200);const g=X.gaps(2);
 X.ok('интервалы 20/40/80 с, не раньше срока',g.length===3&&[20,40,80].every((w,i)=>g[i]>=w&&g[i]<w+1.5),g);
 await stale(X,T,closed,'после четвёртого 503');const l=X.S.log[5];
 for(const s of [5,40,78]){await X.at(l,s);await T.click('#swRefresh')}
 X.R.ui['Обновить на 78-й с']=await T.ui();X.ok('после 4-го отказа ручное Обновить на 5/40/78 с не шлёт GET',X.n()===6,X.n()-2);
 await X.at(l,95);X.ok('пятого автоматического запроса нет за 95 с',X.n()===6);
 await T.click('#swRefresh');await sleep(300);X.ok('после срока ручное Обновить шлёт ровно один GET',X.n()===7)});
add('A503-klines',async X=>{
 const {T,closed}=await warm(X,p=>p==='klines'?bad(503):null);await X.until(()=>X.n()>=10,150000);await sleep(200);
 const k=X.S.log.slice(2).filter(g=>g.p==='klines'),g=k.slice(1).map((x,i)=>+((x.t-k[i].t)/1000).toFixed(3));
 X.ok('отказ на klines: 4 попытки, паузы 20/40/80',k.length===4&&[20,40,80].every((w,i)=>g[i]>=w&&g[i]<w+1.5),g);
 await stale(X,T,closed,'после 4-й');await sleep(25000);X.fact('GET за 4 попытки (time+klines)',X.n()-2)});
add('B503-hide',async X=>{
 const {B,T,closed,g}=await warm(X,()=>bad(503));const other=await B.tab(null);
 await X.at(g,5);X.R.ui.скрыта=await T.ui();X.ok('вкладка действительно скрыта',X.R.ui.скрыта.hidden===true);
 await X.at(g,9);await T.front();await sleep(300);X.R.ui['возврат на 9-й с']=await T.ui();X.ok('возврат до срока: GET нет',X.n()===3);
 for(let i=0;i<4;i++){await other.front();await sleep(300);await T.front();await sleep(300)}
 X.ok('четыре быстрых скрытия и возврата: GET нет',X.n()===3);
 await X.until(()=>X.n()>=4,15000);const a=(X.S.log[3].t-g.t)/1000;X.ok('следующий GET в свой срок 20 с',a>=20&&a<21.5,a);
 const h=X.S.log[3];await X.at(h,5);await other.front();await X.at(h,50);X.ok('скрыта дольше 40 с: GET в фоне нет',X.n()===4);
 await T.front();await sleep(700);X.ok('возврат после срока: ровно один GET',X.n()===5,(X.S.log[4]?.t-h.t)/1000);
 const l=X.S.log[4];await X.at(l,10);await other.front();await sleep(1000);await T.front();await X.until(()=>X.n()>=6,75000);
 const c=(X.S.log[5]?.t-l.t)/1000;X.ok('третья пауза 80 с сохранена через скрытие',c>=80&&c<81.5,c);await stale(X,T,closed,'конец')});
add('C503-active-controls',async X=>{
 const {T,closed,g}=await warm(X,(p,n)=>n===1?bad(503):null);
 for(let i=0;i<5;i++){await T.click('#swRefresh');await T.frame('5m');await sleep(200);await T.frame('1h');await sleep(200)}
 X.R.ui['после 10 переключений']=await T.ui();X.ok('Обновить ×5 и интервал ×10 до срока: GET нет',X.n()===3);
 X.ok('закрытые свечи сохранены',await T.closed()===closed);
 await X.until(()=>X.n()>=5,20000);await sleep(300);X.ok('один цикл в срок, последний выбранный интервал',X.n()===5&&(X.S.log[3].t-g.t)>=20000&&X.S.log[4].f==='1h',X.since(3));X.R.ui.успех=await T.ui()});
add('C503-ticker-archive-auto',async X=>{
 const {T,closed,g}=await warm(X,(p,n)=>n===1?bad(503):null);
 await T.sym('ETH');X.R.ui['ввод ETH']=await T.ui();await T.enter();await sleep(200);X.R.ui['Enter ETH до срока']=await T.ui();
 await T.click('#swAuto');await sleep(200);await T.click('#swAuto');await sleep(200);await T.click('#swAuto');await sleep(200);
 await T.click('#swArchive');await sleep(200);X.R.ui.архив=await T.ui();await T.click('#swAuto');await sleep(200);X.R.ui['рынок из архива до срока']=await T.ui();
 await T.sym('ETH');await T.enter();await X.at(g,19.5);X.ok('тикер, Enter, Пауза/Включить, Архив до срока: GET нет',X.n()===3);
 await X.at(g,26);X.ok('после смены тикера обновление выключено, само не возобновляется',X.n()===3);
 await T.click('#swRefresh');await sleep(500);X.ok('после срока один ручной цикл ETH',X.n()===5&&X.S.log[4].sym==='ETHUSDT',X.since(3));X.R.ui.ETH=await T.ui()});
add('D503-retry-after',async X=>{
 const {T}=await warm(X,()=>bad(503,{...EXP,'Retry-After':'60'}));await X.until(()=>X.n()>=4,70000);const a=(X.S.log[3].t-X.S.log[2].t)/1000;
 X.ok('503 с доступным Retry-After: 60 — повтор не раньше 60 с',a>=60,a);X.R.ui.экран=await T.ui()});
add('E503-reload-neighbour',async X=>{
 const {B,T,g}=await warm(X,()=>bad(503));await X.at(g,3);await T.go();await sleep(500);X.fact('перезагрузка на 3-й с после 503: новые GET',X.since(3));
 const i=X.n();await B.tab(HTML,true);await sleep(500);X.fact('новая вкладка сразу после: новые GET',X.since(i))});
add('F503-radar',async X=>{
 const {T,g}=await warm(X,()=>bad(503));await X.at(g,2);await T.click('#run');await sleep(1500);X.fact('радар запущен вручную на 2-й с после 503 графика: GET',X.since(3));X.R.ui.экран=await T.ui()});
for(const [name,st] of [['G429-known',429],['G418-known',418]])add(name,async X=>{
 let lim=false;X.S.plan=()=>lim?bad(st,{...EXP,'Retry-After':'130'}):null;
 const B=await X.open(),T=await B.tab();await sleep(4000);const N=await B.tab(HTML,true);await sleep(1500);
 X.ok('обе вкладки видимы одновременно',!(await T.ui()).hidden&&!(await N.ui()).hidden);
 const ct=await T.closed(),cn=await N.closed();const i=X.n();lim=true;await X.until(()=>X.n()>i,12000);const g=X.S.log[i];await sleep(300);
 const first=(await T.ui()).price===''?[T,N,ct,cn]:[N,T,cn,ct],[W,V,cw,cv]=first;
 X.R.ui['сосед через 0,3 с после отказа']=await V.ui();await stale(X,W,cw,'получившая отказ');
 await X.until(async()=>(await V.ui()).price==='',12000);X.fact('сосед убрал цену через, с',+((mono()-g.t)/1000).toFixed(1));await stale(X,V,cv,'сосед после своей проверки');
 X.fact('хранилище',await W.store());
 for(const s of [15,60,118,122,128]){await X.at(g,s);for(const t of [W,V]){await t.click('#swRefresh');await t.frame('5m');await t.click('#swAuto');await sleep(100)}}
 X.ok('15–128 с: Обновить, интервал, Включить в обеих вкладках — GET нет',X.n()===i+1,X.n()-i);
 await W.go();await sleep(300);const Z=await B.tab(HTML,true);await sleep(300);X.ok('перезагрузка и новая вкладка до срока — GET нет',X.n()===i+1);X.R.ui['новая вкладка до срока']=await Z.ui();
 lim=false;await X.at(g,131);X.ok('само после срока не возобновилось',X.n()===i+1);await V.click('#swRefresh');await sleep(500);X.ok('после 130 с ручной запрос проходит',X.n()===i+3,X.since(i+1));X.R.ui['после срока']=await V.ui()});
for(const [name,st,h] of [['H429-hidden',429,{'Retry-After':'130'}],['H418-absent',418,EXP],['H429-invalid-abc',429,{...EXP,'Retry-After':'abc'}],['H429-overflow',429,{...EXP,'Retry-After':'99999999999999999999'}],['H429-invalid-GMT',429,{...EXP,'Retry-After':'soon 5 GMT'}]])add(name,async X=>{
 let lim=false;X.S.plan=()=>lim?bad(st,h):null;
 const B=await X.open(),T=await B.tab(),N=await B.tab(HTML,true);await sleep(1500);const ct=await T.closed(),i=X.n();lim=true;await X.until(()=>X.n()>i,12000);const g=X.S.log[i];await sleep(12000);lim=false;
 X.ok('соседняя открытая вкладка после отказа GET не шлёт',X.n()===i+1,X.n()-i);const u=await stale(X,T,ct,'через 12 с');
 X.fact('сообщение о неизвестном сроке',/Срок ограничения Binance неизвестен/.test(u.status));X.fact('хранилище',await T.store());
 await T.click('#swRefresh');await N.click('#swAuto');await sleep(300);X.ok('повторный ручной запрос — GET нет',X.n()===i+1);
 await X.at(g,123);await T.click('#swRefresh');await sleep(500);X.ok('через 123 с локальный минимум не снимает неизвестный запрет',X.n()===i+1,X.since(i+1));X.R.ui['123-я с']=await T.ui();
 if(name!=='H429-hidden')return;
 await T.go();await sleep(500);X.ok('перезагрузка — GET нет',X.n()===i+1);X.R.ui.перезагрузка=await T.ui();
 const copy=path.join(tmp,'copy-'+name+'.html');fs.copyFileSync(HTML,copy);const C=await B.tab(copy,true);await sleep(500);X.ok('копия файла по другому пути file:// в том же профиле — GET нет',X.n()===i+1);
 await B.quit();const B2=await X.open(B.profile),T2=await B2.tab();await sleep(800);X.ok('новый процесс Chromium с тем же профилем — GET нет',X.n()===i+1);X.R.ui['новый процесс']=await T2.ui();
 const B3=await X.open();await B3.tab();await sleep(800);X.fact('чистый профиль: новые GET (запрет не переносится)',X.since(i+1))});
for(const ms of [300,10000])add('J429-SIGKILL-'+ms,async X=>{
 X.S.plan=()=>bad(429);const B=await X.open();await B.tab();await X.until(()=>X.S.log[0]?.status,5000);await sleep(ms);const s=X.n();await B.kill();fs.rmSync(path.join(B.profile,'SingletonLock'),{force:true});
 const B2=await X.open(B.profile),T=await B2.tab();await sleep(800);X.fact('после аварийного завершения через '+ms+' мс: новые GET',X.since(s));X.fact('хранилище до нового ответа/после',Object.keys(await T.store()).length)});
add('K429-opaque',async X=>{
 const {B,T,closed,g}=await warm(X,()=>bad(429,{'Retry-After':'130','Access-Control-Allow-Origin':null}));await stale(X,T,closed,'непрозрачный отказ');
 await X.at(g,30);X.ok('автоматического повтора за 30 с нет',X.n()===3);X.fact('хранилище',await T.store());
 await T.click('#swRefresh');await sleep(400);X.fact('Обновить на 30-й с: новые GET',X.since(3));let i=X.n();await T.go();await sleep(500);X.fact('перезагрузка: новые GET',X.since(i))});
for(const st of [429,503])add('L'+st+'-inflight',async X=>{
 // Отказ уходит с сервера через 1,5 с, пользователь успевает переключить интервал каждые 0,5 с.
 X.S.plan=(p,n)=>n<=2?null:bad(st,{...EXP,'Retry-After':'130'},1500);const B=await X.open(),T=await B.tab();
 await X.until(()=>X.n()>=3,15000);for(const f of ['5m','1h','5m','1h','15m']){await sleep(500);await T.frame(f)}
 await sleep(2500);X.fact('5 переключений, пока ответ в пути: GET',X.since(3));X.R.ui.экран=await T.ui();const i=X.n();await T.frame('5m');await sleep(300);X.ok('после полученного отказа новых GET нет',X.n()===i)});
add('N-headers',async X=>{
 const blank=path.join(tmp,'blank.html');fs.writeFileSync(blank,'<!doctype html><meta charset=utf-8>');
 const v={'доступный':bad(429,{...EXP,'Retry-After':'130'}),'скрытый':bad(429,{'Retry-After':'130'}),'отсутствует':bad(418,EXP),'невалидный abc':bad(429,{...EXP,'Retry-After':'abc'}),'невалидный GMT':bad(429,{...EXP,'Retry-After':'soon 5 GMT'}),'503 с доступным':bad(503,{...EXP,'Retry-After':'60'}),'без ACAO':bad(429,{'Retry-After':'130','Access-Control-Allow-Origin':null})};
 const B=await X.open();X.fact('версия',B.version);let cur;X.S.plan=()=>cur;
 const F=await B.tab(blank);for(const k in v){cur=v[k];X.fact(k,{сервер:v[k].h,JS:await F.js(`fetch('https://fapi.binance.com/fapi/v1/time',{cache:'no-store',credentials:'omit'}).then(r=>({origin:location.origin,type:r.type,status:r.status,retryAfter:r.headers.get('Retry-After')}),e=>({ошибка:e.name}))`)})}});
(async()=>{const t=Date.now();const q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 const lane=async()=>{while(q.length)await run(...q.shift())};await Promise.all(Array.from({length:+process.env.LANES||8},lane));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));
 const c=Object.values(out).flatMap(r=>r.checks);console.log('ИТОГ PASS '+c.filter(x=>x[0]==='PASS').length+' FAIL '+c.filter(x=>x[0]==='FAIL').length+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с');process.exit()})();
```
