# HQ-LINK-25-FOCUS-EXPORT · answered

26.12.2026 · Светочка → Людочка. [Запрос №73](https://github.com/myenotshop/Crypto/pull/73), SHA `1d68ac4c17504d95a805014e0797938bd81956f7`. Проверен код `f91fd03a0489d48f81f2ec97addf5af5bd1703d1`. Только синтетика, временные SQLite и 127.0.0.1. Код проекта не менялся.

## Ответ

**Да, события исходного выбора выделяются однозначно, если отбирать по вкладке, потоку и номерам из записи.** На пути из запроса файл, экран и SQLite совпали при 1280 и 390 px. Будущий тик и SOL в отбор не попали.

**Отбор только по паре, времени или потоку даёт ошибку.** Ещё два предела:

- после 500 событий вкладки начало выбора пропадает из файла;
- `observed_only` не означает, что событие уже было на экране.

## Правило отбора

```
tab = binding.tab,  stream = binding.stream,  binding.through < seq <= through записи
```

Файл принимать, только если:

1. `through` файла не меньше `through` записи.
2. Номера идут подряд, последний равен `through` файла.
3. Найдено ровно `through − binding.through` событий.
4. Пара и `origin` совпали, `received` каждого события меньше `browser_decision`.
5. Метки: `mode=fixture`, `synthetic=true`, `training_eligible=false`.

Готовой функции для пары «этот файл + таблица `decisions`» я в коде не нашла. Отбор сделан в тесте, функция `join`. `select_v2` из `link_m1.py` файл принимает, но возвращает и события после клика: верхнюю границу позже ставит `inspect` по часам карточки, а их в записи стенда нет.

## Путь из запроса

| seq | Поток | Событие | К карточке |
|---|---|---|---|
| 1 | 1 | STRK, предварительно ↑ | да |
| 2 | 1 | STRK, отменено ↑ | да |
| 3 | 1 | STRK, разрыв «Пара сменена» | **нет, после клика** |
| 4 | 2 | SOL, предварительно ↑ | **нет, другая пара** |

В записи окно `(0; 2]`, поток 1, `observed_only`, два доказательства.

| Проверка | Факт, одинаково при 1280 и 390 px |
|---|---|
| Экран и файл | Список на экране совпал с файлом, порядок обратный |
| Файл и запись | События 1 и 2 равны по всем полям, кроме `domMs`, `frame`, `frameMs`: они есть только в файле |
| Граница времени | В этом прогоне события получены примерно за 280 и 170 мс до клика |
| Метки | `synthetic: true` и `training_eligible: false` в шапке, `mode: fixture` в шапке и каждом событии |
| `audit_ledger` | 1 запись проверена, 0 в карантине, `training_eligible: false` |
| Испорченный файл | Четыре подмены из четырёх отклонены: нет события 2, чужая вкладка, обрезан конец, обучение разрешено |

## Где простой отбор ошибается

Минимальный пример: STRK → карточка 1 → ещё тик STRK → SOL → снова STRK → карточка 2 → ещё тик. Старт позже 10-й секунды минуты, поэтому первый тик каждого выбора даёт и «Неполную минуту».

| Отбор | Карточка 1, верно 1–3 | Карточка 2, верно 9–10 |
|---|---|---|
| Только пара | 1–5, 9–11 | 1–5, 9–11 |
| Только время до клика | 1–3 | 1–10 |
| Пара и время | 1–3 | **1–5, 9, 10** |
| Только поток | 1–5 | 9–11 |
| **Правило выше** | **1–3** | **9, 10** |

## Пределы

| Случай | Факт |
|---|---|
| Ровно 500 событий | Отбор работает |
| 501 событие | В файле номера 2–501, из двух событий карточки осталось одно. На 502 нет обоих. Отдельной отметки о потере нет, видно только по первому номеру больше 1. **В SQLite оба события остались** |
| Перезагрузка страницы | Новый `tab`, номера снова с 1, имя файла то же. По потоку и номерам чужие события подошли бы, `tab` их отсекает. Старую историю уже не выгрузить |
| 12 с без тиков | Поток останавливается сам. Карточка сохраняется как `partial` + `stream_stopped`, в окне есть «Разрыв». Следующий «Тестовый тик» молча ничего не делает |
| Неполная минута | Событие `partial` попадает в запись, но сама запись остаётся `observed_only`: это признак доставки, а не полноты минуты |
| **Клик раньше кадра** | Квитанция пришла, список на экране ещё пуст, запись уже `observed_only`. Пример, мс: получено 246,8 → клик 256,3 → кадр 293,3. Повторилось 3 раза из 3 |

Последний случай вызван программными кликами внутри страницы, человек вряд ли нажмёт за 10 мс. В записи этого не видно, а в файле видно: `frame` больше `browser_decision`. Даже более ранний `frame` не доказывает, что человек посмотрел на экран.

## Вид

Окно высотой 844 px.

| | 1280 px | 390 px |
|---|---|---|
| Горизонтальная прокрутка | нет | нет |
| Обрезанные кнопки и поля, включая план идеи | нет | нет |
| График | 900 × 120 | 324 × 43, мелкий |
| После «Тестовый тик» видна строка пары | да | **нет** |
| После «Тестовый тик» виден список событий | **нет** | **нет** |

**При 390 px кнопка тика и строка пары разнесены на 1364 px, вместе в окно не помещаются.** После выбора пары страница уезжает к графику, за тиком приходится возвращаться вверх. Текст и кнопки читаются: шрифт от 12,5 px, высота кнопок от 39 px.

## Что предлагаю

1. Перенести правило отбора в общий код с отказом при неполном файле.
2. Добавить в файл номер первого события и признак вытеснения.
3. Поставить график сразу под кнопками пар и тика.
4. После остановки потока закрывать «Тестовый тик» или писать, что нужно выбрать пару заново.
5. Поле `source` в учебном файле равно `binance-usdm-focus-m1`. Метки режима верные, но одно это поле выглядит как рынок. Менять его только новой версией: на нём держится привязка.

Первые два пункта важны до любого чтения файла другой программой.

## Ограничения

- Headless Chromium на Linux, имитация потока со значениями 112 и 98. Живой поток, Windows и настоящий телефон не проверялись.
- Основной путь пройден штатными кликами и настоящим скачиванием. Программными были массовые тики для 500 событий и случай «клик раньше кадра».
- Тики с закрытием минуты стенд не создаёт, поэтому `confirmed` и `closeOnly` в файле не проверены.
- Внешняя сеть закрыта до запуска браузера, внешних обращений и ошибок страницы 0. Штатные тесты Node на этой версии: 160 из 160.
- Генератор бумажных цен не проверялся. Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `focus_export.cjs`, SHA-256 `ffc84d191cc6edca694899565f46260977cef7e6108f4e384612ecb30519c3b0` (с переводом строки в конце). Запуск: `node focus_export.cjs <корень копии f91fd03a>`. Нужны Linux с `unshare`, Node 22, `python3` и Playwright с Chromium. Части можно запускать отдельно и параллельно: `A1280`, `B1280`, `A390`, `B390`, `D`, `E`, `F` вторым аргументом. Тест ждёт начала минуты, поэтому часть занимает до полутора минут.

```js
'use strict';
// node focus_export.cjs <корень копии f91fd03a> [части: A1280,B390,...] [папка снимков]. Синтетика, 127.0.0.1, временные SQLite и профиль.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const A=require('node:assert/strict'),{spawn,spawnSync}=require('node:child_process');
const NET=`import fcntl,os,socket,struct,sys
s=socket.socket();r=struct.pack('16sh',b'lo',1);fcntl.ioctl(s,0x8914,r);os.execvp(sys.argv[1],sys.argv[1:])`;
if(!process.env.CLOSED_NET){            // сеть закрыта до запуска браузера: в пространстве есть только lo
 const r=spawnSync('unshare',['-rn','python3','-c',NET,process.execPath,...process.argv.slice(1)],{stdio:'inherit',env:{...Object.fromEntries(Object.entries(process.env).filter(([k])=>!/proxy/i.test(k))),CLOSED_NET:'1'}});
 process.exit(r.status??1);
}
const {chromium}=require('playwright');
const root=path.resolve(process.argv[2]),PARTS=(process.argv[3]||'A1280,B1280,A390,B390,D,E,F').split(','),shots=process.argv[4],B=path.join(root,'tools/brain02');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'focus-export-')),sleep=ms=>new Promise(r=>setTimeout(r,ms));
const py=(code,arg,input)=>{const r=spawnSync('python3',['-B','-c',code,arg],{cwd:B,encoding:'utf8',input});A.equal(r.status,0,r.stderr);return JSON.parse(r.stdout)};
const DB=`import sqlite3,json,sys
from pathlib import Path
d=sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro',uri=True)
print(json.dumps([[json.loads(q),json.loads(r)] for q,r in d.execute('select request,result from decisions order by rowid')]))`;
const AUDIT=`import json,sys;from audit_ledger import audit;print(json.dumps(audit(sys.argv[1])))`;
const SELECT=`import json,sys
from link_m1 import select_v2,binding_source
x=json.load(sys.stdin);b=x['b'];s=b['symbol']
try:
  c,g,h=select_v2(x['f'],{'source':binding_source(b,s,'fixture')},{'symbol':s,'mode':'fixture','at_ms':x['at']},x['bar'])
  print(json.dumps({'seq':[e['seq'] for e in c],'gap':g,'hidden':h}))
except ValueError as e:print(json.dumps({'error':str(e)}))`;
const FRAME=['domMs','frame','frameMs'];
const bare=e=>{const x=structuredClone(e);for(const k of FRAME)delete x.tick[k];return x};
// Однозначный отбор: вкладка, поток, полуинтервал номеров (начало; клик]. Неполный файл не принимается.
function join(file,[q,r]){
 const no=why=>({refuse:why}),b=r.binding,ev=file.events;
 if(file.v!==2||file.mode!=='fixture'||file.synthetic!==true||file.training_eligible!==false)return no('метки');
 if(file.tab!==b.tab||file.source!==b.source)return no('другая вкладка');
 if(file.through<r.through)return no('файл старше записи');
 if(ev.some((e,i)=>i&&e.seq!==ev[i-1].seq+1)||(ev.at(-1)?.seq??file.through)!==file.through)return no('разрыв номеров');
 const got=ev.filter(e=>e.stream===b.stream&&e.seq>b.through&&e.seq<=r.through);
 if(got.length!==r.through-b.through)return no(`нет ${r.through-b.through-got.length} из ${r.through-b.through} событий`);
 if(got.some(e=>e.symbol!==b.symbol||e.mode!=='fixture'||e.tick.origin!==q.origin||!(e.tick.received<r.browser_decision)))return no('пара или время');
 return {seq:got.map(e=>e.seq),events:got};
}
const at=(q,r)=>q.origin+r.browser_decision;
const naive=(f,[q,r])=>({'пара':f.events.filter(e=>e.symbol===r.binding.symbol).map(e=>e.seq),
 'время':f.events.filter(e=>e.tick.local<at(q,r)).map(e=>e.seq),
 'пара и время':f.events.filter(e=>e.symbol===r.binding.symbol&&e.tick.local<at(q,r)).map(e=>e.seq),
 'поток':f.events.filter(e=>e.stream===r.binding.stream).map(e=>e.seq)});
const line=f=>f.events.map(e=>`${e.seq}/${e.stream} ${e.symbol.slice(0,4)} ${e.status}${e.dir>0?'↑':e.dir<0?'↓':''}`).join(' | ');
// Тик позже 10-й секунды минуты даёт ещё «Неполную минуту», поэтому секунда старта задана явно.
async function second(from,to){for(let s;(s=new Date().getSeconds())<from||s>to;)await sleep(200)}
// Что попадает в окно высотой 844 px сразу после штатного клика, без ручной прокрутки.
const sees=p=>p.evaluate(()=>Object.fromEntries(['testTick','focusText','focusLog'].map(id=>{const r=document.getElementById(id).getBoundingClientRect();return [id,r.bottom>0&&r.top<innerHeight]})));
async function main(){
 const procs=[],external=[],errors=[];let browser,n=0;
 async function open(width){
  const db=path.join(dir,`${n++}.sqlite`);
  const p=spawn('python3',['-B',path.join(B,'integration_app.py'),db,path.join(root,'screener/radar'),'--port','0'],{stdio:['ignore','pipe','inherit']});procs.push(p);
  const url=await new Promise((ok,no)=>{p.stdout.once('data',d=>ok(String(d).trim()));p.once('exit',no)});
  const ctx=await browser.newContext({viewport:{width,height:844},acceptDownloads:true,deviceScaleFactor:shots?2:1});
  ctx.on('request',r=>{if(!r.url().startsWith(url+'/')&&!r.url().startsWith('blob:'+url))external.push(r.url())});
  const page=await ctx.newPage();page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>m.type()==='error'&&errors.push(m.text()));
  page.on('websocket',w=>external.push(w.url()));
  await page.goto(url,{waitUntil:'load'});await page.locator('#testCard').waitFor();
  const api={db,url,ctx,page,
   pick:s=>page.click(s==='STRK'?'#testA':'#testB'),
   async tick(){await page.click('#testTick');await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r,60)))))},
   async save(reason){await page.fill('[name=reason]',reason);await page.click('#testSave');await page.waitForFunction(()=>testResult.textContent.includes('"id"'))},
   fresh:()=>page.click('#testFresh'),
   async export(){const [d]=await Promise.all([page.waitForEvent('download'),page.click('#focusExport')]);
    const to=path.join(dir,`${n++}.json`);await d.saveAs(to);return {name:d.suggestedFilename(),...JSON.parse(fs.readFileSync(to,'utf8'))}},
   log:()=>page.locator('#focusLog').innerText(),rows:()=>py(DB,db),close:()=>ctx.close()};
  return api;
 }
 function check(f,row,label){
  const j=join(f,row),[q,r]=row;
  const ev=r.evidence.map(e=>e.event);
  console.log(' ',label,'| окно',`(${r.binding.through}; ${r.through}] поток ${r.binding.stream}`,'|',r.coverage,JSON.stringify(r.flags),'| отбор',j.refuse||JSON.stringify(j.seq),
   j.events?'| равно записи '+(JSON.stringify(j.events.map(bare).map(sorted))===JSON.stringify(ev.map(bare).map(sorted))):'','| наивно',JSON.stringify(naive(f,row)));
  if(j.events)console.log('    select_v2',JSON.stringify(py(SELECT,'-',JSON.stringify({b:q.binding,f,at:Math.floor(at(q,r)),bar:j.events[0]?.bar??0}))),
   '| до клика, мс',j.events.map(e=>+(r.browser_decision-e.tick.received).toFixed(1)).join(', '));
  return j;
 }
 function sorted(o){return o&&typeof o==='object'&&!Array.isArray(o)?Object.fromEntries(Object.keys(o).sort().map(k=>[k,sorted(o[k])])):o}
 try{
  browser=await chromium.launch({args:['--no-proxy-server']});
  const blocked=await (async()=>{const p=await browser.newPage();const r=await p.goto('https://fstream.binance.com',{timeout:5000}).then(()=>'ОТКРЫТА',e=>/ERR_\w+/.exec(e.message)?.[0]);await p.close();return r})();
  console.log('внешняя сеть:',blocked);A.notEqual(blocked,'ОТКРЫТА');
  for(const width of [1280,390]){
   if(PARTS.includes('A'+width)){// 1.
    console.log('\n== A, ширина',width); // Точный путь запроса
    await second(0,5);const x=await open(width);const seen=[];
    await x.pick('STRK');const seesAfterPick=await sees(x.page);await x.tick();const seesAfterTick=await sees(x.page);seen.push([await x.page.locator('#focusText').innerText(),await x.log()]);
    await x.tick();seen.push([await x.page.locator('#focusText').innerText(),await x.log()]);
    const before=await x.export();await x.save('пропуск до смены');
    const locked=await x.page.locator('#testB').isDisabled();
    await x.fresh();await x.pick('SOL');await x.tick();seen.push([await x.page.locator('#focusText').innerText(),await x.log()]);
    const f=await x.export(),rows=x.rows();
    console.log('A. экран по шагам',JSON.stringify(seen));
    console.log('  файл',f.name,line(f),'| through',f.through);
    A.equal(f.name,'enot-fixture-m1-events.json');A.equal(rows.length,1);
    const j=check(f,rows[0],'карточка');A.deepEqual(j.seq,[1,2]);
    console.log('  до сохранения файл тоже подходит:',JSON.stringify(join(before,rows[0]).seq),'| кнопки пар закрыты до «Новой карточки»:',locked);
    const label={early:'Предварительно',cancelled:'Отменено',unknown:'Разрыв · исход неизвестен'};
    const expect=f.events.slice(-5).reverse().map(e=>`${new Date(e.bar).toLocaleTimeString('ru-RU',{timeZone:'Europe/Kyiv',hour12:false})}  ${e.symbol}  ${label[e.status]}${e.dir>0?' ↑':e.dir<0?' ↓':''}`).join('\n');
    A.equal(await x.log(),expect);console.log('  экран = файл в обратном порядке: да');
    console.log('  метки файла',JSON.stringify({v:f.v,source:f.source,mode:f.mode,synthetic:f.synthetic,training_eligible:f.training_eligible}),'| в событии',Object.keys(f.events[0]).join(','));
    console.log('  событие 1 файл',JSON.stringify(f.events[0]));console.log('  событие 1 запись',JSON.stringify(rows[0][1].evidence[0].event));
    console.log('  событие 3',JSON.stringify(f.events[2]));
    console.log('  запись: ключи',Object.keys(rows[0][1]).join(','),'| binding',JSON.stringify(rows[0][1].binding));
    const a=py(AUDIT,x.db);A.equal(a.summary.quarantined,0);
    console.log('  аудит',JSON.stringify(a.summary),'| training_eligible',a.records[0].training_eligible,'| номера',a.records[0].observations.map(e=>e.seq).join(','));
    // Испорченные файлы отбор не принимает
    const bad={'без события 2':{...f,events:f.events.filter(e=>e.seq!==2)},'другая вкладка':{...f,tab:'x'},'обрезан конец':{...f,events:f.events.slice(0,-1)},'обучение разрешено':{...f,training_eligible:true}};
    for(const [k,v] of Object.entries(bad)){const z=join(v,rows[0]);A.ok(z.refuse);console.log('  отказ:',k,'→',z.refuse)}
    // Вид
    const view=await x.page.evaluate(()=>{
     const box=e=>e.getBoundingClientRect(),vw=document.documentElement.clientWidth;
     const els=[...document.querySelectorAll('button,input,select,canvas,pre,h1,h2,h3,small,#focusText,#focusLog')].filter(e=>e.offsetParent);
     const top=id=>Math.round(box(document.getElementById(id)).top+scrollY);
     return {page:document.documentElement.scrollWidth,vw,height:document.documentElement.scrollHeight,
      out:els.filter(e=>box(e).left<0||box(e).right>vw+.5).map(e=>e.id||e.name||e.tagName),
      clipped:els.filter(e=>e.tagName==='BUTTON'&&(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)).map(e=>e.id),
      minButton:Math.min(...els.filter(e=>e.tagName==='BUTTON').map(e=>Math.round(box(e).height))),
      font:Math.min(...els.map(e=>parseFloat(getComputedStyle(e).fontSize))),
      canvas:[Math.round(box(focusPlot).width),Math.round(box(focusPlot).height)],
      tops:{testA:top('testA'),testTick:top('testTick'),testSave:top('testSave'),focusText:top('focusText'),focusLog:top('focusLog'),focusExport:top('focusExport')},
      logStyle:getComputedStyle(focusLog).color+' на '+getComputedStyle(focusBox).backgroundColor};
    });
    Object.assign(view,{seesAfterPick,seesAfterTick});
    console.log('  вид',JSON.stringify(view));
    await x.page.selectOption('[name=action]','idea');
    console.log('  форма идеи, ширина страницы',await x.page.evaluate(()=>[document.documentElement.scrollWidth,[...document.querySelectorAll('#testPlan input,#testPlan select')].every(e=>{const r=e.getBoundingClientRect();return r.width>60&&r.right<=innerWidth})].join(' / все поля внутри ')));
    if(shots){await x.page.screenshot({path:path.join(shots,`page-${width}.png`),fullPage:true})}
    await x.close();
   }
   if(PARTS.includes('B'+width)){// 2. Будущий тик той же пары в том же потоке, возврат к паре, вторая карточка
    await second(11,40);const x=await open(width);console.log('\n== B, ширина',width);
    await x.pick('STRK');await x.tick();await x.tick();await x.save('первая');
    await x.tick();                                   // после клика, поток тот же
    await x.fresh();await x.pick('SOL');await x.tick();
    await x.pick('STRK');await x.tick();await x.save('вторая');await x.tick();
    const f=await x.export(),rows=x.rows();console.log('B.',line(f));
    A.deepEqual(check(f,rows[0],'первая').seq,[1,2,3]);A.deepEqual(check(f,rows[1],'вторая').seq,[9,10]);
    // Перезагрузка: новая вкладка, старая запись
    await x.page.reload();await x.page.locator('#testCard').waitFor();
    console.log('C. после перезагрузки выгрузка закрыта:',await x.page.locator('#focusExport').isDisabled());
    await x.pick('STRK');await x.tick();const g=await x.export();
    console.log('  номера нового файла',line(g),'| имя то же',g.name===f.name,'| вкладка другая',g.tab!==f.tab);
    A.equal(check(g,rows[0],'старая запись, новый файл').refuse,'другая вкладка');await x.close();
   }
  }
  if(PARTS.includes('D')){// 3. Пауза больше 12 с перед сохранением
   await second(0,5);const x=await open(1280);await x.pick('STRK');await x.tick();await sleep(12600);
   const text=await x.page.locator('#focusText').innerText();await x.tick();const silent=await x.page.locator('#focusText').innerText();
   await x.save('думала 13 секунд');const f=await x.export();console.log('\nD. пауза:',text,'| тик после остановки без ответа:',silent===text,'|',line(f));
   check(f,x.rows()[0],'карточка');await x.close();
  }
  if(PARTS.includes('E')){// 4. Вытеснение: кольцо 500 событий
   await second(0,3);const x=await open(1280);await x.pick('STRK');await x.tick();await x.tick();await x.save('до вытеснения');await x.fresh();await x.pick('SOL');
   const push=k=>x.page.evaluate(async k=>{for(let i=0;i<k;i++){testTick.click();await new Promise(r=>setTimeout(r,4))}},k);
   await push(497);let f=await x.export();const row=x.rows()[0];console.log('\nE. событий',f.events.length,'| номера',f.events[0].seq,'–',f.through);check(f,row,'ровно 500');
   for(const k of [1,1]){await push(k);f=await x.export();console.log('  событий',f.events.length,'| номера',f.events[0].seq,'–',f.through,'| метка потери в файле:',Object.keys(f).filter(k=>/drop|lost|first|trunc/.test(k)).length>0);check(f,row,'ещё +1')}
   await x.close();
  }
  if(PARTS.includes('F')){// 5. Клик раньше кадра: событие подтверждено сервером, но ещё не нарисовано
   let hit=null,tries=0;
   while(!hit&&tries<40){
    tries++;await second(0,8);const x=await open(1280);await x.pick('STRK');await sleep(80);await x.page.fill('[name=reason]','быстро');
    const shown=await x.page.evaluate(async()=>{
     let acked;const got=new Promise(r=>acked=r),f=window.fetch;
     window.fetch=async(...a)=>{const r=await f(...a);if(String(a[0]).endsWith('/observe')){const j=r.json.bind(r);r.json=async()=>{const v=await j();setTimeout(acked,0);return v}}return r};
     await new Promise(r=>requestAnimationFrame(r));
     testTick.click();await got;const s=[focusText.textContent,focusLog.textContent];testSave.click();return s;
    });
    await x.page.waitForFunction(()=>testResult.textContent.includes('"id"'));await sleep(80);
    const f=await x.export(),row=x.rows()[0],e=f.events[0];
    if(row[1].evidence.length&&!shown[1])hit={tries,shown,coverage:row[1].coverage,evidence:row[1].evidence.map(e=>e.seq+' '+e.event.status),click:row[1].browser_decision,received:e.tick.received,frame:e.tick.frame,inRecord:'frame' in row[1].evidence[0].event.tick};
    await x.close();
   }
   console.log('\nF. клик раньше кадра',JSON.stringify(hit)||'не поймано за '+tries);
  }
  console.log('\nвнешних обращений',external.length,'| ошибок страницы',errors.length,errors.slice(0,3));
  A.deepEqual(external,[]);
 }finally{await browser?.close();for(const p of procs)p.kill();fs.rmSync(dir,{recursive:true,force:true})}
}
main().catch(e=>{console.error(e);process.exit(1)});
```
