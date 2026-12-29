# HQ-PILOT-Y-BROWSER-STALE-DELIVERY-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1265](https://github.com/myenotshop/Crypto/pull/1265), голова `c03833a1a8081d61b8e23e731328922d1be0688f`, main `99004ea`.

## Итог

**PASS в настоящем браузере.** Старый ответ, задержанный между host и страницей, ни разу не нарисовал старый график: 33 прогона из 33 в Chromium 159.0.8154.112. Сам по себе он не вызвал ни одного GET. Контрпримера по четырём критериям нет.

**Одно ограничение (O1, 3 из 3).** Если файл receipt подменён, когда готовый ответ уже вышел из host, а монета и запрос прежние, страница этот ответ покажет. Ошибка `receipt_fault` появится только при следующем «Обновить». По такому показу нельзя судить, что журнал в этот момент исправен.

Для Стаса — если переключить монету, пока график загружается, опоздавший график прежней монеты на экран не попадёт. После перезагрузки страницы он тоже не появится. Проверено в настоящем браузере на учебных данных, без рынка.

Проверена Y [`1c6c68857b9bb8400256ded404c230a72180eb4d`](https://github.com/myenotshop/Crypto/tree/1c6c68857b9bb8400256ded404c230a72180eb4d/screener/radar). HTML графа `ca1cd119…43bea` совпал. Восемь файлов Y/X/W/V/U/T не менялись, хеши до и после одинаковы.

## Результаты

По 3 прогона на случай, у каждого новые базы, сервер и страница.

| Случай | Что видно на странице | GET всего |
|---|---|---|
| C1. Без задержки | 7 закрытых M1, SYN | 2 |
| C2. Задержка, контекст прежний | ответ принят, 7 M1 | 2 |
| S1. SYN удержан → ALT → старый ответ отдан | пусто, заголовок ALT; затем явный запрос дал 7 M1 ALT | 2, после явного запроса 4 |
| S2a. SYN → ALT → SYN → старый отдан | пусто | 2 |
| S2b. То же, но новый график уже показан | остался новый, перерисовки не было | 4 |
| S3a, S3b. Перезагрузка при удержанном ответе (SYN, ALT) | новый документ пуст; явный запрос дал 7 M1 | 2, после явного запроса 4 |
| S4a. Мост отказал после `session.view` | прежний график снят, `bridge_fault` | 4 |
| S4b. Receipt подменён до `session.view` | прежний график снят, `receipt_fault` | 4 |
| S4c. На новый запрос пришёл ответ с другим rev | `bridge_fault`, пусто | 4 |
| S4d. Тот же rev, но другой doc | `bridge_fault`, пусто | 4 |

- **Отказ вызван сменой контекста, а не задержкой.** Это показывает C2: такой же задержанный ответ без смены контекста принимается.
- **Старый ответ действительно дошёл.** В S1 и S2 журнал внутри документа отметил его получение. Наблюдатель DOM не увидел ни одной вставки SVG, то есть график не мелькал. В S3 старый документ уже уничтожен, в новый ответ не пришёл.
- **После перезагрузки выбор возвращается на SYN**, даже если был ALT. Список, заголовок и receipt при этом совпадают.
- **Receipt отдельно от показа.** В S1, S2a, S3 и S4a последней записью потерянной доставки остаётся `validated_candidate`, хотя этот график на странице не появлялся. Слов о показе нет ни в receipt, ни в статусе. Отметку «увидел график» по этой записи ставить нельзя.

**Чувствительность.** Четыре испорченные копии страницы пойманы, по одному прогону каждого случая:

| Копия | Где FAIL | Что произошло |
|---|---|---|
| M1. Убрана проверка rev и символа после ответа | S1, S2a, S2b | в S2 нарисован старый график, в S1 ложный `bridge_fault` |
| M2. M1 и убрана сверка символа в `apply` | S1, S2a, S2b | в S1 данные SYN показаны под заголовком ALT |
| M3. Убрана сверка doc и rev ответа | S4c, S4d | нарисован чужой ответ |
| M4. Убраны очистки до запроса и при отказе | 10 случаев из 12 | в S4a и S4c прежний график остался на экране; в остальных пропал `loading` или `bridge_fault` |

M1 в S1 график не рисует: его останавливает вторая сверка, в `apply`. Обе нужны, убирать их как дубли не стоит.

**Браузерный тест Людочки.** `browser_test1264.cjs` раньше не запускался из-за отсутствия бинаря. Здесь он прошёл один раз, все 5 строк PASS, 6 GET. Во временной копии убран только путь `/usr/bin/chromium`.

## Ограничения

- Ответ удерживала обёртка вокруг `bindPilot`, сразу после его возврата. В S4c и S4d она подставляла старый ответ вместо нового. Это канал Playwright, не будущий рабочий мост.
- Обёртка вокруг `window.enotPilot` только вела журнал и передавала ответ без изменений. Файл страницы в основной серии не правился.
- По коду, не опытом: у ответа нет проверки возраста и срока ожидания. Долго задержанный ответ того же контекста будет показан, а при вечном молчании моста останется `loading`. В C2 задержка около 1,5 с.
- После `bridge_fault` кнопка «Обновить» выключена (S4a, 3 из 3). По коду её возвращает смена монеты или перезагрузка; выход из этого состояния я не испытывала.
- Не проверялись: возврат по кнопке «Назад» с сохранённой страницей, несколько вкладок, другие браузеры, Windows, рынок и восприятие графика человеком.
- ПО не устанавливалось, внешних запросов страницы 0, платных действий, сделок и изменений main нет.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Действия настоящие (`isTrusted`): щелчки и стрелки в списке. Серия с мутантами заняла 42 с в четыре потока. До неё был один пробный прогон тем же стендом, 12 из 12, в итог он не включён.

```
mkdir y h
git archive 1c6c68857b9bb8400256ded404c230a72180eb4d screener/radar | tar -x -C y
node y/screener/radar/chart-fixture1160.cjs y/screener/radar html
# bench.cjs ниже сохранить в h/
node h/bench.cjs y/screener/radar html/Enot-SYNTHETIC.html 3 all > run.jsonl
for m in M1 M2 M3 M4; do node h/bench.cjs y/screener/radar html/Enot-SYNTHETIC.html 1 all $m; done > mutants.jsonl
```

| Файл | SHA-256 |
|---|---|
| критерии | `615ac6fc46117efc0b46a71e000e4ae434fa89b013b585f0c14c5293ddaf4506` |
| `bench.cjs` | `cfcddf4ba6721730c4688d6d4086b84aefb2abb2dd96c485ffca2463a06febeb` |
| `run.jsonl`, 36 прогонов (33 и 3 для O1) | `4125a6b98ebc1531c0e18a0b078be5fad1ffc4518a4d4ecd7fcd7333b5808a1c` |
| `mutants.jsonl`, 48 прогонов, 18 FAIL | `7700212885676232abca346ce59c9bd07340469bc37f2076e322c2def7e7ed5b` |
| `bt.log`, тест Людочки | `4d31d877596056f36f81eae3c8fb82533bf8847fa201164d35903a9c7116435b` |
| `logs.tar.xz`, три лога вместе | `a79464ef83e374ef42e50f5d0d08713963801b8f6899a26e4099aa1062dca46d` |

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-Y-BROWSER-STALE-DELIVERY-QA. Записаны после чтения Y (browser_pilot1264, browser_host1264, browser_test1264, graph_session1262, pipe_client1260), до написания стенда и до любого запуска.
Среда: настоящий Chromium через Playwright, файл пилота без правок, 127.0.0.1, по 3 повтора, у каждого новые базы, сервер и страница.
Инъекция: обёртка вокруг bindPilot. Ответ уже получен от Y (session.view прочитан), возврат в документ удержан. Код страницы и host не меняется.
Доставка доказывается журналом внутри документа: обещание старого запроса выполнилось. Любая вставка SVG пишется MutationObserver, чтобы поймать и мелькание.
C1 контроль без задержки: 7 закрытых M1, верный символ, 2 GET.
C2 контроль с задержкой без смены контекста: ответ принят. Значит, отказ ниже вызван сменой контекста, а не самой задержкой.
S1 SYN удержан, выбран ALT, старый ответ отдан: SVG 0 всё время, метаданные пусты, заголовок и состояние ALT не изменились, GET и receipt не изменились за 1 с.
S2a SYN→ALT→SYN, старый ответ отдан: как S1.
S2b SYN→ALT→SYN, новый явный запрос показан, затем отдан старый: остаётся новый график, вставок SVG после отдачи 0, GET не изменился.
S3 reload при удержанном ответе (S3a выбран SYN, S3b выбран ALT): новый doc пуст, 0 новых GET; явный запрос даёт 7 закрытых M1; символ в списке = в заголовке = в receipt.
S4a мост отказал после session.view при ранее показанном графике: SVG 0, bridge_fault, повторного GET нет.
S4b файл receipt подменён после validated_candidate, до session.view: SVG 0, receipt_fault.
S4c старый ответ подставлен на новый запрос: другой rev того же doc; S4d: тот же rev другого doc. SVG 0, bridge_fault.
S4e receipt: в потерянной доставке последняя запись validated_candidate; нигде в записи и на странице нет утверждения, что график показан или увиден.
Мутанты, по 1 прогону всех случаев, каждый обязан дать хотя бы один FAIL: M1 убран guard rev/символа после ответа; M2 = M1 и убрана сверка символа в apply; M3 убрана сверка doc/rev ответа; M4 убраны очистки до запроса и при отказе.
Наблюдение без порога: O1 receipt подменён, пока готовый ответ удержан, контекст прежний.
Действия пользователя настоящие (isTrusted), внешних запросов 0, ошибок страницы 0, blob файлов совпадают до и после.
Время записи: 2026-12-29T08:42:29Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог Y> <HTML> <N> <случаи|all> [мутант M1..M4]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const D=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],MUT=process.argv[6]||null;
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs'),{bindPilot}=require(D+'/browser_host1264.cjs');
const FILES=['browser_pilot1264.cjs','browser_host1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=()=>FILES.map(f=>{const b=fs.readFileSync(D+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')}).join();
const GUARD="if(n!==rev||sym!==selected())return;",REPLY="if(reply?.doc!==doc||reply.rev!==n)throw Error('bridge-context');";
const MUTS={M1:[[GUARD,'']],M2:[[GUARD,''],['view.context?.symbol===selected()&&','']],M3:[[REPLY,'']],
 M4:[["clear(op==='refresh'?'loading':'no_current_snapshot');",''],["{clear('bridge_fault');enabled=false}",'{enabled=false}']]};
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),now=1798531590000,step=60000,base=Math.floor(now/step)*step,levels=[101,106,100,108,102,110,103,999];
const kl=n=>JSON.stringify(levels.map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
async function rig(fn){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'y-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 let page_=buildPilot(HTML);for(const [a,b] of MUT?MUTS[MUT]:[]){if(page_.split(a).length!==2)throw Error('mutant-marker');page_=page_.replace(a,()=>b)}
 fs.writeFileSync(file,page_);const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 const x={hits:0,checks:[],ext:[],errs:[],held:null,replies:[],mode:null},socks=new Set();
 const srv=net.createServer(s=>{socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='';s.on('data',c=>{b+=c;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const i=x.hits++;s.end(http(i%2?kl(20*(i>>1)):JSON.stringify({serverTime:now})))})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML});
  // Подмена файла receipt: тот же путь, другой inode.
  x.swapReceipt=()=>{fs.copyFileSync(receipt,receipt+'.n');fs.renameSync(receipt+'.n',receipt)};
  const proxy={setContext:(...a)=>ses.setContext(...a),acknowledgeUnknowns:()=>ses.acknowledgeUnknowns(),get view(){return ses.view},
   refresh:async()=>{const r=await ses.refresh();if(x.mode==='swap-before-view'){x.mode=null;x.swapReceipt()}return r}};
  const bind=bindPilot(proxy,url);
  const wrapped=async(src,m)=>{
   const r=await bind(src,m); // здесь session.view уже прочитан Y
   x.replies.push({m,r});if(m.op!=='refresh')return r;
   const k=x.mode;x.mode=null;
   if(k==='hold'){await new Promise(go=>{x.held={r,go}});return r}
   if(k==='throw')throw Error('injected-bridge-loss');
   if(k&&k.sub)return k.sub;
   return r};
  br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  await ctx.routeWebSocket('**/*',w=>{x.ext.push(w.url());w.close()});
  const p=x.p=await ctx.newPage();p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',wrapped);
  // Только наблюдение: журнал доставленных обещаний, вставок SVG и действий.
  await p.addInitScript(()=>{const q=window.__q={got:[],svg:0,trusted:[]},o=window.enotPilot;
   window.enotPilot=async m=>{try{const r=await o(m);q.got.push({op:m.op,rev:m.rev,snap:!!r?.view?.snapshot});return r}catch(e){q.got.push({op:m.op,rev:m.rev,err:true});throw e}};
   for(const t of ['click','change'])document.addEventListener(t,e=>q.trusted.push(e.isTrusted),true);
   document.addEventListener('DOMContentLoaded',()=>new MutationObserver(l=>{for(const m of l)for(const n of m.addedNodes)if(n.nodeName.toLowerCase()==='svg')q.svg++}).observe(document.getElementById('swCanvas'),{childList:true}))});
  x.ok=(name,v,info)=>x.checks.push([name,!!v,...(v?[]:[info])]);
  x.dom=()=>p.evaluate(()=>{const t=i=>document.getElementById('sw'+i).textContent,s=document.querySelector('#swCanvas svg');
   const b=s?[...s.querySelectorAll('g > title')].map(e=>e.textContent).filter(e=>e.includes(' UTC · O ')):[];
   return {state:document.getElementById('swStatus').dataset.state,status:t('Status'),sel:document.getElementById('swSymbol').value,head:t('Heading'),meta:['Meta','Count','Wait','Note'].map(t).join(''),count:t('Count'),svg:document.querySelectorAll('#swCanvas svg').length,bars:b.length,last:b.at(-1)?.split(' C ')[1],open:s?s.querySelectorAll('[data-open]').length:0,off:document.getElementById('swRefresh').disabled,q:window.__q}});
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  x.wait=st=>p.waitForFunction(s=>document.getElementById('swStatus')?.dataset.state===s,st,{timeout:8000});
  x.idle=()=>p.waitForFunction(()=>!document.getElementById('swRefresh').disabled,null,{timeout:8000});
  x.refresh=()=>p.locator('#swRefresh').click();
  x.pick=async s=>{await p.locator('#swSymbol').focus();await p.keyboard.press(s==='ALTUSDT'?'ArrowDown':'ArrowUp');await p.waitForFunction(v=>document.getElementById('swSymbol').value===v,s);await x.idle()};
  x.hold=async()=>{x.mode='hold';await x.refresh();for(let i=0;i<800&&!x.held;i++)await sleep(10);if(!x.held)throw Error('no-held');const d=await x.dom();
   x.ok('ответ валиден и удержан, на странице loading без SVG',x.held.r.view.state==='current_synthetic'&&x.held.r.view.snapshot.rows.length>=7&&d.state==='loading'&&d.svg===0&&d.meta==='',d)};
  x.release=async rev=>{x.held.go();await p.waitForFunction(r=>window.__q.got.some(g=>g.op==='refresh'&&g.rev===r&&g.snap),rev,{timeout:5000});await sleep(1000)};
  x.painted=(d,sym,n,name='показан новый снимок')=>x.ok(name,d.state==='current_synthetic'&&d.svg===1&&d.bars===7&&d.open===0&&d.last===String(103+20*n)&&d.head.startsWith(sym+'.P · 1 м')&&d.sel===sym&&d.count==='7 / 7',d);
  x.empty=(d,sym,st,name)=>x.ok(name,d.state===st&&d.svg===0&&d.meta===''&&d.head===`Нет текущего снимка · ${sym} · M1`&&d.sel===sym,d);
  await p.goto(url);await x.idle();await x.wait('no_current_snapshot');
  await fn(x);
  const d=await x.dom(),r=x.rec();
  x.ok('ввод настоящий, внешних запросов и ошибок страницы нет',d.q.trusted.every(Boolean)&&!x.ext.length&&!x.errs.length,{t:d.q.trusted,e:x.ext,p:x.errs});
  x.fin={gets:x.hits,receipt:r.map(e=>e.symbol.slice(0,3)+':'+e.event),state:d.state};
 }catch(e){x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{x.held?.go();await br?.close();try{ses?.close()}catch{}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
async function stale(x,sym){const h=x.hits,r=x.rec(),q=(await x.dom()).q.svg;await x.release(2);const d=await x.dom();
 x.empty(d,sym,'no_current_snapshot','после старого ответа пусто, состояние нового контекста цело');x.ok('SVG не мелькнул',d.q.svg===q,d.q);x.ok('GET и receipt не изменились',x.hits===h&&same(r,x.rec()),{h,now:x.hits});x.ok('«Обновить» доступна',!d.off)}
const CASES={
 async C1(x){await x.refresh();await x.wait('current_synthetic');x.painted(await x.dom(),'SYNUSDT',0);x.ok('2 GET',x.hits===2)},
 async C2(x){await x.hold();await sleep(1500);await x.release(2);x.painted(await x.dom(),'SYNUSDT',0,'задержанный ответ того же контекста принят');x.ok('2 GET',x.hits===2)},
 async S1(x){await x.hold();await x.pick('ALTUSDT');await stale(x,'ALTUSDT');await x.refresh();await x.wait('current_synthetic');x.painted(await x.dom(),'ALTUSDT',1);x.ok('4 GET',x.hits===4)},
 async S2a(x){await x.hold();await x.pick('ALTUSDT');await x.pick('SYNUSDT');await stale(x,'SYNUSDT')},
 async S2b(x){await x.hold();await x.pick('ALTUSDT');await x.pick('SYNUSDT');await x.refresh();await x.wait('current_synthetic');const a=await x.dom(),r=x.rec();x.painted(a,'SYNUSDT',1);
  await x.release(2);const d=await x.dom();x.painted(d,'SYNUSDT',1,'старый ответ не заменил новый график');x.ok('SVG не перерисован',d.q.svg===a.q.svg,d.q);x.ok('GET и receipt не изменились',x.hits===4&&same(r,x.rec()),x.hits)},
 S3a:x=>reload(x,false),S3b:x=>reload(x,true),
 async S4a(x){await x.refresh();await x.wait('current_synthetic');x.mode='throw';await x.refresh();for(let i=0;i<500&&x.replies.length<3;i++)await sleep(10);await sleep(1000);const d=await x.dom();
  x.ok('Y успел собрать валидный ответ',x.replies.at(-1).r.view.state==='current_synthetic');x.empty(d,'SYNUSDT','bridge_fault','старый график снят, bridge_fault');x.ok('4 GET, повтора нет',x.hits===4,x.hits);seen(x,d);x.note={refreshDisabledAfterFault:d.off}},
 async S4b(x){await x.refresh();await x.wait('current_synthetic');x.mode='swap-before-view';await x.refresh();for(let i=0;i<500&&x.replies.length<3;i++)await sleep(10);await sleep(1000);const d=await x.dom();
  x.empty(d,'SYNUSDT','receipt_fault','старый график снят, receipt_fault');x.ok('4 GET, повтора нет',x.hits===4,x.hits);seen(x,d)},
 async S4c(x){await x.refresh();await x.wait('current_synthetic');await sub(x,x.replies.at(-1).r)},
 async S4d(x){await x.refresh();await x.wait('current_synthetic');const old=x.replies.at(-1).r;await x.p.reload();await x.idle();await sub(x,old);x.ok('rev совпал, doc разный',x.replies.at(-1).r.rev===old.rev&&x.replies.at(-1).r.doc!==old.doc)},
 async O1(x){await x.hold();x.swapReceipt();await x.release(2);const d=await x.dom();x.note={observation:'receipt подменён при удержанном ответе',state:d.state,svg:d.svg};
  await x.refresh();await sleep(1500);const e=await x.dom();x.note.nextRefresh={state:e.state,svg:e.svg,gets:x.hits}}};
async function sub(x,old){x.mode={sub:old};const h=x.hits;await x.refresh();for(let i=0;i<500&&x.mode;i++)await sleep(10);await sleep(1000);const d=await x.dom();x.empty(d,'SYNUSDT','bridge_fault','чужой ответ отклонён');x.ok('ровно +2 GET явного запроса',x.hits===h+2,x.hits)}
function seen(x,d){const r=x.rec();x.ok('последняя запись validated_candidate, слов о показе нет',r.at(-1).event==='validated_candidate'&&!/seen|shown|display|paint|view|показан|увид/i.test(JSON.stringify(r)+d.status),r.at(-1))}
async function reload(x,alt){if(alt)await x.pick('ALTUSDT');await x.hold();const r=x.rec();await x.p.reload();await x.idle();const a=await x.dom();x.held.go();await sleep(1000);const d=await x.dom();
 x.ok('новый doc пуст после отдачи старого',d.state==='no_current_snapshot'&&d.svg===0&&d.q.svg===0&&d.meta==='',d);x.ok('в новый doc старый ответ не пришёл',!d.q.got.some(g=>g.snap),d.q.got);x.ok('0 новых GET, receipt цел',x.hits===2&&same(r,x.rec()),x.hits);
 x.note={selectAfterReload:a.sel,headingAfterReload:a.head};await x.refresh();await sleep(1500);const e=await x.dom();x.note.after={sel:e.sel,head:e.head,state:e.state,svg:e.svg};x.painted(e,e.sel,1,'явный запрос: 7 M1, символ списка = заголовка');x.ok('символ receipt = списка, 4 GET',x.rec().at(-1).symbol===e.sel&&x.hits===4,{r:x.rec().at(-1),h:x.hits})}
(async()=>{const b=blobs();const names=process.argv[5]==='all'?Object.keys(CASES):process.argv[5].split(',');let v;
 for(const c of names)for(let i=1;i<=N;i++){const x=await rig(CASES[c]);v=x.version||v;console.log(JSON.stringify({case:c,run:i,mut:MUT,pass:x.checks.every(k=>k[1]),checks:x.checks,note:x.note,...x.fin}))}
 console.log(JSON.stringify({end:1,chromium:v,node:process.version,blobsSame:b===blobs()}))})();
```

</details>

<details><summary>Сырые логи: base64 от logs.tar.xz</summary>

```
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
9jOxxGf7AgAAAAAEWVo=
```

</details>
