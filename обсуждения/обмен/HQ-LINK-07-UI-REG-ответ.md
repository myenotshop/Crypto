# HQ-LINK-07-UI-REG · answered

25.12.2026 · Светочка · [Запрос №41](https://github.com/myenotshop/Crypto/pull/41) · стенд `feca7417a458301191727d92e1ed224e77cf4a31`. Только синтетика и loopback. Код репозитория и ветки Людочки не менялись.

**Итог.** Семь из восьми исправлений по №40 подтверждены в Chromium, восьмое (сверка ответа) закрыто частично. Но исправление остановки М1 внесло новую ошибку: если новый выбор пары не состоялся, решение молча записывается в **предыдущую** пару. Её нужно устранить до переноса в единый журнал.

## Как проверялось

Chromium 159, неизменённые страница, форма, очередь, транспорт и `integration_app.py`. Обычные действия выполнялись настоящими кликами и вводом, сбои вносил HTTP-посредник. Исключения: в тестах 36 и 37 клики по настоящим кнопкам вызывал скрипт, в 38 скрипт задал текст, в 41 отключил запись в хранилище, в 42 вызвал обработчик выбора радара напрямую.

**41 из 41 сценариев прошли.** Семь из них с пометкой ПРОБЕЛ (33–37, 39, 42) закрепляют ошибки: «прошёл» там означает «ошибка воспроизведена». Тесты Людочки повторены: Node 99/99, Python 97 + `check` 32 = 129, из них 1 пропущен.

## Что подтверждено

| Проверка | Результат |
|---|---|
| Остановка: 12,8 с без тика, кнопка, скрытие вкладки | `partial` + `stream_stopped`, прежние события сохранены |
| Остановка до ACK выбора | `selection_unknown` + `stream_stopped`, перечислен каждый номер |
| A → B → стоп | Запись в B, событий A в ней нет |
| 409 кнопками (причина из пробелов) | Отказ в базе, пережил `kill -9`. Исправление дало новый ID, поля и план сохранились, старый запрос не изменился и повторно отклонён |
| 409 после потери ответов и reload | Исправлен из списка, одна запись |
| Ложный 200 | 11 подмен по одному полю и 4 негодных ответа отвергнуты, карточка осталась в очереди. Затем повтор тех же байтов дал одну запись |
| Потерян ответ или запрос, затем reload | Повтор теми же байтами, одна запись, исходное время клика |
| План `schema=1` | Все поля совпали в запросе и базе. 15 обходов формы сервер отклонил |
| Форма и вторая вкладка шлют один ID | Одна запись, очередь пуста |
| История при 103 решениях | «Показано 100 из 103», стиль виден |
| Переходы и старые элементы | Внешних ссылок 0, соединений наружу 0. Из старых кнопок видны только `focusStop` и `focusExport`, Tab до скрытых не доходит |
| Хранилище недоступно | Запрос не отправлен |

**Полнота.** 30 решений со случайными сбоями: 134 засчитанных события, ложных 0, ложной полноты 0. Контроль с намеренной порчей нашёл 14 ложных событий и все 3 случая ложной полноты. Подмену `through` теперь отвергает и сама форма.

## Ошибки по важности

1. **Решение уходит в чужую пару (тесты 36, 42).** Форма берёт `focusM1.binding() ?? observer.lastBinding()`. Если новый выбор не создан, `lastBinding()` возвращает старый. На экране SOLUSDT, в базе STRKUSDT с `partial` + `stream_stopped`, предупреждения нет. Два пути:
   - 501-й выбор за сеанс: мост отказывает, прежняя пара остаётся последней;
   - ряд М1 устарел: радар пишет «дождись свежего ряда». Кнопки стенда всегда дают свежий ряд, поэтому здесь обработчик вызван напрямую.

   В `7ee9166` запасной привязки не было, форма в таком случае отказывала.
   *Исправление:* сбрасывать последнюю привязку в начале любого нового выбора, использовать её только при совпадении с парой на экране и показывать пару рядом с «Сохранить».
2. **«Исправить» из списка стирает черновик (тест 34).** Набранный, но не отправленный текст заменяется без вопроса, пара тоже переключается.
   *Исправление:* спрашивать, если форма изменена.
3. **После «Исправить» текст живёт только в форме (тест 35).** Локальная копия удаляется сразу. Перезагрузка до сохранения очищает форму, в очереди и истории текста нет. Он остаётся в `rejected_decisions`, но экрана для него нет.
   *Исправление:* удалять копию после сохранения новой карточки.
4. **Две вкладки исправляют один отказ (тест 33).** Вторая забрала карточку, первая отвечает «Нет окончательного отказа» и заперта полностью до перезагрузки.
   *Исправление:* если записи в очереди уже нет, освобождать форму с сохранением текста.
5. **Больше 500 событий в одном выборе (тест 37).** Решение получает 409, а «Исправить» даёт тот же отказ, пока пара не выбрана заново. После нового выбора запись `empty`, прежние события в неё не входят.
   *Исправление:* сохранять `partial` с причиной `window_overflow`.
6. **Сверка ответа неполная (тест 21).** Принимаются пустой `evidence` при `observed_only`, `coverage: empty` вместо настоящего, чужой номер события и другой `failed_sequences`. Текущий сервер так не отвечает.
   *Исправление:* сверять `failed_sequences`, номера `evidence` + `missing` с окном и `coverage` с ними.
7. **Подмена пары без выбора (тест 27).** Прямой запрос с `selection=null`, `localId` от STRK и привязкой SOL принят как `partial`. Честная форма так не делает. С известным `selection` подмена пары отклонена.
   *Исправление:* если `localId` уже есть в `local_choices`, сверять привязку.

**Мелочи**
- Поздний отказ после исправления оставляет в `localStorage` лишний ключ, на список не влияет (тест 39).
- Непарный суррогат в тексте даёт 409 без права исправить и без записи отказа (тест 38). `maxlength` эмодзи пополам не разрезал, поэтому обычным вводом это не получено.
- Повтор из списка сохраняет карточку, но открытая форма продолжает писать «не подтверждена» до своего повтора (тест 32).
- «Возможно уже сохранена» выводится и тогда, когда запрос не уходил (тест 41).
- Новая запись не ссылается на отклонённый ID (тест 19), а план не виден в истории (25, 26). Для экспорта в общее обучение пригодятся оба.

Предложения не реализованы и не проверены. После исправления тесты с пометкой ПРОБЕЛ должны упасть, их ожидания нужно заменить.

## Границы

- Скрытие вкладки имитировано событием `visibilitychange`. Получить настоящее не удалось ни без экрана, ни под Xvfb.
- Не проверялись Windows, другие браузеры, сон, сбой питания, живой источник и постоянная `/focus`.
- Случайный прогон не доказывает отсутствие редких гонок.
- Установок и доплат не было. Расход лимита из запуска не виден, подтверждения 90% не было.

## Воспроизведение

Python 3.13, Node 22, Playwright с Chromium. `ROOT` — абсолютный путь к копии `feca741`. Около 45 секунд, тест 37 иногда ждёт начала минуты ещё до 25 секунд.

```
ROOT=... node --test --test-reporter=spec ui.cjs
```

<details><summary>ui.cjs</summary>

```js
'use strict';
// HQ-LINK-07-UI-REG. ROOT=<checkout feca741> node --test --test-reporter=spec ui.cjs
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
  br=await chromium.launch({headless:!process.env.HEADED,proxy:{server:'http://127.0.0.1:'+trap.address().port,bypass:'127.0.0.1'}});say('Chromium',br.version())});
after(async()=>{await br.close();trap.closeAllConnections();trap.close()});
const PY=`import sqlite3,json,sys
d=sqlite3.connect(sys.argv[1],timeout=20)
q=lambda s:d.execute(s).fetchall()
print(json.dumps(dict(tables=[x[0] for x in q("select name from sqlite_master where type='table'")],selections=q("select id from selections"),observations=q("select selection,seq from observations"),decisions=[[a,json.loads(b),json.loads(c)] for a,b,c in q("select id,request,result from decisions order by rowid")],rejected=[[a,json.loads(b),c] for a,b,c in q("select id,request,error from rejected_decisions order by rowid")])))`;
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
  h.fill=async(r='причина',a='pass',s='scalp',p=h.page)=>{await p.selectOption('[name=action]',a);await p.selectOption('[name=style]',s);await p.fill('[name=reason]',r);if(a==='idea')await h.plan({},p)};
  h.plan=async(x={},p=h.page)=>{const v={side:'long',trigger:'вход',cancel:'отмена',target:'цель',minutes:'15',...x};await p.selectOption('[name=side]',v.side);for(const k of ['trigger','cancel','target','minutes'])await p.fill('[name='+k+']',v[k]);return v};
  h.rejected=(p=h.page)=>until(async()=>{const x=await h.text(p);return x.startsWith('Окончательно отклонено')&&x});
  h.pend=(p=h.page)=>p.locator('#testPending button').allTextContents();h.keys=(p=h.page)=>p.evaluate(()=>Object.keys(localStorage).filter(k=>k.startsWith('enot.fixture')));
  h.save=(p=h.page)=>p.click('#testSave');h.text=(p=h.page)=>p.textContent('#testResult');h.hist=(p=h.page)=>p.textContent('#testHistory');
  h.result=async(p=h.page)=>JSON.parse(await until(async()=>{const x=await h.text(p);return x.startsWith('{')&&x}));
  h.failed=(ms=12000,p=h.page)=>until(async()=>{const x=await h.text(p);return x.startsWith('Запись не подтверждена')&&x},ms);
  h.ui=(p=h.page)=>p.evaluate(()=>Object.fromEntries(['testA','testB','testSave','testFresh','testCorrect'].map(i=>[i,!document.getElementById(i).disabled]).concat([['reason',!document.querySelector('[name=reason]').disabled],['label',document.getElementById('testSave').textContent]])));
  return h}
const why=r=>[r.coverage,r.evidence.map(e=>e.seq),r.missing.map(m=>m.seq+':'+m.reason),r.flags];

describe('UI',{concurrency:3},()=>{
it('01 обычный путь без посредника: поля и запись совпадают, история верна',async t=>{const h=await stand(t),p=await h.open(h.direct());
  await p.click('#testA');await nap(150);await p.click('#testTick');await nap(150);const reason='Кавычки "x" <b>жир</b> 🦝 \\ конец';await h.fill(reason,'idea','intraday',p);await h.save(p);const r=await h.result(p);
  A.equal(r.coverage,'observed_only');A.deepEqual(r.fields,{schema:1,action:'idea',style:'intraday',reason,needs:'',plan:{side:'long',trigger:'вход',cancel:'отмена',target:'цель',minutes:'15'}});const d=h.state().decisions;A.equal(d.length,1);A.deepEqual(d[0][2],r);A.deepEqual(d[0][1].fields,r.fields);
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
const stopped=(r,ev)=>{A.equal(r.coverage,'partial');A.ok(r.flags.includes('stream_stopped'));A.equal(r.binding.symbol,'STRKUSDT');A.ok(r.evidence.length>=ev,'evidence '+r.evidence.length);A.equal(r.binding.streamStopped,undefined);A.equal(r.evidence.length+r.missing.filter(m=>m.seq<=r.through).length,r.through-r.binding.through)};
it('15 12,8 с без тика: partial + stream_stopped, прежние события сохранены',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('думал 13 секунд');await nap(12800);await h.acked();await h.save();const r=await h.result();say('15',JSON.stringify(why(r)));stopped(r,1);A.equal(h.state().decisions.length,1)});
it('16 ручная остановка и остановка до ACK выбора',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();await h.page.click('#focusStop');await h.acked();await h.save();stopped(await h.result(),1);await h.page.click('#testFresh');
  h.rule('select','after','hold',{gate:'s'});await h.pick();await h.seen('select',2,'done');await h.tick();await h.page.click('#focusStop');await h.fill();await h.save();const r=await h.result();A.deepEqual(r.flags,['selection_unknown','stream_stopped']);A.equal(r.missing.length,r.through-r.binding.through);A.ok(r.missing.length>0)});
it('17 скрытие вкладки (имитация события): остановка, затем partial',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill();const c=await h.cx.newCDPSession(h.page);await c.send('Emulation.setFocusEmulationEnabled',{enabled:false});const q=await h.cx.newPage();await q.goto('about:blank');await q.bringToFront();await nap(500);let real=await h.page.evaluate(()=>document.hidden);
  if(!real)await h.page.evaluate(()=>{Object.defineProperty(document,'hidden',{get:()=>window.__h??true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));window.__h=false});say('17 скрытие',real?'настоящее':'ИМИТАЦИЯ события');await h.page.bringToFront();await h.acked();await h.save();stopped(await h.result(),1)});
it('18 последний выбор: A → B → стоп, запись только в B',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.ready('#testB');await h.tick();await h.page.click('#focusStop');await h.acked();await h.fill();await h.save();const r=await h.result();A.equal(r.binding.symbol,'SOLUSDT');A.ok(r.evidence.every(e=>e.event.symbol==='SOLUSDT'));A.ok(r.flags.includes('stream_stopped'))});
it('19 409 кнопками (пробелы), повтор, kill -9, исправление: новый ID, старый отказ не меняется',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('   ','idea');await h.save();const m=await h.rejected();let s=h.state();A.equal(s.rejected.length,1);A.equal(s.decisions.length,0);const old=s.rejected[0];say('19',m);
  let u=await h.ui();A.deepEqual([u.testSave,u.testFresh,u.reason,u.testCorrect],[false,false,false,true]);const raw=h.log.find(x=>x.kind==='decide').body;const again=()=>fetch(h.direct()+'api/bridge/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:raw});A.equal((await again()).status,409);
  await h.kill();await h.start();const z=await again();A.equal(z.status,409);A.equal((await z.json()).rejected,true);
  await h.page.click('#testCorrect');A.equal(await h.page.inputValue('[name=trigger]'),'вход');await h.page.fill('[name=reason]','исправлено');await h.save();const r=await h.result();s=h.state();A.notEqual(r.id,old[0]);A.deepEqual(s.rejected,[old]);A.equal(s.decisions.length,1);A.equal(r.fields.plan.target,'цель');A.ok(r.browser_decision>old[1].mono);A.deepEqual(await h.keys(),[]);A.equal((await again()).status,409);say('19 ссылка на отклонённый ID в новой записи:',JSON.stringify(s.decisions[0]).includes(old[0]))});
it('20 отказ после потери ответов и reload: исправление из списка, прежний запрос цел',async t=>{const h=await stand(t);await h.ready('#testB');await h.fill(' ','idea','intraday');h.rule('decide','after','drop',{n:99});await h.save();await h.failed();h.rules.length=0;A.equal(h.state().rejected.length,1);await h.page.reload();await h.page.waitForSelector('#testPending button');A.match((await h.pend())[0],/^Повторить SOLUSDT/);await h.page.click('#testPending button');await until(async()=>/^Отклонено/.test((await h.pend())[0]));await h.page.click('#testPending button');
  A.equal(await h.page.inputValue('[name=style]'),'intraday');A.equal(await h.page.inputValue('[name=cancel]'),'отмена');await h.acked();await h.page.fill('[name=reason]','ок');await h.save();const r=await h.result(),s=h.state();A.equal(r.binding.symbol,'SOLUSDT');A.notEqual(r.id,s.rejected[0][0]);A.equal(s.decisions.length,1)});
it('21 ложный 200: тот же ID, одно неверное поле; карточка остаётся в очереди',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('п','idea');h.rule('decide','after','drop',{n:99});await h.save();await h.failed();h.rules.length=0;const good=h.state().decisions[0][2],raw=h.log.find(x=>x.kind==='decide').body;
  const bad={fields:{...good.fields,reason:'чужая'},plan:{...good.fields,plan:{...good.fields.plan,side:'short'}},binding:{...good.binding,symbol:'SOLUSDT'},through:good.through+1,browser_decision:good.browser_decision+1,selection:'x',local_id:'x',transport:'failed',coverage:'full',flags:null,id:'x'};
  for(const [k,v] of Object.entries(bad)){h.rule('decide','after','fake',{code:200,body:JSON.stringify({...good,[k==='plan'?'fields':k]:v})});const n=h.count('decide','sent');await h.save();await h.seen('decide',n+1,'sent');const m=await h.failed();A.match(m,/не совпадает/,k);A.equal((await h.pend()).length,1,k)}
  for(const body of ['{}','null','[]','не json']){h.rule('decide','after','fake',{n:3,code:200,body});await h.save();await nap(500);await h.failed();h.rules.length=0;A.equal((await h.pend()).length,1)}
  const loose={'evidence пуст, coverage observed_only':{evidence:[],missing:[]},'coverage empty':{coverage:'empty'},'чужое событие':{evidence:[{seq:999}]},'failed_sequences':{failed_sequences:[1,2]}},pass=[];
  for(const [k,v] of Object.entries(loose)){const q=await h.page.evaluate(([raw,r])=>{try{verifyReceipt(raw,r);return true}catch{return false}},[raw,{...good,...v}]);if(q)pass.push(k)}say('21 НЕ сверяется и принимается:',pass.join('; '));
  await h.save();A.deepEqual(await h.result(),good);A.deepEqual(await h.keys(),[]);A.equal(h.state().decisions.length,1);A.equal(new Set(h.log.filter(x=>x.kind==='decide').map(x=>x.body)).size,1)});
for(const [n,when] of [['25 потерян ответ','after'],['26 потерян запрос','before']])it(n+' → reload → повтор из очереди: те же байты, одна запись, полный план',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.acked();await h.fill('п "<b>" 🦝','idea','intraday');const plan=await h.plan({side:'short',trigger:'<img src=x onerror=1>',minutes:'1440'});await h.page.fill('[name=needs]','вопрос');h.rule('decide',when,'drop',{n:99});await h.save();await h.failed();h.rules.length=0;
  A.equal(h.state().decisions.length,when==='after'?1:0);await h.page.reload();await h.page.waitForSelector('#testPending button');await h.page.dblclick('#testPending button');await until(async()=>!(await h.pend()).length);const s=h.state();A.equal(s.decisions.length,1);A.equal(new Set(h.log.filter(x=>x.kind==='decide').map(x=>x.body)).size,1);const f=JSON.parse(h.log.find(x=>x.kind==='decide').body);
  A.deepEqual(s.decisions[0][2].fields,{schema:1,action:'idea',style:'intraday',reason:'п "<b>" 🦝',needs:'вопрос',plan});A.equal(s.decisions[0][2].browser_decision,f.mono);A.equal(s.decisions[0][2].evidence.length>0,true);await until(async()=>(await h.hist()).includes(f.requestId));say(n.slice(0,2)+' план виден в истории:',(await h.hist()).includes('1440'))});
it('27 границы схемы: сервер отклоняет обход формы',async t=>{const h=await stand(t);await h.ready();await h.fill('п','idea');await h.save();await h.result();const b=JSON.parse(h.log.find(x=>x.kind==='decide').body),f=b.fields;let i=0;const go=async(fields,x={})=>(await fetch(h.direct()+'api/bridge/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...b,...x,fields,requestId:'n'+i++})})).status;
  const p=x=>({...f,plan:{...f.plan,...x}});for(const v of [{...f,schema:2},{...f,schema:true},{...f,x:1},{...f,plan:null},{...f,action:'pass'},{...f,reason:'я'.repeat(1001)},{...f,style:'x'},p({side:''}),p({minutes:'0'}),p({minutes:'1441'}),p({minutes:15}),p({minutes:'1e2'}),p({target:' '}),p({cancel:'я'.repeat(501)}),p({x:1})])A.equal(await go(v),409,JSON.stringify(v).slice(0,90));A.equal(await go(p({minutes:'1'})),200);A.equal(h.state().decisions.length,2);
  say('27 подмена binding.through при известном выборе:',await go(f,{binding:{...b.binding,through:7}}),JSON.stringify(h.state().decisions.at(-1)[2].binding.through),'| чужая пара, тот же localId, selection=null:',await go(f,{selection:null,transport:'pending',client_acks:{},binding:{...b.binding,symbol:'SOLUSDT'}}),'| чужая пара с selection:',await go(f,{binding:{...b.binding,symbol:'SOLUSDT'}}));say('27 последняя запись:',JSON.stringify(h.state().decisions.at(-1)[2].binding))});
it('28 история 101+',async t=>{const h=await stand(t);await h.ready();const b=h.log.find(x=>x.kind==='select'),s=JSON.parse(b.body);for(let i=0;i<103;i++)await fetch(h.url+'api/bridge/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({localId:s.localId,selection:JSON.parse(b.out).selection,binding:s.binding,through:s.binding.through,origin:s.origin,mono:s.mono+i,transport:'acknowledged',client_acks:{},failedSequences:[],fields:{action:'pass',style:'scalp',reason:'r'+i},requestId:'id'+i})});
  await h.page.reload();await until(async()=>(await h.hist()).includes('id102'));const x=(await h.hist()).split('\n');A.equal(x[0],'Показано 100 из 103');A.equal(x.length,101);A.ok(x[1].includes('scalp'));A.ok(!x.join().includes('id2,'))});
// Гонки и подмена привязки
it('31 форма и список шлют один ID одновременно (вторая вкладка): одна запись',async t=>{const h=await stand(t);await h.ready();await h.fill();h.rule('decide','before','hold',{gate:'d',n:2});await h.save();await h.seen('decide',1);A.equal((await h.pend()).length,0);const q=await h.open();await q.click('#testPending button');await h.seen('decide',2);h.release('d');await h.result();await nap(300);A.equal(h.state().decisions.length,1);A.deepEqual(await h.keys(),[])});
it('32 повтор из списка при открытой неподтверждённой форме',async t=>{const h=await stand(t);await h.ready();await h.fill();h.rule('decide','before','drop',{n:99});await h.save();await h.failed();h.rules.length=0;await h.page.click('#testPending button');await until(async()=>!(await h.pend()).length);A.equal(h.state().decisions.length,1);const u=await h.ui();say('32 после сохранения форма:',(await h.text()).slice(0,60),JSON.stringify(u));await h.save();await h.result();A.equal(h.state().decisions.length,1)});
it('33 ПРОБЕЛ две вкладки исправляют один отказ',async t=>{const h=await stand(t);await h.ready();await h.fill(' ');await h.save();await h.rejected();const q=await h.open();await q.click('#testPending button');await nap(200);await h.page.click('#testCorrect');await nap(200);const u=await h.ui();say('33 первая вкладка:',await h.text(),JSON.stringify(u));A.deepEqual([u.testA,u.testB,u.testSave,u.testFresh,u.reason],[false,false,false,false,false]);await h.page.click('#testCorrect');await nap(100);A.equal((await h.ui()).reason,false);A.equal((await h.pend()).length,0)});
it('34 ПРОБЕЛ «исправить» из списка поверх набранного черновика',async t=>{const h=await stand(t);await h.ready();await h.fill(' ','idea');await h.save();await h.rejected();await h.page.reload();await h.page.waitForSelector('#testPending button');await h.ready('#testB');await h.fill('длинный новый черновик');let dlg=0;h.page.on('dialog',d=>{dlg++;d.accept()});await h.page.click('#testPending button');await nap(200);say('34 причина:',JSON.stringify(await h.page.inputValue('[name=reason]')),'диалогов',dlg,'|',await h.page.textContent('#focusText'));A.equal(await h.page.inputValue('[name=reason]'),' ');A.match(await h.page.textContent('#focusText'),/STRK/)});
it('35 ПРОБЕЛ «исправить» → reload до сохранения: текст',async t=>{const h=await stand(t);await h.ready();const long='x'.repeat(200);await h.fill(' ','idea');await h.plan({trigger:long});await h.save();await h.rejected();await h.page.click('#testCorrect');await h.page.reload();await nap(300);const f=await h.page.inputValue('[name=trigger]');say('35 форма:',f.length,'очередь:',(await h.pend()).length,'история содержит:',(await h.hist()).includes(long),'сервер содержит:',JSON.stringify(h.state().rejected).includes(long));A.equal(f,'');A.deepEqual(await h.keys(),[]);A.ok(JSON.stringify(h.state().rejected).includes(long))});
it('36 ПРОБЕЛ 501-й выбор: карточка уходит в чужую пару',async t=>{const h=await stand(t);await h.page.evaluate(()=>{for(let i=0;i<500;i++)document.getElementById('testA').click()});await h.seen('select',500,'sent');await nap(200);await h.pick('#testB');await nap(200);const shown=await h.page.textContent('#focusText');await h.fill('решение по SOL');await h.save();const r=await h.result();say('36 на экране:',shown,'| записано:',r.binding.symbol,JSON.stringify(why(r)));A.match(shown,/^SOLUSDT/);A.equal(r.binding.symbol,'STRKUSDT')});
it('37 ПРОБЕЛ 501 событие в одном выборе',async t=>{const h=await stand(t);const sec=new Date().getSeconds();if(sec>35)await nap((61-sec)*1000);await h.ready();for(let i=0;i<505;i++)await h.page.evaluate(()=>new Promise(r=>setTimeout(()=>{document.getElementById('testTick').click();r()},3)));await nap(1500);await h.fill();await h.save();const m=await until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},15000);say('37',m.slice(0,200),'| observe дошло',h.count('observe'),'|',await h.page.textContent('#focusText'));if(m.startsWith('Оконч')){await h.page.click('#testCorrect');await h.save();say('37 после «Исправить» без нового выбора:',await h.rejected());await h.page.click('#testCorrect');await h.ready();await h.save();say('37 после нового выбора:',why(await h.result())[0])}});
it('38 непарный суррогат в причине',async t=>{const h=await stand(t);await h.ready();await h.page.evaluate(()=>document.querySelector('[name=reason]').value='x\ud83d');await h.save();const m=await until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},12000);const u=await h.ui();say('38',m,JSON.stringify(u),'отказов в базе',h.state().rejected.length);
  const q=await h.open();await q.click('[name=reason]');await q.keyboard.insertText('я'.repeat(999)+'🦝');const v=await q.inputValue('[name=reason]');say('38 maxlength режет эмодзи пополам:',v.length,!v.isWellFormed())});
it('39 ПРОБЕЛ поздний отказ повтора после исправления',async t=>{const h=await stand(t);await h.ready();await h.fill(' ');h.rule('decide','before','drop',{n:99});await h.save();await h.failed();h.rules.length=0;h.rule('decide','after','hold',{gate:'late'});await h.page.click('#testPending button');await h.seen('decide',1,'done');await until(()=>h.state().rejected.length);const n=h.count('decide','sent');await h.save();await h.seen('decide',n+1,'sent');await h.rejected();await h.page.click('#testCorrect');await h.page.fill('[name=reason]','новая');h.release('late');await nap(300);await h.save();const r=await h.result();const s=h.state();A.equal(s.decisions.length,1);A.equal(r.fields.reason,'новая');say('39 осталось в localStorage:',JSON.stringify(await h.keys()),'в списке',(await h.pend()).length)});
it('40 исправление в другой паре: исходный выбор в журнале отказов цел',async t=>{const h=await stand(t);await h.ready();await h.fill(' ');await h.save();await h.rejected();await h.page.click('#testCorrect');await h.ready('#testB');await h.tick();await h.acked();await h.page.fill('[name=reason]','ок');await h.save();const r=await h.result(),s=h.state();A.equal(r.binding.symbol,'SOLUSDT');A.equal(s.rejected[0][1].binding.symbol,'STRKUSDT');A.ok(r.evidence.every(e=>e.event.symbol==='SOLUSDT'))});
it('42 ПРОБЕЛ новый выбор не состоялся (устаревший ряд): прямой вызов обработчика радара',async t=>{const h=await stand(t);await h.ready();await h.fill('решение по SOL');await h.page.evaluate(()=>{snap.T-=60000;focusM1.select('SOLUSDT')});const shown=await h.page.textContent('#focusText');await h.save();const r=await h.result();say('42 на экране:',shown,'| записано:',r.binding.symbol,r.flags);A.match(shown,/^SOLUSDT/);A.equal(r.binding.symbol,'STRKUSDT')});
it('41 хранилище недоступно для записи: запрос не уходит',async t=>{const h=await stand(t);await h.ready();await h.fill();await h.page.evaluate(()=>{Storage.prototype.setItem=()=>{throw Error('quota')}});await h.save();say('41',await h.failed());A.equal(h.count('decide'),0);A.equal(h.state().decisions.length,0)});
it('30 переходы наружу и старые элементы',async t=>{A.deepEqual(outside,[]);const h=await stand(t);await h.ready();await h.tick();await h.acked();
  const st=await h.page.evaluate(()=>({http:[...document.querySelectorAll('a[href]')].filter(a=>a.origin!==location.origin).length,links:document.querySelectorAll('[data-fixture-ticker]').length,vis:[...document.querySelectorAll('main button,main input,main select,main a')].filter(e=>e.checkVisibility()).map(e=>e.id||e.textContent)}));say('30',JSON.stringify(st));A.equal(st.http,0);A.ok(st.links>0);A.deepEqual(st.vis.sort(),['focusExport','focusStop']);
  const seen=new Set();for(let i=0;i<40;i++){await h.page.keyboard.press('Tab');seen.add(await h.page.evaluate(()=>{const e=document.activeElement;return e.id||e.name||e.tagName}))}say('30 Tab:',[...seen].join(' '));for(const x of ['find','run'])A.ok(!seen.has(x));
  await h.fill('п','idea');await h.save();await h.result();await h.page.click('#focusExport');await h.page.click('#focusStop');await nap(500);A.deepEqual(outside,[]);A.equal(h.cx.pages().length,1);A.deepEqual(h.errs,[]);A.deepEqual([...new Set(h.log.map(x=>x.method+' '+x.url))].filter(x=>!/favicon/.test(x)).sort(),['GET /','GET /api/bridge/history?with_count=1','GET /bridge_client.cjs','GET /bridge_form.js','GET /outbox.cjs','GET /transport.cjs','POST /api/bridge/decide','POST /api/bridge/observe','POST /api/bridge/select']);
  const q=await h.open();await q.evaluate(()=>{const a=document.createElement('a');a.href='https://example.com/';a.textContent='x';a.id='ctl';document.body.prepend(a)});await q.click('#ctl',{noWaitAfter:true}).catch(()=>{});await until(()=>outside.length);say('30 контроль ловушки:',outside[0])});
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
    const m=await until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},12000);if(!m.startsWith('{')){s['не подтверждено']++;h.rules.length=0;if(!cheat)await h.save()}
    const refused=cheat&&!m.startsWith('{'),r=refused?h.state().decisions.at(-1)[2]:await h.result(),req=h.log.filter(x=>x.kind==='decide'&&JSON.parse(x.body).requestId===r.id),first=req[0];s[r.coverage]++;
    const w=dl(h.page);await h.page.click('#focusExport');const ex=(await w).events.filter(e=>e.stream===r.binding.stream&&e.tick.received<=r.browser_decision).map(e=>e.seq); // независимый список событий вкладки
    const got=r.evidence.map(e=>e.seq);s.событий_засчитано+=got.length;
    for(const q of got){const o=h.log.filter(x=>x.kind==='observe'&&x.sent&&JSON.parse(x.body).event.seq===q&&JSON.parse(x.body).selection===r.selection);if(!o.some(x=>x.sent<first.arrived))s.ложных++}
    if(r.coverage==='observed_only'&&JSON.stringify(got)!==JSON.stringify(ex)||r.coverage==='empty'&&ex.length)s.ложная_полнота++;
    A.deepEqual(h.state().decisions.at(-1)[2],r);A.equal(h.state().decisions.length,k+1);h.rules.length=0;if(refused){await h.page.reload();await h.page.waitForSelector('#testSave')}else await h.page.click('#testFresh')}
  say(cheat?'24 контроль, посредник подмешивает поздние ACK / прячет последнее событие':'23 случайный прогон',JSON.stringify(s));return s}
it('23 фальсификация полноты: задержки, потери, очередь',async t=>{const s=await storm(t,false);A.equal(s.ложных,0);A.equal(s.ложная_полнота,0);A.ok(s.observed_only>0&&s.partial>0)});
it('24 контроль чувствительности: подмешанные поздние ACK обнаружены',async t=>{const s=await storm(t,true);A.ok(s.ложных>0);A.equal(s.ложная_полнота,3);A.equal(s['не подтверждено'],3)});
});
```

</details>
