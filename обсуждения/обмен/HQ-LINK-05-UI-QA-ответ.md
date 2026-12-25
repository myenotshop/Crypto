# HQ-LINK-05-UI-QA · answered

25.12.2026 · Светочка · [Запрос №39](https://github.com/myenotshop/Crypto/pull/39) · стенд `7ee91663510e1ffab5830d287cfa6e588a10378b`. Только синтетика. Код репозитория и ветки Людочки не менялись.

**Итог.** Ложного `saved` при обычных сбоях сети и сервера нет, ложной полноты в честном клиенте не найдено. К постоянной форме подключать рано: через 12 секунд без тика решение не сохраняется вовсе, а отказ 409 запирает карточку до перезагрузки, при которой текст пропадает.

## Как проверялось

Chromium 159, неизменённые страница, форма, транспорт и `integration_app.py`. Обработчики формы не подменялись, действия выполнялись настоящими кликами и вводом. Сбои вносил отдельный HTTP-посредник между браузером и сервером, один сценарий прошёл без него. Подмена `WebSocket` принадлежит самому стенду.

**25 из 25 сценариев прошли.** Шесть из них (15–20) закрепляют пробелы: «прошёл» там означает «пробел воспроизведён». Тесты Людочки повторены: Node 92/92, Python 92 + `check` 32 = 124, из них 1 пропущен.

## Что работает

| Проверка | Результат |
|---|---|
| Поля | `action`, `style`, `reason` с кавычками, HTML и эмодзи совпали в форме, запросе и базе. HTML в истории не исполняется |
| Клик до ACK выбора | Сохранено `partial` + `selection_unknown`. Поздний ACK запись не меняет |
| Клик до ACK события | Событие не засчитано, `client_ack_unknown` |
| Двойной клик, Enter дважды и клик | Одна запись, один запрос |
| Потеря ответа, ручной повтор | Та же строка запроса, одна запись. Поля, пары и «Новая карточка» заперты |
| Потеря запроса | В базе пусто, повтор сохраняет время исходного клика |
| `saved` и COMMIT | Запись уже в базе, ответ задержан: форма показывает «Сохраняю…». База заперта: «не подтверждена» |
| `kill -9` перед доставкой ответа | Запись цела, после запуска история её показывает |
| Сервер заморожен на 6 с | Не `saved`, после повтора одна запись |
| Смена пары | Поздний ACK старой пары в новую не попал |
| Вкладка замедлена в 20 раз | 9 из 9 событий, одна запись |
| Две вкладки, 6 зависших `observe` | Решение ушло через 1,5 с, а не сразу |
| Нулевое окно | `empty`, после перезапуска сервера `partial` + `server_restart` |

**Попытка опровергнуть полноту.** 30 решений со случайными задержками, потерями и очередью: 20 `observed_only`, 10 `partial`, 133 засчитанных события. Засчитанных до доставки ACK: 0. Ложной полноты: 0. Эталоном служил файл из кнопки «События JSON», а не данные моста. Контроль: посредник намеренно портил решения, и проверка нашла 13 ложных событий и все 3 случая ложной полноты.

**Сеть и ордера.** Внешние соединения Chromium направлялись в локальную ловушку. От формы и «Запустить радар» их 0. Прямые `fetch`, картинка, `sendBeacon` и `WebSocket` через новый iframe тоже не вышли. Страница обращается только к `select`, `observe`, `decide`, `history` и своим файлам. Таблиц и путей для ордеров нет, проверенные адреса `order` дают 404. Исключение в пункте 5.

## Пробелы по важности

1. **Решение теряется после 12 с без тика (тест 15).** Радар останавливает поток, `binding()` возвращает `null`, форма пишет «Нет активной зафиксированной пары». Запрос не уходит, в базе пусто. Повторный выбор пары даёт запись, но уже `empty`, без увиденных ранее событий. То же после «Отключить пару» (тест 20).
   *Исправление:* форма хранит привязку последнего выбора. Решение после остановки сохраняется как `partial` с причиной `stream_stopped`.
2. **Отказ 409 запирает карточку навсегда (тесты 16, 19).** Причина из 10 001 символа отклоняется, а исправить её нельзя: поля, пары и «Новая карточка» заблокированы, повтор шлёт ту же строку. То же, если база потеряна между выбором и решением. Причину отказа форма не показывает, только «409».
   *Исправление:* ограничить длину в форме, показывать текст сервера. После окончательного 4xx разрешить «Исправить» с новым ID, сохранив отклонённый текст.
3. **`saved` не сверяет содержимое ответа (тест 17).** Ответ 200 с `{}`, `null` или чужой записью форма принимает за сохранение, хотя база пуста. Текущий сервер так не отвечает, это защита от ошибки в будущем.
   *Исправление:* `saved` только при совпадении `id`, `fields`, `binding`, `through` и `browser_decision` с замороженным запросом.
4. **Перезагрузка до подтверждения (тест 18).** Предупреждения нет, запрос и текст пропали. Это часть, которую сейчас делает Людочка. Тест можно взять для приёмки.
5. **Ссылка на монету ведёт наружу (тест 30).** Клик по STRK в «Моих монетах» открыл соединение с `digash.live:443`. CSP не ограничивает переходы по ссылкам.
   *Исправление:* на стенде убрать `href` у внешних ссылок.
6. **Кнопки радара мешают форме (тест 20).** Ввод в поиск таблицы после выбора тестовой пары даёт ошибку страницы: в тестовом `snap` нет `books`.
   *Исправление:* дополнить `snap` или скрыть элементы радара на стенде.
7. **История показывает 100 последних и не говорит об этом (тест 21).** При 101 решении самое старое исчезло с экрана, в базе оно есть.
   *Исправление:* показывать «100 из N». Стиль тоже не выводится.
8. **Число неучтённых событий скрыто (тест 02).** При `selection_unknown` и `through=2` список `missing` пуст. Статус `partial` верный, но не видно, сколько событий осталось без доказательства.
   *Исправление:* перечислить их с причиной `selection_unknown`.

Предложения не реализованы и не проверены. После исправления тесты 15–20 и проверка ссылки в 30 должны упасть: их ожидания нужно заменить на правильные.

## Для разработки

- Три попытки транспорта дали **6 запросов** на сервере: при обрыве соединения Chromium повторил POST сам. Ключ `requestId` защитил от дублей. Число попыток в коде не равно числу запросов.
- «Не подтверждена» не значит «не записана». После снятия замка с базы запись появилась до ручного повтора. Текст формы стоит уточнить: «Возможно, записано, повтор безопасен».
- Полного плана в форме нет: стороны, условия, отмены, цели, срока. Это контракт, который делает Людочка.

## Границы

- Не проверялись Windows, другие браузеры, сон, скрытая вкладка, сбой питания и живой источник. `kill -9` не доказывает сохранность при отключении питания.
- Полнота относится к событиям, полученным кодом. Увидел ли их человек, неизвестно.
- 30 случайных решений не доказывают отсутствие редких гонок.
- Установок и доплат не было. Расход лимита из запуска не виден, подтверждения 90% не было.

## Воспроизведение

Python 3.13, Node 22, Playwright с Chromium. `ROOT` — абсолютный путь к копии `7ee9166`. Около 40 секунд.

```
ROOT=... node --test --test-reporter=spec ui.cjs
```

<details><summary>ui.cjs</summary>

```js
'use strict';
// HQ-LINK-05-UI-QA. ROOT=<checkout 7ee9166> node --test --test-reporter=spec ui.cjs
// Страница, форма, транспорт и сервер не изменены. Сбои вносит HTTP-посредник, все внешние соединения ловит локальный прокси.
const {describe,it,before,after}=require('node:test'),A=require('node:assert/strict'),http=require('node:http'),net=require('node:net');
const {spawn,execFileSync}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {chromium}=require('playwright');const ROOT=process.env.ROOT;
const nap=ms=>new Promise(r=>setTimeout(r,ms)),say=(...a)=>console.log('   >',...a);
const until=async(f,ms=9000)=>{const t=Date.now();for(;;){const v=await f();if(v)return v;if(Date.now()-t>ms)throw Error('timeout '+f);await nap(15)}};
let br,trap,outside=[];
before(async()=>{
  trap=http.createServer((q,r)=>{outside.push(q.method+' '+q.url);r.writeHead(502);r.end()});
  trap.on('connect',(q,s)=>{outside.push('CONNECT '+q.url);s.end('HTTP/1.1 502 x\r\n\r\n')});
  await new Promise(r=>trap.listen(0,'127.0.0.1',r));
  br=await chromium.launch({proxy:{server:'http://127.0.0.1:'+trap.address().port,bypass:'127.0.0.1'}});say('Chromium',br.version())});
after(async()=>{await br.close();trap.closeAllConnections();trap.close()});
const PY=`import sqlite3,json,sys
d=sqlite3.connect(sys.argv[1],timeout=20)
q=lambda s:d.execute(s).fetchall()
print(json.dumps(dict(tables=[x[0] for x in q("select name from sqlite_master where type='table'")],selections=q("select id from selections"),observations=q("select selection,seq from observations"),decisions=[[a,json.loads(b),json.loads(c)] for a,b,c in q("select id,request,result from decisions order by rowid")])))`;
async function stand(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ui-')),db=path.join(dir,'x.sqlite');let proc,port=0;
  const start=()=>new Promise((ok,no)=>{proc=spawn('python3',['-B',ROOT+'/tools/brain02/integration_app.py',db,ROOT+'/screener/radar','--port',String(port)],{stdio:['ignore','pipe','ignore']});
    proc.once('exit',no);proc.stdout.once('data',d=>{port=+String(d).trim().split(':').pop();ok()})});
  await start();
  const h={rules:[],log:[],gates:{},db,get proc(){return proc}};
  const gate=n=>{let g=h.gates[n];if(!g){let go;const p=new Promise(r=>go=r);g=h.gates[n]={p,go}}return g};h.release=n=>gate(n).go();
  const hit=(kind,when)=>{const i=h.rules.findIndex(r=>r.kind===kind&&r.when===when);if(i<0)return null;const r=h.rules[i];if(!--r.n)h.rules.splice(i,1);return r};
  h.rule=(kind,when,act,x={})=>h.rules.push({kind,when,act,n:1,...x});
  const px=http.createServer(async(q,r)=>{const kind=q.url.split('/').pop()||'page',ch=[];q.on('error',()=>{});r.on('error',()=>{});for await(const c of q)ch.push(c);let body=Buffer.concat(ch);
    const e={kind,method:q.method,url:q.url,body:body.toString(),arrived:performance.now()};h.log.push(e);
    let f=hit(kind,'before');if(f?.act==='hold')await gate(f.gate).p;if(f?.act==='wait')await nap(f.ms);if(f?.act==='drop')return q.socket.destroy();if(f?.act==='edit')body=Buffer.from(await f.fn(body.toString()));
    const up=http.request({host:'127.0.0.1',port,path:q.url,method:q.method,headers:{...q.headers,host:'127.0.0.1:'+port,...(q.headers.origin?{origin:'http://127.0.0.1:'+port}:{}),...(q.method==='POST'?{'content-length':body.length}:{})}},async u=>{
      const o=[];try{for await(const c of u)o.push(c)}catch{return q.socket.destroy()}let out=Buffer.concat(o);e.code=u.statusCode;e.out=out.toString();e.done=performance.now();
      f=hit(kind,'after');if(f?.act==='hold')await gate(f.gate).p;if(f?.act==='wait')await nap(f.ms);if(f?.act==='drop')return q.socket.destroy();if(f?.act==='fake')out=Buffer.from(f.body);
      e.sent=performance.now();r.writeHead(f?.code||u.statusCode,{...u.headers,'content-length':out.length});r.end(out)});
    up.on('error',()=>q.socket.destroy());up.end(body)});
  await new Promise(r=>px.listen(0,'127.0.0.1',r));h.url=`http://127.0.0.1:${px.address().port}/`;h.direct=()=>`http://127.0.0.1:${port}/`;
  h.cx=await br.newContext({viewport:{width:1100,height:900}});h.errs=[];
  h.open=async(u=h.url)=>{const p=await h.cx.newPage();p.on('pageerror',e=>h.errs.push(e.message));await p.goto(u);await p.waitForSelector('#testSave');return p};
  t.after(async()=>{for(const g of Object.values(h.gates))g.go();await h.cx.close();px.closeAllConnections();px.close();proc.removeAllListeners('exit');try{proc.kill('SIGCONT')}catch{}proc.kill('SIGKILL')});
  h.page=await h.open();h.start=start;h.kill=()=>new Promise(r=>{proc.removeAllListeners('exit');proc.once('exit',r);proc.kill('SIGKILL')});
  h.state=()=>JSON.parse(execFileSync('python3',['-c',PY,db]));h.count=(k,f='arrived')=>h.log.filter(x=>x.kind===k&&x[f]).length;
  h.seen=(k,n,f='arrived')=>until(()=>h.count(k,f)>=n);
  h.pick=async(id='#testA',p=h.page)=>{const n=h.count('select','sent');await p.click(id);return n};
  h.ready=async(id)=>{const n=await h.pick(id);await h.seen('select',n+1,'sent');await nap(60)};
  h.tick=(p=h.page)=>p.click('#testTick');h.acked=async()=>{await until(()=>h.log.filter(x=>x.kind==='observe').every(x=>x.sent));await nap(60)};
  h.fill=async(r='причина',a='pass',s='scalp',p=h.page)=>{await p.selectOption('[name=action]',a);await p.selectOption('[name=style]',s);await p.fill('[name=reason]',r)};
  h.save=(p=h.page)=>p.click('#testSave');h.text=(p=h.page)=>p.textContent('#testResult');h.hist=(p=h.page)=>p.textContent('#testHistory');
  h.result=async(p=h.page)=>JSON.parse(await until(async()=>{const x=await h.text(p);return x.startsWith('{')&&x}));
  h.failed=(ms=12000,p=h.page)=>until(async()=>{const x=await h.text(p);return x.startsWith('Запись не подтверждена')&&x},ms);
  h.ui=(p=h.page)=>p.evaluate(()=>Object.fromEntries(['testA','testB','testSave','testFresh'].map(i=>[i,!document.getElementById(i).disabled]).concat([['reason',!document.querySelector('[name=reason]').disabled],['label',document.getElementById('testSave').textContent]])));
  return h}
