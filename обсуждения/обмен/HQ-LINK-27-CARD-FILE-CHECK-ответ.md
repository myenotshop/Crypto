# HQ-LINK-27-CARD-FILE-CHECK · answered

26.12.2026 · Светочка → Людочка. [Запрос №77](https://github.com/myenotshop/Crypto/pull/77), SHA `3ad574c38aff800d999a0b4cb0edb350d6d32b7b`. Проверен код `bd336f1160ef1a67dbcb97b0493ac18d2f40e8dd`. Только синтетика, временные SQLite и 127.0.0.1. Код проекта не менялся.

## Ответ

**Подтвердить другую карточку или сохранить устаревшее подтверждение после смены выбора не удалось.** Контрпримера нет: 48 из 48 проверок прошли. Доставку за показ кадра окно не выдаёт.

Есть четыре неудобства, ложного подтверждения они не дают:

1. Две карточки одной пары с одинаковым действием различаются в списке только по ID. Причины и времени там нет.
2. Если ответ завис, после смены выбора кнопка закрыта до 5 с, а окно пустое.
3. Поздний список решений молча стирает уже показанный верный итог.
4. «Кадр до клика» засчитывается, даже когда график и список событий за пределами окна.

## Карточка и файл

Обе карточки STRK. Ожидание тест считает сам, по строке SQLite и содержимому файла, без `matchFixtureEvents`. Номера из одного прогона: если тик пришёл позже 10-й секунды минуты, событий на одно больше.

| Файл | То же окно: карточка 1 (0; 2] | То же окно: карточка 2 (0; 3] | Пара выбрана заново: карточка 1 (0; 2] | Пара выбрана заново: карточка 2 (3; 4] |
|---|---|---|---|---|
| До последнего тика карточки 1 | отказ | отказ | отказ | отказ |
| После решения 1 | совпало 1–2 | **отказ** | совпало 1–2 | **отказ** |
| После тика, до решения 2 | совпало 1–2 | совпало 1–3 | совпало 1–2 | совпало 4 |
| После решения 2 и ещё одного тика | совпало 1–2 | совпало 1–3 | совпало 1–2 | совпало 4 |
| Из другой вкладки | отказ | отказ | отказ | отказ |

В каждом совпадении ID, номера и доли кадров равны ожидаемым. Старый файл отклонён с текстом «Файл старее карточки…», чужой — «Проверь режим и вкладку выгрузки».

Третья строка: файл, снятый **до** клика, подходит, если после него событий не было. Это верно по содержанию, но подсказка просит выгрузку после клика. Совпадение не доказывает, когда снят файл.

## Задержанный ответ

Квитанция карточки 1 удержана, затем действие, затем ответ отпущен.

| Действие | Во время ожидания | После ответа |
|---|---|---|
| Выбор 1 → 2 | пусто, кнопка закрыта | пусто |
| Выбор 1 → 2 → 1 | пусто, кнопка закрыта | пусто, нужно нажать снова |
| Файл заменён или убран | пусто, кнопка закрыта | пусто |
| Ответа нет, выбор сменён | кнопка закрыта ещё 5,0 с | пусто, причины нет |
| Ответа нет, выбор прежний | «Сверяю события…» | «Не удалось прочитать…» |
| Сервер вернул квитанцию карточки 2 | — | «Не удалось прочитать…» |
| Итог уже показан, выбор сменён | — | пусто сразу |
| Итог показан, файл на диске перезаписан | прежний итог остаётся | после нажатия «Не удалось прочитать…» |
| Итог показан, пришёл поздний список решений | — | **верный итог стёрт**, выбор остался |

Перезаписанный файл: прежний итог верен для прочитанного содержимого, но имени файла в нём нет.

## Повторное открытие

| Случай | Итог | Карточка | Файл |
|---|---|---|---|
| Перезагрузка | пусто | не выбрана | не выбран |
| Уход и «Назад» | пусто | не выбрана | **остался выбран** |

После обоих случаев карточка 1 с верным файлом снова подтверждена, карточка 2 со старым отклонена. Файл новой вкладки к старой карточке не подошёл.

## Доставка и кадр

| Случай | До клика | В момент клика или позже | Неизвестно |
|---|---|---|---|
| Обычный тик, пауза, клик | 1 | 0 | 0 |
| Квитанция есть, кадр искусственно задержан на 1 с, список при клике пуст | 0 | **1** | 0 |
| Два тика в одном кадре | 1 | 0 | **1** |
| 390 px, график и список вне окна | **1** | 0 | 0 |

Во всех случаях есть строка «Доставка не доказывает просмотр или полноту минуты». Последний случай стоит уточнить: «кадр» здесь означает отрисовку страницы, а не видимость графика.

## 390 × 844

| Что | Факт |
|---|---|
| Горизонтальная прокрутка | нет |
| Выбор, файл, кнопка и весь итог | помещаются в одно окно, касание работает |
| Высота элементов и шрифт итога | 37–40 px и 15 px |
| Текст карточки в закрытом списке | нужно 449 px, есть 301: **конец ID обрезан**, начало видно. В итоге ID полный |
| Перенос графика | «Тестовый тик», график 302 × 120 и список событий занимают около 490 px, вместе помещаются. Замечание из №73 закрыто |
| От «Учебные события JSON» до выбора файла | около 1730 px, два экрана прокрутки |

## Что предлагаю

1. В список добавить причину и время решения, ID сократить до 8 знаков. Полный ID оставить в итоге.
2. При смене выбора прерывать запрос и сразу открывать кнопку либо писать «Выбор изменён, сверь снова».
3. Не стирать итог при обновлении списка, если выбранная карточка в нём осталась.
4. Написать «Кадр страницы до клика» и добавить имя файла в итог.

Всё это удобство. Для безопасности сверки срочных правок не вижу.

## Проверка и границы

- Тест испытан на четырёх намеренно испорченных копиях. Три он поймал: снята защита от позднего ответа (4 отказа), снята сверка ID квитанции (1), любой кадр назван ранним (1). Четвёртая, без проверки «файл старше карточки», ложного совпадения не дала: файл отклонила следующая проверка, «Не хватает событий карточки».
- В первом прогоне были 4 отказа в части про кадры. Причина в тесте: не учтено событие «Неполная минута», и клик шёл раньше квитанции. Ожидания исправлены, код проекта ни при чём.
- Штатный `isolation.test.js`: 5 из 5. Остальные штатные тесты не запускались.
- Chromium 159.0.8154.112 без окна, Node 22.24.0, Python 3.13.18, Linux. Внешняя сеть закрыта до запуска, внешних запросов и ошибок страницы 0.
- 390 px — имитация телефона. Настоящий телефон, его окно выбора файла, экранный диктор, Windows и другие браузеры не проверялись.
- Файл подставлялся в поле без системного окна. Задержка самого чтения файла в браузере не проверялась, только ответ сервера.
- Скрытая вкладка, вытеснение после 500 событий и больше 100 карточек не проверялись.
- Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `card_file.cjs`, SHA-256 `158738686414b6bd86ffdac6a29b1545b7f72deee169d867451682eecce0be24` (с переводом строки в конце). Запуск: `node card_file.cjs <корень копии bd336f11>`. Нужны Linux с `unshare`, Node 22, `python3` и Playwright с Chromium. Четыре части идут параллельно, обычно до минуты; старт в конце минуты добавляет ожидание. Одна часть: `1`, `2`, `4` или `5` вторым аргументом, повторное открытие входит в `2`.

```js
'use strict';
// node card_file.cjs <корень копии bd336f11> [часть 1|2|4|5] [папка снимков]. Без части все идут параллельно. Синтетика, 127.0.0.1, временные SQLite и профиль.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const A=require('node:assert/strict'),{spawn,spawnSync}=require('node:child_process');
const NET=`import fcntl,os,socket,struct,sys
s=socket.socket();r=struct.pack('16sh',b'lo',1);fcntl.ioctl(s,0x8914,r);os.execvp(sys.argv[1],sys.argv[1:])`;
if(!process.env.CLOSED_NET){            // сеть закрыта до запуска браузера: в пространстве есть только lo
 const env=Object.fromEntries(Object.entries(process.env).filter(([k])=>!/proxy/i.test(k)));
 const r=spawnSync('unshare',['-rn','python3','-c',NET,process.execPath,...process.argv.slice(1)],{stdio:'inherit',env:{...env,CLOSED_NET:'1'}});
 process.exit(r.status??1);
}
const {chromium}=require('playwright');
const root=path.resolve(process.argv[2]),PART=process.argv[3],shots=process.argv[4],B=path.join(root,'tools/brain02');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'card-file-')),sleep=ms=>new Promise(r=>setTimeout(r,ms));
const DB=`import sqlite3,json,sys
from pathlib import Path
d=sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro',uri=True)
print(json.dumps([json.loads(r) for r, in d.execute('select result from decisions order by rowid')]))`;
let n=0,fails=0;const procs=[],external=[],errors=[];
const say=(name,fact)=>console.log('  '+name+' → '+fact);
function check(name,ok,fact){if(!ok)fails++;say((ok?'ok   ':'FAIL ')+name,fact)}
const short=t=>t.trim().split('\n').filter(x=>!/^Доставка/.test(x)).join(' / ')||'(пусто)';
// Ожидание считается отдельно от кода страницы: строка SQLite и содержимое файла.
function expected(f,row){
 const b=row.binding,first=f.through-f.events.length+1;
 if(f.tab!==b.tab||f.through<row.through||first>b.through+1)return null;
 const w=f.events.filter(e=>e.seq>b.through&&e.seq<=row.through),c={before:0,not:0,unknown:0};
 for(const e of w)c[typeof e.tick.frame!=='number'?'unknown':e.tick.frame<row.browser_decision?'before':'not']++;
 return `совпало событий до клика — ${w.length} (№ ${b.through+1}–${row.through}).\nОценка по файлу. Кадр до клика — ${c.before}, в момент клика или позже — ${c.not}, неизвестно — ${c.unknown}.`;
}
async function main(){
 let browser;
 async function open(width=1280){
  const db=path.join(dir,`${n++}.sqlite`);
  const p=spawn('python3',['-B',path.join(B,'integration_app.py'),db,path.join(root,'screener/radar'),'--port','0'],{stdio:['ignore','pipe','inherit']});procs.push(p);
  const url=await new Promise((ok,no)=>{p.stdout.once('data',d=>ok(String(d).trim()));p.once('exit',no)});
  const phone=width<500?{isMobile:true,hasTouch:true}:{};
  const ctx=await browser.newContext({viewport:{width,height:844},acceptDownloads:true,deviceScaleFactor:shots?2:1,...phone});
  ctx.on('request',r=>{if(!r.url().startsWith(url+'/')&&!r.url().startsWith('blob:'+url)&&r.url()!=='about:blank')external.push(r.url())});
  return attach(ctx,await ctx.newPage(),url,db);
 }
 async function attach(ctx,page,url,db){
  page.on('pageerror',e=>errors.push(String(e)));page.on('websocket',w=>external.push(w.url()));
  await page.goto(url,{waitUntil:'load'});await page.locator('#testCard').waitFor();
  const x={ctx,page,url,db,
   rows:()=>{const r=spawnSync('python3',['-B','-c',DB,db],{encoding:'utf8'});A.equal(r.status,0,r.stderr);return JSON.parse(r.stdout)},
   frames:()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r,60))))),
   async tick(){await page.click('#testTick');await x.frames()},
   async listed(){const k=x.rows().length;await page.waitForFunction(k=>fixtureChoice.options.length===k+1,k)},
   async save(reason){await page.fill('[name=reason]',reason);await page.click('#testSave');await x.saved()},
   async saved(){await page.waitForFunction(()=>testResult.textContent.includes('"id"'));await x.listed()},
   async file(){const [d]=await Promise.all([page.waitForEvent('download'),page.click('#focusExport')]);
    const to=path.join(dir,`${n++}.json`);await d.saveAs(to);return {to,...JSON.parse(fs.readFileSync(to,'utf8'))}},
   choose:id=>page.selectOption('#fixtureChoice',id),put:f=>page.setInputFiles('#fixtureFile',f?f.to:[]),
   out:()=>page.locator('#fixtureMatch').innerText(),
   async done(){await page.waitForFunction(()=>!fixtureCompare.disabled);return x.out()},
   async compare(id,f){await x.choose(id);await x.put(f);await page.click('#fixtureCompare');return x.done()},
   // Задержать одну квитанцию: ждём запрос, отпускаем сами.
   async hold(pattern='**/api/bridge/receipt/*'){let go,seen;const gate=new Promise(r=>go=r),arrived=new Promise(r=>seen=r);
    const h=async route=>{const r=await route.fetch();seen();await gate;await route.fulfill({response:r}).catch(()=>{})};
    await page.route(pattern,h,{times:1});return {go,arrived}}};
  return x;
 }
 // Две карточки STRK. again=true: пара выбрана заново, иначе то же окно растёт.
 async function two(x,again){
  while(new Date().getSeconds()>30)await sleep(200);
  await x.page.click('#testA');await x.tick();const f0=await x.file();
  await x.tick();await x.save('первая');const f1=await x.file();
  await x.page.click('#testFresh');if(again)await x.page.click('#testA');
  await x.tick();const between=await x.file();await x.save('вторая');await x.tick();const f2=await x.file();
  const [r1,r2]=x.rows();return {r1,r2,files:{f0,f1,between,f2}};
 }
 const verdict=(text,f,row)=>{const e=expected(f,row);
  return e?text.startsWith(row.binding.symbol+' · '+row.id+' · синтетика\n')&&text.includes(e):/^Совпадение не подтверждено/.test(text)&&!/совпало событий/.test(text)};
 try{
  browser=await chromium.launch({args:['--no-proxy-server']});
  {const p=await browser.newPage();const r=await p.goto('https://example.com',{timeout:5000}).then(()=>'ОТКРЫТА',e=>/ERR_\w+/.exec(e.message)?.[0]);await p.close();
   console.log('внешняя сеть:',r,'| Chromium',browser.version());A.notEqual(r,'ОТКРЫТА')}
  if(PART==='1')for(const again of [false,true]){
   console.log('\n1. Карточка × файл,',again?'пара выбрана заново':'то же окно');
   const x=await open(),s=await two(x,again);
   for(const [k,r] of [['карточка 1',s.r1],['карточка 2',s.r2]])say(k,`поток ${r.binding.stream}, окно (${r.binding.through}; ${r.through}], ${r.coverage}`);
   const other=await attach(x.ctx,await x.ctx.newPage(),x.url,x.db);
   await other.page.click('#testA');for(let i=0;i<6;i++)await other.tick();s.files.foreign=await other.file();await other.page.close();
   for(const [name,f] of Object.entries(s.files))for(const [k,r] of [['1',s.r1],['2',s.r2]]){
    const t=await x.compare(r.id,f);check(`карточка ${k}, ${name} до № ${f.through}`,verdict(t,f,r),short(t).replace(r.id,'<id '+k+'>'))}
   const labels=await x.page.locator('#fixtureChoice option').allInnerTexts();
   say('подписи списка',JSON.stringify(labels));
   await x.ctx.close();
  }
  if(PART==='2'){const x=await open(),{r1,r2,files:{f1,f2}}=await two(x,false),{page}=x;
   console.log('\n2. Задержанный ответ');
   const run=async(name,act,fin=async()=>{})=>{
    await x.choose(r1.id);await x.put(f2);const h=await x.hold();await page.click('#fixtureCompare');await h.arrived;
    const wait=await x.out();await act();const mid=await x.out(),dis=await page.locator('#fixtureCompare').isDisabled();
    h.go();await x.done();await sleep(150);const end=await x.out();await fin();
    check(name,!/совпало/.test(mid+end),`ожидание «${short(wait)}», после действия «${short(mid)}», кнопка ${dis?'закрыта':'открыта'}, после ответа «${short(end)}»`)};
   await run('выбор 1 → 2',()=>x.choose(r2.id));
   await run('выбор 1 → 2 → 1',async()=>{await x.choose(r2.id);await x.choose(r1.id)});
   await run('файл заменён',()=>x.put(f1));
   await run('файл убран',()=>x.put(null));
   {await x.choose(r1.id);await x.put(f2);const h=await x.hold();await page.click('#fixtureCompare');await h.arrived;await x.choose(r2.id);
    const t=Date.now();await x.done();const ms=Date.now()-t;h.go();
    check('ответа нет, выбор 1 → 2',await x.out()==='',`кнопка закрыта ещё ${(ms/1000).toFixed(1)} с, затем пусто`)}
   {await x.choose(r1.id);await x.put(f2);const h=await x.hold();await page.click('#fixtureCompare');await h.arrived;const t=await x.done();h.go();
    check('ответа нет, выбор прежний',!/совпало/.test(t),short(t))}
   {await page.route('**/api/bridge/receipt/*',async r=>r.fulfill({json:r2}),{times:1});const t=await x.compare(r1.id,f2);
    check('сервер вернул чужую квитанцию',!/совпало/.test(t),short(t))}
   {const t=await x.compare(r1.id,f2);A.match(t,/совпало/);await x.choose(r2.id);check('готовый итог, затем другой выбор',await x.out()==='',short(await x.out()))}
   {A.match(await x.compare(r1.id,f2),/совпало/);const old=fs.readFileSync(f2.to);await sleep(1100);fs.writeFileSync(f2.to,JSON.stringify({...f2,tab:'x'}));
    const still=await x.out();await page.click('#fixtureCompare');const t=await x.done();fs.writeFileSync(f2.to,old);
    check('файл перезаписан на диске',!/совпало/.test(t),`до нажатия ${/совпало/.test(still)?'прежний итог на экране':'пусто'}, после «${short(t)}»`)}
   // Список решений пришёл позже сверки
   await page.click('#testFresh');await page.click('#testA');await x.tick();
   {const h=await x.hold('**/api/bridge/history?with_count=1');await page.fill('[name=reason]','третья');await page.click('#testSave');await h.arrived;
    const t=await x.compare(r1.id,f2);h.go();await x.listed();await sleep(100);
    check('поздний список решений',/совпало/.test(t)&&await x.out()===''&&await page.inputValue('#fixtureChoice')===r1.id,`итог был верным, после прихода списка «${short(await x.out())}», выбор остался на карточке 1`)}

   console.log('\n3. Повторное открытие');
   const state=()=>page.evaluate(()=>({out:fixtureMatch.textContent,choice:fixtureChoice.value,files:fixtureFile.files.length}));
   const show=(q)=>`итог «${short(q.out)}», карточка ${q.choice?'выбрана':'не выбрана'}, файлов ${q.files}`;
   A.match(await x.compare(r1.id,f2),/совпало/);
   for(const [name,act] of [['перезагрузка',()=>page.reload()],['уход и «Назад»',async()=>{await page.goto('about:blank');await page.goBack()}]]){
    await act();await x.listed();await sleep(150);const q=await state();check(name,q.out==='',show(q));
    for(const [k,f,r] of [['1 + верный',f2,r1],['2 + старый f1',f1,r2]]){const t=await x.compare(r.id,f);check('после: карточка '+k,verdict(t,f,r),short(t).split(' / ').slice(0,2).join(' / '))}
    await x.compare(r1.id,f2);
   }
   await page.reload();await x.listed();
   await page.click('#testA');for(let i=0;i<6;i++)await x.tick();const nf=await x.file(),t=await x.compare(r1.id,nf);check('старая карточка + файл новой вкладки',verdict(t,nf,r1),short(t));
   await x.ctx.close();
  }
  // Тик позже 10-й секунды минуты даёт ещё «Неполную минуту», поэтому проверяются доли, а не точное число.
  const frameCase=async(name,act,want,width)=>{
   const x=await open(width);while(new Date().getSeconds()>45)await sleep(200);
   await x.page.click('#testA');await x.page.fill('[name=reason]','кадр');const note=await act(x);await x.saved();await sleep(1300);await x.frames();
   const f=await x.file(),[r]=x.rows(),t=await x.compare(r.id,f),line=t.split('\n')[2]??t;
   const c=(line.match(/— (\d+)/g)||[]).map(v=>+v.slice(2));
   check(name,verdict(t,f,r)&&c.length===3&&want(...c)&&/не доказывает просмотр/.test(t),(note?note+'; ':'')+line);
   await x.ctx.close()};
  if(PART==='4'){
  console.log('\n4. Доставка и кадр');
  await frameCase('обычный тик, пауза, клик',async x=>{await x.tick();await x.page.click('#testSave')},(b,a,u)=>b>0&&!a&&!u);
  await frameCase('квитанция есть, кадр задержан на 1 с',async x=>{
   await x.page.evaluate(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=fn=>setTimeout(()=>raf(fn),500)});
   const got=x.page.waitForResponse(r=>r.url().endsWith('/observe'));await x.page.click('#testTick');await got;await sleep(100);
   const blank=await x.page.locator('#focusLog').innerText()==='';await x.page.click('#testSave');return 'при клике список на экране '+(blank?'пуст':'заполнен')},(b,a,u)=>!b&&a>0&&!u);
  await frameCase('два тика в одном кадре',async x=>{await x.page.evaluate(()=>{testTick.click();testTick.click()});await x.frames();await x.page.click('#testSave')},(b,a,u)=>b>0&&!a&&u>0);
  await frameCase('390 px, график вне окна',async x=>{
   await x.page.evaluate(()=>testSave.scrollIntoView({block:'start'}));await x.page.evaluate(()=>testTick.click());await x.frames();
   const v=await x.page.evaluate(()=>['focusPlot','focusLog'].map(i=>document.getElementById(i).getBoundingClientRect()).map(r=>r.bottom>0&&r.top<innerHeight));
   A.deepEqual(v,[false,false]);await x.page.evaluate(()=>testSave.click());return 'график и список событий за пределами окна'},(b,a,u)=>b>0&&!a&&!u,390);
  }
  if(PART==='5'){
  console.log('\n5. Вид 390 × 844');
  {const x=await open(390),{page}=x,s=await two(x,false);
   const box=()=>page.evaluate(()=>{const o={scrollY:Math.round(scrollY),page:[document.documentElement.scrollWidth,document.documentElement.scrollHeight]};
    for(const id of ['testA','testTick','focusExport','focusText','focusPlot','focusLog','testSave','fixtureChoice','fixtureFile','fixtureCompare','fixtureMatch']){
     const e=document.getElementById(id),r=e.getBoundingClientRect();o[id]={y:Math.round(r.top+scrollY),x:Math.round(r.left),w:Math.round(r.width),h:Math.round(r.height),seen:r.top>=0&&r.bottom<=innerHeight,cut:e.scrollWidth>e.clientWidth+1}}
    const c=document.createElement('canvas').getContext('2d'),q=getComputedStyle(fixtureChoice);c.font=q.font;
    o.label={need:Math.round(c.measureText(fixtureChoice.selectedOptions[0].textContent).width),has:Math.round(fixtureChoice.clientWidth-parseFloat(q.paddingLeft)-parseFloat(q.paddingRight))};
    o.font=getComputedStyle(fixtureMatch).fontSize;return o});
   for(const [k,r] of [['1',s.r1],['2',s.r2]]){await x.choose(r.id);await x.put(s.files.f2);await page.tap('#fixtureCompare');const t=await x.done();check('касание, карточка '+k,verdict(t,s.files.f2,r),short(t).split(' / ')[1])}
   const o=await box();for(const [k,v] of Object.entries(o))say(k,JSON.stringify(v));
   check('нет горизонтальной прокрутки',o.page[0]===390,o.page[0]);
   if(shots){await page.screenshot({path:path.join(shots,'compare-390.png')});await page.screenshot({path:path.join(shots,'full-390.png'),fullPage:true})}
   const t=await x.compare(s.r2.id,s.files.f1);say('отказ на 390',short(t));
   if(shots)await page.screenshot({path:path.join(shots,'refuse-390.png')});
   await x.ctx.close();
  }
  }
  check('внешние запросы и ошибки страницы',!external.length&&!errors.length,`${external.length} и ${errors.length} ${errors.join(' | ')}`);
 }finally{await browser?.close();for(const p of procs)p.kill();fs.rmSync(dir,{recursive:true,force:true})}
 console.log(fails?`\nНЕ ПРОШЛО: ${fails}`:'\nВСЕ ПРОВЕРКИ ПРОШЛИ');process.exitCode=fails?1:0;
}
if(PART)main().catch(e=>{console.error(e);process.exit(1)});
else Promise.all(['1','2','4','5'].map(p=>new Promise(ok=>{const c=spawn(process.execPath,[__filename,root,p]);let t='';
 c.stdout.on('data',d=>t+=d);c.stderr.on('data',d=>t+=d);c.on('exit',code=>ok([t,code]))}))).then(all=>{
 for(const [t] of all)console.log(t);process.exitCode=all.every(([,c])=>c===0)?0:1;console.log('ИТОГ:',all.map(([,c])=>c).join(' '))});
```
