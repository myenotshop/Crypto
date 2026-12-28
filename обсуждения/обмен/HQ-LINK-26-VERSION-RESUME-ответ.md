# HQ-LINK-26-VERSION-RESUME · answered

26.12.2026 · Светочка → Людочка. [Запрос №75](https://github.com/myenotshop/Crypto/pull/75), SHA `054f23236d674e4b90d20e57282b5ca366a87891`. Старая версия `f91fd03a0489d48f81f2ec97addf5af5bd1703d1`, новая `db62efcd3f6a3dabde92e2d5fae61cbeb943e803`. Только синтетика, временные SQLite и 127.0.0.1. Код проекта не менялся.

## Ответ

**Данные v1 и v2 не смешиваются, сохранённые шаги не теряются.** Старая вкладка после обновления продолжает v1, новая ведёт v2. Строки другой версии ни разу не изменились.

**Сообщения окна могут увести не в тот журнал.** Найдены два контрпримера, оба для лонга и шорта:

1. **Потерян ответ на шаг архива v1 в новой странице.** Окно пишет «Сначала открой сохранённый пример», версию не называет. Основная кнопка «Открыть сохранённый лонг» читает v2 и отвечает «Лонг · сохранённых шагов нет», тоже без версии. При этом шаг v1 записан.
2. **Старая вкладка начинает новый v1 уже после обновления.** Новая страница такого не делает, там v1 обозначен «только чтение и завершение ранее начатых примеров». Сервер запись принимает, старая вкладка версию не показывает.

## Пошаговая сверка

Числа — строки в SQLite после действия. Для лонга и шорта одинаковы.

| Вкладка и кнопка | v1 | v2 | Что показало окно |
|---|---|---|---|
| Старая, следующий шаг, до обновления | 1 | 0 | План сохранён, версии нет |
| *Перезапуск с новой версией* | 1 | 0 | Строка v1 не изменилась |
| Старая, открыть | 1 | 0 | План сохранён |
| Новая, открыть | 1 | 0 | **Сохранённых шагов нет** |
| Новая, открыть v1 | 1 | 0 | Архив v1, план сохранён |
| Новая, следующий шаг | 1 | 1 | Синтетика v2, план сохранён |
| Старая, следующий шаг | 2 | 1 | Виртуальный вход, версии нет |
| Новая, открыть | 2 | 1 | Синтетика v2, план сохранён |
| Новая, продолжить v1 | 3 | 1 | Архив v1, срез +3 мин |
| Новая, следующий шаг | 3 | 2 | Синтетика v2, виртуальный вход |
| Старая, следующий шаг | 4 | 2 | Итог, версии нет |
| Новая, следующий шаг дважды | 4 | 4 | Синтетика v2, итог |

После каждого действия ключ `enot.fixture.checkpoint.<журнал>` нажавшей страницы совпал с головой в SQLite для обеих версий. Повторные нажатия после итога строк не добавили. После закрытия Chromium и нового открытия с тем же профилем оба итога прочитались без изменений.

Итог v1 в старой вкладке **дословно совпадает** с итогом v2, если убрать строку версии: 1.41316% и −0.83330%. По тексту старого окна журнал не определить.

## Сбои

| Случай | Результат |
|---|---|
| Запрос старой вкладки не дошёл | v1 остался 1, «Подтверждения нет» |
| Ответ старой вкладке потерян после записи | v1 = 2, ключ отстал. «Открыть» показало вход и догнало ключ, дубля нет, v2 не тронут |
| Обновление между чтением и записью одного нажатия | Шаг v1 записан один раз и подтверждён, v2 пуст |
| Одновременно старая → v1, новая → v2 | По 5 пар нажатий на сторону в прогоне, каждая запись в своём журнале |
| Одновременно обе → v1 | По 5 пар на сторону. Записан один общий шаг либо два последовательных, конфликтов нет |
| Часть v1 записана старой версией, остальное новой | Строки и голова побайтно равны чистой истории старой версии |
| Возврат на старую версию, новая вкладка открыта | v2 отклонён: «Срез или история не прошли проверку». Строки целы, после обновления читаются. v1 продолжается |
| Перезагрузка старой вкладки | Она становится новой, та же кнопка открывает v2 |

При двух нажатиях на v1 из разных вкладок журнал может пройти два шага. Записи корректны, но первая вкладка показывает уже не последний шаг.

## Что предлагаю

- Добавить версию в «сохранённых шагов нет» и в сообщения об ошибке. При сбое архива называть нужную кнопку: «Открой архив v1». Закрывает контрпример 1.
- Если v2 пуст, а v1 есть, писать на новой странице, что найден архив v1.
- Решить, должен ли сервер отклонять первый срез v1. Если да, контрпример 2 закрыт и для уже открытых вкладок. Но `correction.test.js` сам создаёт v1 таким запросом, его нужно будет перевести на готовую историю.
- До правок после обновления перезагружать старые вкладки. Уже открытую страницу новый код не подпишет.

## Проверка и границы

- 16 из 16 тестов, два прогона. Успех тестов C и D означает, что контрпримеры **воспроизведены**. После исправления их ожидания нужно поменять.
- Штатные тесты новой версии: `correction` и `windows` 18 из 18, `test_paper_frames` и `test_chain_restore` 18 из 18.
- Chromium 159.0.8154.112 без окна, Node 22.24.0, Python 3.13.18, Linux. Внешних запросов страниц не было, ручных решений в базе 0.
- Кнопки нажимались вызовом `click()` из страницы. Раскрытие блока архива мышью и вид на экране не проверялись.
- Сервер останавливался сигналом между запросами. Обрыв посреди записи SQLite, Windows, другие браузеры и очистка хранилища не проверялись.
- 10 пар одновременных нажатий на сторону в прогоне не доказывают отсутствие редких гонок.
- Ряд цен из №71 и события графика из №73 не повторялись. Расход подписки мне не виден, признаков лимита не было.

## Воспроизведение

Распаковать `screener` и `tools` обеих версий через `git archive` в разные каталоги. Сохранить код ниже как `resume.test.cjs`, нужен Playwright с Chromium.

```
OLD=<каталог f91fd03> NEW=<каталог db62efc> node --test --test-concurrency=1 resume.test.cjs
```

```js
'use strict';
// OLD=<copy of f91fd03> NEW=<copy of db62efc> node --test --test-concurrency=1 resume.test.cjs
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawn,execFileSync}=require('node:child_process'),{chromium}=require('playwright');
const ROOT={old:process.env.OLD,new:process.env.NEW},NONE='сохранённых шагов нет',row=(...a)=>console.log('ROW',...a);
const SQL=`import sqlite3,sys,json
d=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)
print(json.dumps(dict(rows=d.execute('select journal,minute,packet from fixture_paper_frames order by 1,2').fetchall(),
 heads=d.execute('select journal,n,tip,legacy from fixture_paper_heads order by 1').fetchall(),
 decisions=d.execute('select count(*) from decisions').fetchone()[0])))`;
async function stand(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-resume-')),file=path.join(dir,'l.sqlite'),external=[];
 let proc,port=0,ctx;
 const start=async v=>{
  proc=spawn('python3',['-B',ROOT[v]+'/tools/brain02/integration_app.py',file,ROOT[v]+'/screener/radar','--port',String(port)],{stdio:['ignore','pipe','inherit']});
  const u=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('exit',no)});
  port=+u.split(':').pop();return u};
 const stop=()=>new Promise(r=>{proc.once('exit',r);proc.kill()});
 const browse=async()=>{
  ctx=await chromium.launchPersistentContext(path.join(dir,'profile'),{args:['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  ctx.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:'+port+'/'))external.push(r.url())})};
 const s={start,stop,browse,restart:async v=>{await stop();await start(v)},closeBrowser:()=>ctx.close(),
  open:async()=>{const p=await ctx.newPage();await p.goto('http://127.0.0.1:'+port+'/');await p.waitForSelector('#fixtureLong');return p},
  db:()=>JSON.parse(execFileSync('python3',['-c',SQL,file],{encoding:'utf8'})),
  n:j=>s.db().rows.filter(r=>r[0]===j).length,
  rows:j=>JSON.stringify(s.db().rows.filter(r=>r[0]===j)),
  head:j=>{const h=s.db().heads.find(r=>r[0]===j);return h?h[1]+':'+h[2]:null},
  key:(p,j)=>p.evaluate(k=>localStorage.getItem(k),'enot.fixture.checkpoint.'+j)};
 try{await start('old');await browse();await run(s);A.equal(s.db().decisions,0);A.deepEqual(external,[])}
 finally{await ctx?.close().catch(()=>{});await stop();fs.rmSync(dir,{recursive:true,force:true})}
}
const settled=async p=>{await p.waitForFunction(()=>!document.getElementById('fixtureLong').disabled&&!/^Сверяю/.test(document.getElementById('fixturePaperReport').textContent));
 return p.locator('#fixturePaperReport').textContent()};
const press=async(p,id)=>{await p.evaluate(i=>document.getElementById(i).click(),id);return settled(p)};
const short=t=>t.split('\n').map(x=>x.slice(0,95)).join(' / ');
// The first POST only: lost after commit, or never delivered.
const lose=(p,commit)=>p.route('**/api/bridge/paper',async r=>{if(commit)await r.fetch();await r.abort()},{times:1});
const SIDES=[['Long','long'],['Short','short']];

for(const [B,name] of SIDES){
 const v1='fixture-'+name+'-v1',v2='fixture-'+name+'-v2';
 test('A step by step, both versions open, '+name,()=>stand(async s=>{
  const old=await s.open();
  A.equal(await old.locator('#resumeLong').count(),0);
  const say=async(who,p,id,mine,delta)=>{
   const other=mine===v1?v2:v1,frozen=s.rows(other),before=s.n(mine),t=await press(p,id);
   row('A',name,who,id,'| v1='+s.n(v1),'v2='+s.n(v2),'|',short(t));
   A.equal(s.rows(other),frozen);A.equal(s.n(mine),before+delta);
   for(const j of [v1,v2]){const h=s.head(j);if(h)A.equal(await s.key(p,j),h)}
   return t};
  await say('old',old,'fixture'+B,v1,1);
  const planned=s.rows(v1);
  await s.restart('new');A.equal(s.rows(v1),planned);
  const fresh=await s.open();
  A.match(await say('old',old,'read'+B,v1,0),/План сохранён/);
  A.match(await say('new',fresh,'read'+B,v2,0),new RegExp(NONE));
  A.match(await say('new',fresh,'legacy'+B,v1,0),/Архив v1[^]*План сохранён/);
  A.match(await say('new',fresh,'fixture'+B,v2,1),/Синтетика v2[^]*План сохранён/);
  A.match(await say('old',old,'fixture'+B,v1,1),/Виртуальный вход/);
  A.match(await say('new',fresh,'read'+B,v2,0),/План сохранён/);
  A.match(await say('new',fresh,'resume'+B,v1,1),/Архив v1[^]*\+3 мин сохранён/);
  await say('new',fresh,'fixture'+B,v2,1);
  const o=await say('old',old,'fixture'+B,v1,1);
  await say('new',fresh,'fixture'+B,v2,1);
  const w=await say('new',fresh,'fixture'+B,v2,1);
  const a=await say('new',fresh,'legacy'+B,v1,0);
  A.doesNotMatch(o,/v1|v2/);
  const drop=t=>t.split('\n').filter((_,i)=>i!==1).join('\n');
  row('A',name,'old final text == new v2 text without version line:',o===drop(w),'; == archive:',o===drop(a));
  A.equal(o,drop(a));
  for(const [p,id,j] of [[old,'fixture',v1],[fresh,'fixture',v2],[fresh,'resume',v1]])await say('extra',p,id+B,j,0);
  // Real browser restart, same profile, then one more application restart.
  await s.closeBrowser();await s.restart('new');await s.browse();
  const again=await s.open();
  A.equal(await press(again,'read'+B),w);A.equal(await press(again,'legacy'+B),a);
  row('A',name,'heads',JSON.stringify(s.db().heads.map(h=>[h[0],h[1],h[2].slice(0,12),h[3]])));
 }));
 test('B response lost in the old tab after upgrade, '+name,()=>stand(async s=>{
  const old=await s.open();await press(old,'fixture'+B);await s.restart('new');const fresh=await s.open();
  await press(fresh,'fixture'+B);const other=s.rows(v2),seen=await s.key(old,v1);
  await lose(old,false);const t0=await press(old,'fixture'+B);
  row('B',name,'not delivered v1='+s.n(v1),short(t0));A.equal(s.n(v1),1);
  await lose(old,true);const t=await press(old,'fixture'+B);
  row('B',name,'lost after commit v1='+s.n(v1),short(t));
  A.match(t,/Подтверждения нет/);A.equal(s.n(v1),2);A.equal(await s.key(old,v1),seen);A.notEqual(seen,s.head(v1));
  A.match(await press(fresh,'legacy'+B),/Виртуальный вход/);
  A.match(await press(old,'read'+B),/Виртуальный вход/);
  A.equal(await s.key(old,v1),s.head(v1));A.equal(s.n(v1),2);A.equal(s.rows(v2),other);
 }));
 test('C COUNTEREXAMPLE lost archive step, the on-screen hint leads to the other journal, '+name,()=>stand(async s=>{
  const old=await s.open();await press(old,'fixture'+B);await s.restart('new');const fresh=await s.open();
  await lose(fresh,true);const t=await press(fresh,'resume'+B);A.equal(s.n(v1),2);
  A.match(t,/Сначала открой сохранённый пример/);A.doesNotMatch(t,/v1|v2|Архив/);
  const m=await press(fresh,'read'+B);
  A.match(m,new RegExp(NONE));A.doesNotMatch(m,/v1|v2|Архив/);
  row('C',name,'v1='+s.n(v1),'v2='+s.n(v2),short(t),'=>',short(m));
  const next=await press(fresh,'fixture'+B);A.equal(s.n(v1),2);A.equal(s.n(v2),1);
  row('C',name,'then main next step: v1='+s.n(v1),'v2='+s.n(v2),short(next));
  A.match(await press(fresh,'legacy'+B),/Виртуальный вход/);
 }));
 test('D COUNTEREXAMPLE old tab starts a new v1 after upgrade, '+name,()=>stand(async s=>{
  const old=await s.open();await s.restart('new');const fresh=await s.open();
  A.match(await press(fresh,'resume'+B),new RegExp(NONE));A.equal(s.n(v1),0);
  await press(fresh,'fixture'+B);
  const t=await press(old,'fixture'+B);A.equal(s.n(v1),1);A.equal(s.n(v2),1);
  row('D',name,'v1='+s.n(v1),'v2='+s.n(v2),short(t));A.doesNotMatch(t,/v1|v2/);
  await old.reload();A.equal(await old.locator('#resumeLong').count(),1);
  const r=await press(old,'read'+B);row('D',name,'same tab reloaded',short(r));A.match(r,/Синтетика v2/);
 }));
 test('E upgrade between GET and POST of one old click, '+name,()=>stand(async s=>{
  const old=await s.open();await press(old,'fixture'+B);
  let go,held=new Promise(r=>go=r);
  await old.route('**/api/bridge/paper',async r=>{go();await s.restart('new');await r.continue()},{times:1});
  const p=press(old,'fixture'+B);await held;const t=await p;
  row('E',name,'v1='+s.n(v1),'v2='+s.n(v2),short(t));
  // either outcome must be honest: confirmed and stored, or unconfirmed and recoverable
  if(/Подтверждения нет/.test(t))await press(old,'read'+B);
  else A.match(t,/Виртуальный вход/);
  A.equal(await s.key(old,v1),s.head(v1));A.equal(s.n(v2),0);
 }));
 test('F mixed v1 history equals a pure old one byte for byte, '+name,async()=>{
  const got=[];
  for(const mix of [false,true])await stand(async s=>{
   let p=await s.open();await press(p,'fixture'+B);
   if(mix){await s.restart('new');p=await s.open()}
   for(let i=0;i<3;i++)await press(p,(mix?'resume':'fixture')+B);
   A.equal(s.n(v1),4);got.push([s.rows(v1),s.head(v1)])});
  A.deepEqual(got[0],got[1]);row('F',name,'identical, head',got[0][1].slice(0,14));
 });
 test('G simultaneous clicks, '+name,async()=>{
  const out={};
  for(let k=0;k<10;k++)await stand(async s=>{
   const old=await s.open();await press(old,'fixture'+B);await s.restart('new');const fresh=await s.open();
   const both=k%2?'resume':'fixture';
   const [a,b]=await Promise.all([press(old,'fixture'+B),press(fresh,both+B)]);
   const c=/Подтверждения нет/,tag=both+' v1='+s.n(v1)+' v2='+s.n(v2)+' old:'+(c.test(a)?'unconfirmed':'ok')+' new:'+(c.test(b)?'unconfirmed':'ok');
   out[tag]=(out[tag]||0)+1;
   if(both==='fixture'){A.equal(s.n(v1),2);A.equal(s.n(v2),1)}else{A.ok([2,3].includes(s.n(v1)));A.equal(s.n(v2),0)}
   await press(old,'read'+B);await press(fresh,'legacy'+B);A.equal(await s.key(old,v1),s.head(v1))});
  row('G',name,JSON.stringify(out));
 });
 test('H application rolled back to the old version, new tab still open, '+name,()=>stand(async s=>{
  const old=await s.open();await press(old,'fixture'+B);await s.restart('new');const fresh=await s.open();
  await press(fresh,'fixture'+B);const kept=s.rows(v2);await s.restart('old');
  const t=await press(fresh,'fixture'+B);row('H',name,'new tab v2:',short(t));
  A.match(t,/не прошли проверку/);A.equal(s.rows(v2),kept);
  A.match(await press(fresh,'resume'+B),/Архив v1[^]*Виртуальный вход/);A.equal(s.n(v1),2);
  await s.restart('new');A.match(await press(fresh,'read'+B),/План сохранён/);
 }));
}
```