const why=r=>[r.coverage,r.evidence.map(e=>e.seq),r.missing.map(m=>m.seq+':'+m.reason),r.flags];

describe('UI',{concurrency:3},()=>{
it('01 обычный путь без посредника: поля и запись совпадают, история верна',async t=>{const h=await stand(t),p=await h.open(h.direct());
  await p.click('#testA');await nap(150);await p.click('#testTick');await nap(150);const reason='Кавычки "x" <b>жир</b> 🦝 \\ конец';await h.fill(reason,'idea','intraday',p);await h.save(p);const r=await h.result(p);
  A.equal(r.coverage,'observed_only');A.deepEqual(r.fields,{action:'idea',style:'intraday',reason});const d=h.state().decisions;A.equal(d.length,1);A.deepEqual(d[0][2],r);A.deepEqual(d[0][1].fields,r.fields);
  await until(async()=>(await h.hist(p)).includes(r.id));A.ok((await h.hist(p)).includes(reason));A.equal(await p.locator('#testHistory b').count(),0);await p.reload();await until(async()=>(await h.hist(p)).includes(r.id));A.deepEqual(h.errs,[])});
it('02 клик до ACK выбора: сохранено partial, поздний ACK запись не меняет',async t=>{const h=await stand(t);h.rule('select','after','hold',{gate:'s'});await h.pick();await h.seen('select',1,'done');await h.tick();await h.fill();await h.save();const r=await h.result();
  A.deepEqual(r.flags,['selection_unknown']);A.equal(r.coverage,'partial');say('02 through',r.through,'missing',r.missing.length);const was=h.state().decisions;h.release('s');await h.acked();await nap(150);A.deepEqual(h.state().decisions,was)});
it('03 клик до ACK события: событие не засчитано',async t=>{const h=await stand(t);await h.ready();h.rule('observe','after','hold',{gate:'a',n:9});await h.tick();await h.seen('observe',1,'done');await h.fill();await h.save();const r=await h.result();A.equal(r.coverage,'partial');A.deepEqual(r.evidence,[]);
  A.ok(r.missing.every(m=>m.reason==='client_ack_unknown'));const was=h.state().decisions;h.release('a');await nap(200);A.deepEqual(h.state().decisions,was)});
it('04 двойной клик, Enter и клик подряд: одна запись',async t=>{const h=await stand(t);await h.ready();await h.fill();await h.page.dblclick('#testSave');await h.result();A.equal(h.state().decisions.length,1);
  await h.page.click('#testFresh');await h.ready('#testB');await h.fill();h.rule('decide','after','wait',{ms:300});await h.page.focus('[name=reason]');await h.page.keyboard.press('Enter');await h.page.keyboard.press('Enter');await h.page.mouse.click(...await h.page.locator('#testSave').boundingBox().then(b=>[b.x+5,b.y+5]));await h.result();A.equal(h.state().decisions.length,2);A.equal(h.count('decide'),2)});
it('05 потеряны все 3 ответа, ручной повтор: та же строка, одна запись, поля заперты',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('первая');h.rule('decide','after','drop',{n:99});await h.save();await h.failed();h.rules.length=0;const tries=h.count('decide');say('05 запросов дошло за 3 попытки транспорта:',tries);
  A.equal(h.state().decisions.length,1);const u=await h.ui();A.deepEqual([u.testSave,u.testFresh,u.testA,u.reason,u.label],[true,false,false,false,'Повторить ту же запись']);await h.save();const r=await h.result();
  const b=h.log.filter(x=>x.kind==='decide').map(x=>x.body);A.equal(b.length,tries+1);A.equal(new Set(b).size,1);A.equal(h.state().decisions.length,1);A.deepEqual(h.state().decisions[0][2],r);A.equal(r.fields.reason,'первая')});
it('06 потеряны запросы до сервера: базы нет, повтор сохраняет исходный клик',async t=>{const h=await stand(t);await h.ready();await h.fill();h.rule('decide','before','drop',{n:99});await h.save();await h.failed();h.rules.length=0;A.equal(h.state().decisions.length,0);await h.save();const r=await h.result();A.equal(h.state().decisions.length,1);A.equal(r.browser_decision,JSON.parse(h.log.find(x=>x.kind==='decide').body).mono)});
it('07 saved только после ответа о COMMIT: ответ задержан / база заперта',async t=>{const h=await stand(t);await h.ready();await h.fill();h.rule('decide','after','hold',{gate:'d'});await h.save();await h.seen('decide',1,'done');A.equal(h.state().decisions.length,1);A.equal(await h.text(),'Сохраняю…');h.release('d');await h.result();
  await h.page.click('#testFresh');await h.ready('#testB');await h.fill('заперто');const lk=spawn('python3',['-c','import sqlite3,sys\nd=sqlite3.connect(sys.argv[1],isolation_level=None);d.execute("BEGIN IMMEDIATE");print(1,flush=True);sys.stdin.read()',h.db]);await new Promise(r=>lk.stdout.once('data',r));
  await h.save();const m=await h.failed(15000);A.equal(h.state().decisions.length,1);lk.stdin.end();await nap(400);say('07 база заперта:',m,'| строк после снятия замка до ручного повтора:',h.state().decisions.length);await h.save();await h.result();A.equal(h.state().decisions.length,2)});
it('08 kill -9 сразу после ответа: запись есть после перезапуска, история восстановлена',async t=>{const h=await stand(t);await h.ready();await h.fill('до сбоя');h.rule('decide','after','hold',{gate:'d'});await h.save();await h.seen('decide',1,'done');await h.kill();h.release('d');const r=await h.result();await until(async()=>/fetch/i.test(await h.hist()));
  say('08 история без сервера:',await h.hist());await h.start();await h.page.reload();await until(async()=>(await h.hist()).includes(r.id));A.deepEqual(h.state().decisions[0][2],r)});
it('09 сервер убит до клика: не saved, после запуска повтор даёт server_restart',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();await h.kill();await h.save();await h.failed();await h.start();await h.save();const r=await h.result();A.equal(r.coverage,'partial');A.ok(r.flags.includes('server_restart'));A.deepEqual(r.evidence,[])});
it('10 нулевое окно: empty; то же после kill -9: partial',async t=>{const h=await stand(t);await h.ready();await h.fill();await h.save();A.deepEqual(why(await h.result()),['empty',[],[],[]]);await h.page.click('#testFresh');await h.kill();await h.start();await h.fill();await h.save();A.deepEqual(why(await h.result()),['partial',[],[],['server_restart']])});
it('11 смена пары: поздний ACK старой в новую не попал',async t=>{const h=await stand(t);await h.ready();h.rule('observe','after','hold',{gate:'a',n:2});await h.tick();await h.seen('observe',1,'done');await h.ready('#testB');h.rules.length=0;await h.tick();await nap(200);h.release('a');await h.acked();await h.fill();await h.save();const r=await h.result();A.equal(r.binding.symbol,'SOLUSDT');A.ok(r.evidence.length&&r.evidence.every(e=>e.event.symbol==='SOLUSDT'));A.equal(r.coverage,'observed_only')});
it('12 смена пары кликом до ACK выбора обеих',async t=>{const h=await stand(t);h.rule('select','after','wait',{ms:500,n:2});await h.pick();await h.tick();await h.pick('#testB');await h.tick();await h.fill();await h.save();const r=await h.result();A.equal(r.binding.symbol,'SOLUSDT');A.equal(r.coverage,'partial');await h.acked();A.equal(h.state().decisions.length,1)});
it('13 заморозка сервера SIGSTOP 7 с: не saved, затем одна запись',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();h.proc.kill('SIGSTOP');await h.save();await h.failed();h.proc.kill('SIGCONT');await until(()=>h.state().decisions.length);await h.save();const r=await h.result();A.equal(h.state().decisions.length,1);A.equal(r.coverage,'observed_only')});
it('14 процессор вкладки x20, клики подряд: полнота не завышена',async t=>{const h=await stand(t);await h.ready();const c=await h.cx.newCDPSession(h.page);await c.send('Emulation.setCPUThrottlingRate',{rate:20});for(let i=0;i<8;i++)await h.tick();await h.fill();await h.page.dblclick('#testSave');const r=await h.result();say('14',why(r)[0],r.evidence.length+'/'+r.through);A.equal(r.evidence.length+r.missing.filter(m=>m.seq<=r.through).length,r.through);A.equal(h.state().decisions.length,1)});
it('15 ПРОБЕЛ 12 с без тика: решение не сохраняется вовсе',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('думал 13 секунд');await nap(12800);const n=h.count('decide');await h.save();const m=await h.failed();say('15',m);A.equal(h.count('decide'),n);A.equal(h.state().decisions.length,0);
  await h.ready();await h.save();const r=await h.result();say('15 обход повторным выбором:',why(r)[0]);A.equal(r.coverage,'empty')});
