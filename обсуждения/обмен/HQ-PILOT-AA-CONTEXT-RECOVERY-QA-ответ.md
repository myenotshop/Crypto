# HQ-PILOT-AA-CONTEXT-RECOVERY-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1269](https://github.com/myenotshop/Crypto/pull/1269), голова `d02379235f0c12a72e28b75daeea5d4caf6603e5`, main `06f42b6c`.

## Итог

**PASS в настоящем браузере.** В Chromium 159.0.8154.112 исправление AA работает: 21 прогон из 21, INVALID нет. Если смена монеты потерялась, один щелчок «Обновить» даёт график выбранной монеты: 2 GET, одна попытка ALT. До щелчка страница пуста и сама ничего не запрашивает.

**Прежняя ошибка на Z1 воспроизведена, 6 из 6.** Там после потери смены монеты два щелчка «Обновить» подряд дают `bridge_fault` и 0 GET.

Для Стаса — если переключение монеты потерялось по дороге, кнопка «Обновить» теперь загружает именно ту монету, что выбрана на экране. Раньше она в этом случае не помогала. Проверено на учебных данных, без рынка.

Проверена AA [`ddba33f712604d8dbb94033b5c1f9eb7c0186473`](https://github.com/myenotshop/Crypto/tree/ddba33f712604d8dbb94033b5c1f9eb7c0186473/screener/radar). Blob host `87bb7aaf`, пилота `37a65682`, X2 `270f4f28` и HTML графа `ca1cd119…43bea` совпали с запросом. Восемь рабочих файлов AA до и после опыта одинаковы.

## Результаты

По 3 прогона на случай, у каждого новые базы, сервер и страница. Бюджет ответа 1500 мс. Каждый случай, кроме K2, начинается с подтверждённого графика SYN (2 GET, generation 1).

| Случай | Сразу после сбоя | После щелчка «Обновить» |
|---|---|---|
| L. Смена на ALT потеряна до host | `bridge_fault`, пусто, 0 GET | host переведён на ALT один раз, +2 GET, 1 попытка ALT generation 2, график ALT |
| D1. Смена задержана, доставлена после нового графика | `bridge_timeout`, пусто, 0 GET | как в L; затем старая смена отвергнута, все слои прежние |
| D2. То же, но доставлена, пока новый GET ещё идёт | `bridge_timeout`, пусто, 0 GET | старая смена отвергнута, попытка не прервана, график ALT, всего +2 GET |
| D3. То же, но человек уже вернул SYN | `bridge_timeout`, пусто, 0 GET | график SYN; старая смена на ALT отвергнута, host остался на SYN |
| A. Смена дошла до host, потерян ответ | `bridge_fault`, пусто, 0 GET | host повторно не переводится, generation остаётся 2, +2 GET, график ALT |
| K1. `ack` SYN при показанном графике ALT | отвергнут, все слои прежние | обычное обновление ALT работает, +2 GET |
| K2. `ack` ALT при host на SYN и незакрытой истории | отвергнут: 0 GET, 0 строк, host не переведён | см. ниже |

- **K2 показывает, что отказ настоящий.** После явного перевода на ALT тот же щелчок «Закрыть неизвестную доставку» принят и пишет ровно одну строку `unresolved_on_restart`, 0 GET. Затем «Обновить» даёт график ALT.
- **Старая смена приходила через 3,2–3,6 с после отправки,** то есть позже срока страницы и позже нового щелчка.
- **Показ проверен отдельно от кандидата.** Id попытки совпал в receipt, ответе моста и host. На странице отдельно подтверждены одна новая вставка SVG, 7 закрытых свечей, последнее закрытие 123 вместо 103 и непустые пиксели области графика. После потери пикселей графика 0.

**Чувствительность стенда,** по одному прогону семи случаев на каждой порче host:

| Порча | Упали | Прошли |
|---|---|---|
| MR. Снята проверка номера команды | D1, D2, D3 | L, A, K1, K2 |
| MK. Снят запрет `ack` с другой монетой | K1, K2 | L, D1, D2, D3, A |
| MB. «Обновить» всегда меняет контекст | все семь, в том числе A | — |

На MR в D3 страница показывает SYN, а host уже стоит на ALT. Защищает от этого именно проверка номера.

## Ограничения

- **GET не содержит монету.** Стенд T/V/W всегда отправляет `GET /fixture`. Монета подтверждена по контексту host, receipt и заголовку, но не по самому запросу. Перед подключением настоящего источника это надо проверить отдельно.
- **K1 и K2 обычными действиями не достигнуты.** После смены монеты кнопка «Закрыть» выключается. В K1 `ack` отправлен скриптом через мост страницы. В K2 скрипт изменил значение списка без события `change`, а щелчок по кнопке настоящий. Незавершённая попытка в K2 внесена в базу заранее, а не получена сбоем.
- В L и D1–D3 до следующей команды host ещё хранит снимок SYN, хотя страница уже пуста. Это не ложный показ, но `session.view` нельзя считать признаком того, что видит человек.
- В K2 у host в состоянии `unresolved` поле контекста пустое. Что он не переведён, видно по отсутствию вызова `setContext`.
- Потери и задержки вносила обёртка вокруг `bindPilot`; сами файлы AA не менялись. Настоящий обрыв канала браузера не проверялся.
- Снимок экрана подтверждает отрисовку, но не то, что человек увидел график.
- O1 (подмена receipt после host) не проверялась и исправленной не считается. Сроки Z, исключение внутри `setContext` и занятый host при потере смены не повторялись. Другие браузеры, Windows и рынок не проверялись.
- Критерии не слепые: до них я прочитала код AA и собственный тест Людочки.
- В запросе указано 93% недельной квоты. Порог 90% снят решением Стаса от 29.12 (README обмена, п. 1), поэтому работа выполнена. Остаток квоты отсюда не виден.
- ПО не устанавливалось, внешних запросов страницы 0. Платных действий, сделок и изменений main нет.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `0c2721ef`](https://github.com/myenotshop/Crypto/commit/0c2721ef7396487b3a12376c8f5bdabab3160901) до написания стенда и первого запуска. Перед серией был один пробный прогон тем же стендом, 7 из 7; он есть в архиве, в 21 не входит. Всё вместе в четыре потока заняло 64 с.

```
mkdir aa z1 h
git archive ddba33f712604d8dbb94033b5c1f9eb7c0186473 screener/radar | tar -x -C aa
git archive 9d2a62739c7f14f432e1ac3d44a133d24821e655 screener/radar | tar -x -C z1
node aa/screener/radar/chart-fixture1160.cjs aa/screener/radar html
# bench.cjs ниже сохранить в h/
node h/bench.cjs aa/screener/radar html/Enot-SYNTHETIC.html 3 all > run.jsonl
node h/bench.cjs z1/screener/radar html/Enot-SYNTHETIC.html 3 L,D1 z1 > z1.jsonl
for m in MR MK MB; do node h/bench.cjs aa/screener/radar html/Enot-SYNTHETIC.html 1 all $m; done > mut.jsonl
```

| Файл | SHA-256 |
|---|---|
| критерии | `1116f3dc288900045db9cc93680d7ec13c847be826db1768b86696db68a81574` |
| `bench.cjs` | `10bfc36069c3d079c3ca798b7f5d1c3b4a2e284534ab4dd2d595876bde707036` |
| `run.jsonl`, 21 прогон AA | `0afec7476a49fcc4346fe82d342179aeb7d3c20a0a50607f5038dde8af116d99` |
| `z1.jsonl`, 6 прогонов Z1 | `a0b4c5e613549a7d1710b496f8e49ec73ffb4fdb572667658ad29e0658f1f33c` |
| `mut.jsonl`, 21 прогон порченых копий, 12 FAIL | `a12c57a296dac5add9edd31b800a01aa64fccb7e49cdf5b503376c078a591b34` |
| `trial.jsonl`, пробный прогон | `9b6da5a715fca06638c6b59443336bf42f8b7f538554504a912d555febd39f54` |
| `logs.tar.xz`, четыре лога вместе | `636898fae66e400291e6cf592dbb4ab711a8187cb8ea3350f24ac88b8dec8d62` |

В `z1.jsonl` отметка PASS означает, что ошибка воспроизведена. В журнале прогона: `layers` — срез всех слоёв по шагам (GET, вызовы `setContext`, строки receipt, SVG сейчас/вставок всего, пиксели, последнее закрытие, контекст host); `bridge` — судьба каждой команды; `journal` — события страницы в мс.

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-AA-CONTEXT-RECOVERY-QA. Записаны после чтения AA ddba33f7 (browser_host1264, browser_pilot1264, graph_session1262, context_recovery1268), до написания стенда и до любого запуска. Свой тест Людочки прочитан, поэтому критерии не слепые.
Среда: настоящий установленный Chromium через Playwright, 127.0.0.1, у каждого прогона новые базы, сервер и страница. Файлы AA без правок. Бюджет ответа 1500 мс. По 3 повтора.
Действия: монета меняется клавишей на сфокусированном списке, кнопки нажимаются мышью; события change и click обязаны быть isTrusted. Исключения названы в K1 и K2.
Потеря и задержка: обёртка вокруг bindPilot, сам host не меняется. «До host» значит, что bindPilot не вызван. Вызовы session.setContext считает обёртка объекта session.
Слои записываются отдельно: GET на сокете; receipt отдельным соединением только для чтения (попытка, монета, generation, событие); контекст host; ответ моста; вставка SVG через MutationObserver; пиксели снимка экрана области графика. validated_candidate сам по себе показом не считается.
Начало каждого случая, кроме K2: щелчок «Обновить», подтверждённый график SYN, 2 GET, 1 попытка SYN, generation 1.

L  select ALT потерян до host. Сразу: bridge_fault, SVG и подписи сняты, пиксели пустые, 0 новых GET и строк receipt, setContext не вызван, «Обновить» доступна, «Закрыть доставку» выключена. За 1,5 с без действий ничего не меняется. Один щелчок «Обновить»: ровно один setContext (2, ALT), ровно +2 GET, ровно одна новая попытка, вся ALT generation 2, последнее событие validated_candidate; одна вставка SVG, заголовок ALTUSDT.P, 7 закрытых M1, последнее закрытие 123, а не 103.
D1 select ALT удержан до host дольше срока: bridge_timeout, пусто, 0 GET. Щелчок «Обновить» даёт график ALT, как в L. Затем удержанный select доставлен: host отвергает его как pilot-binding-context; setContext, контекст и снимок host, GET, receipt, SVG (разметка и число вставок), пиксели прежние ещё 1 с.
D2 как D1, но старый select доставлен, пока первый GET нового refresh удержан на сокете: отвергнут, попытка не superseded, итог как в L, всего +2 GET.
D3 как D1, но до доставки человек вернул SYN и обновил: на странице новый график SYN. Старый select ALT отвергнут, host и страница остаются на SYN, лишних GET нет.
A  select ALT дошёл до host, потерян ответ: bridge_fault, пусто, 0 GET, setContext (2, ALT) уже был. Щелчок «Обновить»: новых setContext 0, generation остаётся 2, +2 GET, график ALT.
K1 график ALT показан. Из главного кадра страницы прямо через мост отправлен ack SYN со следующим rev: отвергнут; setContext, контекст и снимок host, GET, receipt, SVG прежние. Следующий щелчок «Обновить» работает: +2 GET, setContext 0. Отправка скриптом, потому что кнопка в этом состоянии выключена.
K2 в receipt заранее внесена одна незавершённая попытка. Щелчок «Обновить» даёт historical_delivery_unresolved и 0 GET. Значение списка изменено скриптом на ALT без события change, затем настоящий щелчок по «Закрыть неизвестную доставку»: страница сама отправляет ack ALT при контексте SYN. Он отвергнут: 0 GET, 0 строк, setContext 0. Контроль, что тот же ack с верной монетой действует: «Обновить» (setContext ALT, 0 GET, снова unresolved), «Закрыть» (ровно одна строка unresolved_on_restart, 0 GET), «Обновить» (+2 GET, график ALT).

Контрпример Z1 9d2a6273, по 3 повтора L и D1: два щелчка «Обновить» подряд дают bridge_fault, 0 GET, 0 строк, SVG нет. Если на Z1 график появится, стенд не воспроизводит OBS.
Чувствительность, порченые копии host AA, по 1 прогону: MR снята проверка rev, обязаны упасть D1, D2, D3; MK снят запрет ack с другой монетой, обязаны упасть K1, K2; MB refresh всегда меняет контекст, обязан упасть A.
Общее: внешних запросов 0, ошибок страницы 0, blob AA до и после одинаковы. Не выполнено условие порядка (например, GET не удержан) - INVALID, а не PASS.
Не проверяется и не утверждается: O1 (подмена receipt после host), сроки Z, исключение внутри setContext, занятый host при потере select, рынок, другие браузеры, что человек увидел график.
Время записи: 2026-12-29T09:07:32Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог> <HTML> <N> <случаи|all> [z1|MR|MK|MB]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const D=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],V=process.argv[6]||'aa',B=1500;
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs');
const FILES=['browser_host1264.cjs','browser_pilot1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=()=>FILES.map(f=>{const b=fs.readFileSync(D+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')});
const MUT={MR:['||rev<=current.rev',''],MK:["if(op==='ack'&&(sym!==current.sym||!current.bound))deny();",''],MB:["const rebind=op==='select'","const rebind=op==='refresh'||op==='select'"]}[V];
// Порча только в памяти, файлы на диске не меняются.
const {bindPilot}=(()=>{let s=fs.readFileSync(D+'/browser_host1264.cjs','utf8');if(MUT){if(s.split(MUT[0]).length!==2)throw Error('mutant-marker');s=s.replace(MUT[0],MUT[1])}const m={exports:{}};Function('module','exports','require',s)(m,m.exports,require);return m.exports})();
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),sha=s=>crypto.createHash('sha256').update(s).digest('hex').slice(0,16),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const now=1798531590000,step=60000,base=Math.floor(now/step)*step,levels=[101,106,100,108,102,110,103,999];
const kl=n=>JSON.stringify(levels.map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
class Invalid extends Error{}
async function rig(fn,history){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'aa-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 fs.writeFileSync(file,buildPilot(HTML,{replyDeadlineMs:B}));const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 if(history){const d=new DatabaseSync(receipt),id=crypto.randomUUID(),q=d.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,1,?,?,?)');q.run(id,'SYNUSDT','started','synthetic_loopback');q.run(id,'SYNUSDT','read_intent','time');d.close()}
 const x={hits:0,lines:[],ctx:[],bridge:[],log:[],checks:[],ext:[],errs:[],held:null,mode:null,wire:null,wireNext:false},socks=new Set();
 const srv=net.createServer(s=>{socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='';s.on('data',c=>{b+=c;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const i=x.hits++;x.lines.push(b.split('\r\n')[0]);
  const go=()=>s.end(http(i%2?kl(20*(i>>1)):JSON.stringify({serverTime:now})));if(x.wireNext){x.wireNext=false;x.wire=go}else go()})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML});
  const sc=ses.setContext.bind(ses);ses.setContext=(g,s)=>{x.ctx.push([g,s]);return sc(g,s)};
  const bind=bindPilot(ses,url);
  const wrapped=async(src,m)=>{
   const e={op:m.op,rev:m.rev,sym:m.sym};x.bridge.push(e);
   const k=x.mode&&x.mode.op===m.op?x.mode.kind:null;if(k)x.mode=null;
   if(k==='lost-before'){e.lost='before';throw Error('injected-before-host')}
   if(k==='hold-before'){e.held=true;await new Promise(go=>{x.held={e,go}})}
   let r;try{r=await bind(src,m);e.host=r.view.state;e.attempt=r.view.snapshot?.attempt}catch(q){e.host='deny:'+q.message;throw q}finally{e.done=true}
   if(k==='lost-after'){e.lost='after';throw Error('injected-after-host')}
   return r};
  br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  await ctx.routeWebSocket('**/*',w=>{x.ext.push(w.url());w.close()});
  const p=x.p=await ctx.newPage(),eye=await(await br.newContext()).newPage();p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',wrapped);
  await p.addInitScript(()=>{const J=window.__j=[],log=(k,o={})=>J.push({k,t:performance.now(),...o}),o=window.enotPilot;
   // Только запись: сообщение и ответ проходят без изменений.
   window.enotPilot=async m=>{window.__last=m;log('ask',{op:m.op,rev:m.rev,v:m.sym});try{const r=await o(m);log('got',{op:m.op,rev:m.rev,v:r?.view?.state});return r}catch(e){log('got',{op:m.op,rev:m.rev,v:'rejected'});throw e}};
   for(const n of ['click','change'])document.addEventListener(n,e=>log(n,{id:e.target.id,trusted:e.isTrusted,v:e.target.value}),true);
   new MutationObserver(l=>{for(const m of l){if(m.type==='attributes')log('state',{v:m.target.dataset.state});for(const [q,k] of [[m.addedNodes,'svg+'],[m.removedNodes,'svg-']])for(const n of q||[])if(n.nodeName.toLowerCase()==='svg')log(k)}}).observe(document,{subtree:true,childList:true,attributes:true,attributeFilter:['data-state']})});
  x.ok=(name,v,info)=>x.checks.push([name,!!v,...(v?[]:[info])]);
  x.need=(name,v,info)=>{if(!v)throw new Invalid(name+' '+JSON.stringify(info))};
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT seq,attempt,generation g,symbol,event,detail FROM receipts ORDER BY seq').all().map(r=>({...r}))}finally{d.close()}};
  const pixels=async()=>{const b=(await p.locator('#swCanvas').screenshot()).toString('base64');return eye.evaluate(async b=>{const m=await createImageBitmap(await(await fetch('data:image/png;base64,'+b)).blob()),c=new OffscreenCanvas(m.width,m.height).getContext('2d');c.drawImage(m,0,0);const a=c.getImageData(8,8,m.width-16,m.height-16).data;let n=0,h=0;for(let i=0;i<a.length;i+=4){if(a[i]!==16||a[i+1]!==27||a[i+2]!==41)n++;h=(h*31+a[i]*65536+a[i+1]*256+a[i+2])>>>0}return [n,h]},b)};
  // Единый срез всех слоёв. Чтение session.view снимок не меняет.
  x.snap=async step=>{const d=await p.evaluate(()=>{const t=i=>document.getElementById('sw'+i).textContent,s=document.querySelector('#swCanvas svg');
    const b=s?[...s.querySelectorAll('g > title')].map(e=>e.textContent).filter(e=>e.includes(' UTC · O ')):[];
    return {state:document.getElementById('swStatus').dataset.state,head:t('Heading'),meta:['Meta','Count','Wait','Note'].map(t).join(''),count:t('Count'),svg:document.querySelectorAll('#swCanvas svg').length,bars:b.length,last:b.at(-1)?.split(' C ')[1],html:s?.outerHTML||'',off:document.getElementById('swRefresh').disabled,ackOff:document.getElementById('swAck').disabled,sel:document.getElementById('swSymbol').value,j:window.__j}});
   d.ins=d.j.filter(e=>e.k==='svg+').length;d.html=d.html&&sha(d.html);[d.px,d.pxh]=await pixels();
   const v=ses.view;d.host=[v.context?.symbol,v.context?.generation,v.state,v.snapshot?.attempt];d.gets=x.hits;d.sets=x.ctx.length;d.rec=x.rec();
   x.log.push([step,d.state,'GET '+d.gets,'setContext '+d.sets,'rec '+d.rec.length,'svg '+d.svg+'/'+d.ins,'px '+d.px,d.last||'-',v.context?.symbol+'#'+v.context?.generation+' '+v.state].join(' | '));return d};
  const KEYS=['state','head','meta','svg','html','ins','px','pxh','host','gets','sets','rec'];
  x.still=(a,b,name,keys=KEYS)=>{const bad=keys.filter(k=>!same(a[k],b[k]));x.ok(name,!bad.length,bad.map(k=>[k,a[k],b[k]]))};
  x.idle=()=>p.waitForFunction(()=>!document.getElementById('swRefresh').disabled,null,{timeout:8000});
  x.wait=s=>p.waitForFunction(s=>document.getElementById('swStatus')?.dataset.state===s,s,{timeout:B+4000});
  x.click=id=>p.locator('#sw'+id).click();
  x.settle=async()=>{await x.idle();await p.waitForFunction(()=>!['loading'].includes(document.getElementById('swStatus').dataset.state));await sleep(30)};
  x.pick=async(key,want)=>{await p.locator('#swSymbol').focus();await p.keyboard.press(key);x.need('монета на странице',await p.locator('#swSymbol').inputValue()===want,want)};
  x.until=async(f,name)=>{for(let i=0;i<400;i++){if(f())return;await sleep(5)}throw new Invalid(name)};
  x.empty=(d,st,sym,name)=>x.ok(name,d.state===st&&d.svg===0&&d.meta===''&&d.px===0&&d.head==='Нет текущего снимка · '+sym+' · M1',d.state+' svg'+d.svg+' px'+d.px+' '+d.head);
  // a - срез до щелчка, d - после; n - номер пары GET, sets - ожидаемые вызовы setContext.
  x.fresh=(a,d,sym,g,n,sets,name)=>{const add=d.rec.slice(a.rec.length),ids=new Set(add.map(r=>r.attempt)),ask=x.bridge.filter(e=>e.op==='refresh').at(-1);
   x.ok(name+': SVG '+sym,d.state==='current_synthetic'&&d.svg===1&&d.ins===a.ins+1&&d.bars===7&&d.last===String(103+20*n)&&d.count==='7 / 7'&&d.head.startsWith(sym+'.P · 1 м')&&d.px>0,[d.state,d.svg,d.ins-a.ins,d.bars,d.last,d.head,d.px]);
   x.ok(name+': ровно +2 GET',d.gets===a.gets+2,d.gets-a.gets);
   x.ok(name+': одна попытка, монета и generation',ids.size===1&&add.length===6&&add.every(r=>r.symbol===sym&&r.g===g)&&add.at(-1).event==='validated_candidate',add);
   x.ok(name+': попытка receipt = ответ моста = host',ask.attempt&&ids.has(ask.attempt)&&d.host[3]===ask.attempt&&d.host[0]===sym&&d.host[1]===g,[ask,d.host]);
   x.ok(name+': setContext',same(x.ctx.slice(a.sets),sets),x.ctx.slice(a.sets))};
  await p.goto(url);await x.idle();await x.wait('no_current_snapshot');
  if(!history){const a=await x.snap('открыто');x.ok('открытие: 0 GET',a.gets===0&&a.sets===1&&a.px===0,a.gets);await x.click('Refresh');await x.wait('current_synthetic');await x.settle();x.s0=await x.snap('SYN подтверждён');x.fresh(a,x.s0,'SYNUSDT',1,0,[],'исходный')}
  await fn(x);
  const j=await p.evaluate(()=>window.__j);
  x.ok('события настоящие, внешних запросов и ошибок страницы нет',j.filter(e=>e.k==='click'||e.k==='change').every(e=>e.trusted)&&!x.ext.length&&!x.errs.length,{e:x.ext,p:x.errs});
  x.ok('GET только /fixture',x.lines.every(l=>l==='GET /fixture HTTP/1.1'),x.lines);
  x.fin={layers:x.log,setContext:x.ctx,bridge:x.bridge.map(e=>[e.op,e.rev,e.sym,e.lost?'lost-'+e.lost:e.held?'held':'',e.host||'-',e.attempt?.slice(0,8)||''].filter(Boolean).join(' ')),receipt:x.rec().map(r=>[r.seq,r.attempt.slice(0,8),'g'+r.g,r.symbol,r.event,r.detail.slice(0,24)].join(' ')),journal:j.map(e=>[Math.round(e.t),e.k,e.id||e.op||'',e.rev||'',e.v||''].filter(v=>v!=='').join(' '))};
 }catch(e){if(e instanceof Invalid)x.invalid=e.message;else x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{x.held?.go();x.wire?.();await sleep(20);await br?.close();try{ses?.close()}catch{}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
async function quiet(x,a,name,ms=1500){await sleep(ms);const b=await x.snap(name);x.still(a,b,name+': все слои прежние');return b}
async function refresh(x,step){await x.click('Refresh');await x.settle();return x.snap(step)}
async function lose(x,kind,state,sets=0){
 x.mode={op:'select',kind};await x.pick('ArrowDown','ALTUSDT');await x.wait(state);const a=await x.snap('select ALT: '+kind);
 x.empty(a,state,'ALTUSDT','пусто, '+state);x.ok('0 новых GET и строк receipt',a.gets===x.s0.gets&&same(a.rec,x.s0.rec),a.gets);x.ok('setContext после select: '+sets,a.sets===x.s0.sets+sets,x.ctx);
 x.ok('«Обновить» доступна, «Закрыть доставку» выключена',!a.off&&a.ackOff,[a.off,a.ackOff]);return quiet(x,a,'1,5 с без действий')}
async function old(x,a){for(const k of [1,2]){const d=await refresh(x,'Z1 щелчок '+k);x.empty(d,'bridge_fault','ALTUSDT','OBS '+k+': bridge_fault, пусто');x.ok('OBS '+k+': 0 GET, 0 строк, setContext 0',d.gets===a.gets&&same(d.rec,a.rec)&&d.sets===a.sets,d.gets)}}
async function late(x,b){const e=x.held.e;x.need('select ещё удержан',!e.done);x.held.go();await x.until(()=>e.done,'select не доставлен');x.ok('старый select отвергнут host',e.host==='deny:pilot-binding-context',e.host);if(b)await quiet(x,b,'после доставки старого select',1000)}
const CASES={
 L:[async x=>{const a=await lose(x,'lost-before','bridge_fault');if(V==='z1')return old(x,a);const d=await refresh(x,'обновить');x.fresh(a,d,'ALTUSDT',2,1,[[2,'ALTUSDT']],'ALT');await quiet(x,d,'после графика ALT')}],
 D1:[async x=>{const a=await lose(x,'hold-before','bridge_timeout');if(V==='z1')return old(x,a);const d=await refresh(x,'обновить');x.fresh(a,d,'ALTUSDT',2,1,[[2,'ALTUSDT']],'ALT');await late(x,d)}],
 D2:[async x=>{const a=await lose(x,'hold-before','bridge_timeout');x.wireNext=true;await x.click('Refresh');await x.until(()=>x.wire,'GET не удержан');const e=x.bridge.at(-1);
  await late(x);await sleep(150);const m=await x.snap('GET удержан, старый select доставлен');x.need('refresh ещё идёт',!e.done&&m.gets===a.gets+1&&m.state==='loading',[m.state,m.gets]);x.ok('контекст host не сдвинут',m.host[0]==='ALTUSDT'&&m.host[1]===2&&m.host[2]==='loading'&&m.sets===a.sets+1,m.host);
  x.wire();await x.settle();const d=await x.snap('GET отпущен');x.fresh(a,d,'ALTUSDT',2,1,[[2,'ALTUSDT']],'ALT');x.ok('попытка не superseded',!d.rec.some(r=>r.event==='superseded'));await quiet(x,d,'после графика ALT',1000)}],
 D3:[async x=>{await lose(x,'hold-before','bridge_timeout');await x.pick('ArrowUp','SYNUSDT');await x.settle();const a=await x.snap('возврат на SYN');x.empty(a,'no_current_snapshot','SYNUSDT','SYN выбран, пусто');const d=await refresh(x,'обновить');x.fresh(a,d,'SYNUSDT',2,1,[],'SYN');await late(x,d)}],
 A:[async x=>{const a=await lose(x,'lost-after','bridge_fault',1);x.ok('host уже на ALT generation 2',a.host[0]==='ALTUSDT'&&a.host[1]===2,a.host);const d=await refresh(x,'обновить');x.fresh(a,d,'ALTUSDT',2,1,[],'ALT')}],
 K1:[async x=>{await x.pick('ArrowDown','ALTUSDT');await x.settle();const a=await x.snap('select ALT дошёл'),d=await refresh(x,'обновить');x.fresh(a,d,'ALTUSDT',2,1,[],'ALT');x.ok('кнопка «Закрыть доставку» выключена',d.ackOff);
  const r=await x.p.evaluate(async()=>{const m=window.__last;try{await window.enotPilot({doc:m.doc,rev:m.rev+1,op:'ack',sym:'SYNUSDT'});return 'accepted'}catch(e){return String(e.message)}});x.ok('ack SYN отвергнут',r.includes('pilot-binding-context'),r);
  const q=await quiet(x,d,'после ack SYN',500),e=await refresh(x,'обновить ещё раз');x.fresh(q,e,'ALTUSDT',2,2,[],'ALT снова')}],
 K2:[async x=>{const z=await x.snap('открыто, история не закрыта'),a=await refresh(x,'обновить SYN');x.empty(a,'historical_delivery_unresolved','SYNUSDT','unresolved, пусто');x.ok('0 GET, кнопка «Закрыть» доступна',a.gets===0&&!a.ackOff&&same(a.rec,z.rec),a.gets);
  await x.p.evaluate(()=>{document.getElementById('swSymbol').value='ALTUSDT'});await x.click('Ack');await x.settle();const e=x.bridge.at(-1),b=await x.snap('«Закрыть» с ALT при host SYN');
  x.need('страница отправила ack ALT',e.op==='ack'&&e.sym==='ALTUSDT',e);x.ok('ack ALT отвергнут',e.host==='deny:pilot-binding-context',e.host);x.empty(b,'bridge_fault','ALTUSDT','bridge_fault, пусто');x.still(a,b,'host, GET, receipt, setContext прежние',['host','gets','sets','rec']);
  const c=await refresh(x,'обновить ALT');x.empty(c,'historical_delivery_unresolved','ALTUSDT','снова unresolved');x.ok('контекст ALT, 0 GET, 0 строк',same(x.ctx.slice(b.sets),[[2,'ALTUSDT']])&&c.gets===0&&same(c.rec,b.rec),x.ctx);
  await x.click('Ack');await x.settle();const f=await x.snap('«Закрыть» с ALT при host ALT');x.ok('верный ack: одна строка unresolved_on_restart, 0 GET',f.gets===0&&f.rec.length===c.rec.length+1&&f.rec.at(-1).event==='unresolved_on_restart'&&f.sets===c.sets,f.rec.at(-1));
  const g=await refresh(x,'обновить ALT');x.fresh(f,g,'ALTUSDT',2,0,[],'ALT')},true]};
(async()=>{const b=blobs(),names=process.argv[5]==='all'?Object.keys(CASES):process.argv[5].split(',');let v;
 for(const c of names)for(let i=1;i<=N;i++){const x=await rig(...CASES[c]);v=x.version||v;console.log(JSON.stringify({v:V,case:c,run:i,result:x.invalid?'INVALID':x.checks.every(k=>k[1])?'PASS':'FAIL',invalid:x.invalid,n:x.checks.length,failed:x.checks.filter(k=>!k[1]),...x.fin}))}
 console.log(JSON.stringify({end:1,v:V,at:new Date().toISOString(),chromium:v,node:process.version,blobs:b,blobsSame:same(b,blobs())}))})();
```

</details>

<details><summary>Сырые логи: base64 от logs.tar.xz</summary>

```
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
```

</details>
