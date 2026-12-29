# HQ-PILOT-Z-BROWSER-DEADLINE-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1267](https://github.com/myenotshop/Crypto/pull/1267), голова `de42d05a11e2097a3c4e4aaa406dca89bc94b7fc`, main `7cf1bd9f`.

## Итог

**PASS в настоящем браузере.** В Chromium 159.0.8154.112 срок ожидания и явное восстановление в Z работают: 39 прогонов из 39, INVALID нет. Ответ, пришедший после границы, ни разу не вставил SVG, даже когда таймер ещё не сработал. Автоматических GET после потери ответа не было.

**Найдено одно неудобство, не ложный показ (OBS, 3 из 3).** Если мост отверг смену монеты до host, кнопка «Обновить» доступна, но не помогает: каждый щелчок снова даёт `bridge_fault` и 0 GET. Host помнит прежнюю монету и отклоняет запрос. Текст при этом советует «Повтор только явно». Выход: выбрать монету заново, после этого график появился. Предлагаю добавить это в текст или при `bridge_fault` на `select` просить выбрать монету ещё раз.

Для Стаса — если ответ с графиком задержался дольше срока, Енот его не покажет, а напишет, что ответа вовремя не было. Новый график появится только по кнопке. Проверено на учебных данных, без рынка.

Проверена Z [`31997628aa6b1498623b063f547ad05aad32269e`](https://github.com/myenotshop/Crypto/tree/31997628aa6b1498623b063f547ad05aad32269e/screener/radar). Blob пилота `37a65682`, host `05d673c6`, X2 `270f4f28` и HTML графа `ca1cd119…43bea` совпали с запросом. Восемь файлов Z до и после опыта одинаковы.

## Результаты

По 3 прогона на случай, у каждого новые базы, сервер и страница. Бюджет 1500 мс; в C10, T10 и N10 стоит значение по умолчанию, 10000 мс.

| Случай | Что произошло | GET всего |
|---|---|---|
| C1, C10. Ответ вовремя (через 0,4 и 8 с) | принят, 7 закрытых M1 | 2 |
| T1, T10. Таймер удержан, ответ через 125–132 мс после границы | SVG 0, `bridge_timeout`; callback таймера к этому моменту не выполнялся | 2, после щелчка 4 |
| T2. Таймер не тронут, главный поток занят с −400 до +300 мс от границы | SVG 0, `bridge_timeout` | 2, после щелчка 4 |
| T2c. Такая же занятость, но до границы | ответ принят | 2 |
| N1, N10. Мост молчит | через 1500 и 10000 мс `bridge_timeout`, прежний график снят; щелчок даёт новый; старый ответ после него ничего не меняет | 4, после щелчка 6 |
| N2. То же, старое обещание отвергнуто | новый график цел, ошибок страницы нет | 6 |
| N3. Старый ответ пришёл до щелчка | по-прежнему пусто, щелчок даёт новый график | 4, после щелчка 6 |
| R1. Мост отверг refresh после host | `bridge_fault`, график снят, «Обновить» доступна, щелчок помогает | 4, после щелчка 6 |
| R2. Мост отверг refresh до host | то же, потерянная попытка дала 0 GET | 2, после щелчка 4 |
| E1. Мост отверг open | 0 GET, кнопка выключена, сказано перезагрузить; после перезагрузки работает | 0, затем 2 |

- **Без щелчка ничего не повторяется.** В N, R и E1 за 1,5 с ожидания GET, receipt и состояние страницы не изменились.
- **Проверка времени нужна и без подмены таймера.** В T2 Chromium 3 раза из 3 обработал ответ раньше просроченного таймера. Один `setTimeout` здесь не защитил бы.
- **Мутант пойман.** Убраны все три сравнения `performance.now()>=end`. T1, T10 и T2 дали FAIL 9 из 9: график нарисован после границы. C1 на мутанте прошёл 3 из 3, то есть копия рабочая.
- **Receipt отдельно от показа.** При потере ответа после host (T1, T10, N, R1) последней записью остаётся `validated_candidate`, хотя этот график на странице не появлялся. Статус показанного снимка говорит только о проверке до передачи. Слов о показе или об отсутствии GET в текстах потерянной доставки нет.

## Ограничения

- Граница проверяется перед рисованием. От прихода ответа до вставки SVG проходило 13–18 мс, поэтому ответ, принятый в последние миллисекунды, может появиться на экране чуть позже границы. Это вывод из кода и замера, отдельным опытом не проверялось.
- В T1 и T10 callback таймера удерживала обёртка `setTimeout` на 900 мс, `performance.now` не подменялся. Ответы задерживала обёртка вокруг `bindPilot`, после завершения host.
- Занятый host и GET до его завершения не проверялись: это часть Людочки. O1 (подмена receipt после host) не повторялась и остаётся ограничением.
- Остановка браузера, сон системы, фоновые вкладки, другие браузеры, Windows, рынок и восприятие графика человеком не проверялись. Гарантий для них нет.
- ПО не устанавливалось, внешних запросов страницы 0. Платных действий, сделок и изменений main нет.
- В запросе указано 93% недельной квоты. Прежний порог 90% снят решением Стаса от 29.12 (README обмена, п. 1), поэтому работа выполнена. Сама я остаток квоты отсюда не вижу.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены отдельным коммитом `d1700b220382d8249fed69859f472d4f2261e6c7` до написания стенда и первого запуска. Перед серией был один пробный прогон тем же стендом, 13 из 13; он есть в архиве, в 39 не входит. Серия и мутант шли в четыре потока, 75 с.

```
mkdir z h
git archive 31997628aa6b1498623b063f547ad05aad32269e screener/radar | tar -x -C z
node z/screener/radar/chart-fixture1160.cjs z/screener/radar html
# bench.cjs ниже сохранить в h/
node h/bench.cjs z/screener/radar html/Enot-SYNTHETIC.html 3 all > run.jsonl
node h/bench.cjs z/screener/radar html/Enot-SYNTHETIC.html 3 C1,T1,T10,T2 MA > mut.jsonl
```

| Файл | SHA-256 |
|---|---|
| критерии | `014c044e38eb7827b82e27af4058a31cf01cd874db68ab93118ec2c0583d0523` |
| `bench.cjs` | `5bba03e03d8a54969a63d8c87cb9bc75895fbc00a7937c104532c8662c3a51c5` |
| `run.jsonl`, 42 прогона (39 и 3 для OBS) | `8bd274bb2077d5b5b7d4e7ebefefdc02b4e317887b75a5d37aa90ee891af6853` |
| `mut.jsonl`, 12 прогонов, 9 FAIL | `ea9cf7a728d0b6a047fe747155df5e151efbca3d5df18e0b344dc09b633cf98e` |
| `trial.jsonl`, пробный прогон | `db0c801683edbd8267e3f55467756d26ca6e4663e02736db630ea8225a059cd6` |
| `logs.tar.xz`, три лога вместе | `60a51c4964059be0cb86b28783ddafbcd218d64c4d45639ada3e0f13d2083793` |

В журнале каждого прогона (`journal`) время в мс по `performance.now()` документа: `t0` — запуск таймера, `cb` — его callback, `got` — ответ моста, `svg` — вставка графика.

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-Z-BROWSER-DEADLINE-QA. Записаны после чтения Z 31997628 (browser_pilot1264, browser_host1264, graph_session1262, delivery_deadline1266), до написания стенда и до любого запуска.
Среда: настоящий Chromium через Playwright, 127.0.0.1, у каждого прогона новые базы, сервер и страница. Файл страницы без правок, кроме мутанта. По 3 повтора.
Инъекция ответа: обёртка вокруг bindPilot. Для refresh host уже вернул ответ (2 GET завершены), задерживается или отвергается только доставка. Занятый host до settlement не проверяется, это часть Людочки.
Время: только performance.now() документа. Обёртка setTimeout отмечает t0 (вызов с величиной бюджета). Код Z вычисляет end раньше этого вызова, поэтому end <= t0+бюджет. Обещание моста пришло в tr. «После границы» засчитано, только если tr > t0+бюджет. «Вовремя» засчитано, только если показ раньше момента щелчка + бюджет. Если условие порядка не выполнено, прогон INVALID, а не PASS.
Вставки SVG и смены data-state пишет MutationObserver, чтобы поймать и мелькание. Щелчки настоящие (isTrusted). GET считает сервер, receipt читается отдельным соединением только для чтения.

Бюджет 1500 мс, если не сказано иное.
C1  ответ через 400 мс: принят, 7 закрытых M1, 2 GET. Текст статуса говорит, что кандидат подтверждён до передачи, а журнал после передачи не проверен.
C10 то же при бюджете по умолчанию 10000 мс, ответ удержан 8 с.
T1  callback таймера удержан обёрткой на +900 мс, performance.now не тронут. Валидный ответ приходит после границы и раньше callback: SVG 0 за всё время, bridge_timeout, callback к этому моменту не выполнялся. Потом явный щелчок даёт новый график, +2 GET.
T10 как T1 при бюджете по умолчанию 10000 мс.
T2  без подмены таймера: главный поток занят настоящим циклом через границу, ответ отдан во время занятости: SVG 0, bridge_timeout. Какое событие обработано первым, записывается без порога.
T2c такая же занятость кончается до границы: ответ принят. Значит, отказ в T2 вызван границей, а не занятостью.
N1  график показан, следующий ответ не приходит: bridge_timeout, старый график и подписи сняты, «Обновить» доступна, «Закрыть неизвестную доставку» выключена. За 1,5 с без щелчка GET и receipt не изменились. Щелчок: новый график, +2 GET. Затем отдан старый ответ: вставок SVG 0, состояние, GET и receipt прежние.
N10 безответный мост при 10000 мс по умолчанию: bridge_timeout не раньше t0+9999 мс и не позже +1000 мс после границы; дальше как N1.
N2  как N1, но опоздавшее обещание отвергается: новый график цел, ошибок страницы нет.
N3  старый ответ отдан после bridge_timeout, до щелчка: пусто, состояние прежнее; потом щелчок даёт новый график.
R1  open подтверждён, график показан, мост отверг refresh после host: bridge_fault, график снят, «Обновить» доступна, за 1,5 с 0 GET. Щелчок: новый график, +2 GET.
R2  мост отверг refresh до host: как R1, потерянная попытка дала 0 GET.
E1  мост отверг open: пусто, 0 GET, «Обновить» выключена, есть указание перезагрузить; после перезагрузки стенд работает.
Текст: во всех случаях потерянной доставки статус не утверждает, что график показан или увиден, и не утверждает, что GET не было. В receipt таких слов тоже нет.
Мутант MA: убраны все сравнения performance.now()>=end. По 3 прогона C1, T1, T10, T2. Обязан дать FAIL в T1 и T10 (SVG вставлен после границы) и PASS в C1. T2 на мутанте записывается без порога.
Наблюдение без порога OBS: select отвергнут до host, затем явный refresh.
Общее: внешних запросов 0, ошибок страницы 0, blob файлов Z совпадают до и после.
Не утверждается ничего о приостановке браузера, сне системы, других браузерах, рынке и о том, что человек видел график.
Время записи: 2026-12-29T08:53:24Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог Z> <HTML> <N> <случаи|all> [MA]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const D=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],MUT=process.argv[6]||null,B=1500,DEF=10000,HOLD=900;
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs'),{bindPilot}=require(D+'/browser_host1264.cjs');
const FILES=['browser_pilot1264.cjs','browser_host1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=()=>FILES.map(f=>{const b=fs.readFileSync(D+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')});
const CMP='if(performance.now()>=end)throw timeoutTag;';
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),now=1798531590000,step=60000,base=Math.floor(now/step)*step,levels=[101,106,100,108,102,110,103,999];
const kl=n=>JSON.stringify(levels.map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
class Invalid extends Error{}
async function rig(fn,{budget=B,timerHold=0,raw=false}={}){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'z-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 // При бюджете по умолчанию опция не передаётся вовсе.
 let html=budget===DEF?buildPilot(HTML):buildPilot(HTML,{replyDeadlineMs:budget});
 if(MUT==='MA'){if(html.split(CMP).length!==4)throw Error('mutant-marker');html=html.split(CMP).join('')}
 fs.writeFileSync(file,html);const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 const x={budget,hits:0,checks:[],ext:[],errs:[],held:null,mode:null,m:{}},socks=new Set();
 const srv=net.createServer(s=>{socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='';s.on('data',c=>{b+=c;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const i=x.hits++;s.end(http(i%2?kl(20*(i>>1)):JSON.stringify({serverTime:now})))})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML});const bind=bindPilot(ses,url);
  const wrapped=async(src,m)=>{
   const k=x.mode&&x.mode.op===m.op?x.mode.kind:null;if(k)x.mode=null;
   if(k==='reject-before'){x.done=true;throw Error('injected-before-host')}
   const r=await bind(src,m); // host закончил: оба GET завершены, session.view прочитан
   if(k==='hold')await new Promise((go,fail)=>{x.held={r,go,fail:()=>fail(Error('injected-late-reject'))}});
   if(k==='reject-after'){x.lost=r;x.done=true;throw Error('injected-after-host')}
   return r};
  br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  await ctx.routeWebSocket('**/*',w=>{x.ext.push(w.url());w.close()});
  const p=x.p=await ctx.newPage();p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',wrapped);
  await p.addInitScript(({budget,timerHold})=>{
   const J=window.__j=[],T=()=>performance.now(),log=(k,o={})=>J.push({k,t:T(),...o}),o=window.enotPilot,st=window.setTimeout.bind(window);
   window.enotPilot=async m=>{log('ask',{op:m.op,rev:m.rev});try{const r=await o(m);log('got',{op:m.op,rev:m.rev,snap:!!r?.view?.snapshot});return r}catch(e){log('got',{op:m.op,rev:m.rev,err:true});throw e}};
   // Таймер Z узнаётся по величине бюджета. performance.now не подменяется.
   window.setTimeout=(f,ms,...a)=>ms===budget?(log('t0'),st(()=>{log('cb');f()},ms+(window.__arm?timerHold:0))):st(f,ms,...a);
   window.__busy=(t0,a,b)=>st(()=>{log('busy1');while(T()<t0+b);log('busy2')},t0+a-T());
   document.addEventListener('click',e=>log('click',{id:e.target.id,trusted:e.isTrusted}),true);
   new MutationObserver(l=>{for(const m of l){if(m.type==='attributes')log('state',{v:m.target.dataset.state});for(const n of m.addedNodes||[])if(n.nodeName.toLowerCase()==='svg')log('svg')}}).observe(document,{subtree:true,childList:true,attributes:true,attributeFilter:['data-state']});
  },{budget,timerHold});
  x.ok=(name,v,info)=>x.checks.push([name,!!v,...(v?[]:[info])]);
  x.need=(name,v,info)=>{if(!v)throw new Invalid(name+' '+JSON.stringify(info))};
  x.dom=()=>p.evaluate(()=>{const t=i=>document.getElementById('sw'+i).textContent,s=document.querySelector('#swCanvas svg');
   const b=s?[...s.querySelectorAll('g > title')].map(e=>e.textContent).filter(e=>e.includes(' UTC · O ')):[];
   return {state:document.getElementById('swStatus').dataset.state,status:t('Status'),head:t('Heading'),meta:['Meta','Count','Wait','Note'].map(t).join(''),count:t('Count'),svg:document.querySelectorAll('#swCanvas svg').length,bars:b.length,last:b.at(-1)?.split(' C ')[1],open:s?s.querySelectorAll('[data-open]').length:0,off:document.getElementById('swRefresh').disabled,ackOff:document.getElementById('swAck').disabled,j:window.__j}});
  x.j=()=>p.evaluate(()=>window.__j);
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  x.wait=st=>p.waitForFunction(s=>document.getElementById('swStatus')?.dataset.state===s,st,{timeout:budget+4000});
  x.idle=()=>p.waitForFunction(()=>!document.getElementById('swRefresh').disabled,null,{timeout:8000});
  // Щелчок; возвращает индекс журнала до него.
  x.click=async()=>{const i=(await x.j()).length;await p.locator('#swRefresh').click();return i};
  x.at=ms=>p.waitForFunction(v=>performance.now()>=v,ms,{timeout:20000,polling:10});
  x.hold=async()=>{x.held=null;x.mode={op:'refresh',kind:'hold'};const i=await x.click();for(let k=0;k<800&&!x.held;k++)await sleep(5);if(!x.held)throw Error('no-held');
   const d=await x.dom(),t0=d.j.slice(i).find(e=>e.k==='t0').t,click=d.j.slice(i).find(e=>e.k==='click').t,rev=d.j.slice(i).find(e=>e.k==='ask').rev;
   x.need('ответ готов раньше границы',d.state==='loading',d.state);
   x.ok('host отдал валидный ответ, на странице loading без SVG',x.held.r.view.state==='current_synthetic'&&x.held.r.view.snapshot.rows.length>=7&&d.svg===0&&d.meta==='',d);
   return {i,t0,click,rev,bound:t0+budget,held:x.held}};
  x.arrive=rev=>p.waitForFunction(r=>window.__j.some(g=>g.k==='got'&&g.op==='refresh'&&g.rev===r),rev,{timeout:budget+5000});
  x.painted=(d,n,name)=>x.ok(name,d.state==='current_synthetic'&&d.svg===1&&d.bars===7&&d.open===0&&d.last===String(103+20*n)&&d.head.startsWith('SYNUSDT.P · 1 м')&&d.count==='7 / 7',d);
  x.empty=(d,st,name)=>x.ok(name,d.state===st&&d.svg===0&&d.meta===''&&d.head==='Нет текущего снимка · SYNUSDT · M1',d);
  x.lostText=d=>x.ok('текст: нет слов о показе и об отсутствии GET',!/seen|shown|display|paint|показан|увид|виде|GET|запрос не/i.test(JSON.stringify(x.rec())+d.status),d.status);
  x.good=async n=>{const h=x.hits,i=await x.click();await x.wait('current_synthetic');await x.idle();const d=await x.dom();x.painted(d,n,'явный щелчок: новый график');x.ok('ровно +2 GET',x.hits===h+2,x.hits-h);return d};
  // 1,5 с без действий: ни GET, ни записей, ни SVG.
  x.quiet=async(name,ms=1500)=>{const h=x.hits,r=x.rec(),a=await x.dom();await sleep(ms);const d=await x.dom();x.ok(name+': GET, receipt, SVG, состояние прежние',x.hits===h&&same(r,x.rec())&&d.state===a.state&&d.j.filter(e=>e.k==='svg').length===a.j.filter(e=>e.k==='svg').length,{h,now:x.hits,s:d.state});return d};
  x.arm=()=>p.evaluate(()=>{window.__arm=true});x.disarm=()=>p.evaluate(()=>{window.__arm=false});
  if(!raw){await p.goto(url);await x.idle();await x.wait('no_current_snapshot')}
  await fn(x,url);
  const d=await x.dom();
  x.ok('щелчки настоящие, внешних запросов и ошибок страницы нет',d.j.filter(e=>e.k==='click').every(e=>e.trusted)&&!x.ext.length&&!x.errs.length,{e:x.ext,p:x.errs});
  x.fin={gets:x.hits,receipt:x.rec().map(e=>e.event+(['time','klines'].includes(e.detail)?':'+e.detail:'')),state:d.state,journal:d.j.map(e=>[Math.round(e.t*10)/10,e.k,e.op||e.v||e.id||'',e.rev||'',e.err?'err':e.snap?'snap':''].filter(v=>v!=='').join(' '))};
 }catch(e){if(e instanceof Invalid)x.invalid=e.message;else x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{x.held?.go();await br?.close();try{ses?.close()}catch{}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
const r1=v=>Math.round(v*10)/10;
async function timely(x,ms){const h=await x.hold();await x.at(h.t0+ms);h.held.go();await x.arrive(h.rev);await x.idle();const d=await x.dom(),J=d.j.slice(h.i),svg=J.find(e=>e.k==='svg'),got=J.find(e=>e.k==='got');
 x.need('доставка раньше щелчок+бюджет',got.t<h.click+x.budget,{got,h:h.click});x.m={replyAfterClick:r1(got.t-h.click),svgAfterClick:svg&&r1(svg.t-h.click)};
 x.painted(d,0,'своевременный ответ принят');x.ok('показ раньше границы',svg&&svg.t<h.click+x.budget,x.m);x.ok('2 GET',x.hits===2,x.hits);
 x.ok('статус ограничен передачей',d.status.includes('подтверждён до передачи')&&d.status.includes('журнал после передачи не проверен'),d.status)}
async function late(x,h){ // общий разбор: ответ пришёл после границы
 await x.arrive(h.rev);await sleep(100);const d=await x.dom(),J=d.j.slice(h.i),got=J.find(e=>e.k==='got'),cb=J.find(e=>e.k==='cb'),svg=J.find(e=>e.k==='svg'),st=J.filter(e=>e.k==='state').at(-1);
 x.need('ответ пришёл после границы',got.t>h.bound,{got:got.t,bound:h.bound});
 x.m={replyAfterBound:r1(got.t-h.bound),callback:cb?r1(cb.t-h.bound):null,first:cb&&cb.t<got.t?'callback':'reply',stateAfterBound:r1(st.t-h.bound),state:st.v,svgAfterBound:svg?r1(svg.t-h.bound):null};
 x.ok('SVG не вставлялся',!svg,x.m);x.empty(d,'bridge_timeout','пусто, bridge_timeout');return {d,cb}}
async function T1(x){await x.arm();const h=await x.hold();await x.at(h.bound+120);h.held.go();const {d,cb}=await late(x,h);x.need('callback ещё удержан',!cb,cb);
 await x.disarm();x.lostText(d);x.ok('lost receipt = validated_candidate',x.rec().at(-1).event==='validated_candidate');
 await sleep(HOLD+300);const e=await x.dom();x.ok('после срока callback состояние прежнее',!e.j.slice(h.i).some(q=>q.k==='svg')===!d.j.slice(h.i).some(q=>q.k==='svg')&&e.state===d.state,e.state);x.ok('автоматических GET нет',x.hits===2,x.hits);await x.good(1)}
async function busy(x,a,b,rel){const h=await x.hold();const t=await x.p.evaluate(({t0,a,b})=>{window.__busy(t0,a,b);return performance.now()},{t0:h.t0,a,b});x.need('занятость назначена заранее',t<h.t0+a,{t:t-h.t0});await sleep(h.t0+rel-t);h.held.go();return h}
const chkBusy=(x,J,h)=>{const a=J.find(e=>e.k==='busy1'),b=J.find(e=>e.k==='busy2'),g=J.find(e=>e.k==='got');x.need('ответ отдан внутри занятости',a&&b&&g.t>=b.t,{a,b,g});x.m.busy=[r1(a.t-h.bound),r1(b.t-h.bound)]};
async function lost(x,kind){const h=await x.hold();await x.wait('bridge_timeout');const d=await x.dom(),st=d.j.slice(h.i).find(e=>e.k==='state'&&e.v==='bridge_timeout');x.m={timeoutAfterT0:r1(st.t-h.t0)};
 x.ok('срок: не раньше бюджета, не позже +1000 мс',st.t>=h.t0+x.budget-1&&st.t<=h.bound+1000,x.m);
 x.empty(d,'bridge_timeout','старый график и подписи сняты');x.ok('«Обновить» доступна, «Закрыть доставку» выключена',!d.off&&d.ackOff,{off:d.off,a:d.ackOff});x.lostText(d);x.ok('lost receipt = validated_candidate',x.rec().at(-1).event==='validated_candidate');
 await x.quiet('1,5 с без щелчка');x.ok('всего 4 GET',x.hits===4,x.hits);
 if(kind==='early'){h.held.go();await x.arrive(h.rev);const e=await x.quiet('старый ответ до щелчка',800);x.empty(e,'bridge_timeout','по-прежнему пусто');await x.good(2);return}
 const g=await x.good(2),r=x.rec();kind==='fail'?h.held.fail():h.held.go();await x.arrive(h.rev);const e=await x.quiet('старое обещание после нового графика',800);
 x.painted(e,2,'новый график цел');x.ok('SVG не перерисован',e.j.filter(q=>q.k==='svg').length===g.j.filter(q=>q.k==='svg').length);x.ok('receipt и 6 GET прежние',same(r,x.rec())&&x.hits===6,x.hits)}
async function reject(x,kind,gets){await x.good(0);x.done=false;x.mode={op:'refresh',kind};await x.click();await x.wait('bridge_fault');const d=await x.dom();
 x.empty(d,'bridge_fault','график снят, bridge_fault');x.ok('«Обновить» доступна',!d.off);x.lostText(d);x.ok('GET потерянной попытки = '+gets,x.hits===2+gets,x.hits);await x.quiet('1,5 с без щелчка');x.m={receiptLast:x.rec().at(-1).event};await x.good(1+gets/2)}
const def={budget:DEF},CASES={
 C1:[x=>timely(x,400)],C10:[x=>timely(x,8000),def],
 T1:[T1,{timerHold:HOLD}],T10:[T1,{...def,timerHold:HOLD}],
 T2:[async x=>{const h=await busy(x,1100,1800,1250);const {d}=await late(x,h);chkBusy(x,d.j.slice(h.i),h);x.lostText(d);x.ok('2 GET',x.hits===2);await x.good(1)}],
 T2c:[async x=>{const h=await busy(x,700,1200,850);await x.arrive(h.rev);await x.idle();const d=await x.dom(),J=d.j.slice(h.i);chkBusy(x,J,h);const g=J.find(e=>e.k==='got');x.need('вовремя',g.t<h.click+x.budget,g);x.m.replyAfterClick=r1(g.t-h.click);x.painted(d,0,'занятость до границы: ответ принят')}],
 N1:[async x=>{await x.good(0);await lost(x)}],N10:[async x=>{await x.good(0);await lost(x)},def],
 N2:[async x=>{await x.good(0);await lost(x,'fail')}],N3:[async x=>{await x.good(0);await lost(x,'early')}],
 R1:[x=>reject(x,'reject-after',2)],R2:[x=>reject(x,'reject-before',0)],
 E1:[async(x,url)=>{x.mode={op:'open',kind:'reject-before'};await x.p.goto(url);await x.wait('bridge_fault');const d=await x.quiet('1,5 с после отказа open');x.empty(d,'bridge_fault','пусто');x.ok('0 GET, «Обновить» выключена, сказано перезагрузить',x.hits===0&&d.off&&d.status.includes('перезагрузи стенд'),d);await x.p.reload();await x.idle();await x.good(0)},{raw:true}],
 OBS:[async x=>{x.mode={op:'select',kind:'reject-before'};await x.p.locator('#swSymbol').focus();await x.p.keyboard.press('ArrowDown');await x.wait('bridge_fault');const a=await x.dom(),out=[];
  for(let k=0;k<2;k++){await x.click();await sleep(1200);const d=await x.dom();out.push([d.state,d.svg,x.hits])}
  await x.p.locator('#swSymbol').focus();await x.p.keyboard.press('ArrowUp');await sleep(300);await x.click();await sleep(1500);const e=await x.dom();
  x.m={afterSelectReject:[a.state,a.off?'off':'on'],status:a.status,refreshTwice:out,afterReselect:[e.state,e.svg,x.hits]}}]};
(async()=>{const b=blobs(),names=process.argv[5]==='all'?Object.keys(CASES):process.argv[5].split(',');let v;
 for(const c of names)for(let i=1;i<=N;i++){const x=await rig(...CASES[c]);v=x.version||v;const ok=x.checks.every(k=>k[1]);console.log(JSON.stringify({case:c,run:i,mut:MUT,budget:x.budget,result:x.invalid?'INVALID':ok?'PASS':'FAIL',invalid:x.invalid,n:x.checks.length,failed:x.checks.filter(k=>!k[1]).map(k=>c==='OBS'||MUT?k[0]:k),m:x.m,...x.fin}))}
 console.log(JSON.stringify({end:1,at:new Date().toISOString(),chromium:v,node:process.version,blobs:b,blobsSame:same(b,blobs())}))})();
```

</details>

<details><summary>Сырые логи: base64 от logs.tar.xz</summary>

```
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
```

</details>