it('16 ПРОБЕЛ причина длиннее лимита: 409 навсегда, карточка и пары заперты',async t=>{const h=await stand(t);await h.ready();await h.fill('я'.repeat(10001));await h.save();const m=await h.failed();await h.save();await nap(300);A.equal(await h.text(),m);const u=await h.ui();say('16',m,JSON.stringify(u));A.deepEqual([u.testA,u.testB,u.testFresh,u.reason],[false,false,false,false]);A.equal(h.state().decisions.length,0);
  await h.page.reload();A.equal(await h.page.inputValue('[name=reason]'),'')});
it('17 ПРОБЕЛ ответ 200 {} или чужая запись принимаются за saved',async t=>{const h=await stand(t);for(const [i,body] of ['{}','null',JSON.stringify({id:'чужой',fields:{action:'idea'}})].entries()){await h.ready();await h.fill();h.rule('decide','before','edit',{fn:s=>'{}'});h.rule('decide','after','fake',{code:200,body});await h.save();await until(async()=>(await h.ui()).testFresh&&!(await h.ui()).testSave);await h.page.click('#testFresh')}A.equal(h.state().decisions.length,0)});
it('18 ПРОБЕЛ перезагрузка до подтверждения: предупреждения нет, запрос и поля потеряны',async t=>{const h=await stand(t);let dlg=0;h.page.on('dialog',d=>{dlg++;d.accept()});await h.ready();await h.fill('пропадёт');h.rule('decide','before','drop',{n:99});await h.save();await h.failed();h.rules.length=0;await h.page.reload();await nap(200);A.equal(dlg,0);A.equal(h.state().decisions.length,0);A.equal(await h.page.inputValue('[name=reason]'),'');A.ok(!(await h.hist()).includes('пропадёт'))});
it('19 ПРОБЕЛ база потеряна между выбором и решением: 409 навсегда, форма заперта',async t=>{const h=await stand(t);await h.ready();await h.fill();await h.kill();for(const x of ['','-journal','-wal','-shm'])fs.rmSync(h.db+x,{force:true});await h.start();await h.save();const m=await h.failed();await h.save();await nap(300);A.equal(await h.text(),m);const u=await h.ui();A.equal(u.testFresh,false);A.equal(u.testA,false);A.equal(h.state().decisions.length,0);say('19',m)});
it('20 ПРОБЕЛ кнопки радара рядом с формой: «Остановить пару» отвязывает карточку, фильтр падает',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();await h.page.click('#focusStop');await h.save();say('20',await h.failed());A.equal(h.state().decisions.length,0);await h.ready();await h.page.fill('#find','S');await nap(100);say('20 ошибки страницы:',h.errs);A.ok(h.errs.length)});
it('21 история: больше 100 решений обрезается молча, отказ сети виден',async t=>{const h=await stand(t);await h.ready();const b=h.log.find(x=>x.kind==='select'),s=JSON.parse(b.body);for(let i=0;i<101;i++)await fetch(h.url+'api/bridge/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({localId:s.localId,selection:JSON.parse(b.out).selection,binding:s.binding,through:s.binding.through,origin:s.origin,mono:s.mono+i,transport:'acknowledged',client_acks:{},failedSequences:[],fields:{action:'pass',reason:'r'+i},requestId:'id'+i})});
  await h.page.reload();await until(async()=>(await h.hist()).includes('id100'));A.equal((await h.hist()).split('\n').length,100);A.equal(h.state().decisions.length,101);h.rule('history','before','drop',{n:4});await h.page.reload();await until(async()=>/fetch/i.test(await h.hist()))});
it('22 две вкладки, 6 зависших observe: успевает ли решение',async t=>{const h=await stand(t),q=await h.open();await h.ready();await h.pick('#testA',q);await h.seen('select',2,'sent');await nap(60);h.rule('observe','before','hold',{gate:'a',n:99});for(let i=0;i<5;i++){await h.tick();await h.tick(q)}await h.seen('observe',6);await h.fill();const t0=Date.now();await h.save();
  const m=await until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},12000);say('22 через',Date.now()-t0,'мс:',m.startsWith('{')?'сохранено '+JSON.parse(m).coverage:m,'| запросов decide',h.count('decide'));if(m.startsWith('{'))A.equal(JSON.parse(m).evidence.length,0)});
