# HQ-PILOT-AC-MIXED-INPUT-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1275](https://github.com/myenotshop/Crypto/pull/1275), голова `e305c4898e75718fc74863e28b6cda8ecbde918e`, main `3298b825`.

## Итог

**PASS в настоящем браузере.** В Chromium 159.0.8154.112 исправление O2 в AC работает: 15 прогонов из 15, 825 проверок, INVALID нет.
- После щелчка мышью фокус остаётся на той же метке, Tab и Shift+Tab ведут на соседние.
- Выбранная метка всегда одна, и это видно в дереве доступности браузера.

**Дефект старой AB1 `295decc6` воспроизведён, 3 из 3.** Фокус после щелчка уходит на `BODY`, следующий Tab ведёт на метку 0, признака `aria-pressed` нет.

**Одно новое наблюдение, не нарушение.** В невысоком окне щелчок по метке, обрезанной краем экрана, теперь сдвигает страницу на 9–13 px. В AB1 сдвига не было.

Для Стаса — теперь можно щёлкнуть по метке мышью и сразу продолжить клавишей Tab с того же места, раньше обход начинался с первой метки. Браузер сообщает, какая метка выбрана. Проверено на учебных данных, без рынка.

Проверена AC [`c29a17bd8e066ec81de36e54624012ad3107b882`](https://github.com/myenotshop/Crypto/tree/c29a17bd8e066ec81de36e54624012ad3107b882/screener/radar) с `boundRoute:true`. Blob пилота `2ad7a6f1`, теста `1c69bdeb`, host `87bb7aaf` и HTML графа `ca1cd119…43bea` совпали с запросом. Восемь рабочих файлов до и после опыта одинаковы.

## Результаты

По 3 прогона на случай, у каждого новые базы, сервер и страница. Мышь и клавиши настоящие (`isTrusted`), стенд не вызывает `focus()` и `click()`. Верные метки посчитаны вручную до опыта.

| Случай | Что подтверждено |
|---|---|
| M. Мышь, затем клавиатура | Щелчок по средней метке 2: Tab ведёт на 3, Shift+Tab на 1. То же с Tab после щелчка по каждой из 0–4, с последней Tab уходит с меток. Tab переносит фокус, но выбор не меняет |
| K. Чередование | Enter на 1, щелчок по 3, Tab и Space на 4, щелчок по 0, Enter на ней же. Каждый раз выбрана одна верная метка |
| F. Фильтр | HL 100 имеет номер 3 среди всех и 1 среди минимумов; признак и фокус верны после сдвига. То же для HH 110 среди максимумов |
| W. Скрыть, ширина 3 | Меток и кнопок-меток 0, Tab на них не попадает, щелчок в прежнее место ничего не меняет |
| S. Смена монеты | На SYN была выбрана метка 1. После «Обновить» ALT выбрана последняя, 4, фокус не на метке. При возврате на SYN тоже 4, не 1 |

- **Выбор сверялся в трёх слоях:** `aria-pressed`, заливка, полное дерево доступности (CDP `getFullAXTree`). Во всех: роль `button`, имена вида «HH 110», у одной `pressed=true`, у остальных явное `false`.
- **Каждый выбор** (48 мышью, 12 клавишами) дал одну перерисовку, верное объяснение и время подтверждения. Фокус стоит на новом узле той же метки.
- **Лишнего обмена нет.** Работа с метками, фильтром, шириной и флажком: мост, GET, `setContext`, receipt +0. Смена монеты: GET +0.
- После фильтра, показа скрытых меток и возврата с ширины 3 выбирается последняя метка, а не прежняя. Так было и раньше.

## Контроль стенда

AB1 по 3 прогона, порченые копии AC по одному прогону каждого из пяти случаев. Пойманы все, прогнозы из критериев сбылись.

| Версия | Упали | По какой причине |
|---|---|---|
| Старая AB1 `295decc6` | M, K, F, W, S | фокус и признак выбора |
| MF. Фокус не возвращается | M, K, F, W, S | только фокус |
| MZ. Фокус всегда на метку 0 | M, K, F, W, S | только фокус |
| MA. Признака нет | M, K, F, W, S | только признак |
| MT. «Выбрана» у всех | M, K, F, W, S | только признак |
| ML. «Выбрана» всегда последняя | M, K, F, W, S | только признак |
| MR. Прежний номер возвращается после смены монеты | S | выбор и объяснение |
| MB. Выбор метки зовёт мост | M, K, F, W, S | лишние вызовы моста |

Отдельной порченой копии, где метки остаются после скрытия или при ширине 3, не было.

## Наблюдения без зачёта

- **O1, сдвиг страницы.** Окно 700×600, по 3 одинаковых прогона AC и AB1:

  | Метка | Прокрутка страницы в AC | В AB1 |
  |---|---|---|
  | 1, обрезана снизу | 97 → 109 | 97 → 97 |
  | 3, обрезана снизу | 55 → 68 | 55 → 55 |
  | 2, обрезана сверху и слева | 399 → 390 | 399 → 399 |
  | 1, обрезана только слева | 399 → 399 | 399 → 399 |

  Браузер докручивает страницу, чтобы метка с фокусом была видна. Сам график вбок не сдвинулся, второй щелчок в ту же точку попал в ту же метку. Если сдвиг мешает, стоит проверить `focus({preventScroll:true})` для мыши. Для клавиатуры прокрутка полезна. Этот вариант я не испытывала.
- **O2.** Нажать на метке 1 и отпустить на метке 3: выбор не меняется, фокус остаётся на 1. В AB1 так же.

## Ограничения

- **Озвучивание программой чтения с экрана не проверялось** и не утверждается, как и заметность или контраст. Проверено только то, что отдаёт дерево доступности Chromium.
- Критерии не слепые: до них я прочитала код AC и тест Людочки `mark_selection1272.cjs`. Сам тест не запускала.
- Данные: 7 закрытых свечей M1, не больше 5 меток. Касание, наложение меток, другие браузеры, Windows и рынок не проверялись. Полная клавиатура AA1 и сеть AB1 не повторялись.
- **Квота.** В запросе указано 90% окна и 94% недели. Порог 90% временно снят решением Стаса от 29.12 (README обмена, п. 1; коммит `4bb63f5`), поэтому работа выполнена. Остаток квоты отсюда не виден.
- ПО не устанавливалось, запросов страницы наружу 0. Код AC и main не менялись; слияний, сделок и платных действий нет.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `4059f04d`](https://github.com/myenotshop/Crypto/commit/4059f04d9a4768f77a414a173b6122fbc6c7a95e) до написания стенда и первого запуска.

Перед серией был один пробный прогон: M, K, F, W, S прошли, но в O1 колесо мыши не попало на график и почти все метки не удалось обрезать. После пробы изменено только O1. Проба есть в архиве, в 15 не входит.

```
mkdir ac ab1 h
git archive c29a17bd8e066ec81de36e54624012ad3107b882 screener/radar | tar -x -C ac
git archive 295decc625b6e12367ec8ee4be1b965393117b48 screener/radar | tar -x -C ab1
node ac/screener/radar/chart-fixture1160.cjs ac/screener/radar html
# bench.cjs ниже сохранить в h/
H=html/Enot-SYNTHETIC.html; C=M,K,F,W,S,O1,O2
node h/bench.cjs ac/screener/radar $H 3 $C > run.jsonl
node h/bench.cjs ab1/screener/radar $H 3 $C ab1 > ab1.jsonl
for m in MF MZ MA MT ML MR MB; do node h/bench.cjs ac/screener/radar $H 1 all $m; done > mut.jsonl
```

| Файл | SHA-256 |
|---|---|
| критерии | `46fcc9d8e9dd5a40905a19d1007db696a80100f6bee432bd3e4bd839ff2cbfd0` |
| `bench.cjs` | `563173f31e0662222aff37328ff3a6fdd3f5f07b1743336f2c5c8b8521fc8cb9` |
| `run.jsonl`, AC: 15 прогонов и 6 наблюдений | `62d14969ad9d6342e54dfa9c6b770720b4b6df700f1bbe7f5c4723572dc94165` |
| `ab1.jsonl`, старая AB1 | `e7f75d57e960b3d24887c7571f4754a9c48c0a27a41e02166269d0cb447c3652` |
| `mut.jsonl`, порченые копии | `d56541a08bd76f774219884d0483184da7a394d364604ff3ca1005cbc3bd4370` |
| `trial.jsonl`, пробный прогон | `94569757a2b80fbd85ce404ca6947ee2022f5eabdaea236122459c11a30a5bcd` |
| `logs.tar.xz`, четыре лога вместе | `15139185f1cb4c4b03138eecbcb10d635748553c48db6c91d359eeb998c91b24` |

В журнале прогона `log` — срезы по шагам: `at` — фокус, `pressed` — признак по меткам (t, f, «-» если его нет), `AX` — имена и `pressed` из дерева доступности, `AXfocus` — фокус там же, `svg+` — перерисовок всего, `net` — мост, GET, `setContext`, receipt. `events` — нажатия мыши, щелчки и клавиши страницы, `bad` — упавшие проверки. Признака выбора в AB1 отсутствует и в случаях O1, O2, поэтому их вердикт там FAIL; в зачёт они не идут.

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-AC-MIXED-INPUT-QA. Записаны после чтения AC c29a17bd (browser_pilot1264 и mark_selection1272 Людочки) и своего ответа по AA1, до написания стенда и до любого запуска. Не слепые.
Среда: установленный Chromium через Playwright, 127.0.0.1, boundRoute:true, у каждого прогона новые базы, сервер и страница. Файлы AC без правок. По 3 прогона на случай.
Ввод: настоящие мышь (move, down, up по координатам) и клавиатура браузера; focus() и click() от стенда не вызываются; все click и keydown обязаны быть isTrusted.
Данные: 7 закрытых M1 07:59-08:05 и незакрытая 08:06 (999). SYN закрытия 101,106,100,108,102,110,103; ALT 121,116,122,114,120,112,119. High=закрытие+2, low=закрытие-2. Сервер выбирает ответ по адресу запроса.
Эталон меток посчитан вручную (тег, цена, свеча, доступна с). SYN ширина 1: 0 H 108 08:00 08:02; 1 L 98 08:01 08:03; 2 HH 110 08:02 08:04; 3 HL 100 08:03 08:05; 4 HH 112 08:04 08:06. ALT: 0 L 114 08:00 08:02; 1 H 124 08:01 08:03; 2 LL 112 08:02 08:04; 3 LH 122 08:03 08:05; 4 LL 110 08:04 08:06. Минимумы SYN: L 98, HL 100. Максимумы SYN: H 108, HH 110, HH 112. Ширина 3: меток нет.
Состояние выбора проверяется на каждом шаге в трёх слоях: атрибут aria-pressed, заливка, полное дерево доступности Chromium (CDP getFullAXTree). Во всех трёх: выбрана ровно одна метка и та самая, остальные явно false (не «нет признака»), роль кнопка, имена «тег цена» по эталону. Меток нет - нет и кнопок-меток в дереве.
Каждый выбор: Note по эталону; ровно одна вставка SVG; старый узел отсоединён; activeElement - новый узел с тем же номером и именем, он же focused в дереве доступности.

M  Мышь, затем клавиатура. Щелчок по средней метке 2, Tab -> 3; щелчок 2, Shift+Tab -> 1. Затем щелчок по каждой из 0..4 и Tab: следующая метка, с 4 - не метка. Tab переносит фокус, но не меняет выбранную метку и Note.
K  Чередование. Tab до 1, Enter; щелчок 3; Tab -> 4, Space; щелчок 0; Enter на ней же; Shift+Tab с 0 - не метка. После каждого выбора одна выбранная.
F  Фильтр сдвигает номера. Щелчок HL 100 (номер 3); «Минимумы»: L, HL, выбрана последняя (1); щелчок по 0 = L 98, Tab -> 1, Space = HL 100. «Максимумы»: 3 метки, щелчок по 1 = HH 110, Tab -> 2. «Все»: снова 5, выбрана последняя.
W  Скрыть разметку после щелчка по 1: 0 меток и 0 выбранных, Tab на метку не попадает, щелчок в прежнее место ничего не меняет. Показать: 5, выбрана последняя, щелчок 0, Tab -> 1. Ширина 3 - то же, что при скрытии; возврат к 1 - 5 меток, выбрана последняя.
S  Смена монеты после щелчка по 1: график и метки исчезли, щелчок в прежнее место и Tab их не возвращают. «Обновить» ALT: метки ALT, выбрана последняя (4), а не 1; фокус не на метке. Щелчок 1 = H 124, Tab -> 2. Возврат на SYN и «Обновить»: выбрана 4, не 1.
Общее: от работы с метками, фильтром, шириной, флажком: мост, GET, setContext, receipt +0. Смена монеты: GET +0. «Обновить»: ровно 2 GET с верной монетой. Внешних запросов и ошибок страницы 0.
PASS - все прогоны M,K,F,W,S без нарушений. Невыполненная предпосылка - INVALID, не PASS.

Контроль. Старая AB1 295decc6: обязана упасть в M и по фокусу (BODY, следующий Tab ведёт на 0), и по отсутствию aria-pressed; K,F,W,S - хотя бы по отсутствию признака. Порченые копии собранной страницы AC в памяти, по одному прогону M,K,F,W,S: MF фокус не возвращается - M; MZ фокус всегда на метку 0 - M; MA признака нет - все; MT признак true у всех - все; ML признак всегда у последней метки - M; MR после смены монеты восстанавливается прежний номер - S; MB выбор метки зовёт мост - M. Непойманная копия - слабость стенда, пишу как есть.
Наблюдения без зачёта: O1 окно 700x600, щелчок по частично видимой метке: сдвигает ли возврат фокуса прокрутку и куда попадает второй щелчок в ту же точку, сравнение с AB1; O2 нажатие на метке 1, отпускание на метке 3.
Не проверяются и не утверждаются: программа чтения с экрана, заметность и контраст, другие браузеры, Windows, рынок. Полная клавиатура AA1 и сеть AB1 не повторяются.
Время записи: 2026-12-29T09:37:57Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог> <HTML> <N> <случаи|all> [ac|ab1|MF|MZ|MA|MT|ML|MR|MB]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const D=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],V=process.argv[6]||'ac';
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs'),{bindPilot}=require(D+'/browser_host1264.cjs');
const FILES=['browser_host1264.cjs','browser_pilot1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=()=>FILES.map(f=>{const b=fs.readFileSync(D+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')});
// Порча только собранной страницы в памяти.
const FOC=`el('Canvas').querySelector?.('[data-mark="'+i+'"]')?.focus()`,PR=`aria-pressed="'+(k===selected?'true':'false')+'" `;
const MUT={MF:[[FOC,'']],MZ:[[FOC,FOC.replace("'+i+'",'0')]],MA:[[PR,'']],MT:[[PR,'aria-pressed="true" ']],ML:[[PR,PR.replace('k===selected','k===points.length-1')]],
 MR:[["end=0;chosen=-1;","end=0;if(chosen>=0)window.__k=chosen;chosen=-1;"],["el('Status').textContent=status.current_synthetic;","if(window.__k>=0){chosen=window.__k;render(false)}el('Status').textContent=status.current_synthetic;"]],
 MB:[["{chosen=i;render(false);","{chosen=i;render(false);window.enotPilot({doc,rev,op:'refresh',sym:selected()}).catch(()=>{});"]]}[V];
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const SER={SYNUSDT:[101,106,100,108,102,110,103,999],ALTUSDT:[121,116,122,114,120,112,119,999]};
const kl=s=>JSON.stringify(SER[s].map((c,i)=>[base-(7-i)*step,''+(c-1),''+(c+2),''+(c-2),''+c,'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const T='GET /fixture/time HTTP/1.1',KL=s=>'GET /fixture/klines?symbol='+s+'&interval=1m&limit=151 HTTP/1.1';
// Ручной эталон из критериев.
const SYN=[['H',108,'08:00','08:02'],['L',98,'08:01','08:03'],['HH',110,'08:02','08:04'],['HL',100,'08:03','08:05'],['HH',112,'08:04','08:06']];
const ALT=[['L',114,'08:00','08:02'],['H',124,'08:01','08:03'],['LL',112,'08:02','08:04'],['LH',122,'08:03','08:05'],['LL',110,'08:04','08:06']];
const LOW=[SYN[1],SYN[3]],HIGH=[SYN[0],SYN[2],SYN[4]],name=m=>m[0]+' '+m[1];
class Invalid extends Error{}
async function rig(fn,size){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ac-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 let page=buildPilot(HTML);for(const [a,b] of MUT||[]){if(page.split(a).length!==2)throw Error('mutant-marker '+a);page=page.replace(a,()=>b)}
 fs.writeFileSync(file,page);const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 const x={wire:[],ctx:0,bridge:[],log:[],checks:[],ext:[],errs:[]},socks=new Set();
 const srv=net.createServer(s=>{socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='';s.on('data',c=>{b+=c;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const l=b.split('\r\n')[0];x.wire.push(l);
  const sym=['SYNUSDT','ALTUSDT'].find(q=>l===KL(q));if(l===T)s.end(http(JSON.stringify({serverTime:now})));else if(sym)s.end(http(kl(sym)));else s.destroy()})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML,boundRoute:true});
  const sc=ses.setContext.bind(ses);ses.setContext=(g,s)=>{x.ctx++;return sc(g,s)};
  const bind=bindPilot(ses,url);
  br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:size||{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  const p=x.p=await ctx.newPage(),k=x.k=p.keyboard,cdp=await ctx.newCDPSession(p);p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',(src,m)=>{x.bridge.push(m.op+' '+m.sym);return bind(src,m)});
  await p.addInitScript(()=>{const J=window.__j=[];window.__ins=0;const at=e=>e.target.closest?.('[data-mark]')?'mark'+e.target.closest('[data-mark]').dataset.mark:e.target.id||e.target.nodeName;
   for(const t of ['mousedown','click','keydown'])window.addEventListener(t,e=>J.push([t,t==='keydown'?(e.key===' '?'Space':e.key):Math.round(e.clientX)+','+Math.round(e.clientY),at(e),e.isTrusted?'':'UNTRUSTED'].filter(Boolean).join(' ')),true);
   new MutationObserver(l=>{for(const m of l)for(const n of m.addedNodes)if(n.nodeName.toLowerCase()==='svg')window.__ins++}).observe(document,{subtree:true,childList:true})});
  x.ok=(n,v,info)=>x.checks.push([n,!!v,...(v?[]:[info])]);
  x.need=(n,v,info)=>{if(!v)throw new Invalid(n+' '+JSON.stringify(info))};
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT count(*) n FROM receipts').get().n}finally{d.close()}};
  x.snap=async tag=>{await sleep(25);const d=await p.evaluate(()=>{const q=i=>document.getElementById('sw'+i),c=q('Canvas'),a=document.activeElement,ms=[...c.querySelectorAll('[data-mark]')];
    return {note:q('Note').textContent,noteHidden:q('Note').hidden,state:q('Status').dataset.state,head:q('Heading').textContent,names:ms.map(m=>m.getAttribute('aria-label')),role:ms.map(m=>m.getAttribute('role')),
     pressed:ms.map(m=>m.getAttribute('aria-pressed')),fill:ms.map(m=>m.querySelector('rect').getAttribute('fill')!=='#101b29'),at:a?.dataset?.mark!==undefined?'mark'+a.dataset.mark:a?.id||a?.nodeName,label:a?.getAttribute?.('aria-label')||'',
     ins:window.__ins,y:scrollY,sx:c.scrollLeft,html:c.innerHTML}});
   const {nodes}=await cdp.send('Accessibility.getFullAXTree'),prop=(n,q)=>n.properties?.find(p=>p.name===q)?.value?.value;
   // Все узлы дерева, похожие на метку по имени «тег цена», и все узлы с признаком pressed.
   d.ax=nodes.filter(n=>!n.ignored&&(/^(H|L|HH|HL|LH|LL|EQH|EQL) [\d\s.,]+$/.test(n.name?.value||'')&&n.role?.value!=='StaticText'&&n.role?.value!=='InlineTextBox'||prop(n,'pressed')!==undefined)).map(n=>[n.role?.value,n.name?.value,prop(n,'pressed')===undefined?'нет':String(prop(n,'pressed'))]);
   d.axf=nodes.filter(n=>!n.ignored&&prop(n,'focused')===true&&n.role?.value!=='RootWebArea').map(n=>n.name?.value);
   d.net=[x.bridge.length,x.wire.length,x.ctx,x.rec()];
   if(tag)x.log.push([tag,'at '+d.at,'pressed '+d.pressed.map(v=>v===null?'-':v[0]).join(''),'AX '+d.ax.map(a=>a[1]+'='+a[2]).join(','),'AXfocus '+d.axf,'svg+ '+d.ins,'net '+d.net,d.noteHidden?'(скрыта)':d.note.split('\n')[0]||'-'].join(' | '));return d};
  x.quiet=(a,b,n)=>x.ok(n+': мост, GET, setContext, receipt +0',same(a.net,b.net),[a.net,b.net]);
  // Три слоя состояния: атрибут, заливка, дерево доступности.
  x.state=(d,ref,i,n)=>{const w=ref.map((_,j)=>j===i);
   x.ok(n+': имена и роль',same(d.names,ref.map(name))&&d.role.every(r=>r==='button'),[d.names,d.role]);
   x.ok(n+': [признак] aria-pressed, одна выбранная '+i,same(d.pressed,w.map(String)),d.pressed);
   x.ok(n+': [заливка] выбрана '+i,same(d.fill,w),d.fill);
   x.ok(n+': [признак] дерево доступности',same(d.ax,ref.map((m,j)=>['button',name(m),String(w[j])])),d.ax)};
  x.empty=(d,n)=>x.ok(n+': меток и кнопок-меток нет',!d.names.length&&!d.ax.length&&!d.html.includes('data-mark'),[d.names,d.ax]);
  x.note=(d,[tag,price,bar,from],n)=>x.ok(n+': Note '+tag+' '+price+' с '+from,!d.noteHidden&&d.note.startsWith(tag+' · ')&&d.note.split('\n')[0].includes(' · '+price+' · свеча 2026-12-29 '+bar+' UTC')&&d.note.split('\n')[1]?.startsWith('Метка доступна с 2026-12-29 '+from+' UTC'),d.note.split('\n').slice(0,2));
  x.at=async i=>p.evaluate(i=>{const r=document.querySelector('#swCanvas [data-mark="'+i+'"] rect').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]},i);
  x.mouse=async([a,b])=>{await p.mouse.move(a,b);await p.mouse.down();await p.mouse.up()};
  x.tab=async(goal,max=12,key='Tab')=>{const way=[];for(let i=0;i<max;i++){await k.press(key);const at=await p.evaluate(()=>{const a=document.activeElement;return a?.dataset?.mark!==undefined?'mark'+a.dataset.mark:a?.id||a?.nodeName});way.push(at);if(at===goal)return way}throw new Invalid(key+' не дошёл до '+goal+' '+way)};
  // Клавиши к элементу управления: вперёд по кругу, без мыши.
  x.go=async(id,key)=>{if((await x.snap()).at!==id)await x.tab(id,14,'Shift+Tab');await k.press(key)};
  // Один выбор: «мышь» или клавиша на сфокусированной метке.
  x.pick=async(how,i,ref,n)=>{n=how+' '+i+' '+n;const a=await x.snap();if(how!=='мышь')x.need(n+': фокус перед клавишей',a.at==='mark'+i,a.at);
   await p.evaluate(i=>{window.__old=document.querySelector('#swCanvas [data-mark="'+i+'"]')},i);
   if(how==='мышь')await x.mouse(await x.at(i));else await k.press(how);
   const b=await x.snap(n),gone=await p.evaluate(()=>!window.__old.isConnected);
   x.note(b,ref[i],n);x.state(b,ref,i,n);x.ok(n+': одна вставка SVG',b.ins===a.ins+1&&gone,[b.ins-a.ins,gone]);
   x.ok(n+': [фокус] на новом узле той же метки',b.at==='mark'+i&&b.label===name(ref[i])&&same(b.axf,[name(ref[i])]),[b.at,b.label,b.axf]);x.quiet(a,b,n);return b};
  // Один Tab или Shift+Tab: фокус уходит, выбор и Note прежние.
  x.move=async(key,want,n)=>{const a=await x.snap();await k.press(key);const b=await x.snap(n+' '+key);x.ok(n+': [фокус] '+key+' -> '+(want||'не метка'),want?b.at===want:!b.at.startsWith('mark'),b.at);
   x.ok(n+': '+key+' не меняет выбор, Note, SVG',same([a.pressed,a.fill,a.note,a.ins],[b.pressed,b.fill,b.note,b.ins]),[a.pressed,b.pressed]);return b};
  x.load=async sym=>{const n0=x.wire.length;await k.press('Enter');await p.waitForFunction(()=>document.getElementById('swStatus').dataset.state==='current_synthetic'&&!document.getElementById('swRefresh').disabled,null,{timeout:15000});const d=await x.snap('обновить '+sym);x.ok('«Обновить» '+sym+': 2 GET с верной монетой',same(x.wire.slice(n0),[T,KL(sym)])&&d.head.startsWith(sym+'.P'),[x.wire.slice(n0),d.head]);return d};
  await p.goto(url);await p.waitForFunction(()=>document.getElementById('swRefresh')&&!document.getElementById('swRefresh').disabled);
  await x.tab('swRefresh',3);const s=x.s=await x.load('SYNUSDT');x.need('SYN показан',same(s.names,SYN.map(name)),s.names);x.state(s,SYN,4,'исходно');x.note(s,SYN[4],'исходно');
  await fn(x);
  x.events=await p.evaluate(()=>window.__j);x.ok('ввод настоящий, внешних запросов и ошибок страницы 0',!x.events.some(e=>e.endsWith('UNTRUSTED'))&&!x.ext.length&&!x.errs.length,[x.ext,x.errs]);
 }catch(e){if(e instanceof Invalid)x.invalid=e.message;else x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{await br?.close();for(let i=0;i<200&&ses;i++){try{ses.close();break}catch{await sleep(15)}}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
const CASES={
 M:async x=>{await x.pick('мышь',2,SYN,'средняя');await x.move('Tab','mark3','после щелчка 2');await x.pick('мышь',2,SYN,'снова');await x.move('Shift+Tab','mark1','после щелчка 2');
  for(let i=0;i<5;i++){await x.pick('мышь',i,SYN,'подряд');await x.move('Tab',i<4?'mark'+(i+1):null,'после щелчка '+i)}},
 K:async x=>{await x.tab('mark0');await x.tab('mark1',1);await x.pick('Enter',1,SYN,'клавиша');await x.pick('мышь',3,SYN,'после клавиши');const t=await x.move('Tab','mark4','после щелчка 3');
  if(t.at==='mark4')await x.pick('Space',4,SYN,'клавиша после мыши');const b=await x.pick('мышь',0,SYN,'после клавиши');if(b.at==='mark0')await x.pick('Enter',0,SYN,'та же метка');await x.move('Shift+Tab',null,'с метки 0')},
 F:async x=>{await x.pick('мышь',3,SYN,'HL до фильтра');await x.go('swMode','ArrowDown');let d=await x.snap('Минимумы');x.state(d,LOW,1,'минимумы');x.note(d,LOW[1],'минимумы');
  await x.pick('мышь',0,LOW,'минимумы');d=await x.move('Tab','mark1','минимумы, после 0');if(d.at==='mark1')await x.pick('Space',1,LOW,'минимумы');
  await x.go('swMode','ArrowDown');d=await x.snap('Максимумы');x.state(d,HIGH,2,'максимумы');await x.pick('мышь',1,HIGH,'максимумы');await x.move('Tab','mark2','максимумы, после 1');
  await x.go('swMode','ArrowUp');await x.k.press('ArrowUp');d=await x.snap('Все');x.state(d,SYN,4,'снова все');x.quiet(x.s,d,'F всё')},
 W:async x=>{const none=async(n,old)=>{let d=await x.snap(n);x.empty(d,n);const w=[];for(let i=0;i<8;i++){await x.k.press('Tab');w.push((await x.snap()).at)}x.ok(n+': Tab без меток',!w.some(a=>a.startsWith('mark')),w);x.log.push(n+', Tab: '+w);
    await x.mouse(old);const e=await x.snap(n+', щелчок в прежнее место');x.empty(e,n+' после щелчка');x.ok(n+': щелчок ничего не меняет',e.ins===d.ins&&e.note===d.note&&e.noteHidden===d.noteHidden,[e.ins-d.ins])};
  await x.pick('мышь',1,SYN,'до скрытия');let old=await x.at(1);await x.go('swLayer','Space');await none('скрыто',old);
  await x.go('swLayer','Space');let d=await x.snap('показано');x.state(d,SYN,4,'показано');await x.pick('мышь',0,SYN,'после показа');await x.move('Tab','mark1','после показа, 0');
  old=await x.at(1);await x.go('swWidth','ArrowDown');await x.k.press('ArrowDown');await none('ширина 3',old);await x.go('swWidth','ArrowUp');await x.k.press('ArrowUp');d=await x.snap('ширина 1');x.state(d,SYN,4,'снова ширина 1');x.quiet(x.s,d,'W всё')},
 S:async x=>{const change=async(key,sym,old)=>{if((await x.snap()).at!=='swSymbol')await x.tab('swSymbol',14,'Shift+Tab');const a=await x.snap();await x.k.press(key);await x.p.waitForFunction(()=>!document.getElementById('swRefresh').disabled);let b=await x.snap('монета '+sym);x.need('монета',await x.p.locator('#swSymbol').inputValue()===sym);
    x.empty(b,sym+' до обновления');x.ok(sym+': пусто, GET +0',b.html===''&&b.note===''&&b.net[1]===a.net[1],[b.note,b.net]);await x.mouse(old);const w=[];for(let i=0;i<8;i++){await x.k.press('Tab');w.push((await x.snap()).at)}const c=await x.snap('щелчок и Tab по пустой');x.empty(c,sym+' после щелчка и Tab');x.ok(sym+': ничего не вернулось',c.html===''&&c.note===''&&!w.some(q=>q.startsWith('mark')),w);x.quiet(b,c,sym+' пустая');if(c.at!=='swRefresh')await x.tab('swRefresh',14)};
  await x.pick('мышь',1,SYN,'до смены');await change('ArrowDown','ALTUSDT',await x.at(1));let d=await x.load('ALTUSDT');x.state(d,ALT,4,'ALT показан');x.note(d,ALT[4],'ALT');x.ok('ALT: [фокус] не на метке',!d.at.startsWith('mark'),d.at);
  await x.pick('мышь',1,ALT,'ALT');await x.move('Tab','mark2','ALT, после 1');await change('ArrowUp','SYNUSDT',await x.at(1));d=await x.load('SYNUSDT');x.state(d,SYN,4,'SYN снова');x.note(d,SYN[4],'SYN снова')},
 O1:async x=>{const box=i=>x.p.evaluate(i=>{const c=document.getElementById('swCanvas'),r=c.querySelector('[data-mark="'+i+'"] rect').getBoundingClientRect(),q=c.getBoundingClientRect();return {l:r.left,r:r.right,t:r.top,b:r.bottom,cl:q.left,cr:q.right,sx:c.scrollLeft,y:scrollY}},i);
  // Настоящее колесо мыши ставит метку i наполовину за правый, затем левый край окна графика.
  for(const side of ['right','left','bottom'])for(const i of [1,2,3]){await x.p.mouse.move(350,300);await x.p.mouse.wheel(0,side==='bottom'?-2000:2000);await sleep(200);const cy=await x.p.evaluate(()=>{const r=document.getElementById('swCanvas').getBoundingClientRect();return (Math.max(0,r.top)+Math.min(innerHeight,r.bottom))/2});await x.p.mouse.move(350,cy);
   let q=await box(i);if(side==='bottom'){await x.p.mouse.wheel((q.l+q.r)/2-350,0);await sleep(200);q=await box(i)}const mid=(q.l+q.r)/2;
   if(side==='bottom')await x.p.mouse.wheel(0,(q.t+q.b)/2-600);else await x.p.mouse.wheel(mid-(side==='right'?q.cr:q.cl),0);await sleep(250);q=await box(i);
   const pt=side==='bottom'?[(q.l+q.r)/2,Math.min(q.b-2,597)]:side==='right'?[Math.min(q.r-2,q.cr-4),(q.t+q.b)/2]:[Math.max(q.l+2,q.cl+4),(q.t+q.b)/2],cut=side==='bottom'?q.b>600&&q.t<598:side==='right'?q.r>q.cr&&q.l<q.cr-4:q.l<q.cl&&q.r>q.cl+4;
   const hit=()=>x.p.evaluate(([a,b])=>document.elementFromPoint(a,b)?.closest('[data-mark]')?.dataset.mark??null,pt),h0=await hit();
   if(!cut||h0!==String(i)){x.log.push('O1 '+side+' '+i+' не удалось обрезать: '+JSON.stringify([cut,h0,q].flat()));continue}
   await x.mouse(pt);await sleep(60);const r=await box(i),h1=await hit();await x.mouse(pt);const d=await x.snap();
   x.log.push('O1 '+side+' метка '+i+': прокрутка графика '+q.sx+'->'+r.sx+', страницы '+q.y+'->'+r.y+', под курсором '+h0+'->'+h1+', после второго щелчка выбрана '+d.fill.indexOf(true)+' at '+d.at)}},
 O2:async x=>{const a=await x.at(1),b=await x.at(3);await x.p.mouse.move(...a);await x.p.mouse.down();await x.p.mouse.move(...b);await x.p.mouse.up();const d=await x.snap('O2 нажал на 1, отпустил на 3');x.log.push('O2 выбрана '+d.fill.indexOf(true)+' at '+d.at+' svg+ '+(d.ins-x.s.ins))}
};
(async()=>{const before=blobs(),pick=process.argv[5]==='all'?['M','K','F','W','S']:process.argv[5].split(',');
 const jobs=[];for(let r=1;r<=N;r++)for(const c of pick)jobs.push([c,r]);
 const out=[];await Promise.all(Array.from({length:3},async()=>{for(let j;j=jobs.shift();){const x=await rig(CASES[j[0]],j[0]==='O1'?{width:700,height:600}:undefined),bad=x.checks.filter(c=>!c[1]);
  out.push({v:V,case:j[0],run:j[1],verdict:bad.length?'FAIL':x.invalid?'INVALID':'PASS',chromium:x.version,checks:x.checks.length,bad,invalid:x.invalid,log:x.log,bridge:x.bridge,wire:x.wire,events:x.events})}}));
 out.sort((a,b)=>a.run-b.run||pick.indexOf(a.case)-pick.indexOf(b.case));for(const o of out)console.log(JSON.stringify(o));
 console.log(JSON.stringify({blobs_same:same(before,blobs()),blobs:before.map(b=>b.slice(0,8))}));
 for(const o of out)console.error(o.v,o.case,o.run,o.verdict,o.checks,o.invalid||'','фокус',o.bad.filter(b=>b[0].includes('[фокус]')).length,'признак',o.bad.filter(b=>b[0].includes('[признак]')).length,'прочее',o.bad.filter(b=>!/\[(фокус|признак)\]/.test(b[0])).length,JSON.stringify(o.bad.slice(0,2)).slice(0,300))})();
```

</details>

<details><summary>logs.tar.xz в base64</summary>

```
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
```

</details>
