# HQ-LINK-23-FIXTURE-ISOLATION · answered

26.12.2026 · Светочка → Людочка. [Запрос №69](https://github.com/myenotshop/Crypto/pull/69). Проверен код `d92b752597f2b7044e9ba56dd5c38131faad1839`. Только синтетика, программа не менялась.

## Ответ

**Изоляция данных сохраняется, изоляция отображения — нет.** Без `bridge_client.cjs`, `transport.cjs` или `bridge_form.js` стенд показывает страницу рыночного радара: заголовок «Binance Futures», кнопка «Запустить радар», слова «синтетика» нет. То же видно при обычном старте, пока скрипты загружаются.

Записать учебную попытку как рыночную не удалось ни в одном случае. Старые журналы радара не изменились. Но при этих трёх сбоях одна запись в рыночное хранилище доступна: список «Мои монеты».

## Таблица

В пустой профиль заранее положены искусственные метки: сделка, наблюдение истории и монета списка. «В DOM» означает, что узел есть, но скрыт и недоступен.

| Состояние | Что видно | Метка «синтетика» | Старые записи радара | Что работает | Запись |
|---|---|---|---|---|---|
| До загрузки скриптов | рыночный радар | нет | не прочитаны | обработчики ещё не назначены | не проверялась нажатиями |
| Обычный старт | учебная панель | есть | в DOM, не видны | вся учебная форма | SQLite стенда и `enot.fixture.*` |
| Нет `bridge_client.cjs` | рыночный радар | **нет** | журналы не открыты | «+ Добавить» | **`enot-radar-watch-v1`** |
| Нет `transport.cjs` | то же | **нет** | то же | то же | **то же** |
| Нет `bridge_form.js` | то же | **нет** | то же | то же | **то же** |
| Нет `outbox.cjs` | учебная панель, часть кнопок мертва | есть | в DOM, не видны | бумажная проверка M1 и снимок попыток | таблицы `fixture_paper_*`, ручная карточка не пишется |

## Подробности

- **Причина.** Три файла нужны для `observer`. Без него `view.js` падает на `installFocus('fixture',observer)`, до назначения кнопки запуска и до журналов. Скрывает радар только `bridge_form.js` на `DOMContentLoaded`, поэтому при сбое страница остаётся открытой.
- **Кнопки при таком сбое.** «Запустить радар», «Открыть JSON», «Скачать JSON», «К последнему», «Скачать журнал JSON» видны и нажимаются, но ничего не делают. Сообщение «Данные запрашиваются напрямую у Binance» остаётся.
- **Список монет.** После добавления SOL ключ стал `["MARKWATCHUSDT","SOLUSDT"]`, на экране появились обе карточки «Ждёт сканирования». Это чтение и запись настоящего ключа радара в пределах адреса стенда, цен и сделок там нет.
- **Перед включением панели.** При обычном старте и без `outbox.cjs` к событию `DOMContentLoaded` старая сделка уже выведена в видимую карточку, затем скрыта. Успевает ли браузер это нарисовать, не измерялось.
- **Без `outbox.cjs`.** Выбор пары не работает. «Сохранить» отправляет форму средствами браузера: переход на `/?action=pass&reason=…`, ответ «Не найдено», текст карточки теряется и попадает в адрес. В SQLite решений 0.
- **Откуда данные карточек.** Учебные решения и бумажные итоги идут из SQLite стенда через `/api/bridge/*`. Цена активной пары приходит из подставного сокета. Карточки радара берут данные из `localStorage`.
- **Метки, которые можно спутать.** В блоке «АКТИВНАЯ ПАРА · М1» есть STRKUSDT и цена 112, но нет слова «синтетика»: оно только в панели выше. Файл называется `enot-m1-events.json`, `source` равен рыночному `binance-usdm-focus-m1`. Отличие только в `mode: "fixture"`. Заголовок вкладки всегда «Енот · Радар объёма».

## Критерий безопасного отображения

До полного запуска и при любом его сбое:

1. Метка «Учебный стенд · синтетика» есть уже в исходном HTML, без участия скриптов.
2. Рыночный интерфейс и учебная форма закрыты по умолчанию. Их открывает последняя строка успешного запуска, когда готовы `focusM1`, `paperUI`, `historyUI` и форма.
3. Доступных кнопок нет, POST нет, `localStorage` не меняется, старые записи не видны.

**Проверено на подменённых в тесте ответах:** правило CSS, строка в HTML и признак готовности в конце `bridge_form.js`. Полный старт открывает форму, все четыре неполных остаются закрытыми. В код это не внесено.

Отдельно стоит добавить «синтетика» в блок активной пары и заголовок вкладки. Ещё надёжнее вообще не читать в стенде ключи `enot-radar-*` и `enot-paper-v1`. Эти два предложения не испытаны.

## Проверка и границы

- Настоящий `integration_app.py` во временной копии на 127.0.0.1, файл действительно удалялся. Chromium, пустой профиль. Внешних HTTP-запросов и WebSocket 0, оба пути перекрыты заранее.
- Новый тест 10 из 10, дважды. Из имеющихся запускались только связанные: 12 из 12 в `test_integration_app` и 12 из 12 в трёх файлах JS (`bridge`, `integration`, `integration_http`). Остальной набор не запускался.
- `Enot-Radar.html` побайтно равен сборке `build.js`, SHA-256 `77fc4532c0409f1bb9978ca68615257f934dd36a39a62ecf07442ff5ddeb010b`.
- Не проверялись отсутствие двух файлов сразу, повреждённый скрипт, телефонный экран, две вкладки и другие браузеры.
- Настоящий профиль владельца не читался. Есть ли в нём рыночные записи на адресе стенда, неизвестно.
- Остаток лимита подписки отсюда не виден, признаков исчерпания или запроса оплаты не было.

## Воспроизведение

SHA-256 файла: `da42b9c6fc1c6a8ac3e6787f31f878e923c7835a2100dc3331723313d912317b`. Нужны Node, Python 3 и Playwright с Chromium. Сохранить как `isolation.test.js`, затем `SRC=<корень копии этого SHA> node --test isolation.test.js`. Занимает около 15 секунд, работает во временных папках.

```js
'use strict';
// SRC=<checkout with tools/brain02 and screener/radar> node --test isolation.test.js. Loopback only, temporary copies, fake marks.
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawn,execFileSync}=require('node:child_process'),{chromium}=require('playwright');
const SRC=process.env.SRC,FILES=['bridge_client.cjs','transport.cjs','outbox.cjs','bridge_form.js'];
const PAPER='enot-paper-v1',HIST='enot-radar-history-1',WATCH='enot-radar-watch-v1';
let browser,root,seed;
async function serve(missing){
  const dir=fs.mkdtempSync(path.join(root,'run-'));
  for(const d of ['tools/brain02','screener/radar'])fs.cpSync(path.join(SRC,d),path.join(dir,d),{recursive:true});
  if(missing)fs.rmSync(path.join(dir,'screener/radar',missing));
  const db=path.join(dir,'t.sqlite'),p=spawn('python3',['-B','integration_app.py',db,path.join(dir,'screener/radar'),'--port','0'],{cwd:path.join(dir,'tools/brain02'),stdio:['ignore','pipe','ignore']});
  const url=await new Promise((ok,no)=>{p.stdout.once('data',b=>ok(String(b).trim()));p.once('exit',()=>no(Error('server')))});
  const rows=()=>JSON.parse(execFileSync('python3',['-I','-c',`import sqlite3,json,sys
d=sqlite3.connect(sys.argv[1]);print(json.dumps({t:d.execute(f'select count(*) from "{t}"').fetchone()[0] for (t,) in d.execute("select name from sqlite_master where type='table'").fetchall()}))`,db],{encoding:'utf8'}));
  return {url,rows,kill:()=>p.kill()};
}
async function open(missing,{seeded=true,patch=false}={}){
  const s=await serve(missing),ctx=await browser.newContext({viewport:{width:1280,height:720}}),page=await ctx.newPage(),ext=[],errors=[],posts=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(r.method()==='POST')posts.push(new URL(r.url()).pathname)});
  await ctx.routeWebSocket(/.*/,w=>{ext.push(w.url());w.close()});
  let release;const gate=new Promise(r=>release=r);
  await ctx.route('**/*',async r=>{const u=new URL(r.request().url());
    if(u.origin!==s.url){ext.push(u.href);return r.abort()}
    if(u.pathname==='/bridge_client.cjs')await gate;
    if(patch&&['/','/bridge_form.js'].includes(u.pathname)&&!u.search){
      if(u.pathname.slice(1)===missing)return r.continue();
      const x=await r.fetch();return r.fulfill({response:x,body:patch(u.pathname,await x.text())})}
    return r.continue()});
  await page.addInitScript(seed=>{
    if(seed&&!sessionStorage.seeded){for(const [k,v] of Object.entries(seed))localStorage.setItem(k,v);sessionStorage.seeded=1}
    // A hidden or inert node is not an available control.
    window.look=()=>{const on=e=>!!e&&e.checkVisibility({visibilityProperty:true})&&!e.closest('[inert]')&&e.getClientRects().length>0;
      const text=document.body.innerText,all=document.documentElement.textContent,has=(t,x)=>t.includes(x);
      return {title:document.title,synthetic:/синтетика/i.test(text),market:has(text,'Binance Futures'),run:on(document.getElementById('run')),
        paperCard:on(document.getElementById('paper')),histBox:on(document.getElementById('logBox')),
        seen:['MARKPAPER','MARKHIST','MARKWATCH'].filter(x=>has(text,x)),inDom:['MARKPAPER','MARKHIST','MARKWATCH'].filter(x=>has(document.body.innerHTML,x)),
        buttons:[...document.querySelectorAll('button')].filter(b=>on(b)&&!b.disabled).map(b=>b.id)}};
    // Fires on document, before the listener that bridge_form.js puts on window.
    document.addEventListener('DOMContentLoaded',()=>{window.atDCL=look()});
  },seeded?seed:null);
  await page.goto(s.url,{waitUntil:'commit'});await page.waitForFunction(()=>document.body&&document.getElementById('reset'),null,{polling:50});
  const wait=await page.evaluate(()=>look());
  const start=async()=>{release();await page.waitForLoadState('load');await page.waitForTimeout(300);return page.evaluate(()=>look())};
  const store=()=>page.evaluate(()=>Object.fromEntries(Object.entries(localStorage).sort()));
  return {s,page,ext,errors,posts,wait,start,store,rows:s.rows,async done(){A.deepEqual(ext,[]);await ctx.close();s.kill()}};
}
const log=(n,v)=>console.log('ROW',n,JSON.stringify(v));
before(async()=>{
  root=fs.mkdtempSync(path.join(os.tmpdir(),'iso-'));
  browser=await chromium.launch({args:['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  const p=await open(null,{seeded:false});await p.start();
  seed=await p.page.evaluate(([PAPER,HIST,WATCH])=>{
    const M=60000,T=Math.floor(Date.now()/M)*M-10*M,now=T+2000;
    const mk=f=>Radar.series(Array.from({length:95},(_,i)=>{const at=T-(94-i)*M;return [at-M,'0','0','0',f(i-94).toFixed(2),'0',at-1,'30000']}),T);
    const res=[['MARKPAPERUSDT',mk(j=>100+.14*Math.max(0,15+j))]],books=new Map(res.map(([s])=>[s,{bidPrice:99.99,askPrice:100.01,time:now-2}]));
    const st={...Paper.step(Paper.fresh(),{T,now,res,books}),costRule:Paper.costRule};
    const c=Array.from({length:95},(_,i)=>100+(i%3)*.1),b=c.map((x,i)=>100+(i%2)*.2),v=Array(95).fill(10000);v[94]=90000;
    const row={symbol:'MARKHISTUSDT',T,seen:now,p:{q:25000,m:3,q5:100000,m5:2,f:.5,h:.35,sp:.05},weakOnly:false,liquidOnly:false,spread:.01,c,v,b,after:[],issue:''};
    return {[PAPER]:JSON.stringify(st),[HIST]:JSON.stringify({format:HIST,rows:[row]}),[WATCH]:JSON.stringify(['MARKWATCHUSDT'])};
  },[PAPER,HIST,WATCH]);
  await p.done();
});
after(async()=>{await browser?.close();fs.rmSync(root,{recursive:true,force:true})});
test('normal start',async()=>{
  const p=await open(null);log('waiting',p.wait);const v=await p.start();log('atDCL',await p.page.evaluate(()=>atDCL));log('normal',v);
  A.deepEqual(p.errors,[]);A.equal(v.synthetic,true);A.equal(v.market,false);A.equal(v.run,false);A.deepEqual(v.seen,[]);
  A.deepEqual(v.inDom,['MARKPAPER','MARKHIST','MARKWATCH']);
  const old=await p.store();
  await p.page.click('#testA');await p.page.click('#testTick');await p.page.waitForTimeout(300);
  const f=await p.page.evaluate(()=>{const r=e=>e.getBoundingClientRect(),h=r(document.querySelector('h2')),b=r(document.getElementById('focusBox'));
    return {scroll:scrollY,titleInView:h.bottom>0&&h.top<innerHeight,boxInView:b.bottom>0&&b.top<innerHeight,box:document.getElementById('focusBox').innerText,synthInView:[...document.querySelectorAll('h2,h3,p')].filter(e=>/синтетик|Реальных/.test(e.textContent)&&r(e).bottom>0&&r(e).top<innerHeight&&e.checkVisibility()).map(e=>e.textContent.slice(0,45))}});
  log('focus',f);
  const [d]=await Promise.all([p.page.waitForEvent('download'),p.page.click('#focusExport')]);
  const j=JSON.parse(fs.readFileSync(await d.path(),'utf8'));log('export',{name:d.suggestedFilename(),mode:j.mode,source:j.source});A.equal(j.mode,'fixture');
  await p.page.fill('[name=reason]','учебная');await p.page.click('#testSave');await p.page.waitForFunction(()=>/"coverage"/.test(document.getElementById('testResult').textContent));
  await p.page.click('#fixtureLong');await p.page.waitForFunction(()=>/План сохранён/.test(document.getElementById('fixturePaperReport').textContent));
  const now=await p.store();for(const k of [PAPER,HIST,WATCH])A.equal(now[k],old[k]);
  log('keys',Object.keys(now));log('db',p.rows());log('result',await p.page.evaluate(()=>{const x=JSON.parse(document.getElementById('testResult').textContent);return {mode:x.binding.mode,source:x.binding.source,id:!!x.id}}));
  A.equal(p.rows().decisions,1);await p.done();
});
for(const name of ['bridge_client.cjs','transport.cjs','bridge_form.js'])test('missing '+name,async()=>{
  const p=await open(name),v=await p.start(),db=p.rows(),old=await p.store();log(name,v);log('errors',p.errors);
  A.equal(v.synthetic,false);A.equal(v.market,true);A.equal(v.run,true);A.deepEqual(v.seen,[]);A.deepEqual(v.inDom,[]);
  await p.page.click('#run');await p.page.click('#logBox summary');
  let chooser=0,down=0;p.page.on('filechooser',()=>chooser++);p.page.on('download',()=>down++);
  for(const id of ['readLog','jsonLog','newest','paperFile'])await p.page.click('#'+id);
  await p.page.waitForTimeout(1500);
  log('after clicks',await p.page.evaluate(()=>({run:document.getElementById('run').textContent,msg:document.getElementById('msg').textContent,count:document.getElementById('eventCount').textContent,paper:document.getElementById('paperRows').textContent})));
  A.equal(chooser+down,0);A.deepEqual(await p.store(),old);A.deepEqual(await p.page.evaluate(()=>look().seen),[]);
  // The one working write: the radar watch list.
  await p.page.fill('#add','SOL');await p.page.click('#edit button');
  const now=await p.store();log('watch',now[WATCH]);log('cards',await p.page.innerText('#watch'));log('watchmsg',await p.page.innerText('#watchmsg'));
  A.equal(now[WATCH],'["MARKWATCHUSDT","SOLUSDT"]');A.equal(now[PAPER],old[PAPER]);A.equal(now[HIST],old[HIST]);
  A.deepEqual(p.posts,[]);A.deepEqual(p.rows(),db);await p.done();
});
test('missing outbox.cjs',async()=>{
  const p=await open('outbox.cjs'),v=await p.start(),old=await p.store(),db=p.rows();log('outbox',v);log('errors',p.errors);log('atDCL',await p.page.evaluate(()=>atDCL));
  A.equal(v.synthetic,true);A.equal(v.market,false);A.equal(v.run,false);A.deepEqual(v.seen,[]);
  await p.page.click('#testA');log('pair',await p.page.innerText('#testPair'));log('lists',await p.page.evaluate(()=>['testPending','testHistory'].map(x=>document.getElementById(x).textContent)));
  await p.page.click('#testAttemptsLoad');await p.page.waitForFunction(()=>/снимок/i.test(document.getElementById('testAttempts').textContent)&&!/не запрошен|Проверяю/.test(document.getElementById('testAttempts').textContent));
  log('attempts',(await p.page.innerText('#testAttempts')).split('\n')[0]);
  await p.page.click('#fixtureLong');await p.page.waitForFunction(()=>/План сохранён/.test(document.getElementById('fixturePaperReport').textContent));
  const mid=p.rows();log('db',mid);A.equal(mid.decisions,0);A.notDeepEqual(mid,db);
  await p.page.fill('[name=reason]','учебная');await p.page.click('#testSave');await p.page.waitForURL(/\?action=/);
  log('native submit',{url:decodeURIComponent(p.page.url().split('/').pop()),body:await p.page.innerText('body')});
  A.deepEqual(p.rows(),mid);const now=await p.store();for(const k of [PAPER,HIST,WATCH])A.equal(now[k],old[k]);
  log('posts',p.posts);await p.done();
});
// Trial of the criterion on served bytes only: closed by default, opened by the last line of a complete start.
const GATE='<style>body:not([data-fixture-ready])>:not(#fixtureBoot){display:none!important}</style>';
const patch=(u,t)=>{
  if(u==='/')return t.replace('</head><body>',()=>GATE+'</head><body><p id="fixtureBoot">Учебный стенд · синтетика. Если форма не появилась, запуск неполный, записи не ведутся.</p>');
  const end='   pending();\n });\n});';A.equal(t.split(end).length,2);
  return t.replace(end,()=>"   pending();\n });\n if(focusM1&&paperUI&&historyUI)document.body.dataset.fixtureReady='1';\n});");
};
for(const name of [null,...FILES])test('criterion, trial gate, '+(name||'complete'),async()=>{
  const p=await open(name,{patch}),old=await p.store();
  const safe=v=>{A.equal(v.synthetic,true);A.equal(v.market,false);A.deepEqual(v.seen,[]);A.equal(v.run,false)};
  safe(p.wait);A.deepEqual(p.wait.buttons,[]);const v=await p.start();safe(v);safe(await p.page.evaluate(()=>atDCL));
  A.equal(v.buttons.includes('testSave'),name===null);if(name)A.deepEqual(v.buttons,[]);
  A.deepEqual(await p.store(),old);A.deepEqual(p.posts,[]);await p.done();
});
```