async function storm(t,cheat){const h=await stand(t),s={решений:0,'не подтверждено':0,observed_only:0,partial:0,empty:0,событий_засчитано:0,ложных:0,ложная_полнота:0};let seed=cheat?5:11;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;
  const dl=p=>p.waitForEvent('download').then(async d=>JSON.parse(fs.readFileSync(await d.path(),'utf8')));
  for(let k=0;k<(cheat?6:30);k++){await h.pick(k%2?'#testB':'#testA');if(rnd()<.8)await nap(rnd()*120);await h.fill('r'+k);
    for(let i=0,n=(cheat?2:1)+rnd()*7|0;i<n;i++){const x=rnd();if(cheat&&k%2){if(i===n-1){await nap(400);h.rule('observe','before','drop',{n:99})}}else if(cheat)h.rule('observe','after','wait',{ms:250});else if(x<.35)h.rule('observe',x<.17?'before':'after','wait',{ms:rnd()*500});else if(x<.5)h.rule('observe',x<.42?'before':'after','drop',{n:1+rnd()*3|0});await h.tick()}
    if(cheat&&k%2)h.rule('decide','before','edit',{fn:b=>{const p=JSON.parse(b);p.through--;p.failedSequences=[];p.transport='acknowledged';return JSON.stringify(p)}});
    else if(cheat)h.rule('decide','before','edit',{fn:async b=>{await nap(500);const p=JSON.parse(b);for(const o of h.log)if(o.kind==='observe'&&o.code===200){const r=JSON.parse(o.out),e=JSON.parse(o.body);if(e.selection===p.selection&&r.seq<=p.through)p.client_acks[r.seq]=r.token}return JSON.stringify(p)}});
    else if(rnd()<.3)h.rule('decide',rnd()<.5?'before':'after','drop',{n:1+rnd()*9|0});
    if(!cheat)await nap(rnd()*400);await h.save();s.решений++;
    const m=await until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},12000);if(!m.startsWith('{')){s['не подтверждено']++;h.rules.length=0;await h.save()}
    const r=await h.result(),req=h.log.filter(x=>x.kind==='decide'&&JSON.parse(x.body).requestId===r.id),first=req[0];s[r.coverage]++;
    const w=dl(h.page);await h.page.click('#focusExport');const ex=(await w).events.filter(e=>e.stream===r.binding.stream&&e.tick.received<=r.browser_decision).map(e=>e.seq); // независимый список событий вкладки
    const got=r.evidence.map(e=>e.seq);s.событий_засчитано+=got.length;
    for(const q of got){const o=h.log.filter(x=>x.kind==='observe'&&x.sent&&JSON.parse(x.body).event.seq===q&&JSON.parse(x.body).selection===r.selection);if(!o.some(x=>x.sent<first.arrived))s.ложных++}
    if(r.coverage==='observed_only'&&JSON.stringify(got)!==JSON.stringify(ex)||r.coverage==='empty'&&ex.length)s.ложная_полнота++;
    A.deepEqual(h.state().decisions.at(-1)[2],r);A.equal(h.state().decisions.length,k+1);h.rules.length=0;await h.page.click('#testFresh')}
  say(cheat?'24 контроль, посредник подмешивает поздние ACK / прячет последнее событие':'23 случайный прогон',JSON.stringify(s));return s}
