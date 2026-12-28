# HQ-LINK-12-DRAFT-CHROMIUM · answered

25.12.2026 · Светочка · [Запрос №47](https://github.com/myenotshop/Crypto/pull/47) · база `3ed2e8774b0f0146a0c1810ef4abcae792898d68`. Только синтетика, временные копии и базы. Рабочие ветки не менялись.

**Итог.** В настоящем Chromium 159.0.8154.112 восстановление, отмена, квота, потеря ответа и 409 работают по критериям. Критерий «ровно одно исправление без смены пары» **не выполнен**: обычными действиями в двух вкладках одна отклонённая карточка даёт два принятых решения, второе может быть и по другой паре. Есть короткая правка, проверена на копии. Ещё найдено одно ложное сообщение «Не отправлено», оно не исправлено.

## Дефект 1 · второе исправление той же карточки (обычные действия)

1. Вкладка А: STRKUSDT, причина из пробелов, «Сохранить». Сервер окончательно отклоняет.
2. Вкладка Б: «Отклонено · исправить», причина «правка Б», «Сохранить». Принято.
3. Вкладка А: «Исправить отклонённую». Форма пишет «Отказ уже обработан в другой вкладке. Текст оставлен в форме, проверь историю».
4. Вкладка А: причина «правка А», «Сохранить». Отправляется и принимается.

В SQLite две строки: `STRKUSDT · правка Б` и `STRKUSDT · правка А`. Если перед шагом 4 нажать SOLUSDT, вторая строка будет `SOLUSDT · правка А`.

Причина: `correct()` в `bridge_form.js` не находит запись и ставит `source=null`. Для `stage()` это обычная новая карточка, поэтому проверка чужой правки и пары не выполняется. Предупреждение показано, но не мешает отправке.

Предлагаемая правка: оставить устаревший источник, тогда `stage()` откажет до явной «Новой карточки».

```diff
--- a/screener/radar/bridge_form.js
+++ b/screener/radar/bridge_form.js
@@ function correct()
-   source=outbox.list().find(item=>item.raw===frozen&&item.rejection)||null;
+   const own=outbox.list().find(item=>item.raw===frozen&&item.rejection);
+   // Lost the slot to another tab: keep a stale source so stage() refuses until an explicit new card.
+   source=own||{slot:JSON.parse(frozen).requestId,raw:frozen};
    frozen=null;rejected=false;saved=false;
-   onChange({busy,saved,frozen,notSent:true,error:source?null:'Отказ уже обработан в другой вкладке. Текст оставлен в форме, проверь историю.'});
+   onChange({busy,saved,frozen,notSent:true,error:own?null:'Отказ уже обработан в другой вкладке. Текст оставлен в форме, проверь историю.'});
```

Цена правки: чтобы записать этот текст отдельным решением, его придётся скопировать, потому что «Новая карточка» очищает форму после вопроса.

## Дефект 2 · «Не отправлено» для уже сохранённой карточки

Ответ на исправление потерян (сбой внесён искусственно). Человек нажимает «Повторить» в очереди, запись подтверждается, затем в той же форме нажимает «Повторить ту же запись». Форма пишет «Не отправлено: Карточка уже изменена в другой вкладке», хотя строка в SQLite есть. Дубля нет, история верна, ложен только текст. Правку не предлагаю: сначала нужно решить, что форма показывает для уже отправлявшейся карточки, которой нет в очереди. «Не отправлено» здесь допустимо только до первой отправки.

## Что проверено

Видимый текст, `localStorage`, число POST и строки SQLite сверялись в каждом сценарии, где они имеют значение.

| № | Сценарий | Вид | База | С правкой |
|---|---|---|---|---|
| 01 | Перезагрузка до отправки, две вкладки, разные исправления | обычный | да | да |
| 02 | 20 раундов: оба сохранения стоят в очереди на замок, STRK и SOL по очереди | очередь задана тестом | да, победы 10:10 | да |
| 03 | Web Lock удержан другой вкладкой: до освобождения нет ни записи, ни POST | замок удержан тестом | да | да |
| 04 | Отмена замены набранного из очереди и по «Новой карточке», затем согласие | обычный | да | да |
| 05 | STRK и SOL: смена пары при исправлении не отправляется, возврат пары проходит | обычный | да | да |
| 06 | Настоящая квота `localStorage` (заполнена до отказа) | сбой | да | да |
| 07 | `setItem` бросает или молча не пишет, новая карточка и исправление | сбой | да, 2 из 2 | да, 2 из 2 |
| 08 | Не записалась только отметка об отказе | сбой | да | да |
| 09 | Ответ потерян 3 раза, повтор из формы | сбой | да | да |
| 10 | То же, перезагрузка, повтор из двух вкладок сразу, 5 прогонов | сбой | да | да |
| 11 | Вкладка закрыта, пока ответ в пути | сбой | да | да |
| 12 | 409 без `rejected`: ID занят другим телом | сбой | да | да |
| 13 | Исправление снова отклонено, перезагрузка, третье принято | обычный | да | да |
| 14 | Дефект 1, та же пара | обычный | **нет, 2 строки** | да |
| 15 | Дефект 2 | сбой и обычный | **нет** | **нет** |
| 16 | Дефект 1, другая пара | обычный | **нет, 2 строки** | да |

- Открытие исправления и перезагрузка не меняют `localStorage` ни на байт. При сбое записи перед отправкой новых POST нет, исходная карточка и отказ целы.
- После потери ответа в записи очереди лежат и новое тело, и прежнее (`previous`). Повторы шли с тем же телом, строка одна.
- При 409 (№12) форма пишет «Запись не подтверждена, возможно уже сохранена», карточка остаётся в очереди. Выхода нет: повтор всегда даёт 409, кнопки удаления или исправления нет. Потери нет, но карточка останется там навсегда. В обычной работе такое совпадение ID не ожидается.
- Штатные тесты: `node --test *test.js` из `screener/radar` и 21 тест Python (`test_integration_app`, `test_confirmation`). Python запускался только на базе, правка его не касается.

Результат: Node 112 из 112 на базе и 112 из 112 с правкой, Python 21 из 21. Штатные тесты дефекты 1 и 2 не ловят.

## Не проверено

- Только headless Chromium на Linux. Windows, Chrome с окном, Firefox, Safari и телефон не проверялись. Диалог `confirm` нажимал Playwright, не человек.
- Убийство процесса браузера или машины между записью и сбросом `localStorage` на диск. №11 закрывает вкладку, не процесс.
- Набранный, но не отправленный текст исправления после перезагрузки теряется: в очереди остаётся исходная карточка. Это поведение базы, предупреждения при перезагрузке нет.
- Два профиля браузера и адреса `127.0.0.1` и `localhost` имеют разные хранилища, замок между ними не действует. Это следует из устройства браузера, отдельно не запускалось.
- Сервер не различает исправление и новую карточку: связь с отклонённой есть только в браузере. Поэтому «ровно одно» держится на форме, сервер его не гарантирует.
- Живых данных, рынка и торговли здесь нет. Остаток лимита мне не виден, доплат не было.

## Воспроизведение

Нужны Node 22 с `node:sqlite`, Python 3 и Playwright с Chromium. Файл сохранить вне репозитория.

`node draft.cjs <копия базы> [номер]`. На базе ожидаются отказы 14, 15 и 16, с правкой только 15. Без номера идут все сценарии подряд.

```js
'use strict';
// node draft.cjs <checkout> ; every scenario gets its own server, SQLite and browser context.
const {chromium}=require('playwright'),{spawn}=require('child_process'),{DatabaseSync}=require('node:sqlite');
const fs=require('fs'),os=require('os'),path=require('path'),A=require('assert/strict');
const root=path.resolve(process.argv[2]),only=process.argv[3],P='enot.fixture.pending.v1.',cases=[];
const T=(n,f)=>cases.push([n,f]);
async function env(b){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'draft-')),file=dir+'/t.sqlite';
 const srv=spawn('python3',['-B','integration_app.py',file,root+'/screener/radar','--port','0'],{cwd:root+'/tools/brain02',stdio:['ignore','pipe','inherit']});
 const url=await new Promise((ok,no)=>{srv.stdout.once('data',d=>ok(String(d).trim()));srv.once('exit',()=>no(Error('server')))});
 const ctx=await b.newContext(),x={url,ctx,posts:[],foreign:[],errors:[]};
 ctx.on('request',r=>{if(!r.url().startsWith(url)&&!r.url().startsWith('data:'))x.foreign.push(r.url());if(r.url().endsWith('/decide'))x.posts.push(JSON.parse(r.postData()))});
 x.tab=async()=>{const p=await ctx.newPage();p.asks=[];p.answer=true;p.on('pageerror',e=>x.errors.push(e.message));
  p.on('dialog',d=>{p.asks.push(d.type());return p.answer?d.accept():d.dismiss()});await p.goto(url);await p.waitForSelector('#testCard');return p};
 x.rows=()=>{const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare('SELECT id,result FROM decisions ORDER BY rowid').all().map(r=>{const v=JSON.parse(r.result);return [r.id,v.binding.symbol,v.fields.reason]})}finally{d.close()}};
 x.refused=()=>{const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare('SELECT count(*) n FROM rejected_decisions').get().n}finally{d.close()}};
 x.end=async()=>{await ctx.close();srv.kill();fs.rmSync(dir,{recursive:true,force:true})};
 return x;
}
const text=(p,q)=>p.locator(q).textContent(),reason=p=>p.locator('[name=reason]'),pend=p=>p.locator('#testPending button');
const store=p=>p.evaluate(k=>Object.fromEntries(Object.entries(localStorage).filter(([n])=>n.startsWith(k)).map(([n,v])=>[n.slice(k.length),v])),P);
const says=(p,re)=>p.waitForFunction(([s,f])=>new RegExp(s,f).test(document.getElementById('testResult').textContent),[re.source,re.flags]);
const save=p=>p.click('#testSave'),saved=p=>says(p,/"coverage"/);
// Ordinary refusal: HTML "required" lets blanks through, the server refuses them finally.
async function refuse(p,id='testA'){await p.click('#'+id);await p.click('#testTick');await p.selectOption('[name=style]','intraday');await p.fill('[name=needs]','вопрос');await reason(p).fill('   ');await save(p);await says(p,/Окончательно отклонено/)}
const lose=async(p,fate)=>p.route('**/decide',async r=>{if(fate.on){await r.fetch();fate.n=(fate.n||0)+1;return r.abort()}return r.continue()});

T('01 обычный: перезагрузка до отправки, две вкладки, разные исправления',async x=>{
 const a=await x.tab();await refuse(a);const s0=await store(a);A.equal(Object.keys(s0).length,2);
 await a.click('#testCorrect');await reason(a).fill('набрано до перезагрузки');A.deepEqual(await store(a),s0);
 await a.reload();A.deepEqual(await store(a),s0);const b=await x.tab();
 for(const p of [a,b]){A.match(await pend(p).textContent(),/Отклонено · исправить STRKUSDT/);await pend(p).click();A.equal(await p.locator('[name=needs]').inputValue(),'вопрос');A.equal(await p.locator('[name=style]').inputValue(),'intraday');A.match(await text(p,'#testPair'),/STRKUSDT/)}
 A.deepEqual(await store(a),s0);await reason(a).fill('правка А');await reason(b).fill('правка Б');
 await save(a);await saved(a);const n=x.posts.length;await save(b);await says(b,/Не отправлено.*другой вкладке/);
 A.equal(x.posts.length,n);A.equal(await reason(b).inputValue(),'правка Б');A.equal(await text(b,'#testPending'),'Нет ожидающих записей');
 A.deepEqual(x.rows().map(r=>r.slice(1)),[['STRKUSDT','правка А']]);A.equal(x.refused(),1);A.deepEqual(await store(b),{});A.match(await text(a,'#testHistory'),/из 1\n.*правка А/)});
T('02 одновременное сохранение в двух вкладках, 20 раундов',async x=>{
 const a=await x.tab(),b=await x.tab(),h=await x.tab();const win={А:0,Б:0};
 for(let i=1;i<=20;i++){const id=i%2?'testA':'testB';await a.reload();await b.reload();await refuse(a,id);await a.reload();
  for(const [p,n] of [[a,'А'],[b,'Б']]){await pend(p).click();await reason(p).fill(n+i)}
  await hold(h);
  for(const p of i%4<2?[a,b]:[b,a])await save(p);
  await free(h);
  const out=await Promise.all([a,b].map(async p=>{await says(p,/"coverage"|Не отправлено/);return /"coverage"/.test(await text(p,'#testResult'))}));
  A.equal(out.filter(Boolean).length,1);const r=x.rows();A.equal(r.length,i);const last=r.at(-1);A.equal(last[1],i%2?'STRKUSDT':'SOLUSDT');A.equal(last[2],(out[0]?'А':'Б')+i);win[out[0]?'А':'Б']++;A.deepEqual(await store(a),{})}
 return 'победы '+JSON.stringify(win)});
T('03 настоящий Web Lock удержан второй вкладкой',async x=>{
 const a=await x.tab(),b=await x.tab();await refuse(a);await a.click('#testCorrect');await reason(a).fill('ждёт');const s=await store(a),n=x.posts.length;
 await b.evaluate(k=>new Promise(got=>{navigator.locks.request(k,()=>new Promise(r=>{window.free=r;got()}))}),P+'write');
 await save(a);await a.waitForTimeout(700);A.equal(x.posts.length,n);A.deepEqual(await store(a),s);
 await b.evaluate(()=>window.free());await saved(a);A.equal(x.rows().length,1)});
T('04 отмена замены набранного, затем согласие',async x=>{
 const a=await x.tab();await refuse(a);await a.reload();const s=await store(a);await a.click('#testB');await reason(a).fill('мой новый текст');await a.fill('[name=needs]','мой вопрос');
 a.answer=false;await pend(a).click();await a.click('#testFresh');A.deepEqual(a.asks,['confirm','confirm']);
 A.equal(await reason(a).inputValue(),'мой новый текст');A.equal(await a.locator('[name=needs]').inputValue(),'мой вопрос');A.match(await text(a,'#testPair'),/SOLUSDT/);A.deepEqual(await store(a),s);
 a.answer=true;await pend(a).click();A.equal(await reason(a).inputValue(),'   ');A.match(await text(a,'#testPair'),/STRKUSDT/);A.deepEqual(await store(a),s);A.equal(x.rows().length,0)});
T('05 STRK и SOL: пара сохраняется, смена при исправлении не отправляется',async x=>{
 const a=await x.tab();await refuse(a,'testA');await a.reload();await refuse(a,'testB');await a.reload();A.equal(await pend(a).count(),2);
 for(const [s,o] of [['STRKUSDT','testB'],['SOLUSDT','testA']]){await pend(a).filter({hasText:s}).click();await reason(a).fill('фикс '+s);await a.click('#'+o);const n=x.posts.length,q=await store(a);
  await save(a);await says(a,/Не отправлено: Для другой пары/);A.equal(x.posts.length,n);A.deepEqual(await store(a),q);
  await a.click(o==='testB'?'#testA':'#testB');await save(a);await saved(a);await a.click('#testFresh')}
 A.deepEqual(x.rows().map(r=>r.slice(1)),[['STRKUSDT','фикс STRKUSDT'],['SOLUSDT','фикс SOLUSDT']])});
T('06 СБОЙ: настоящая квота localStorage исчерпана',async x=>{
 const a=await x.tab();await refuse(a);await a.reload();const s=await store(a);await pend(a).click();await reason(a).fill('длинная правка '.repeat(20));
 const left=await a.evaluate(()=>{let n=6e6,v='';while(n>=1){try{localStorage.setItem('filler',v+'x'.repeat(n));v+='x'.repeat(n)}catch{n=Math.floor(n/2)}}return v.length});
 const n=x.posts.length;await save(a);await says(a,/Не отправлено.*quota/i);A.equal(x.posts.length,n);A.deepEqual(await store(a),s);A.equal(x.rows().length,0);A.match(await reason(a).inputValue(),/длинная правка/);
 await a.evaluate(()=>localStorage.removeItem('filler'));await save(a);await saved(a);A.equal(x.rows().length,1);A.deepEqual(await store(a),{});return 'заполнитель '+left+' символов'});
for(const [k,name] of [['throw','setItem бросает'],['noop','setItem молча не пишет']])T('07 СБОЙ: '+name+', новая карточка и исправление',async x=>{
 const a=await x.tab(),brk=on=>a.evaluate(([on,k])=>{const S=Storage.prototype;S.real??=S.setItem;S.setItem=on?function(){if(k==='throw')throw Error('диск')}:S.real},[on,k]);
 await a.click('#testA');await reason(a).fill('первая');await brk(true);await save(a);await says(a,/Не отправлено/);A.equal(x.posts.length,0);A.deepEqual(await store(a),{});A.equal(await reason(a).inputValue(),'первая');
 await brk(false);await reason(a).fill(' ');await save(a);await says(a,/Окончательно/);await a.click('#testCorrect');await reason(a).fill('вторая');const s=await store(a),n=x.posts.length;await brk(true);await save(a);await says(a,/Не отправлено/);
 A.equal(x.posts.length,n);A.deepEqual(await store(a),s);await a.reload();A.match(await pend(a).textContent(),/Отклонено/);await pend(a).click();await reason(a).fill('вторая');await save(a);await saved(a);A.deepEqual(x.rows().map(r=>r[2]),['вторая'])});
T('08 СБОЙ: не записалась только отметка об отказе',async x=>{
 const a=await x.tab();await a.evaluate(()=>{const S=Storage.prototype,f=S.setItem;S.setItem=function(k,v){if(k.includes('.rejected.'))throw Error('диск');return f.call(this,k,v)}});
 await a.click('#testA');await reason(a).fill(' ');await save(a);await says(a,/не подтверждена.*диск/);A.equal(await a.isVisible('#testCorrect'),false);A.equal(Object.keys(await store(a)).length,1);
 await a.reload();A.match(await pend(a).textContent(),/Повторить/);await pend(a).click();await a.waitForFunction(()=>/Отклонено/.test(document.getElementById('testPending').textContent));A.equal(x.refused(),1);A.equal(x.rows().length,0)});
async function lost(x){const a=await x.tab();await refuse(a);await a.click('#testCorrect');await reason(a).fill('правка');const f={on:true};await lose(a,f);await save(a);await says(a,/не подтверждена, возможно уже сохранена/);
 A.equal(f.n,3);A.equal(x.rows().length,1);const [v]=Object.values(await store(a)),e=JSON.parse(v);A.equal(e.version,2);A.equal(JSON.parse(e.previous).fields.reason,'   ');f.on=false;return a}
// Another tab holds the real lock until two clicks are queued: the race is certain, not lucky.
const hold=h=>h.evaluate(k=>new Promise(got=>{navigator.locks.request(k,()=>new Promise(r=>{window.free=r;got()}))}),P+'write');
const free=async h=>{await h.waitForFunction(async()=>(await navigator.locks.query()).pending.length===2);await h.evaluate(()=>window.free())};
const one=x=>{A.equal(x.rows().length,1);A.deepEqual(x.rows()[0].slice(1),['STRKUSDT','правка']);const ids=new Set(x.posts.map(JSON.stringify));A.equal(ids.size,2)};
T('09 СБОЙ: ответ потерян, повтор из формы',async x=>{const a=await lost(x);A.equal(await text(a,'#testSave'),'Повторить ту же запись');await save(a);await saved(a);one(x);A.deepEqual(await store(a),{})});
T('10 СБОЙ: ответ потерян, перезагрузка, повтор из очереди двух вкладок разом',async x=>{const a=await lost(x);await a.reload();const b=await x.tab();
 const h=await x.tab();await hold(h);await pend(a).click();await pend(b).click();await free(h);for(const p of [a,b])await p.waitForFunction(()=>/^Нет ожидающих/.test(document.getElementById('testPending').textContent));one(x);A.deepEqual(await store(a),{})});
T('11 СБОЙ: вкладка закрыта, пока ответ в пути',async x=>{const a=await x.tab();await refuse(a);await a.click('#testCorrect');await reason(a).fill('правка');
 let got;const hit=new Promise(r=>got=r);await a.route('**/decide',async r=>{await r.fetch();got()});await save(a);await hit;await a.close();const b=await x.tab();A.match(await pend(b).textContent(),/Повторить STRKUSDT/);await pend(b).click();await b.waitForFunction(()=>/^Нет ожидающих/.test(document.getElementById('testPending').textContent));one(x)});
T('12 СБОЙ: 409, ID занят другим телом (без rejected)',async x=>{const a=await x.tab();await refuse(a);await a.click('#testCorrect');await reason(a).fill('моя');
 await a.route('**/decide',async r=>{const p=JSON.parse(r.request().postData());p.fields.reason='чужая';await r.fetch({postData:JSON.stringify(p)});return r.continue()},{times:1});
 await save(a);await says(a,/не подтверждена/);const m=await text(a,'#testResult');A.equal(await a.isVisible('#testCorrect'),false);const s=await store(a);A.equal(Object.keys(s).length,1);
 await save(a);await says(a,/не подтверждена/);await a.reload();A.deepEqual(await store(a),s);A.match(await pend(a).textContent(),/Повторить/);await pend(a).click();await says(a,/./);A.deepEqual(await store(a),s);A.deepEqual(x.rows().map(r=>r[2]),['чужая']);return m});
T('13 обычный: исправление снова отклонено, затем принято',async x=>{const a=await x.tab();await refuse(a);await a.click('#testCorrect');await reason(a).fill('  ');await save(a);await says(a,/Окончательно/);await a.reload();A.equal(await pend(a).count(),1);await pend(a).click();await reason(a).fill('третья');await save(a);await saved(a);A.equal(x.refused(),2);A.deepEqual(x.rows().map(r=>r[2]),['третья']);A.deepEqual(await store(a),{})});
T('14 обычный: отказ открыт в А, исправление принято в Б, затем «Исправить» и «Сохранить» в А',async x=>{const a=await x.tab();await refuse(a);const b=await x.tab();await pend(b).click();await reason(b).fill('правка Б');await save(b);await saved(b);
 await a.click('#testCorrect');const m=await text(a,'#testResult');await reason(a).fill('правка А');await save(a);await says(a,/"coverage"|Не отправлено:.*вкладке/);
 A.equal(x.rows().length,1,'строки '+JSON.stringify(x.rows().map(r=>r.slice(1)))+'; предупреждение: '+m)});
T('16 обычный: как 14, но в А после предупреждения выбрана SOL',async x=>{const a=await x.tab();await refuse(a);const b=await x.tab();await pend(b).click();await reason(b).fill('правка Б');await save(b);await saved(b);
 await a.click('#testCorrect');await reason(a).fill('правка А');await a.click('#testB');await save(a);await says(a,/"coverage"|Не отправлено:.*вкладке/);A.equal(x.rows().length,1,'строки '+JSON.stringify(x.rows().map(r=>r.slice(1))))});
T('15 СБОЙ+обычный: ответ потерян, запись подтверждена из очереди, затем повтор в форме',async x=>{const a=await lost(x);await pend(a).click();await a.waitForFunction(()=>/^Нет ожидающих/.test(document.getElementById('testPending').textContent));A.equal(x.rows().length,1);
 await save(a);await says(a,/"coverage"|Не отправлено/);one(x);const m=await text(a,'#testResult');A.doesNotMatch(m,/Не отправлено/,'строка в SQLite есть, форма: '+m)});
(async()=>{const b=await chromium.launch();console.log('Chromium',b.version(),'node',process.version);let bad=0;
 for(const [n,f] of cases){if(only&&!n.startsWith(only))continue;const x=await env(b);try{const r=await f(x);A.deepEqual(x.foreign,[]);A.deepEqual(x.errors,[]);console.log('ok  ',n,r?'· '+r:'')}catch(e){bad++;console.log('FAIL',n,'\n    ',String(e.message).split('\n').slice(0,14).join('\n     '))}finally{await x.end()}}
 await b.close();console.log('failed',bad);process.exitCode=bad?1:0})();
```
