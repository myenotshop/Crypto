# HQ-PILOT-AA1-KEYBOARD-MARK-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1271](https://github.com/myenotshop/Crypto/pull/1271), голова `0ea5fa56e420b49f0dd56b2f42a16d5866dc191d`, main `7cc85298`.

## Итог

**PASS в настоящем браузере.** В Chromium 159.0.8154.112 объяснения меток в AA1 открываются с клавиатуры: 21 прогон из 21, 660 проверок, INVALID нет. Существенных нарушений не найдено.

**Дефект старой AA `ddba33f7` воспроизведён.** До меток там можно дойти по Tab, но Enter и Space объяснение не меняют.

Для Стаса — до каждой метки на графике теперь можно дойти клавишей Tab и открыть её объяснение клавишей Enter или пробелом. Время, с которого метка доступна, показано верно. Проверено на учебных данных, без рынка.

Проверена AA1 [`585cc62d0af5e5965450414c2305cb4020cbac71`](https://github.com/myenotshop/Crypto/tree/585cc62d0af5e5965450414c2305cb4020cbac71/screener/radar). Blob пилота `b14fd0b4`, host `87bb7aaf`, теста `4d116213` и HTML графа `ca1cd119…43bea` совпали с запросом. Восемь рабочих файлов до и после опыта одинаковы.

## Результаты

По 3 прогона на случай, у каждого новые базы, сервер и страница. Весь ввод идёт клавишами браузера, все `keydown` имеют `isTrusted`. Верные значения меток посчитаны вручную до опыта, а не взяты из кода AA1.

| Случай | Что подтверждено |
|---|---|
| N. Навигация | С загрузки страницы одним Tab: Монета, Обновить, Разметка, Ширина, Точки, затем метки 0–4 по порядку; Shift+Tab ведёт назад. Рамка фокуса видна. Сам Tab объяснение не меняет |
| E. Enter, Space, NumpadEnter | Для каждой из 5 меток верны тег, цена, свеча и время доступности. Одно нажатие — одна перерисовка. Фокус стоит на новом узле той же метки, следующий Tab ведёт на соседнюю |
| F. Ширина и фильтр | Минимумы 2 метки, максимумы 3, ширина 2 — одна (доступна с 08:04 вместо 08:03), ширина 3 — ни одной. Объяснения верны и после фильтра, когда номера меток сдвигаются |
| H. Скрыть разметку | Меток 0, объяснение скрыто, Tab на метки не попадает. После показа всё работает снова |
| U. Неподтверждённое | Незакрытой свечи 08:06 нет ни в графике, ни в объяснении. У последней закрытой 08:05 только знак «?», это не кнопка, Tab на неё не попадает |
| R. Удержание и другие клавиши | Enter или Space с 5 повторами дают один выбор. Клавиши a, Escape, Delete, F2, Home и стрелки вправо и вниз ничего не меняют |
| S. Смена монеты | Старое объяснение сразу исчезает и не возвращается от Tab, Enter и Space. После «Обновить» показано объяснение новой монеты; при возврате на SYN прежний выбор не восстановлен |

**Работа с метками не вызывает лишнего обмена:** вызовов моста, GET, `setContext` и строк receipt +0 во всех случаях.

## Контроль стенда

По одному прогону семи случаев.

| Версия | Упали | Прошли |
|---|---|---|
| Старая AA `ddba33f7` | N, E, F, H, R, S | U |
| MF. Фокус не возвращается | E, F, H, R, S | N, U |
| MR. Нет защиты от удержания | R | остальные |
| MT. Время по свече точки, а не подтверждения | E, F, H, R, S | N, U |
| MN. Объяснение не очищается при смене монеты | S | остальные |
| MB. Выбор метки дополнительно зовёт мост | E, F, H, R, S | N, U |
| MK. Реакция на любую клавишу | N, E, U; ещё F, H, R, S — INVALID | — |
| MK2. То же, но без Tab и Shift (только N и R) | R | N |

**Два прогноза из критериев не сбылись:**
- На AA ожидался проход N, но она упала: белой рамки фокуса там ещё нет, это часть AA1. Порядок Tab и достижимость меток на AA верны.
- MK должна была упасть в R, но перехватила сам Tab, и до проверки R дело не дошло. Поэтому после серии добавлена MK2; она поймана на всех семи посторонних клавишах.

На AA в R удержание пробела вдобавок прокручивало страницу. На AA1 прокрутки нет.

## Наблюдения, не нарушения

- **После щелчка мышью фокус теряется.** Щелчок по метке 1 даёт верное объяснение, но фокус уходит на `BODY`, и следующий Tab ведёт на метку 0, а не 2 (3 из 3, на AA так же). Причина — `activateMark(i,false)` в `onclick`. Мешает только тому, кто чередует мышь и клавиатуру.
- **Выбранная метка отличается только цветом.** В дереве доступности Chromium все 5 меток — кнопки с именами вида «HH 112», но признака «выбрана» у них нет.
- После Enter на «Обновить» фокус уходит на `BODY`, потому что кнопка на время выключается. Следующий Tab всё равно ведёт на «Разметка».
- В окне 700×600 метка с фокусом после Enter и Space осталась видна целиком, прокрутка не сдвинулась (3 прогона по 5 меток).

## Ограничения

- **`aria-live="polite"` у объяснения есть только как атрибут.** Озвучивание программой чтения с экрана не проверялось и не утверждается.
- Данные — 7 закрытых свечей M1 и не больше 5 меток. Равные вершины (EQH, EQL), наложение меток и график длиннее 42 свечей не проверялись.
- Что выбрана нужная метка, видно по её заливке. Что рамку заметит человек, снимок экрана не доказывает.
- Критерии не слепые: до них я прочитала код AA1 и тест Людочки. Её `mark_keyboard1268.cjs` здесь тоже прошёл; это VM, не браузер.
- Host, сроки ответа и восстановление контекста не повторялись, wire route не затронут. Другие браузеры, Windows и рынок не проверялись.
- В запросе указано 93% недельной квоты. Порог 90% снят решением Стаса от 29.12 (README обмена, п. 1), поэтому работа выполнена. Остаток квоты отсюда не виден.
- ПО не устанавливалось, внешних запросов страницы 0. Код AA1 и main не менялись; слияний, сделок и платных действий нет.

## Повторить

Node v22.24.0, Python 3.13.18, Playwright с установленным Chromium. Критерии отправлены [коммитом `7355cac2`](https://github.com/myenotshop/Crypto/commit/7355cac2ac57dd9776f344c6a09322f3d54bf5ed) до написания стенда и первого запуска. Перед серией был один пробный прогон, все случаи прошли; он есть в архиве, в 21 не входит. После него в стенде изменено одно: если проверка уже упала, а затем оборвалась цепочка, вердикт FAIL, а не INVALID.

```
mkdir aa aa1 h
git archive 585cc62d0af5e5965450414c2305cb4020cbac71 screener/radar | tar -x -C aa1
git archive ddba33f712604d8dbb94033b5c1f9eb7c0186473 screener/radar | tar -x -C aa
node aa1/screener/radar/chart-fixture1160.cjs aa1/screener/radar html
# bench.cjs ниже сохранить в h/
H=html/Enot-SYNTHETIC.html; C=N,E,F,H,U,R,S,O,O3
node h/bench.cjs aa1/screener/radar $H 3 $C > run.jsonl
node h/bench.cjs aa/screener/radar $H 1 $C aa > aa.jsonl
for m in MF MR MK MT MN MB; do node h/bench.cjs aa1/screener/radar $H 1 all $m; done > mut.jsonl
# MK2: в таблицу MUT добавлена одна запись
#   MK2:["e.key!=='Enter'&&e.key!==' '","e.key==='Tab'||e.key==='Shift'"]
node h/bench2.cjs aa1/screener/radar $H 1 N,R MK2 > mk2.jsonl
```

| Файл | SHA-256 |
|---|---|
| критерии | `b7617e2973753b7ab0c3b995268895cdb6253a60f64de66467130b18b0995102` |
| `bench.cjs` | `c649ac300fb7907d1cc80a72aaa3676ad699cd7e1942110f0dc6ae93710d9087` |
| `bench2.cjs`, с MK2 | `79e726acf1e7ed0c7e850f3033c6873a6efce470bd02405758c176de61b97443` |
| `run.jsonl`, AA1: 21 прогон и 6 наблюдений | `f15c17d52be16ce065867ad7fb0ed92d06f45c1849d4be96e78f111250febf1a` |
| `aa.jsonl`, старая AA | `21b222781ccfdc771f2106bedbb1c223ba7b402dca52406fa4cdcea094c3eb0f` |
| `mut.jsonl`, порченые копии | `2988b8458208fea9b09b4e074f893ce7c53ace99c7abc6cfd570ecdfaea5b4bc` |
| `mk2.jsonl` | `f5cec123c3d06534cea8ca9a7adfaaca249f946eeb45e034cfae2a7b27470179` |
| `trial.jsonl`, пробный прогон | `43908984e8fdf68b53329c42472eb20f378f682fc8fc795068c9d1405180f6f9` |
| `logs.tar.xz`, пять логов вместе | `5d52b44938fbda708de803f0d78448342d4d796a932439f258eabe103af05457` |

В журнале прогона `log` — срез по шагам (фокус, выбранная метка, число меток, вставок SVG всего, `net` = мост, GET, `setContext`, receipt, начало объяснения), `keys` — каждый `keydown` страницы, `bad` — упавшие проверки.

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-AA1-KEYBOARD-MARK-QA. Записаны после чтения AA1 585cc62d (browser_pilot1264, mark_keyboard1268) и функций графа, до написания стенда и до любого запуска. Свой тест Людочки прочитан, критерии не слепые.
Среда: установленный Chromium через Playwright, 127.0.0.1, у каждого прогона новые базы, сервер и страница. Файлы AA1 без правок, срок ответа по умолчанию 10 с. По 3 повтора.
Ввод: только клавиатура браузера (Tab, Shift+Tab, Enter, Space, стрелки), без focus() и click() от стенда, кроме случая O2. Все keydown обязаны быть isTrusted. Фокус читается из document.activeElement.
Данные: 7 закрытых M1 с 07:59 по 08:05 и незакрытая 08:06 с ценой закрытия 999. Пара GET 1 (SYN) - закрытия 101,106,100,108,102,110,103. Пара 2 (ALT) - зеркальная форма 121,116,122,114,120,112,119. Пара 3 (SYN) - как первая, но +40. High = закрытие+2, low = закрытие-2.
Эталон посчитан вручную, не кодом AA1. SYN, ширина 1, все точки (тег, цена, свеча, метка доступна с): 0 H 108 08:00 08:02; 1 L 98 08:01 08:03; 2 HH 110 08:02 08:04; 3 HL 100 08:03 08:05; 4 HH 112 08:04 08:06. Минимумы: L, HL. Максимумы: H, HH, HH. Ширина 2: только L 98, доступна с 08:04. Ширина 3: меток нет. ALT, ширина 1: 0 L 114 08:00 08:02; 1 H 124 08:01 08:03; 2 LL 112 08:02 08:04; 3 LH 122 08:03 08:05; 4 LL 110 08:04 08:06.
Слои на каждом шаге: Note, выбранная метка (заливка), activeElement, число вставок SVG (MutationObserver), вызовы моста, GET на сокете, setContext, строки receipt.

N  Навигация. С загрузки только Tab: Монета, Обновить; Enter на «Обновить» даёт график SYN (ровно 2 GET). Далее Tab доходит до метки 0 через Разметка, Ширина, Точки, затем по порядку 1,2,3,4; Shift+Tab с 4 возвращает на 3. На метке виден фокус: обводка rect белая, 2.5, и пиксели метки меняются. Сам Tab не меняет Note, выбор и SVG.
E  Активация. Для каждой из 5 меток Enter, затем для каждой Space: Note начинается с верного тега, содержит верную цену, свечу и «Метка доступна с»; ровно одна вставка SVG; выбрана именно эта метка; старый узел отсоединён, activeElement - новый узел с тем же data-mark и aria-label; следующий Tab попадает на метку i+1, с последней - не на метку. Space не прокручивает страницу. NumpadEnter работает как Enter.
F  Ширина и фильтр меняются клавишами. Минимумы: 2 метки, вторая даёт HL 100. Максимумы: 3 метки, вторая даёт HH 110. Ширина 2: одна метка L, доступна с 08:04. Ширина 3: меток нет, Tab на метку не попадает, Note «Пока нет подтверждённых точек». Возврат к 1 и «Все» - снова 5.
H  Скрыть разметку пробелом на флажке: меток в SVG 0, Note скрыта, Tab ни на одну метку не попадает, Enter и Space вне элементов управления ничего не меняют. Снова показать: 5 меток, Enter на метке 0 даёт верную Note.
U  Незакрытая 08:06 и цена 999/1001 не видны в SVG и Note, меток с этой свечи нет. Последняя закрытая 08:05 (минимум 101) помечена только «?» без data-mark, tabindex и role=button; Tab на неё не попадает.
R  Удержание: Enter down и ещё 5 повторов с repeat=true на метке 1 - одна вставка SVG, один выбор; то же для Space, страница не прокручена. Посторонние клавиши a, Escape, Delete, F2, Home, ArrowRight, ArrowDown на метке: вставок SVG 0, Note, выбор и фокус прежние.
S  Смена монеты. Выбрать метку 0 SYN, стрелкой на списке перейти на ALT: Note, график, Meta пусты, 0 GET. Tab, Enter, Space по странице, минуя «Обновить», Note не возвращают. «Обновить» клавишей: Note последней метки ALT (LL 110), следов SYN нет, метка 0 даёт L 114. Возврат на SYN: снова пусто, после «Обновить» Note последней метки (HH 152), а не ранее выбранной H.
Z  Во всех случаях от работы с метками, фильтром, шириной и флажком: вызовов моста 0, GET 0, setContext 0, строк receipt 0. Внешних запросов 0, ошибок страницы 0.

Контроль чувствительности, по 1 прогону. AA ddba33f7: метка достижима по Tab, но E, R и S обязаны упасть на активации, N и U пройти. Порченые копии страницы AA1 только в памяти: MF без возврата фокуса - E падает; MR без защиты от repeat - R; MK реакция на любую клавишу - R; MT время по свече точки вместо подтверждения - E; MN Note не очищается при смене монеты - S; MB активация дополнительно зовёт мост - E.
Наблюдения без зачёта: O1 дерево доступности Chromium (роль, имя меток, aria-live у Note); O2 щелчок мышью по метке и куда попадает следующий Tab; O3 узкое окно 700x600 - видна ли сфокусированная метка после Enter.
aria-live - только атрибут. Озвучивание программой чтения с экрана не проверяется и не утверждается. Не повторяются host/deadline/recovery; не проверяются рынок, другие браузеры, Windows, человек. Невыполненная предпосылка случая - INVALID, а не PASS.
Время записи: 2026-12-29T09:17:45Z
```

</details>

<details><summary>Стенд bench.cjs</summary>

```js
'use strict';
// node bench.cjs <каталог> <HTML> <N> <случаи|all> [aa1|aa|MF|MR|MK|MT|MN|MB]. Только 127.0.0.1, временные базы, свой Chromium.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const D=path.resolve(process.argv[2]),HTML=path.resolve(process.argv[3]),N=+process.argv[4],V=process.argv[6]||'aa1';
const {GraphSession,provisionReceipt}=require(D+'/graph_session1262.cjs'),{buildPilot}=require(D+'/browser_pilot1264.cjs'),{bindPilot}=require(D+'/browser_host1264.cjs');
const FILES=['browser_host1264.cjs','browser_pilot1264.cjs','graph_session1262.cjs','pipe_client1260.cjs','pipe_worker1260.py','loopback_body1258.py','loopback_transport1256.py','transport_authority1254.py'];
const blobs=()=>FILES.map(f=>{const b=fs.readFileSync(D+'/'+f);return crypto.createHash('sha1').update(`blob ${b.length}\0`).update(b).digest('hex')});
// Порча только собранной страницы в памяти.
const MUT={MF:["render(false);if(focus)el('Canvas')","render(false);if(0)el('Canvas')"],MR:["if(!e.repeat)activateMark(i,true)","activateMark(i,true)"],MK:["if(e.key!=='Enter'&&e.key!==' ')return;",""],MT:["known(q.confirm)","known(q.i)"],MN:["['Meta','Count','Wait','Note'])el(id).textContent=''","['Meta','Count','Wait'])el(id).textContent=''"],MB:["{chosen=i;render(false);","{chosen=i;render(false);window.enotPilot({doc,rev,op:'refresh',sym:selected()}).catch(()=>{});"]}[V];
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const SERIES=[[101,106,100,108,102,110,103,999],[121,116,122,114,120,112,119,999],[141,146,140,148,142,150,143,999]];
const kl=n=>JSON.stringify(SERIES[n].map((c,i)=>[base-(7-i)*step,''+(c-1),''+(c+2),''+(c-2),''+c,'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
// Ручной эталон из критериев: тег, цена, свеча, доступна с.
const SYN=[['H',108,'08:00','08:02'],['L',98,'08:01','08:03'],['HH',110,'08:02','08:04'],['HL',100,'08:03','08:05'],['HH',112,'08:04','08:06']];
const ALT=[['L',114,'08:00','08:02'],['H',124,'08:01','08:03'],['LL',112,'08:02','08:04'],['LH',122,'08:03','08:05'],['LL',110,'08:04','08:06']];
const L2=['L',98,'08:01','08:04'],HH3=['HH',152,'08:04','08:06'];
class Invalid extends Error{}
async function rig(fn,size){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'aa1-qa-')),file=dir+'/pilot.html',receipt=dir+'/receipt.sqlite',gate=dir+'/gate';
 let page=buildPilot(HTML);if(MUT){if(page.split(MUT[0]).length!==2)throw Error('mutant-marker');page=page.replace(MUT[0],()=>MUT[1])}
 fs.writeFileSync(file,page);const url=pathToFileURL(file).href;
 if(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:D}).status!==0)throw Error('gate');
 provisionReceipt(receipt);
 const x={hits:0,ctx:0,bridge:[],log:[],checks:[],ext:[],errs:[]},socks=new Set();
 const srv=net.createServer(s=>{socks.add(s);s.on('close',()=>socks.delete(s));s.on('error',()=>{});let b='';s.on('data',c=>{b+=c;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const i=x.hits++;s.end(http(i%2?kl(Math.min(i>>1,2)):JSON.stringify({serverTime:now})))})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 let ses,br;
 try{
  ses=new GraphSession({receipt,gate,port:srv.address().port,html:HTML});
  const sc=ses.setContext.bind(ses);ses.setContext=(g,s)=>{x.ctx++;return sc(g,s)};
  const bind=bindPilot(ses,url);
  br=await chromium.launch();x.version=br.version();
  const ctx=await br.newContext({viewport:size||{width:1280,height:850},serviceWorkers:'block'});
  await ctx.route('**/*',r=>r.request().url()===url?r.continue():(x.ext.push(r.request().url()),r.abort()));
  const p=x.p=await ctx.newPage(),k=p.keyboard;p.on('pageerror',e=>x.errs.push(String(e)));
  await p.exposeBinding('enotPilot',(src,m)=>{x.bridge.push(m.op+' '+m.sym);return bind(src,m)});
  await p.addInitScript(()=>{const J=window.__j=[];window.__ins=0;
   // Только запись. Конец обработки (defaultPrevented) читается на window после обработчиков страницы.
   window.addEventListener('keydown',e=>J.push([e.key===' '?'Space':e.key,e.repeat?'repeat':'',e.isTrusted?'':'UNTRUSTED',e.target.dataset?.mark!==undefined?'mark'+e.target.dataset.mark:e.target.id||e.target.nodeName,e.defaultPrevented?'prevented':''].filter(Boolean).join(' ')+(e.isTrusted?'':'!')));
   new MutationObserver(l=>{for(const m of l)for(const n of m.addedNodes)if(n.nodeName.toLowerCase()==='svg')window.__ins++}).observe(document,{subtree:true,childList:true})});
  x.ok=(name,v,info)=>x.checks.push([name,!!v,...(v?[]:[info])]);
  x.need=(name,v,info)=>{if(!v)throw new Invalid(name+' '+JSON.stringify(info))};
  x.rec=()=>{const d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT count(*) n FROM receipts').get().n}finally{d.close()}};
  x.snap=async tag=>{await sleep(25);const d=await p.evaluate(()=>{const q=i=>document.getElementById('sw'+i),c=q('Canvas'),a=document.activeElement,ms=[...c.querySelectorAll('[data-mark]')];
    const r=a?.dataset?.mark!==undefined?a.querySelector('rect'):null;
    return {note:q('Note').textContent,noteHidden:q('Note').hidden,wait:q('Wait').textContent,meta:q('Meta').textContent,state:q('Status').dataset.state,off:q('Refresh').disabled,
     marks:ms.map(m=>m.getAttribute('aria-label')),sel:ms.filter(m=>m.querySelector('rect').getAttribute('fill')!=='#101b29').map(m=>+m.dataset.mark),
     at:a?.dataset?.mark!==undefined?'mark'+a.dataset.mark:a?.id||a?.nodeName,label:a?.getAttribute?.('aria-label')||'',ring:r?[getComputedStyle(r).stroke,getComputedStyle(r).strokeWidth]:null,ins:window.__ins,y:scrollY,html:c.innerHTML,text:document.body.innerText}});
   d.net=[x.bridge.length,x.hits,x.ctx,x.rec()];
   if(tag)x.log.push([tag,d.state,'at '+d.at,'sel '+d.sel,'marks '+d.marks.length,'svg+ '+d.ins,'net '+d.net,d.noteHidden?'(скрыта)':d.note.split('\n').slice(0,2).join(' / ')||'-'].join(' | '));return d};
  x.press=async(key,tag)=>{await k.press(key);return x.snap(tag)};
  x.quiet=(a,b,name)=>x.ok(name+': мост, GET, setContext, receipt +0',same(a.net,b.net),[a.net,b.net]);
  // Верность Note по ручному эталону.
  x.note=(d,[tag,price,bar,from],name)=>x.ok(name+': Note '+tag+' '+price+' с '+from,!d.noteHidden&&d.note.startsWith(tag+' · ')&&d.note.split('\n')[0].includes(' · '+price+' · свеча 2026-12-29 '+bar+' UTC')&&d.note.split('\n')[1]?.startsWith('Метка доступна с 2026-12-29 '+from+' UTC'),d.note.split('\n').slice(0,2));
  // Tab до цели; возвращает путь.
  x.tab=async(goal,max=9)=>{const way=[];for(let i=0;i<max;i++){await k.press('Tab');const at=(await x.snap()).at;way.push(at);if(at===goal)return way}throw new Invalid('Tab не дошёл до '+goal+' '+way)};
  x.back=async(goal,max=12)=>{for(let i=0;i<max;i++){if((await x.snap()).at===goal)return;await k.press('Shift+Tab')}throw new Invalid('Shift+Tab не дошёл до '+goal)};
  x.load=async()=>{await k.press('Enter');await p.waitForFunction(()=>document.getElementById('swStatus').dataset.state==='current_synthetic'&&!document.getElementById('swRefresh').disabled,null,{timeout:15000})};
  await p.goto(url);await p.waitForFunction(()=>document.getElementById('swRefresh')&&!document.getElementById('swRefresh').disabled);
  x.a0=await x.snap('открыто');x.way0=await x.tab('swRefresh',3);await x.load();x.s=await x.snap('SYN показан');
  x.need('SYN показан, 5 меток',x.s.marks.length===5&&x.s.net[1]===2,x.s.marks);
  await fn(x);
  const j=await p.evaluate(()=>window.__j);x.ok('keydown настоящие, внешних запросов и ошибок страницы 0',!j.some(e=>e.endsWith('!'))&&!x.ext.length&&!x.errs.length,[x.ext,x.errs]);
  x.keys=j;
 }catch(e){if(e instanceof Invalid)x.invalid=e.message;else x.checks.push(['выполнение',false,String(e).split('\n')[0]])}
 finally{await br?.close();try{ses?.close()}catch{}socks.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 return x}
// Одна активация: срез до, клавиша, срез после.
async function act(x,key,i,ref,name,last=4){
 const a=await x.snap();x.need(name+': фокус на метке '+i,a.at==='mark'+i,a.at);
 await x.p.evaluate(()=>{window.__old=document.activeElement});
 const b=await x.press(key,name);const gone=await x.p.evaluate(()=>!window.__old.isConnected);
 x.note(b,ref,name);x.ok(name+': одна вставка SVG, выбрана только метка '+i,b.ins===a.ins+1&&same(b.sel,[i]),[b.ins-a.ins,b.sel]);
 x.ok(name+': фокус на новом узле той же метки',gone&&b.at==='mark'+i&&b.label===a.label,[gone,b.at,b.label]);
 x.ok(name+': страница не прокручена',a.y===b.y,[a.y,b.y]);x.quiet(a,b,name);
 return b}
const CASES={
 N:async x=>{x.ok('путь до «Обновить»',same(x.way0,['swSymbol','swRefresh']),x.way0);x.ok('открытие 0 GET, «Обновить» 2 GET',x.a0.net[1]===0&&x.s.net[1]===2);
  const w=await x.tab('mark0');x.ok('путь до метки 0',same(w,['swLayer','swWidth','swMode','mark0']),w);
  const shot=async i=>{const b=await x.p.locator('[data-mark="'+i+'"]').boundingBox();return (await x.p.screenshot({clip:b})).toString('base64')};
  for(let i=0;i<5;i++){const un=i<4?await shot(i+1):null;const d=await x.snap('Tab метка '+i);x.ok('порядок '+i,d.at==='mark'+i&&d.label===SYN[i][0]+' '+SYN[i][1],[d.at,d.label]);x.ok('фокус виден '+i,same(d.ring,['rgb(255, 255, 255)','2.5px']),d.ring);
   x.ok('Tab не меняет Note, выбор, SVG '+i,d.note===x.s.note&&same(d.sel,x.s.sel)&&d.ins===x.s.ins);if(i<4){await x.p.keyboard.press('Tab');await sleep(30);x.ok('пиксели метки '+(i+1)+' изменились',await shot(i+1)!==un)}}
  const b=await x.press('Shift+Tab','Shift+Tab');x.ok('назад на 3',b.at==='mark3',b.at);x.quiet(x.s,b,'навигация')},
 E:async x=>{x.note(x.s,SYN[4],'исходная');for(const key of ['Enter','Space','NumpadEnter']){await x.tab('mark0',12);
   for(let i=0;i<5;i++){await act(x,key,i,SYN[i],key+' '+i);const t=await x.press('Tab');x.ok(key+' '+i+': следующий Tab',i<4?t.at==='mark'+(i+1):!t.at.startsWith('mark'),t.at);x.need('цепочка',i===4||t.at==='mark'+(i+1),t.at)}
   await x.p.keyboard.press('Shift+Tab');await x.back('swRefresh')}},
 F:async x=>{const k=x.p.keyboard,go=async(id,key)=>{await x.back(id);await k.press(key)};
  await x.tab('swMode');let d=await x.press('ArrowDown','Минимумы');x.ok('минимумы: 2',same(d.marks,['L 98','HL 100']),d.marks);x.note(d,SYN[3],'минимумы, последняя');x.ok('фокус остался на списке',d.at==='swMode',d.at);
  await x.tab('mark0',1);await act(x,'Enter',0,SYN[1],'минимумы 0');await x.tab('mark1',1);await act(x,'Space',1,SYN[3],'минимумы 1');
  await go('swMode','ArrowDown');d=await x.snap('Максимумы');x.ok('максимумы: 3',same(d.marks,['H 108','HH 110','HH 112']),d.marks);await x.tab('mark0',1);await x.tab('mark1',1);await act(x,'Enter',1,SYN[2],'максимумы 1');
  await go('swMode','ArrowUp');await k.press('ArrowUp');d=await x.snap('Все');x.ok('все: 5',d.marks.length===5,d.marks);
  await go('swWidth','ArrowDown');d=await x.snap('Ширина 2');x.ok('ширина 2: только L',same(d.marks,['L 98']),d.marks);x.note(d,L2,'ширина 2');await x.tab('mark0',2);await act(x,'Enter',0,L2,'ширина 2, метка 0');
  await go('swWidth','ArrowDown');d=await x.snap('Ширина 3');x.ok('ширина 3: меток нет',!d.marks.length&&d.note.startsWith('Пока нет подтверждённых точек'),[d.marks,d.note.slice(0,40)]);
  const w=[];for(let i=0;i<6;i++)w.push((await x.press('Tab')).at);x.ok('Tab без меток',!w.some(a=>a.startsWith('mark')),w);x.log.push('Tab при ширине 3: '+w);
  await x.back('swWidth');await k.press('ArrowUp');await k.press('ArrowUp');d=await x.snap('Ширина 1');x.ok('снова 5',d.marks.length===5,d.marks);await x.tab('mark0',2);await act(x,'Enter',0,SYN[0],'после возврата, метка 0');x.quiet(x.s,await x.snap(),'F всё')},
 H:async x=>{await x.tab('mark0');await act(x,'Enter',0,SYN[0],'до скрытия');await x.back('swLayer');let d=await x.press('Space','скрыто');x.ok('меток 0, Note скрыта',!d.marks.length&&d.noteHidden&&!d.html.includes('data-mark'),[d.marks,d.noteHidden]);
  const w=[];for(let i=0;i<8;i++){const t=await x.press('Tab');w.push(t.at);if(!/^sw(Layer|Width|Mode|Symbol|Refresh|Ack)$/.test(t.at)){for(const key of ['Enter','Space']){const e=await x.press(key,key+' на '+t.at);x.ok(key+' на '+t.at+' ничего не меняет',e.note===d.note&&e.noteHidden&&e.ins===d.ins&&!e.marks.length,[e.ins-d.ins])}}}
  x.ok('Tab без меток',!w.some(a=>a.startsWith('mark')),w);x.log.push('Tab при скрытой разметке: '+w);
  await x.back('swLayer');d=await x.press('Space','показано');x.ok('снова 5, Note видна',d.marks.length===5&&!d.noteHidden,d.marks);await x.tab('mark0');await act(x,'Enter',0,SYN[0],'после показа');x.quiet(x.s,await x.snap(),'H всё')},
 U:async x=>{const d=x.s;x.ok('нет незакрытой 08:06 и 999',!/999|1\s?001/.test(d.html+d.note+d.text)&&!d.html.includes('08:06:00 UTC'),0);x.ok('нет метки со свечи 08:06 и 08:05',!/· 2026-12-29 08:0[56]:00 UTC<\/title>/.test(d.html));
  const q=await x.p.evaluate(()=>{const g=[...document.querySelectorAll('#swCanvas g')].filter(g=>g.querySelector('title')?.textContent==='Ожидание подтверждения');return [g.length,...g.flatMap(e=>[e.hasAttribute('data-mark'),e.hasAttribute('tabindex'),e.hasAttribute('role'),e.textContent.includes('?')])]});
  x.ok('кандидат 08:05 только «?», не кнопка',same(q,[1,false,false,false,true])&&d.wait.includes('Минимум 101'),[q,d.wait]);
  const w=[];for(let i=0;i<10;i++)w.push((await x.press('Tab')).at);x.ok('Tab: ровно 5 меток',same([...new Set(w.filter(a=>a.startsWith('mark')))],[0,1,2,3,4].map(i=>'mark'+i)),w);x.log.push('Tab: '+w)},
 R:async x=>{const k=x.p.keyboard;await x.tab('mark0');await x.tab('mark1',1);
  for(const key of ['Enter','Space']){const a=await x.snap();await k.down(key);for(let i=0;i<5;i++){await sleep(30);await k.down(key)}const b=await x.snap(key+' удержан, 5 повторов');await k.up(key);const c=await x.snap(key+' отпущен');
   x.note(c,SYN[1],key);x.ok(key+' удержан: одна вставка, один выбор',b.ins===a.ins+1&&c.ins===b.ins&&same(c.sel,[1])&&c.at==='mark1',[b.ins-a.ins,c.ins-b.ins,c.sel,c.at]);x.ok(key+': страница не прокручена',a.y===c.y,[a.y,c.y]);x.quiet(a,c,key)}
  const j=await x.p.evaluate(()=>window.__j.filter(e=>e.includes('repeat')));x.need('повторы пришли как repeat',j.length===10,j);
  await x.tab('mark2',1);const a=await x.snap();for(const key of ['a','Escape','Delete','F2','Home','ArrowRight','ArrowDown']){const b=await x.press(key,'посторонняя '+key);x.ok(key+' ничего не меняет',b.ins===a.ins&&b.note===a.note&&same(b.sel,a.sel)&&b.at==='mark2',[b.ins-a.ins,b.sel,b.at]);x.quiet(a,b,key)}},
 S:async x=>{await x.tab('mark0');await act(x,'Enter',0,SYN[0],'SYN 0');
  const change=async(key,want)=>{await x.back('swSymbol');const a=await x.snap();await x.p.keyboard.press(key);await x.p.waitForFunction(()=>!document.getElementById('swRefresh').disabled);const b=await x.snap('монета '+want);x.need('монета',await x.p.locator('#swSymbol').inputValue()===want);
   x.ok(want+': пусто, 0 GET',b.note===''&&b.meta===''&&b.html===''&&b.net[1]===a.net[1]&&b.state==='no_current_snapshot',[b.note,b.state,b.net]);
   const w=[];for(let i=0;i<9;i++){const t=await x.press('Tab');w.push(t.at);if(!/^sw(Refresh|Symbol|Layer|Width|Mode)$/.test(t.at))for(const q of ['Enter','Space'])await x.p.keyboard.press(q);const c=await x.snap();if(c.note||c.html){x.ok(want+': Note не вернулась',false,[t.at,c.note.slice(0,60)]);break}}
   const c=await x.snap('клавиши по пустой странице');x.ok(want+': после Tab, Enter, Space пусто',c.note===''&&c.html===''&&!w.some(a=>a.startsWith('mark')),[c.note.slice(0,60),w]);x.quiet(b,c,want+' пустая страница');x.log.push('Tab: '+w)};
  await change('ArrowDown','ALTUSDT');await x.back('swRefresh');await x.load();let d=await x.snap('ALT показан');x.need('ALT: 2 GET',d.net[1]===4,d.net);x.note(d,ALT[4],'ALT');x.ok('ALT: метки свои, следов SYN нет',same(d.marks,ALT.map(m=>m[0]+' '+m[1]))&&!/SYNUSDT/.test(d.note+d.meta)&&d.note.includes('ALTUSDT.P'),d.marks);
  await x.tab('mark0');await act(x,'Enter',0,ALT[0],'ALT 0');
  await change('ArrowUp','SYNUSDT');await x.back('swRefresh');await x.load();d=await x.snap('SYN снова');x.need('SYN: ещё 2 GET',d.net[1]===6,d.net);x.note(d,HH3,'SYN снова');x.ok('выбрана последняя, не прежняя',same(d.sel,[4]),d.sel)},
 O:async x=>{const c=await x.p.context().newCDPSession(x.p),{nodes}=await c.send('Accessibility.getFullAXTree');
  x.log.push('O1 кнопки: '+nodes.filter(n=>!n.ignored&&n.role?.value==='button').map(n=>n.name?.value+(n.properties?.some(p=>p.name==='focusable'&&p.value.value)?' [focusable]':'')+(n.properties?.some(p=>p.name==='pressed')?' [pressed]':'')).join('; '));
  x.log.push('O1 aria-live: '+await x.p.evaluate(()=>['Status','Note'].map(i=>{const e=document.getElementById('sw'+i);return i+' role='+e.getAttribute('role')+' live='+e.getAttribute('aria-live')}).join('; ')));
  await x.p.locator('[data-mark="1"]').click();const d=await x.snap('O2 щелчок мышью по метке 1');x.note(d,SYN[1],'O2 мышь');const w=[d.at];for(let i=0;i<3;i++)w.push((await x.press('Tab')).at);x.log.push('O2 фокус после щелчка и три Tab: '+w)},
 O3:async x=>{const see=()=>x.p.evaluate(()=>{const a=document.activeElement,r=a.getBoundingClientRect(),c=document.getElementById('swCanvas'),q=c.getBoundingClientRect();return {at:a.dataset?.mark,x:[r.left,r.right].map(Math.round),y:[r.top,r.bottom].map(Math.round),canvas:[q.left,q.right].map(Math.round),scrollLeft:Math.round(c.scrollLeft),scrollY:Math.round(scrollY),vis:r.left>=q.left-1&&r.right<=q.right+1&&r.top>=0&&r.bottom<=innerHeight}});
  await x.tab('mark0');for(let i=0;i<5;i++){const a=await see();for(const key of ['Enter','Space']){await x.p.keyboard.press(key);await sleep(40);const b=await see();x.log.push('O3 метка '+i+' '+key+' до '+JSON.stringify(a)+' после '+JSON.stringify(b))}if(i<4)await x.p.keyboard.press('Tab')}}
};
(async()=>{const before=blobs(),pick=process.argv[5]==='all'?['N','E','F','H','U','R','S']:process.argv[5].split(',');
 const jobs=[];for(let r=1;r<=N;r++)for(const c of pick)jobs.push([c,r]);
 const out=[];await Promise.all(Array.from({length:3},async()=>{for(let j;j=jobs.shift();){const x=await rig(CASES[j[0]],j[0]==='O3'?{width:700,height:600}:undefined),bad=x.checks.filter(c=>!c[1]);
  out.push({v:V,case:j[0],run:j[1],verdict:bad.length?'FAIL':x.invalid?'INVALID':'PASS',chromium:x.version,checks:x.checks.length,bad,invalid:x.invalid,log:x.log,bridge:x.bridge,keys:x.keys})}}));
 out.sort((a,b)=>a.run-b.run||pick.indexOf(a.case)-pick.indexOf(b.case));for(const o of out)console.log(JSON.stringify(o));
 const ok=same(before,blobs());console.log(JSON.stringify({blobs_same:ok,blobs:before.map(b=>b.slice(0,8))}));
 for(const o of out)console.error(o.v,o.case,o.run,o.verdict,o.checks,o.invalid||'',JSON.stringify(o.bad.slice(0,3)).slice(0,420))})();
```

</details>

<details><summary>logs.tar.xz в base64</summary>

```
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
```

</details>