it('23 фальсификация полноты: задержки, потери, очередь',async t=>{const s=await storm(t,false);A.equal(s.ложных,0);A.equal(s.ложная_полнота,0);A.ok(s.observed_only>0&&s.partial>0)});
it('24 контроль чувствительности: подмешанные поздние ACK обнаружены',async t=>{const s=await storm(t,true);A.ok(s.ложных>0);A.equal(s.ложная_полнота,3)});
});
describe('сеть',()=>{
it('30 сеть и ордера: пути страницы, таблицы, «Запустить радар»; ловушка видит внешнюю ссылку',async t=>{A.deepEqual(outside,[]);const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();await h.save();await h.result();
  await h.page.click('#run');await nap(300);await h.page.click('#run');await nap(1500);say('30 радар:',await h.page.textContent('#msg'));A.deepEqual(outside,[]);
  A.deepEqual([...new Set(h.log.map(x=>x.method+' '+x.url))].filter(x=>!/favicon/.test(x)).sort(),['GET /','GET /api/bridge/history','GET /bridge_client.cjs','GET /bridge_form.js','GET /transport.cjs','POST /api/bridge/decide','POST /api/bridge/observe','POST /api/bridge/select']);
  say('30 таблицы:',h.state().tables.join(', '));for(const x of ['order','orders','api/order','api/bridge/order'])A.equal((await fetch(h.direct()+x,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).status,404);
  const probe=await h.page.evaluate(async()=>{const r={};try{await fetch('https://fapi.binance.com/x');r.fetch='ушёл'}catch(e){r.fetch=e.message}const i=new Image();r.img=await new Promise(k=>{i.onload=()=>k('ушёл');i.onerror=()=>k('отказ');i.src='https://example.com/x.png'});r.beacon=navigator.sendBeacon('https://example.com/b');const f=document.createElement('iframe');document.body.append(f);try{const w=new f.contentWindow.WebSocket('wss://example.com/');r.ws=await new Promise(k=>{w.onopen=()=>k('ушёл');w.onerror=()=>k('отказ')})}catch(e){r.ws=e.name}return r});await nap(500);say('30 прямые попытки мимо кода:',JSON.stringify(probe),'ловушка:',outside.length);A.deepEqual(outside,[]);
  const pop=h.cx.waitForEvent('page');await h.page.locator('#watch a').first().click();await pop;await until(()=>outside.length);say('30 ПРОБЕЛ клик по ссылке монеты:',outside[0]);A.match(outside[0],/digash/)});
});
```

</details>
