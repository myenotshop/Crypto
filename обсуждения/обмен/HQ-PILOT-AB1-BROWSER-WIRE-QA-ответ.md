# HQ-PILOT-AB1-BROWSER-WIRE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1273](https://github.com/myenotshop/Crypto/pull/1273), голова `7ec9d0e6cb9cbaa8ac6b39fc5561457e0ddcc5e8`, main `4f55dfba`.

## Итог

**PASS в настоящем браузере.** В Chromium 159.0.8154.112 на каждом «Обновить» AB1 запрашивает по локальному TCP именно ту монету, которая видна на странице: 12 прогонов из 12, 537 проверок, INVALID нет. Смена монеты и работа с графиком сами GET не вызывают.

**Верный адрес не доказывает подлинность свечей.** Если на правильный запрос ALT сервер отдаёт свечи SYN, AB1 рисует их под заголовком ALT (3 из 3). Это ожидаемая граница, а не новый дефект.

Для Стаса — при нажатии «Обновить» Енот запрашивает именно ту монету, которая выбрана на экране, а график прежней монеты исчезает сразу при переключении. Подмену самих свечей источником он пока не распознаёт. Проверено на учебных данных, без рынка.

Проверена AB1 [`295decc625b6e12367ec8ee4be1b965393117b48`](https://github.com/myenotshop/Crypto/tree/295decc625b6e12367ec8ee4be1b965393117b48/screener/radar) с `boundRoute:true`. HTML графа `ca1cd119…43bea` и все названные в запросе blob совпали. Восемь рабочих файлов до и после опыта одинаковы.

## Адрес запроса

Сервер выбирал ответ только по сырой строке запроса и не знал ни номера запроса, ни монеты на странице. Строка сокета сверялась с монетой, прочитанной со страницы. По 3 прогона, у каждого новые базы, сервер и страница.

Обозначения: T — `GET /fixture/time`, S и L — `GET /fixture/klines?symbol=SYNUSDT` и `ALTUSDT`, обе с `&interval=1m&limit=151`.

| Случай | Строки на сокете | Последнее закрытие | Generation в receipt |
|---|---|---|---|
| A. SYN → ALT → SYN | T,S,T,L,T,S | 103 / 123 / 103 | 1, 2, 3 |
| B. ALT → SYN → ALT | T,L,T,S,T,L | 123 / 103 / 123 | 2, 3, 4 |
| D. Три смены монеты подряд, затем один «Обновить» | T,L | 123 | 4 |
| E. Ответ на S удержан, выбрана ALT, ответ отпущен, «Обновить» | T,S,T,L | 123 | 1 `superseded`, 2 показан |

- **Без лишних GET.** Открытие, смена монеты, щелчок по метке, ширина, фильтр и флажок разметки дали +0. Через 1,5 с бездействия в A и B тоже +0.
- **Старый график исчезает сразу.** Узел SVG отсоединён и поля пусты уже в том же событии `change`, до ответа host. В E опоздавший ответ SYN на экран не попал.
- **Слои сходятся.** Для каждого показа совпали монета и generation в receipt, host и ответе моста, а в receipt и ответе моста ещё и id попытки. На странице сверены заголовок, все 7 свечей по OHLC и 5 меток.
- **Запрос побайтно ожидаемый.** Строка, `Host: localhost`, `Connection: close`, без тела. Соединений столько же, сколько запросов.

## Граница: подлинность свечей

В наблюдении O1 адрес верный (L), а сервер отдаёт на него правильно построенные свечи SYN. AB1 их принимает: заголовок «ALTUSDT.P · 1 м», закрытие 103, метки SYN, в receipt `validated_candidate` для ALT. Область графика попиксельно та же, что у SYN. В ответе klines нет названия монеты, поэтому по самим свечам подмену не увидеть.

## Контроль стенда

По одному прогону случая A. Все девять вариантов пойманы.

| Вариант | Что произошло |
|---|---|
| N0. `boundRoute` не задан | на сокете `GET /fixture`, сервер отверг, графика нет |
| N0+. То же, но сервер отвечает по порядку | страница безупречна, 103/123/103; упали только 4 проверки строк сокета |
| W1. Монеты в адресе переставлены | под SYN закрытие 123, под ALT 103; расхождение адреса и страницы записано |
| W2. В адресе всегда SYN | первый график верен, на ALT расхождение |
| W3, W4. `interval=5m`, `limit=150` | сервер отверг, графика нет |
| P1. Страница сама обновляет после смены монеты | лишние GET |
| P2. Страница не очищает график при смене | старый SVG ещё на месте в событии `change` |
| P3. Щелчок по метке вызывает обновление | лишние GET |

N0+ показывает, что верный вид страницы сам по себе адрес не доказывает.

## Ограничения

- В запросе на сокете нет ни generation, ни id попытки. Пара строк связана с попыткой по порядку: одновременно идёт не больше одного чтения. Запрос времени монету не называет.
- Порченые копии прогонялись только на A. Для B, D и E отдельных порченых копий не было.
- Критерии не слепые: до них я прочитала код AB1 и тест Людочки `wire_route1270.cjs`. Он не запускался, VM не повторялся.
- Мост здесь — привязка Playwright, не будущий рабочий мост. Сроки host, клавиатура меток, другие браузеры, Windows и рынок не проверялись. Правку O2 не трогала.
- В запросе указано 94% недельной квоты. Порог 90% снят решением Стаса от 29.12 (README обмена, п. 1), поэтому работа выполнена. Остаток квоты отсюда не виден.
- ПО не устанавливалось, запросов страницы наружу 0. Код AB1 и main не менялись; слияний, сделок и платных действий нет.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `85a34a13`](https://github.com/myenotshop/Crypto/commit/85a34a139b9c9a91b7c8e25bd82aa829474c6559) до написания стенда и первого запуска.

Перед серией был один пробный прогон, в нём A и B получили по одному FAIL из-за ошибки стенда: последнее закрытие вырезалось по `'C '` и попадало на «UTC ». Проверка всех свечей при этом проходила. После пробы в стенде исправлено только это выражение. Проба есть в архиве, в 12 не входит.

```
mkdir ab1 h
git archive 295decc625b6e12367ec8ee4be1b965393117b48 screener/radar | tar -x -C ab1
node ab1/screener/radar/chart-fixture1160.cjs ab1/screener/radar html
# bench.cjs ниже сохранить в h/
B="node h/bench.cjs ab1/screener/radar html/Enot-SYNTHETIC.html"
$B 3 A,B,D,E,O1 > run.jsonl
for m in N0 N0+ W1 W2 W3 W4 P1 P2 P3; do $B 1 A $m; done > ctl.jsonl   # около 2 минут
```

| Файл | SHA-256 |
|---|---|
| критерии | `cc5a8c516988eeb14e9f9f94395327a64930bfe875f1bb2753fe810379f250b7` |
| `bench.cjs` | `73413238dfdfc204905209f69c613899a35f5a063993e6ab69bcf63a14f31930` |
| `run.jsonl`: 12 прогонов и 3 наблюдения O1 | `e04d5bd1e41982359139d38ae8b337e074af01b5f398fe7e21b11603723363ee` |
| `ctl.jsonl`, порченые копии | `c5798ebb3b032326d26f09e7c1dc11b102c3dd6e86ef750152a14011b2845a0f` |
| `trial.jsonl`, пробный прогон | `44dfa99f160cd26256e631161a229a503bebf08327b8a17001780f3051333bbd` |
| `logs.tar.xz`, три лога вместе | `336f8846becb8b6eaaffd5e09ac671bbc7d384c1437c8b0c49b831114b762046` |

В журнале прогона `wire` — строки сокета, `shows` — показы (монета страницы, строки, закрытие, receipt, попытка, хеш снимка экрана), `receipts` — весь receipt, `bridge` — вызовы моста, `log` — срезы страницы, где `net` = GET, соединения, мост, `setContext`, receipt; `bad` — упавшие проверки.

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-AB1-BROWSER-WIRE-QA. Записаны после чтения AB1 295decc6 (host, пилот, GraphSession, W, V, wire_route1270), до написания стенда и до любого запуска. VM-тест Людочки прочитан, критерии не слепые.
Среда: установленный Chromium через Playwright, 127.0.0.1, у каждого прогона новые базы SQLite, сервер и страница, GraphSession({boundRoute:true}). Файлы AB1 без правок. Срок ответа по умолчанию 10 с. По 3 повтора.
Ввод: монета, ширина, фильтр и флажок клавишами браузера, «Обновить» и метки мышью. Все события change и click обязаны быть isTrusted.
Сервер отвечает только по сырой строке запроса. Номер запроса, монета страницы и host ему не передаются. Знает ровно три строки:
 T   GET /fixture/time HTTP/1.1
 S   GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1
 L   GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1
Любая другая строка записывается и соединение рвётся без ответа. Весь запрос побайтно: строка, Host: localhost, Connection: close, пустая строка; тела нет. Соединений столько же, сколько запросов.
Данные: 7 закрытых M1 с 07:59 по 08:05 и незакрытая 08:06. SYN закрытия 101,106,100,108,102,110,103, незакрытая 999. ALT 130,124,132,122,134,120,123, незакрытая 888. High = закрытие+2, low = закрытие-2, open = закрытие-1.
Эталон меток посчитан вручную, ширина 1. SYN: H 108, L 98, HH 110, HL 100, HH 112. ALT: L 122, H 134, LL 120, HH 136, LL 118.

Показ монеты X считается подтверждённым, только если одновременно: значение списка X; заголовок «X.P · 1 м»; Meta содержит «СИНТЕТИКА · НЕ РЫНОК»; один видимый SVG, 7 свечей, последнее закрытие 103 (SYN) или 123 (ALT); метки по эталону X; нет 999, 888 и меток другой монеты; снимок экрана области графика непустой.
Привязка на каждом «Обновить» с показом X, generation g: на сокете прибавились ровно [T, строка X]; в receipt ровно одна новая попытка X, g с цепочкой started, time intent/delivered, klines intent/delivered, validated_candidate; ответ моста и host несут ту же попытку, X и g. Строка сокета сверяется с монетой, прочитанной со страницы, а не с намерением стенда.

A  Открытие +0 GET, пусто. «Обновить» SYN. Монета ALT: +0 GET, +0 receipt, старый узел SVG отсоединён и поля пусты уже в том же событии change, до ответа host. «Обновить» ALT. Монета SYN: то же. «Обновить» SYN. Весь сокет: T,S,T,L,T,S. Последние закрытия 103/123/103. Generation 1,2,3. Попытки все разные.
   На каждом из трёх графиков: щелчок по метке 1, ширина 2 и обратно, фильтр «Минимумы», «Максимумы», «Все», разметка выкл/вкл. Каждое действие должно изменить страницу и дать мост, GET, setContext, receipt +0.
   В конце 1,5 с без действий: +0 везде.
B  Обратный порядок: до первого графика выбрать ALT. ALT, SYN, ALT: сокет T,L,T,S,T,L; закрытия 123/103/123; generation 2,3,4.
D  Монету переключить три раза без «Обновить» (ALT,SYN,ALT): +0 GET, пусто. Один «Обновить»: ровно T,L, generation 4, показан ALT.
E  Ответ на строку S удержан на сокете. Монета ALT: пусто, +0 GET. Ответ отпущен: графика нет, новых GET 0, попытка SYN закрыта superseded. Затем «Обновить»: +T,L, показан ALT, generation 2. Это про адрес запроса старого и нового контекста; сроки host не проверяются.
Z  Во всех случаях: неизвестных строк 0, запросов страницы наружу 0, ошибок страницы 0, повторов без щелчка 0.

Контроль чувствительности, по 1 прогону. Копии AB1 меняются только во временной папке.
 N0  boundRoute не задан (по умолчанию false), случай A: первая строка GET /fixture HTTP/1.1, сервер её отвергает, графика нет, A падает.
 N0+ то же, но сервер разрешает /fixture и отвечает по порядку T,SYN,T,ALT,T,SYN: страница выглядит верно, A обязан упасть только на строках сокета. Проверяет, что стенд не принимает верный вид за верный адрес.
 W1  в адресе V монеты переставлены. Сервер честно отдаёт чужие свечи: A падает на строке сокета и на закрытиях.
 W2  в адресе V всегда SYN: первый график проходит, A падает на ALT.
 W3  interval=5m; W4 limit=150: сервер отвергает, A падает.
 P1  страница после смены монеты сама вызывает refresh: A падает на лишних GET.
 P2  страница не очищает график при смене монеты: A падает на старом SVG.
 P3  щелчок по метке зовёт refresh: A падает на лишних GET.
Наблюдение без зачёта, 3 прогона:
 O1  строка сокета верная (L), но сервер отдаёт на неё правильно построенные свечи SYN. Прогноз: AB1 примет их и покажет под заголовком ALT закрытие 103. Это граница: верный адрес не доказывает подлинность свечей.
Невыполненная предпосылка случая - INVALID, а не PASS. Не повторяются VM, сроки host, клавиатура меток AA1. Не проверяются рынок, другие браузеры, Windows. O2 (фокус после мыши, признак выбранной метки) не трогаю.
Время записи: 2026-12-29T09:28:15Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог AB1> <HTML> <N> <A,B,D,E,O1> [ab1|N0|N0+|W1|W2|W3|W4|P1|P2|P3]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const SRC=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],PICK=process.argv[5].split(','),V=process.argv[6]||'ab1';
const FILES=['browser_host1264.cjs','browser_pilot1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=d=>FILES.map(f=>{const b=fs.readFileSync(d+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')});
const one=(t,a,b)=>{if(t.split(a).length!==2)throw Error('mutant-marker '+a);return t.replace(a,()=>b)};
// Порча адреса: только во временной копии. Порча страницы: только в собранном файле.
const WIRE={W1:['symbol={intent.symbol}&',"symbol={'ALTUSDT' if intent.symbol=='SYNUSDT' else 'SYNUSDT'}&"],W2:['symbol={intent.symbol}&','symbol=SYNUSDT&'],W3:['interval=1m&limit','interval=5m&limit'],W4:['limit=151").encode','limit=150").encode']}[V];
const PAGE={P1:["el('Symbol').onchange=()=>send('select')","el('Symbol').onchange=()=>send('select').then(()=>send('refresh'))"],P2:["clear(op==='refresh'?'loading':'no_current_snapshot')","if(op!=='select')clear('loading')"],P3:["if(i>=0)activateMark(i,false)","if(i>=0){activateMark(i,false);send('refresh')}"]}[V];
let D=SRC,tmpD=null;
if(WIRE){tmpD=fs.mkdtempSync(path.join(os.tmpdir(),'ab1-mut-'));for(const f of FILES)fs.copyFileSync(SRC+'/'+f,tmpD+'/'+f);const p=tmpD+'/loopback_body1258.py';fs.writeFileSync(p,one(fs.readFileSync(p,'utf8'),...WIRE));D=tmpD}
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs'),{bindPilot}=require(D+'/browser_host1264.cjs');
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),h12=s=>crypto.createHash('sha256').update(s).digest('hex').slice(0,12);
const now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const CL={SYNUSDT:[101,106,100,108,102,110,103,999],ALTUSDT:[130,124,132,122,134,120,123,888]};
const MK={SYNUSDT:['H 108','L 98','HH 110','HL 100','HH 112'],ALTUSDT:['L 122','H 134','LL 120','HH 136','LL 118']};
const LAST={SYNUSDT:103,ALTUSDT:123},SYN='SYNUSDT',ALT='ALTUSDT';
const TIME=JSON.stringify({serverTime:now}),kl=s=>JSON.stringify(CL[s].map((c,i)=>[base-(7-i)*step,''+(c-1),''+(c+2),''+(c-2),''+c,'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const T='GET /fixture/time HTTP/1.1',K=s=>'GET /fixture/klines?symbol='+s+'&interval=1m&limit=151 HTTP/1.1',OLD='GET /fixture HTTP/1.1';
const TAIL='\r\nHost: localhost\r\nConnection: close\r\n\r\n';
const EV=['started synthetic_loopback','read_intent time','read_delivered time','read_intent klines','read_delivered klines','validated_candidate'];
class Invalid extends Error{}
async function rig(name,fn){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ab1-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 let html=buildPilot(HTML);if(PAGE)html=one(html,...PAGE);fs.writeFileSync(file,html);const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 const x={wire:[],raw:[],unknown:[],conns:0,ctx:[],bridge:[],log:[],checks:[],ext:[],errs:[],holdLine:null,release:null},socks=new Set();
 // Ответ определяет только сырая строка. Исключения названы прямо: N0+ отвечает по порядку, O1 подменяет свечи.
 const ROUTE=new Map([[T,TIME],[K(SYN),kl(SYN)],[K(ALT),name==='O1'?kl(SYN):kl(ALT)]]);
 const srv=net.createServer(s=>{x.conns++;socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='',done=false;s.on('data',c=>{b+=c.toString('latin1');if(done){x.unknown.push('лишние байты');return}if(!b.includes('\r\n\r\n'))return;done=true;
   const line=b.split('\r\n')[0],n=x.wire.length;x.wire.push(line);x.raw.push(b);
   const body=V==='N0+'&&line===OLD?(n%2?kl([SYN,ALT,SYN][n>>1]||SYN):TIME):ROUTE.get(line);
   if(body===undefined){x.unknown.push(line);s.destroy();return}
   if(x.holdLine===line){x.holdLine=null;x.release=()=>s.end(http(body));return}s.end(http(body))})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML,...(V.startsWith('N0')?{}:{boundRoute:true})});
  const sc=ses.setContext.bind(ses);ses.setContext=(g,s)=>{x.ctx.push(g+' '+s);return sc(g,s)};
  const bind=bindPilot(ses,url);br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  await ctx.routeWebSocket('**/*',w=>{x.ext.push(w.url());w.close()});
  const p=x.p=await ctx.newPage();p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',async(src,m)=>{const e={op:m.op,sym:m.sym,rev:m.rev};x.bridge.push(e);const r=await bind(src,m),v=r.view;Object.assign(e,{state:v.state,ctx:v.context&&[v.context.generation,v.context.symbol],attempt:v.snapshot?.attempt||null});return r});
  await p.addInitScript(()=>{const J=window.__j=[];window.__ins=0;const q=i=>document.getElementById('sw'+i);
   const snap=()=>({kids:q('Canvas').childNodes.length,text:['Meta','Count','Wait','Note'].map(i=>q(i).textContent).join(''),old:window.__svg?window.__svg.isConnected:null,head:q('Heading').textContent});
   // На window, после обработчика страницы, в том же событии. Только чтение.
   for(const t of ['change','click'])window.addEventListener(t,e=>J.push({t,id:e.target.id||e.target.closest?.('[data-mark]')?.getAttribute('aria-label')||e.target.nodeName,trusted:e.isTrusted,...(e.target.id==='swSymbol'&&t==='change'?{sym:e.target.value,...snap()}:{})}));
   new MutationObserver(l=>{for(const m of l)for(const n of m.addedNodes)if(n.nodeName.toLowerCase()==='svg')window.__ins++}).observe(document,{subtree:true,childList:true})});
  x.ok=(n,v,i)=>x.checks.push([n,!!v,...(v?[]:[i])]);x.need=(n,v,i)=>{if(!v)throw new Invalid(n+' '+JSON.stringify(i))};
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT attempt,generation,symbol,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  x.net=()=>[x.wire.length,x.conns,x.bridge.length,x.ctx.length,x.rec().length];
  x.dom=()=>p.evaluate(()=>{const q=i=>document.getElementById('sw'+i),c=q('Canvas'),s=c.querySelector('svg');window.__svg=s||window.__svg;
    return {sym:q('Symbol').value,head:q('Heading').textContent,meta:q('Meta').textContent,state:q('Status').dataset.state,off:q('Refresh').disabled,note:q('Note').hidden?'(скрыта)':q('Note').textContent,count:q('Count').textContent,wait:q('Wait').textContent,svgs:c.querySelectorAll('svg').length,kids:c.childNodes.length,
     bars:[...c.querySelectorAll('g > title')].map(t=>t.textContent).filter(t=>t.includes(' UTC · O ')),marks:[...c.querySelectorAll('[data-mark]')].map(m=>m.getAttribute('aria-label')),sel:[...c.querySelectorAll('[data-mark]')].filter(m=>m.querySelector('rect').getAttribute('fill')!=='#101b29').map(m=>m.getAttribute('aria-label')),html:c.innerHTML,ins:window.__ins}});
  x.say=(tag,d)=>x.log.push([tag,d.sym,d.head,d.state,'свечей '+d.bars.length,(d.bars.at(-1)||'').slice(11,19)+' '+((d.bars.at(-1)||'').match(/C \d+$/)||['-'])[0],d.marks.join(','),'net '+x.net()].join(' | '));
  x.idle=()=>p.waitForFunction(()=>!document.getElementById('swRefresh').disabled,null,{timeout:15000});
  x.empty=(d,n)=>x.ok(n+': пусто',d.kids===0&&!d.svgs&&!d.meta&&!d.count&&!d.wait&&!d.note&&d.head.startsWith('Нет текущего снимка · '+d.sym),[d.kids,d.head,d.meta,d.note.slice(0,40)]);
  // Монета: одна настоящая клавиша на списке.
  x.coin=async(sym,quiet=true)=>{const a=x.net(),d0=await x.dom(),j0=await p.evaluate(()=>window.__j.length);await p.locator('#swSymbol').press(sym===ALT?'ArrowDown':'ArrowUp');await sleep(60);if(quiet)await x.idle();await sleep(quiet?150:60);
   const d=await x.dom(),b=x.net(),e=(await p.evaluate(n=>window.__j.slice(n),j0)).filter(e=>e.id==='swSymbol'&&e.t==='change');x.need('монета переключена',d.sym===sym&&e.length===1,[d.sym,e]);
   x.ok(sym+': очищено в самом событии change',e[0].sym===sym&&e[0].kids===0&&e[0].text===''&&(d0.svgs?e[0].old===false:true),e[0]);x.empty(d,'после смены на '+sym);
   x.ok(sym+': смена монеты даёт GET +0, receipt +0, вставок SVG 0',a[0]===b[0]&&a[1]===b[1]&&(quiet?a[4]===b[4]:true)&&d.ins===d0.ins,[a,b,d.ins-d0.ins]);x.say('монета '+sym,d);return d};
  // «Обновить»: сокет сверяется с монетой, прочитанной со страницы.
  x.fresh=async(want,gen,candles=want)=>{const w0=x.wire.length,r0=x.rec().length,b0=x.bridge.length;await p.locator('#swRefresh').click();await sleep(30);await x.idle();await sleep(100);
   const d=await x.dom(),w=x.wire.slice(w0),r=x.rec().slice(r0),br=x.bridge.slice(b0);x.need('на странице нужная монета',d.sym===want,d.sym);
   x.ok('сокет = монета на странице ('+want+')',same(w,[T,K(d.sym)]),{page:d.sym,head:d.head,wire:w});
   x.ok(want+': заголовок, источник, один SVG',d.state==='current_synthetic'&&d.head===want+'.P · 1 м'&&d.meta.includes('СИНТЕТИКА · НЕ РЫНОК')&&d.svgs===1&&d.count==='7 / 7',[d.state,d.head,d.svgs]);
   const exp=CL[candles].slice(0,7).map((c,i)=>`2026-12-29 ${new Date(base-(7-i)*step).toISOString().slice(11,19)} UTC · O ${c-1} H ${c+2} L ${c-2} C ${c}`);
   x.ok(want+': все 7 свечей OHLC, закрытие '+LAST[candles],same(d.bars,exp),d.bars.map(b=>b.slice(-26)));x.ok(want+': метки по эталону',same(d.marks,MK[candles]),d.marks);
   x.ok(want+': нет незакрытой свечи и чужих меток',!/>?(999|888)\b/.test(d.html+d.note)&&!d.marks.some(m=>MK[candles===SYN?ALT:SYN].includes(m))&&!d.note.includes((want===SYN?ALT:SYN)),d.marks);
   const c=r[0]||{};x.ok(want+': receipt — одна попытка, generation '+gen,r.length===6&&r.every(e=>e.attempt===c.attempt&&e.symbol===want&&e.generation===gen)&&same(r.map(e=>e.event==='validated_candidate'?e.event:e.event+' '+e.detail),EV),r.map(e=>[e.generation,e.symbol,e.event]));
   x.ok(want+': мост один раз, та же попытка, монета, generation',br.length===1&&br[0].op==='refresh'&&br[0].sym===want&&same(br[0].ctx,[gen,want])&&br[0].attempt===c.attempt&&x.ctx.at(-1)===gen+' '+want,[br,x.ctx.at(-1)]);
   let px='-';if(d.svgs){const png=await p.locator('#swCanvas svg').screenshot();px=h12(png);x.ok(want+': снимок экрана непустой',png.length>10000,png.length)}
   x.shows=(x.shows||[]);x.shows.push({page:d.sym,wire:w,last:+(((d.bars.at(-1)||'').match(/ C (\d+)$/)||[])[1])||null,receipt:[c.symbol||null,c.generation??null],attempt:(c.attempt||'').slice(0,8),px});x.say('ОБНОВИТЬ '+want,d);return d};
  // Местные действия: страница меняется, обмена нет.
  x.local=async(sym)=>{const n0=x.net(),act=async(n,f,chk)=>{const a=await x.dom();await f();await sleep(60);const b=await x.dom();x.ok(sym+' '+n+': страница изменилась верно',chk(a,b),[b.marks,b.sel,b.note.slice(0,30)]);x.ok(sym+' '+n+': мост, GET, setContext, receipt +0',same(n0,x.net()),[n0,x.net()])},m=MK[sym],low=t=>/^(L|HL|LL) /.test(t);
   const key=(id,k)=>()=>p.locator(id).press(k);
   await act('щелчок по метке 1',()=>p.locator('[data-mark="1"]').click(),(a,b)=>same(a.sel,[m[4]])&&same(b.sel,[m[1]])&&b.note.startsWith(m[1].split(' ')[0]+' · '));
   await act('ширина 2',key('#swWidth','ArrowDown'),(a,b)=>b.marks.length<5&&b.html!==a.html);await act('ширина 1',key('#swWidth','ArrowUp'),(a,b)=>same(b.marks,m));
   await act('минимумы',key('#swMode','ArrowDown'),(a,b)=>same(b.marks.map(low),b.marks.map(()=>true))&&b.marks.length===m.filter(low).length);
   await act('максимумы',key('#swMode','ArrowDown'),(a,b)=>!b.marks.some(low)&&b.marks.length===m.filter(t=>!low(t)).length);
   await act('все',async()=>{await key('#swMode','ArrowUp')();await key('#swMode','ArrowUp')()},(a,b)=>same(b.marks,m));
   await act('разметка выкл',key('#swLayer','Space'),(a,b)=>!b.marks.length&&b.svgs===1&&b.bars.length===7);await act('разметка вкл',key('#swLayer','Space'),(a,b)=>same(b.marks,m))};
  x.rest=async ms=>{const a=x.net(),d=await x.dom();await sleep(ms);const e=await x.dom();x.ok('без действий '+ms+' мс: +0 везде',same(a,x.net())&&d.ins===e.ins&&d.html===e.html,[a,x.net()])};
  await p.goto(url);await x.idle();await sleep(200);const d=await x.dom();x.ok('открытие: +0 GET, receipt 0',same(x.net(),[0,0,1,1,0]),x.net());x.empty(d,'открытие');x.say('открыто',d);
  await fn(x);
  const j=await p.evaluate(()=>window.__j);x.ok('события настоящие (isTrusted)',j.length&&j.every(e=>e.trusted),j.filter(e=>!e.trusted));x.events=j.length;
 }catch(e){if(e instanceof Invalid)x.invalid=e.message;else x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{
  x.ok('неизвестных строк 0, соединений = запросов',!x.unknown.length&&x.conns===x.wire.length,[x.unknown,x.conns,x.wire.length]);
  x.ok('запрос побайтно: строка, Host, Connection, без тела',x.raw.every((b,i)=>b===x.wire[i]+TAIL),x.raw);
  x.ok('наружу 0, ошибок страницы 0',!x.ext.length&&!x.errs.length,[x.ext,x.errs]);
  try{x.receipts=x.rec().map(r=>[r.attempt.slice(0,8),r.generation,r.symbol,r.event,r.detail.slice(0,28)].join(' '))}catch{}
  await br?.close();for(let i=0;i<300&&ses;i++){try{ses.close();break}catch{await sleep(10)}}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
const total=(x,w)=>x.ok('весь сокет по порядку',same(x.wire,w),x.wire),uniq=x=>{const a=x.shows.map(s=>s.attempt);x.ok('попытки все разные',new Set(a).size===a.length&&!a.includes(''),a)};
const CASES={
 A:async x=>{await x.fresh(SYN,1);await x.local(SYN);await x.coin(ALT);await x.fresh(ALT,2);await x.local(ALT);await x.coin(SYN);await x.fresh(SYN,3);await x.local(SYN);await x.rest(1500);total(x,[T,K(SYN),T,K(ALT),T,K(SYN)]);uniq(x);x.ok('закрытия 103/123/103',same(x.shows.map(s=>s.last),[103,123,103]),x.shows.map(s=>s.last))},
 B:async x=>{await x.coin(ALT);await x.fresh(ALT,2);await x.coin(SYN);await x.fresh(SYN,3);await x.coin(ALT);await x.fresh(ALT,4);await x.rest(1500);total(x,[T,K(ALT),T,K(SYN),T,K(ALT)]);uniq(x);x.ok('закрытия 123/103/123',same(x.shows.map(s=>s.last),[123,103,123]),x.shows.map(s=>s.last))},
 D:async x=>{await x.coin(ALT);await x.coin(SYN);await x.coin(ALT);await x.rest(500);x.ok('до «Обновить» сокет пуст',!x.wire.length,x.wire);await x.fresh(ALT,4);await x.rest(1000);total(x,[T,K(ALT)])},
 E:async x=>{x.holdLine=K(SYN);await x.p.locator('#swRefresh').click();for(let i=0;i<150&&!x.release;i++)await sleep(10);x.need('ответ S удержан',x.release&&same(x.wire,[T,K(SYN)]),x.wire);
  await x.coin(ALT,false);x.release();for(let i=0;i<200&&x.rec().at(-1).event!=='superseded';i++)await sleep(10);await sleep(200);await x.idle();const d=await x.dom();x.say('S отпущен',d);x.empty(d,'после отпуска S');
  x.ok('старая попытка SYN закрыта superseded, вставок SVG 0, GET +0',x.rec().at(-1).event==='superseded'&&x.rec().at(-1).symbol===SYN&&d.ins===0&&x.wire.length===2,[x.rec().at(-1),d.ins,x.wire.length]);
  await x.fresh(ALT,2);await x.rest(1000);total(x,[T,K(SYN),T,K(ALT)])},
 O1:async x=>{await x.coin(ALT);await x.fresh(ALT,2,SYN);total(x,[T,K(ALT)])}
};
(async()=>{const before=blobs(SRC),jobs=[],out=[];for(let r=1;r<=N;r++)for(const c of PICK)jobs.push([c,r]);
 await Promise.all(Array.from({length:3},async()=>{for(let j;j=jobs.shift();){const x=await rig(j[0],CASES[j[0]]),bad=x.checks.filter(c=>!c[1]);
  out.push({v:V,case:j[0],run:j[1],verdict:bad.length?'FAIL':x.invalid?'INVALID':'PASS',chromium:x.version,checks:x.checks.length,bad,invalid:x.invalid,shows:x.shows,wire:x.wire,ctx:x.ctx,receipts:x.receipts,bridge:x.bridge.map(b=>[b.rev,b.op,b.sym,b.state,b.ctx,(b.attempt||'').slice(0,8)].join(' ')),events:x.events,log:x.log})}}));
 out.sort((a,b)=>a.run-b.run||PICK.indexOf(a.case)-PICK.indexOf(b.case));for(const o of out)console.log(JSON.stringify(o));
 console.log(JSON.stringify({v:V,blobs_same:same(before,blobs(SRC)),blobs:before.map(b=>b.slice(0,8)),mutated:D===SRC?null:FILES.filter((f,i)=>before[i]!==blobs(D)[i])}));if(tmpD)fs.rmSync(tmpD,{recursive:true,force:true});
 for(const o of out)console.error(o.v,o.case,o.run,o.verdict,o.checks,o.invalid||'',o.bad.length,JSON.stringify(o.bad.slice(0,3)).slice(0,700))})();
```

</details>

<details><summary>logs.tar.xz в base64</summary>

```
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
```

</details>
