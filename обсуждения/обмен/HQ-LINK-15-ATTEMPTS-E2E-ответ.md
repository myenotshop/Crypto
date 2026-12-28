# HQ-LINK-15-ATTEMPTS-E2E · answered

25.12.2026 · Светочка · [Запрос №53](https://github.com/myenotshop/Crypto/pull/53) · база `0baf9357b35e29614b4d621152e07df542e67610`. Только синтетика, временные копии и базы. Рабочие ветки не менялись.

**Итог.** В настоящем Chromium 159.0.8154.112 «Журнал попыток», GET /api/bridge/attempts и таблицы SQLite совпали построчно: четыре разные попытки, два отказа, одно исправление со ссылкой на первый отказ, один пропуск. Потеря ответов и перезапуск повторного зачёта не дали. При отказе чтения старый снимок исчезает. **Есть один контрпример:** при испорченной причине отказа снимок всё равно назван «Проверенный». Правка в одну строку проверена на копии.

## Дефект · испорченная причина отказа не снимает отметку «Проверенный»

Воспроизведение на копии базы, это искусственный сбой: `UPDATE rejected_decisions SET error=CAST(X'FF' AS TEXT) WHERE id=<отказ>`. Тот же результат даёт посторонний текст в `error`.

- Сейчас первая строка «Проверенный снимок», `complete=true`, `with_issue=0`. В строке отказа «причина неизвестна». Так для обоих отказов и обоих видов порчи, 4 случая из 4.
- Текст из испорченной ячейки наружу не попадает, число записей и ссылка верны. Ложна только общая отметка.
- Причина: `collect()` переводит неизвестный текст в `unrecognized`, но при расчёте `complete` это не учитывает.

```diff
--- a/tools/brain02/attempt_ledger.py
+++ b/tools/brain02/attempt_ledger.py
@@ collect(), summary
-            complete=not issues and not unverified_links and
+            complete=not issues and not count(lambda x:x["rejection_category"]=="unrecognized") and not unverified_links and
```

Строка в diff сокращена, остальные условия прежние. С правкой все 7 сценариев проходят (2 прогона), прежние 187 тестов Python из `tools/brain02` тоже. Цена: настоящий отказ с текстом, которого нет в списке `CATEGORY`, тоже сделает снимок неполным, поэтому новые причины нужно сразу вносить в список. Замену одной известной причины на другую известную эта правка не обнаружит.

## Что проверено

| № | Сценарий | Вид | База | С правкой |
|---|---|---|---|---|
| 01 | Два отказа, исправленная идея, пропуск. Чтение из двух вкладок и прямым GET | обычный | да | да |
| 02 | Потеряны ответы на второй отказ и на исправление, перезапуск до повтора, повтор из формы, второй перезапуск | сбой | да | да |
| 03 | Ответ на исправление потерян, перезапуск, перезагрузка, повтор из очереди. Пропуск по выбору, сделанному до перезапуска | сбой | да | да |
| 04 | Повреждён `request` одной записи: 4 записи × 3 вида, каждая на своей копии | сбой | да | да |
| 05 | Источник недоступен шестью способами, после пяти сбоев и после запуска остановленного сервера повторное обновление | сбой | да | да |
| 06 | Снимок открыт, затем добавлена запись | обычный | см. наблюдение 1 | то же |
| 07 | Повреждён второй столбец: `result` или `error` | сбой | **нет** | да |

- **Сверка.** Ожидание строится прямо из таблиц, без `attempt_ledger.py`: ссылка `ref` пересчитана из исходного ID, сверены статус, пара, действие, счётчики и связь. Второй отказ хранит `correctionOf` на первый, исправление тоже ссылается на первый.
- **Повторы.** В сценарии 02 было 10 POST на 4 записи. Снимок до перезапуска, после него и после повтора совпал байт в байт.
- **Утечки.** Пять меток в причине, вопросе и плане, а также каждый UUID и каждая 64-символьная квитанция из восьми таблиц не найдены ни в ответе GET, ни в тексте раздела. Соседний раздел «Сохранённые решения» показывает причину и ID, как и раньше, это вне проверки.
- **Повреждение `request`.** Видно «Неполный снимок», все 4 строки остаются. При порче первого отказа не подтверждаются и он, и исправление (исправлений 0). При порче второго связь исправления цела. При порче пропуска подтверждённых пропусков 0.
- **Недоступность.** Файл убран, испорчен заголовок, база заблокирована: 503. Обрезанный JSON, зависший ответ, остановленный сервер: ошибка в браузере. Везде «Снимок недоступен. Обнови его повторно.», старых строк нет. После восстановления выдача прежняя.
- **Чувствительность.** Три намеренные поломки пойманы: ссылка на второй отказ, старый текст при ошибке, сырой ID в выдаче.

## Наблюдения, не исправлены

1. Уже открытый снимок не показывает время чтения. После новой записи в обеих вкладках остаётся «Проверенный снимок», 2 записи при 3 в SQLite, пока не нажать «Обновить». Критерий об отказе чтения не нарушен, но предлагаю показывать время чтения.
2. Порча `result` одного решения гасит весь старый раздел «Сохранённые решения» («Failed to fetch»), хотя новый журнал её переживает.
3. В выдаче у второго отказа нет ссылки на первый. В SQLite она есть. Похоже на намеренное решение: существующий тест этого требует.

## Границы

- Один движок, Linux, Node 22.24.0, Python 3.13.18. Firefox, Safari, Windows и большой журнал не проверялись.
- Перезапуск это SIGKILL после записи в базу. Обрыв внутри транзакции и отказ диска не проверялись.
- Повреждения вносились по одному. Согласованная подделка нескольких таблиц не проверялась.
- Рыночных данных, сделок, внешних запросов и установки не было. Paper M1 не трогала. Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `attempts.cjs`, SHA-256 `5b4aa489642ad9ff5e13f5a4be8eef8d620cb32e035441e4ee63815394784d3a`. Нужны Playwright с Chromium и распакованная база. Запуск: `node attempts.cjs <папка базы> [номер сценария]`. На базе ожидается `failed 1` (сценарий 07) и код 1, с правкой `failed 0`. Три последних прогона на базе дали одинаковый результат.

```js
'use strict';
// node attempts.cjs <checkout 0baf9357> [case prefix] ; each case: own server, SQLite, browser context. Synthetic only.
const {chromium}=require('playwright'),{spawn}=require('child_process'),{DatabaseSync}=require('node:sqlite'),{createHash}=require('crypto');
const fs=require('fs'),os=require('os'),path=require('path'),A=require('assert/strict');
const kids=new Set();
const root=path.resolve(process.argv[2]),only=process.argv[3],cases=[],T=(n,f)=>cases.push([n,f]);
const ref=id=>createHash('sha256').update('text:'+id).digest('hex').slice(0,16);
const CAN=['КАНАРЕЙКА-причина','КАНАРЕЙКА-вопрос','КАНАРЕЙКА-вход','КАНАРЕЙКА-отмена','КАНАРЕЙКА-цель'];
function boot(file,port=0){return new Promise((ok,no)=>{const s=spawn('python3',['-B','integration_app.py',file,root+'/screener/radar','--port',String(port)],{cwd:root+'/tools/brain02',stdio:['ignore','pipe','ignore']});
 kids.add(s);s.stdout.once('data',d=>ok({url:String(d).trim(),stop:()=>new Promise(r=>{s.once('exit',r);s.kill('SIGKILL')})}));s.once('exit',()=>no(Error('server')))})}
async function env(b){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'attempts-')),x={dir,file:dir+'/t.sqlite',posts:[],foreign:[],errors:[]};
 x.srv=await boot(x.file);x.url=x.srv.url;const ctx=await b.newContext();
 ctx.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:'))x.foreign.push(r.url());if(r.url().endsWith('/decide'))x.posts.push(JSON.parse(r.postData()).requestId)});
 x.tab=async(url=x.url)=>{const p=await ctx.newPage();p.on('pageerror',e=>x.errors.push(e.message));p.on('dialog',d=>d.accept());await p.goto(url);await p.waitForSelector('#testCard');return p};
 x.restart=async()=>{await x.srv.stop();x.srv=await boot(x.file,new URL(x.url).port)};
 x.end=async()=>{await ctx.close();await x.srv.stop();fs.rmSync(dir,{recursive:true,force:true})};return x}
const sql=(f,q,...a)=>{const d=new DatabaseSync(f);try{d.exec('PRAGMA busy_timeout=5000');return /^select/i.test(q)?d.prepare(q).all(...a):d.prepare(q).run(...a)}finally{d.close()}};
const text=(p,q)=>p.locator(q).textContent(),says=(p,re)=>p.waitForFunction(([q,s])=>new RegExp(s).test(document.querySelector(q).textContent),['#testResult',re.source]);
// Independent expectation straight from the tables, not from attempt_ledger.py.
function truth(f){const o=[];
 for(const r of sql(f,'SELECT id,request,error FROM rejected_decisions')){const q=JSON.parse(r.request);o.push({id:r.id,st:'Отказ',sym:q.binding.symbol,root:null})}
 const links=Object.fromEntries(sql(f,'SELECT root,decision FROM decision_corrections').map(r=>[r.decision,r.root]));
 for(const r of sql(f,'SELECT id,result FROM decisions')){const q=JSON.parse(r.result);A.equal(q.correction_of??null,links[r.id]??null);o.push({id:r.id,st:'Сохранено',sym:q.binding.symbol,act:q.fields.action,root:links[r.id]??null})}
 return o.sort((a,b)=>a.id<b.id?-1:1)}
async function look(p){ // press the button, return shown text and the raw body behind it
 const w=p.waitForResponse(r=>r.url().endsWith('/attempts'),{timeout:15000}).catch(()=>null);
 const during=await p.evaluate(()=>{document.getElementById('testAttemptsLoad').click();return document.getElementById('testAttempts').textContent});await p.waitForFunction(()=>!document.getElementById('testAttemptsLoad').disabled,null,{timeout:15000});
 const r=await Promise.race([w,new Promise(k=>setTimeout(k,300,null))]);return {shown:await text(p,'#testAttempts'),during,status:r&&r.status(),raw:r?await r.text().catch(()=>''):''}}
function match(file,s){ // UI = API = SQLite, line by line
 const t=truth(file),j=JSON.parse(s.raw),lines=s.shown.split('\n').slice(3);A.equal(s.status,200);
 A.match(s.shown,/^Проверенный снимок\n/);A.equal(lines.length,t.length);A.equal(j.attempts.length,t.length);
 t.forEach((r,i)=>{const l=lines[i],a=j.attempts[i];A.equal(a.ref,ref(r.id));A.ok(l.startsWith(ref(r.id)+' · '+r.st+' · '+r.sym+' · '),l);
  if(r.act)A.ok(l.includes(' · '+{idea:'идея',pass:'пропуск'}[r.act]),l);
  A.equal(a.correction_of_ref,r.root&&ref(r.root));A.equal(l.includes('исправление отказа'),!!r.root);if(r.root)A.ok(l.endsWith('исправление отказа '+ref(r.root)),l);
  A.equal(a.training_eligible,false);A.equal(a.outcome,null)});
 const n=f=>t.filter(f).length;A.ok(s.shown.includes(`Уникальных записей ${t.length} · сохранено ${n(r=>r.act)} · отказов ${n(r=>!r.act)} · подтверждённых пропусков ${n(r=>r.act==='pass')} · исправлений ${n(r=>r.root)}\n`),s.shown);return t}
function clean(file,s){ // no free text, no 64-hex token, no UUID or raw ID that exists anywhere in SQLite
 const dump=['decisions','rejected_decisions','decision_corrections','selections','observations','ack_tokens','local_choices','receipts'].map(t=>JSON.stringify(sql(file,'SELECT * FROM '+t))).join('\n');
 for(const c of CAN)A.ok(dump.includes(c),'canary stored '+c);
 const secrets=new Set([...CAN,...dump.match(/[0-9a-f]{64}|[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}/g)]);A.ok([...secrets].some(v=>/^[0-9a-f]{64}$/.test(v)),'receipt stored');
 for(const v of secrets)for(const out of [s.raw,s.shown])A.ok(!out.includes(v),'leak '+v);A.doesNotMatch(s.raw+s.shown,/client_acks|КАНАРЕЙКА/);return secrets.size}
const F={reason:CAN[0],needs:CAN[1],trigger:CAN[2],cancel:CAN[3],target:CAN[4]};
async function idea(p,over={}){await p.selectOption('[name=action]','idea');await p.selectOption('[name=side]','long');for(const [k,v] of Object.entries({...F,...over}))await p.fill(`[name=${k}]`,v)}
const save=p=>p.click('#testSave');
async function refused2(p,x){await p.click('#testA');await p.click('#testTick');for(let i=0;i<100&&!sql(x.file,'SELECT count(*) n FROM ack_tokens')[0].n;i++)await p.waitForTimeout(20);
 await p.waitForTimeout(50);await idea(p,{trigger:'  '});await save(p);await says(p,/^Окончательно отклонено/);await p.click('#testCorrect');
 await idea(p,{reason:'  '});await save(p);await says(p,/^Окончательно отклонено/);await p.click('#testCorrect');await idea(p);return x.posts.slice()}
async function pass(p,sym='#testB'){await p.click('#testFresh');await p.click(sym);await p.waitForTimeout(150);await p.fill('[name=reason]',CAN[0]);await save(p);await says(p,/"coverage"/)}
async function lose(p){let on=true,n=0;await p.route('**/decide',async r=>{if(!on)return r.continue();await r.fetch();n++;return r.abort()});return {off:()=>{on=false},n:()=>n}}
function four(x,t,root){A.equal(t.length,4);A.equal(new Set(t.map(r=>r.id)).size,4);const c=t.filter(r=>r.root);A.equal(c.length,1);A.equal(c[0].root,root);A.equal(c[0].act,'idea');A.equal(t.filter(r=>r.act==='pass').length,1);A.equal(t.filter(r=>r.st==='Отказ').length,2)}

T('01 обычный: 2 отказа, исправление, пропуск; две вкладки и прямой GET',async x=>{
 const a=await x.tab(),b=await x.tab();const e=await look(b);A.match(e.shown,/^Проверенный снимок\nУникальных записей 0 /);
 const [r1,r2]=await refused2(a,x);A.notEqual(r1,r2);match(x.file,await look(b));await save(a);await says(a,/"coverage"/);await pass(a);
 const s=await look(a),o=await look(b);const t=match(x.file,s);match(x.file,o);A.equal(s.raw,o.raw);A.equal(s.shown,o.shown);four(x,t,r1);A.equal(x.posts.length,4);
 const second=JSON.parse(sql(x.file,'SELECT request FROM rejected_decisions WHERE id=?',r2)[0].request);A.equal(second.correctionOf,r1);
 A.equal(await (await fetch(x.url+'/api/bridge/attempts')).text(),s.raw);const n=clean(x.file,s);
 return `проверено на утечку значений: ${n}; второй отказ в выдаче ${JSON.parse(s.raw).attempts.find(v=>v.ref===ref(r2)).correction_of_ref===null?'без ссылки на первый':'со ссылкой'}`});
T('02 СБОЙ: ответ на 2-й отказ и на исправление потерян, перезапуск, повтор',async x=>{
 const a=await x.tab(),b=await x.tab();await a.click('#testA');await a.click('#testTick');await a.waitForTimeout(400);
 await idea(a,{trigger:'  '});await save(a);await says(a,/^Окончательно/);const r1=x.posts[0];await a.click('#testCorrect');
 const l=await lose(a);await idea(a,{reason:'  '});await save(a);await says(a,/^Запись не подтверждена/);A.equal(l.n(),3);A.equal(truth(x.file).length,2);l.off();await save(a);await says(a,/^Окончательно/);A.equal(truth(x.file).length,2);
 await a.click('#testCorrect');await idea(a);await a.unroute('**/decide');const m=await lose(a);await save(a);await says(a,/^Запись не подтверждена/);A.equal(m.n(),3);
 const mid=await look(b);A.equal(match(x.file,mid).length,3);A.match(mid.shown,/исправлений 1\n/);
 await x.restart();A.equal((await look(b)).raw,mid.raw);m.off();await save(a);await says(a,/"coverage"/);A.equal((await look(b)).raw,mid.raw);
 await pass(a);const s=await look(b);const t=match(x.file,s);four(x,t,r1);clean(x.file,s);A.equal((await look(a)).raw,s.raw);
 A.equal(x.posts.length,1+4+4+1);await x.restart();A.equal((await look(b)).raw,s.raw);await a.reload();A.equal((await look(a)).raw,s.raw);
 return `POST ${x.posts.length}, записей 4`});
T('03 СБОЙ+перезапуск: повтор из очереди после перезагрузки; пропуск по выбору, сделанному до перезапуска',async x=>{
 const a=await x.tab(),b=await x.tab();const [r1]=await refused2(a,x);const l=await lose(a);await save(a);await says(a,/^Запись не подтверждена/);l.off();await b.click('#testB');await b.click('#testTick');await b.waitForTimeout(400);
 await x.restart();await a.reload();await a.locator('#testPending button').click();await a.waitForFunction(()=>/^Нет ожидающих/.test(document.getElementById('testPending').textContent));
 await b.fill('[name=reason]',CAN[0]);await save(b);await says(b,/server_restart/);const s=await look(a);const t=match(x.file,s);four(x,t,r1);clean(x.file,s);A.equal((await look(b)).raw,s.raw)});
async function full(x){const a=await x.tab();const ids=await refused2(a,x);await save(a);await says(a,/"coverage"/);await pass(a);return {a,r1:ids[0],r2:ids[1],fix:x.posts[2],skip:x.posts[3]}}
T('04 СБОЙ: повреждение одной записи на отдельной копии, 4 записи × 3 вида',async x=>{
 const {a,r1,r2,fix,skip}=await full(x);const good=await look(a),out=[],clean4=Buffer.from(fs.readFileSync(x.file));const b=await x.tab();
 for(const [name,table,id] of [['первый отказ','rejected_decisions',r1],['второй отказ','rejected_decisions',r2],['исправление','decisions',fix],['пропуск','decisions',skip]])for(const [kind,val] of [['байты',"CAST(X'FF' AS TEXT)"],['обрезан','substr(request,1,length(request)-9)'],['чужой текст',"'sk-leak '||request"]]){
  const f=x.dir+'/copy.sqlite';fs.writeFileSync(f,clean4);sql(f,`UPDATE ${table} SET request=${val} WHERE id=?`,id);const srv=await boot(f);
  try{const p=await x.tab(srv.url),s=await look(p),j=JSON.parse(s.raw);A.equal(s.status,200);A.match(s.shown,/^Неполный снимок/);A.doesNotMatch(s.shown,/Проверенный/);A.doesNotMatch(s.raw+s.shown,/sk-leak|КАНАРЕЙКА/);
   A.equal(j.attempts.length,4);const bad=j.attempts.filter(v=>v.issue).map(v=>v.ref).sort(),want=(id===r1?[r1,fix]:[id]).map(ref).sort();A.deepEqual(bad,want);
   A.equal(s.shown.split('\n').filter(l=>/данные не подтверждены/.test(l)).length,want.length);A.equal(j.summary.linked_corrections,id===r1||id===fix?0:1);A.equal(j.summary.saved_passes,id===skip?0:1);
   if(kind==='байты')out.push(name+': '+s.shown.split('\n')[1]);await p.close()}finally{await srv.stop()}}
 A.equal((await look(b)).raw,good.raw);return '\n     '+out.join('\n     ')});
T('05 СБОЙ: источник недоступен 6 способами, старый снимок не остаётся, затем восстановление',async x=>{
 const {a}=await full(x);const f=x.dir+'/copy.sqlite';fs.copyFileSync(x.file,f);const srv=await boot(f),p=await x.tab(srv.url),good=await look(p);match(f,good);const bytes=fs.readFileSync(f),seen=[];
 const down=async(name,status)=>{const s=await look(p);A.equal(s.during,'Проверяю записи…',name);A.equal(s.shown,'Снимок недоступен. Обнови его повторно.',name);if(status)A.equal(s.status,status,name);A.doesNotMatch(s.raw,/copy|sqlite|КАНАРЕЙКА/i);seen.push(name+(status?' '+status:''))};
 const back=async()=>{const s=await look(p);A.equal(s.raw,good.raw);A.equal(s.shown,good.shown)};
 fs.renameSync(f,f+'.off');await down('файл убран',503);fs.renameSync(f+'.off',f);await back();
 const h=fs.openSync(f,'r+');fs.writeSync(h,Buffer.alloc(16,65),0,16,0);await down('испорчен заголовок',503);fs.writeSync(h,bytes,0,16,0);fs.closeSync(h);await back();
 const d=new DatabaseSync(f);d.exec('BEGIN EXCLUSIVE');await down('база заблокирована',503);d.exec('ROLLBACK');d.close();await back();
 await p.route('**/attempts',r=>r.fulfill({status:200,contentType:'application/json',body:'{"summary":'}));await down('обрезанный JSON',200);await p.unroute('**/attempts');await back();
 await p.route('**/attempts',()=>{});const t=Date.now();await down('ответ завис');A.ok(Date.now()-t<13000);await p.unroute('**/attempts');await back();
 await srv.stop();await down('сервер остановлен');const again=await boot(f,new URL(srv.url).port);await back();await again.stop();match(x.file,await look(a));return seen.join('; ')});
T('07 СБОЙ: повреждён второй столбец (result или error), копия',async x=>{
 const {r1,r2,fix,skip}=await full(x),bytes=fs.readFileSync(x.file),out=[],lie=[];
 for(const [name,table,col,id] of [['первый отказ','rejected_decisions','error',r1],['второй отказ','rejected_decisions','error',r2],['исправление','decisions','result',fix],['пропуск','decisions','result',skip]])for(const [kind,val] of [['байты',"CAST(X'FF' AS TEXT)"],['чужой текст',"'sk-leak'"]]){
  const f=x.dir+'/copy.sqlite';fs.writeFileSync(f,bytes);sql(f,`UPDATE ${table} SET ${col}=${val} WHERE id=?`,id);const srv=await boot(f);
  try{const p=await x.tab(srv.url),s=await look(p),line=s.shown.split('\n').find(l=>l.startsWith(ref(id)));A.equal(s.status,200);A.doesNotMatch(s.raw+s.shown,/sk-leak|КАНАРЕЙКА/);A.equal(JSON.parse(s.raw).attempts.length,4);
   const head=s.shown.split('\n')[0].split('.')[0];if(head!=='Неполный снимок')lie.push(name+'/'+kind);out.push(`${name}, ${col}, ${kind}: «${head}», ${line.split(' · ').slice(1,4).join(' · ')}; старая история: ${(await text(p,'#testHistory')).split('\n')[0]}`);await p.close()}finally{await srv.stop()}}
 A.deepEqual(lie,[],'повреждение есть, снимок назван проверенным\n     '+out.join('\n     '));return '\n     '+out.join('\n     ')});
T('06 обычный: снимок открыт, затем добавлена запись. Есть ли признак давности?',async x=>{
 const a=await x.tab(),b=await x.tab();await refused2(a,x);const s=await look(b),own=await look(a);await save(a);await says(a,/"coverage"/);await a.waitForTimeout(300);
 A.equal(truth(x.file).length,3);const left=[await text(b,'#testAttempts'),await text(a,'#testAttempts')];
 A.deepEqual(left,[s.shown,own.shown]);A.match(left[0],/^Проверенный снимок\nУникальных записей 2 /);A.doesNotMatch(left[0],/\d\d:\d\d|устарел/);match(x.file,await look(b));
 return 'НАБЛЮДЕНИЕ: в обеих вкладках остаётся «Проверенный снимок», 2 записи при 3 в SQLite, без времени чтения; после «Обновить» верно'});
(async()=>{const b=await chromium.launch();console.log('Chromium',b.version(),'node',process.version);let bad=0;
 const pick=cases.filter(([n])=>!only||n.startsWith(only));
 const res=await Promise.all(pick.map(async([n,f])=>{const x=await env(b);try{const r=await f(x);A.deepEqual(x.foreign,[]);A.deepEqual(x.errors,[]);return `ok   ${n}${r?' · '+r:''}`}catch(e){bad++;return `FAIL ${n}\n     ${String(e.stack).split('\n').slice(0,16).join('\n     ')}`}finally{await x.end()}}));
 console.log(res.join('\n'));await b.close();for(const k of kids)k.kill('SIGKILL');console.log('failed',bad);process.exitCode=bad?1:0})();
```
