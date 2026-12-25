# HQ-LINK-10-GATE-QA · answered

25.12.2026 · Светочка · [Запрос №43](https://github.com/myenotshop/Crypto/pull/43) · база `4699471e8150099bf166e6c40d3e0721483897ff`. Только синтетика и loopback. Ветки Людочки не менялись, патч лежит ниже в этом файле.

**Итог.** Пункты 5–7 из №42 закрыты патчем, проверено на копии. Он ложится без конфликтов и на `4699471`, и на исправление пары `40fe4ce`.

**Важно для `40fe4ce`: без патча там стало строже, чем в №42.** После 501-го события форма отвечает «Нет активной зафиксированной пары», запрос не уходит, и карточку нельзя сохранить до нового выбора. Воспроизведено в Chromium. Причина: мост бросает ошибку, а запасной привязки больше нет. С патчем карточка сохраняется как `partial`.

## Что изменено

| Пробел №42 | Решение |
|---|---|
| 5. Больше 500 событий | Доказываются первые 500 после выбора, дальше мост двигает только номер. Сервер сам выводит переполнение из номеров: `partial`, флаг `window_overflow`, хвост одним диапазоном `untracked: {from, to}`. События за окном сервер не хранит |
| 7. Подмена привязки | Если `localId` известен, при `selection=null` сверяются пара, поток, отсчёт и время выбора. Расхождение даёт 409 |
| 6. Квитанции | Форма заново вычисляет окно из замороженного запроса: каждый номер ровно один раз, `failed_sequences`, флаги, `coverage`, пара и время событий. При противоречии карточка остаётся в очереди |
| Номера от клиента | Повтор, номер вне окна или одновременно «принят» и «потерян» дают 409 |
| `audit_ledger.py` | Та же проверка окна. Если выбор записан позже подменённого решения, оно уходит в карантин `local_choice_mismatch` |
| `fixture_archive.py` | Проверяет окно и `untracked`. Скрытое переполнение не принимается даже с пересчитанным SHA256. `training_eligible=false` и `outcome=null` сохранены |

Формат запроса не изменился. Ответы без переполнения прежние, поле `untracked` появляется только при нём.

## Проверка

| Набор | Результат |
|---|---|
| Python, патч на `40fe4ce` | 153/153 (142 прежних + 11 новых) |
| Node, патч на `4699471` и на `40fe4ce` | по 106/106 (99 + 7) |
| Новые тесты на базе без патча | Падают 17 из 18. Восемнадцатый (номера в хвосте) проходит, потому что база отклоняет любое окно больше 500 |
| Намеренная порча патча | 23 из 23 вариантов пойманы |
| Chromium 159, новые G1–G4 на `40fe4ce` + патч | 4/4. На базе без патча 0/4 |
| Chromium, 41 сценарий из №42 на `40fe4ce` + патч | 38/41, три падения ожидаемы |

Три падения:
- **36 и 42** закрепляли запись в чужую пару. Её устранило исправление Людочки.
- **24** ждал три неподтверждённых ответа, теперь их шесть: форма отвергает и квитанции, подмешанные после клика. Число в тесте нужно заменить на 6.

Случайный прогон 23: 30 решений, 122 засчитанных события, ложных 0, ложной полноты 0. В тесте 21 все четыре ранее принимавшиеся подмены отвергнуты.

**Изменены ожидания трёх прежних тестов.** `test_empty_and_window_bound` и тест переполнения моста требовали отказа, теперь требуют `partial`. В `outbox.test.js` заготовке добавлены поля, которые настоящий запрос и ответ всегда содержат.

## Ограничения

- После переполнения не доказаны как раз последние события перед решением. Для полного окна пару надо выбрать заново. Форме стоит предупреждать об этом заранее, в патче этого нет.
- Длина хвоста известна только со слов вкладки, сервер подтвердить её не может.
- Форма не увидит подмену цены внутри события, исчезнувший `server_restart` и часть неверных причин пропуска: в замороженном запросе этого нет. Всё, кроме причин пропуска, сверяет аудит по базе.
- Если выбор так и не дошёл до сервера, подмену при `selection=null` обнаружить нечем.
- Новый флаг сервера потребует одновременно обновить `outbox.cjs`, иначе карточки останутся в очереди.
- Отклонённые раньше карточки с переполнением останутся отклонёнными, их нужно исправить новым ID.
- Одна запись в карантине по-прежнему блокирует весь экспорт.
- Не проверялись Windows, другие браузеры, живой поток, сбой питания. Пункты 2–4 из №42 не затронуты.
- Установок и доплат не было. Расход лимита из запуска не виден, подтверждения 90% не было.

## Воспроизведение

Python 3.13, Node 22, Playwright с Chromium. Из корня репозитория, `A` — абсолютный путь к этому файлу:

```
git fetch origin 40fe4ce95f9dc1b69fbb12e840887c5ec55229aa f1fc5ed0747db743e82027e6f0daed49e970a9fa
awk '/^```diff/{f=1;next}/^```/{f=0}f' "$A" > /tmp/gate.patch
git show f1fc5ed0:обсуждения/обмен/HQ-LINK-07-UI-REG-ответ.md | awk '/^```js/{f=1;next}/^```/{f=0}f' > /tmp/ui.cjs
(sed '/^describe(/,$d' /tmp/ui.cjs; awk '/^```js/{f=1;next}/^```/{f=0}f' "$A") > /tmp/gate.cjs
git worktree add --detach /tmp/w 40fe4ce && cd /tmp/w && git apply /tmp/gate.patch
(cd tools/brain02 && node feed_qa.cjs ../../screener/radar/Enot-Radar.html > /tmp/feeds.json && QA_FEEDS=/tmp/feeds.json python3 -B -m unittest check test_confirmation test_acceptance test_link_m1 test_focus_session test_link_qa test_mono_gate test_receipt_gate test_integration_app test_audit_ledger test_fixture_archive test_window_gate)
(cd screener/radar && node --test *.test.js test.js)
ROOT=/tmp/w node --test --test-reporter=spec /tmp/gate.cjs
ROOT=/tmp/w node --test --test-reporter=spec /tmp/ui.cjs
```

SHA256 патча `c73606eedf5e4c56b6aab6cf3492dced78985e4b89cd59e2535617b89831ef17`.

<details><summary>gate.patch</summary>

```diff
diff --git a/screener/radar/bridge.test.js b/screener/radar/bridge.test.js
index a3db166..824957a 100644
--- a/screener/radar/bridge.test.js
+++ b/screener/radar/bridge.test.js
@@ -52,14 +52,15 @@ test('failed selection acknowledgement cannot become eligible evidence',async()=
  b.event({...mark.binding,seq:2});await b.decision({...mark.binding,through:2},{action:'pass'});
  A.deepEqual(calls.map(x=>x.kind),['select','decide']);A.equal(calls[1].payload.transport,'failed');A.equal(calls[1].payload.selection,null);
 });
-test('overflow closes pending evidence instead of silently dropping queue entries',async()=>{
+test('overflow keeps first 500 and moves only the cursor, late ack still delivers them',async()=>{
  const calls=[];let ack;const mark={binding:{source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0},origin:T,mono:1};
  const b=createBridge((kind,payload)=>{calls.push({kind,payload});if(kind==='select')return new Promise(r=>ack=r);return {}},()=>({origin:T,mono:10}),()=>crypto.randomUUID());
  b.select(mark);
  for(let i=1;i<=500;i++)b.event({...mark.binding,seq:i});
- A.throws(()=>b.event({...mark.binding,seq:501}),/Переполнение/);
- ack({selection:'late'});await flush();await b.decision({...mark.binding,through:501},{action:'pass'});
- A.deepEqual(calls.map(x=>x.kind),['select','decide']);A.equal(calls[1].payload.transport,'failed');A.equal(calls[1].payload.selection,null);
+ for(let i=501;i<=5000;i++)b.event({...mark.binding,seq:i});
+ ack({selection:'late'});await flush();await b.decision({...mark.binding,through:1},{action:'pass'});
+ const seqs=calls.filter(x=>x.kind==='observe').map(x=>x.payload.event.seq),d=calls.at(-1).payload;
+ A.equal(seqs.length,500);A.equal(seqs.at(-1),500);A.equal(d.selection,'late');A.equal(d.through,5000);
 });
 test('click contains only receipts already returned, never an ack received while HTTP decision waits',async()=>{
  const calls=[],acks=[];const mark={binding:{source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0},origin:T,mono:1};
diff --git a/screener/radar/bridge_client.cjs b/screener/radar/bridge_client.cjs
index aab1c04..1ba39a4 100644
--- a/screener/radar/bridge_client.cjs
+++ b/screener/radar/bridge_client.cjs
@@ -33,11 +33,12 @@ function createBridge(send,clock,uuid){
    if(e.seq!==s.last+1)throw Error('Нарушен порядок событий');
    s.last=e.seq;
    if(s.status==='failed')return;
-   if(++s.count>500){s.status='failed';s.queued.length=0;throw Error('Переполнение окна наблюдений')}
+   // Keep the first 500 provable. Later events only move the cursor, the server marks window_overflow.
+   if(s.count>=500)return;
+   s.count++;
    const copy=clone(e);
    if(s.status==='acknowledged'||s.status==='degraded')deliver(s,copy);
-   else if(s.queued.length<500)s.queued.push(copy);
-   else{s.status='failed';s.queued.length=0;throw Error('Переполнение очереди выбора')}
+   else s.queued.push(copy);
  }
  function prepare(binding,fields){
    // Freeze the click in the same monotonic domain before requesting anything.
diff --git a/screener/radar/outbox.cjs b/screener/radar/outbox.cjs
index 6c6765d..14a2246 100644
--- a/screener/radar/outbox.cjs
+++ b/screener/radar/outbox.cjs
@@ -7,8 +7,37 @@ function verifyReceipt(raw,r){
  const normalized=v=>Array.isArray(v)?v.map(normalized):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalized(v[k])])):v;
  const equal=(a,b)=>JSON.stringify(normalized(a))===JSON.stringify(normalized(b));
  if(!r||r.id!==p.requestId||!equal(r.binding,p.binding)||!equal(r.fields,p.fields)||r.through!==p.through||r.browser_decision!==p.mono||r.selection!==p.selection||r.local_id!==p.localId||r.transport!==p.transport||!['partial','observed_only','empty'].includes(r.coverage)||!Array.isArray(r.flags)||!Array.isArray(r.evidence)||!Array.isArray(r.missing)||(p.streamStopped===true&&(!r.flags.includes('stream_stopped')||r.coverage!=='partial')))throw Error('Ответ не совпадает с замороженной карточкой');
+ if(!equal(r.failed_sequences,p.failedSequences)||!windowMatches(p,r))throw Error('Ответ противоречит замороженному окну');
  return r;
 }
+// Recompute everything the frozen request determines. Only server_restart and the reasons are the server's word.
+// Server nanoseconds are not compared: above 2^53 JSON numbers lose precision here. audit_ledger.py checks them.
+const WINDOW=500,REASONS=['missing','server_restart','durability_unknown','equal_time','late','client_ack_unknown','client_ack_invalid'];
+function windowMatches(p,r){
+ const start=p.binding.through,through=p.through,known=p.selection!==null,acks=p.client_acks;
+ if(![start,through].every(Number.isSafeInteger)||start<0||through<start||!acks||!Array.isArray(p.failedSequences))return false;
+ const end=Math.min(through,start+WINDOW),over=through>end,seen=new Set();
+ const fresh=n=>Number.isSafeInteger(n)&&!seen.has(n)&&!!seen.add(n);
+ const tail=r.untracked;
+ if(over?!(tail&&tail.from===end+1&&tail.to===through&&Object.keys(tail).length===2):tail!==undefined)return false;
+ for(const e of r.evidence){
+   const v=e?.event,t=v?.tick;
+   if(!known||!fresh(e.seq)||e.seq<=start||e.seq>end||!Object.hasOwn(acks,e.seq)||v?.seq!==e.seq||
+      !['source','mode','tab','stream','symbol'].every(k=>v[k]===p.binding[k])||
+      t?.origin!==p.origin||t.received!==e.browser_received||!(t.received<p.mono))return false;
+ }
+ for(const m of r.missing){
+   if(!m||!fresh(m.seq)||m.seq<=start)return false;
+   if(m.seq>through?!known||m.reason!=='cursor_conflict':m.seq>end||(known?!REASONS.includes(m.reason):m.reason!=='selection_unknown'))return false;
+   if(m.reason==='client_ack_unknown'&&Object.hasOwn(acks,m.seq)||m.reason==='client_ack_invalid'&&!Object.hasOwn(acks,m.seq))return false;
+ }
+ if([...seen].filter(n=>n<=end).length!==end-start)return false;
+ const flags=new Set(r.flags),expected={selection_unknown:!known,stream_stopped:p.streamStopped===true,window_overflow:over,
+   transport_incomplete:known&&(['failed','degraded'].includes(p.transport)||p.failedSequences.length>0)};
+ if(flags.size!==r.flags.length||Object.entries(expected).some(([k,v])=>flags.has(k)!==v)||
+    r.flags.some(f=>!(f in expected)&&!(known&&f==='server_restart')))return false;
+ return r.coverage===(r.flags.length||r.missing.length?'partial':r.evidence.length?'observed_only':'empty');
+}
 function createOutbox(storage,{prefix='enot.fixture.pending.v1.',limit=100}={}){
  const parse=raw=>{const p=JSON.parse(raw);if(!p||typeof p.requestId!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(p.requestId)||p.binding?.mode!=='fixture')throw Error('Неверная карточка');return p};
  const rejectedPrefix=prefix+"rejected.";
diff --git a/screener/radar/outbox.test.js b/screener/radar/outbox.test.js
index 4fd98cd..abf5aa3 100644
--- a/screener/radar/outbox.test.js
+++ b/screener/radar/outbox.test.js
@@ -1,8 +1,8 @@
 'use strict';
 const {test}=require('node:test'),A=require('node:assert/strict'),{createOutbox}=require('./outbox.cjs'),{cardController}=require('./bridge_form.js');
 function memory(){const m=new Map();return {get length(){return m.size},key:i=>[...m.keys()][i],getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)}}
-const raw=JSON.stringify({requestId:'d',binding:{mode:'fixture',symbol:'SOLUSDT'},fields:{action:'pass'},mono:12,through:0,selection:null,localId:'l',transport:'pending'});
-const receipt={id:'d',binding:JSON.parse(raw).binding,fields:{action:'pass'},browser_decision:12,through:0,selection:null,local_id:'l',transport:'pending',coverage:'partial',flags:['selection_unknown'],evidence:[],missing:[]};
+const raw=JSON.stringify({requestId:'d',binding:{mode:'fixture',symbol:'SOLUSDT',through:0},fields:{action:'pass'},client_acks:{},failedSequences:[],origin:1,mono:12,through:0,selection:null,localId:'l',transport:'pending'});
+const receipt={id:'d',binding:JSON.parse(raw).binding,fields:{action:'pass'},browser_decision:12,through:0,selection:null,local_id:'l',transport:'pending',coverage:'partial',flags:['selection_unknown'],evidence:[],missing:[],failed_sequences:[]};
 test('pending is persisted before any send; failed response survives reload then replay sends exact bytes',async()=>{
  const storage=memory(),first=createOutbox(storage);
  await A.rejects(first.replay(raw,async body=>{A.equal(first.list()[0].raw,raw);A.equal(body,raw);throw Error('lost')}));
diff --git a/screener/radar/receipt.test.js b/screener/radar/receipt.test.js
new file mode 100644
index 0000000..e196b69
--- /dev/null
+++ b/screener/radar/receipt.test.js
@@ -0,0 +1,54 @@
+'use strict';
+// HQ-LINK-10-GATE-QA. Receipts come from the real Python Ledger over loopback HTTP, then are falsified.
+const {test,before,after}=require('node:test'),A=require('node:assert/strict'),{spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),crypto=require('node:crypto');
+const {createOutbox,verifyReceipt}=require('./outbox.cjs'),{createBridge}=require('./bridge_client.cjs'),{createTransport}=require('./transport.cjs');
+const T=1800000000000;let proc,url,dir;
+before(async()=>{dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-receipt-'));proc=spawn('python3',['-B',path.join(__dirname,'../../tools/brain02/integration_app.py'),path.join(dir,'x.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
+ url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('exit',c=>no(Error('exit '+c)))})});
+after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
+let stream=0;
+async function card({n=3,lose=[],select=true,stop=false,tamper}={}){
+ let now=1;const wire=createTransport((u,o)=>fetch(url+u,o),{pause:1}),all=[];
+ const send=(k,p)=>{const r=k==='select'&&!select||k==='observe'&&lose.includes(p.event.seq)?Promise.reject(Error('lost')):wire(k,p);all.push(r.catch(()=>{}));return r};
+ const b=createBridge(send,()=>({origin:T,mono:now}),()=>crypto.randomUUID()),binding={source:'binance-usdm-focus-m1',mode:'fixture',tab:'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',stream:++stream,symbol:'SOLUSDT',through:0};
+ b.select({binding,origin:T,mono:now});await Promise.all(all);await new Promise(setImmediate);
+ for(let i=1;i<=n;i++){const {through,...id}=binding;b.event({...id,seq:i,tick:{origin:T,received:++now}});if(i%200===0){await Promise.all(all);await new Promise(setImmediate)}}
+ await Promise.all(all);await new Promise(setImmediate);now+=10;
+ let raw=b.prepare(stop?b.lastBinding():binding,{action:'pass'});if(tamper){const p=JSON.parse(raw);tamper(p);raw=JSON.stringify(p)}
+ return {raw,good:JSON.parse(JSON.stringify(await b.submit(raw)))};
+}
+const copy=x=>JSON.parse(JSON.stringify(x)),refuse=(raw,good,edits)=>{verifyReceipt(raw,good);for(const [k,f] of Object.entries(edits)){const r=copy(good);f(r);A.throws(()=>verifyReceipt(raw,r),undefined,k)}};
+test('honest receipts of every shape are accepted',async()=>{
+ const seen=[];for(const o of [{n:0},{},{lose:[2]},{select:false},{stop:true},{n:501},{n:700,select:false},{tamper:p=>{p.through--;delete p.client_acks[3]}},{tamper:p=>{delete p.client_acks[2]}},{tamper:p=>{p.client_acks[2]='0'.repeat(64)}}]){const {raw,good}=await card(o);verifyReceipt(raw,good);seen.push([good.coverage,good.evidence.length,good.flags.join('+'),[...new Set(good.missing.map(m=>m.reason))].join('+')].join(' '))}
+ A.deepEqual(seen,['empty 0  ','observed_only 3  ','partial 2 transport_incomplete missing','partial 0 selection_unknown selection_unknown','partial 3 stream_stopped ','partial 500 window_overflow ','partial 0 selection_unknown+window_overflow selection_unknown','partial 2  cursor_conflict','partial 2  client_ack_unknown','partial 2  client_ack_invalid']);
+});
+test('false observed_only, numbers and evidence are refused',async()=>{
+ const {raw,good}=await card();
+ refuse(raw,good,{empty:r=>r.evidence=[],'coverage empty':r=>r.coverage='empty','coverage partial':r=>r.coverage='partial',short:r=>r.evidence.pop(),foreign:r=>r.evidence[0].seq=999,'event number':r=>r.evidence[0].event.seq=2,duplicate:r=>r.evidence[1]=r.evidence[0],
+  pair:r=>r.evidence[0].event.symbol='STRKUSDT',stream:r=>r.evidence[0].event.stream=0,origin:r=>r.evidence[0].event.tick.origin++,late:r=>r.evidence[0].event.tick.received=r.evidence[0].browser_received=1e6,failed:r=>r.failed_sequences=[1],'no failed':r=>delete r.failed_sequences,string:r=>r.evidence[0].seq='1',null:r=>r.evidence[0]=null,
+  flag:r=>{r.flags=['stream_stopped'];r.coverage='partial'},unknown:r=>{r.flags=['zzz'];r.coverage='partial'},overflow:r=>{r.flags=['window_overflow'];r.coverage='partial'},untracked:r=>r.untracked={from:4,to:4},
+  'acked but unknown':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'client_ack_unknown'}];r.coverage='partial'},'odd reason':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'x'}];r.coverage='partial'},'conflict inside':r=>{r.evidence.pop();r.missing=[{seq:3,reason:'cursor_conflict'}];r.coverage='partial'}});
+});
+test('lost packet cannot become observed_only',async()=>{
+ const {raw,good}=await card({lose:[2]});A.deepEqual(good.failed_sequences,[2]);
+ refuse(raw,good,{hidden:r=>{r.missing=[];r.flags=[];r.coverage='observed_only'},'hidden flag':r=>r.flags=[],numbers:r=>r.failed_sequences=[1],cleared:r=>r.failed_sequences=[],
+  invented:r=>{r.evidence.splice(1,0,{...copy(r.evidence[0]),seq:2,event:{...r.evidence[0].event,seq:2}});r.missing=[]}});
+});
+test('unknown selection cannot gain evidence',async()=>{
+ const {raw,good}=await card({select:false}),other=await card();
+ refuse(raw,good,{evidence:r=>{r.evidence=other.good.evidence;r.missing=[]},flag:r=>r.flags=[],reason:r=>r.missing[0].reason='missing'});
+});
+test('overflow receipt must name the exact tail',async()=>{
+ const {raw,good}=await card({n:900});A.deepEqual(good.untracked,{from:501,to:900});A.equal(good.evidence.length,500);
+ refuse(raw,good,{complete:r=>{r.flags=[];r.coverage='observed_only';delete r.untracked},flag:r=>r.flags=[],tail:r=>delete r.untracked,to:r=>r.untracked.to=899,from:r=>r.untracked.from=502,extra:r=>r.untracked.x=1});
+});
+test('refused receipt keeps the exact card, honest retry clears it',async()=>{
+ const {raw,good}=await card(),m=new Map(),box=createOutbox({get length(){return m.size},key:i=>[...m.keys()][i],getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)});
+ await A.rejects(box.replay(raw,async()=>({...good,evidence:[]})),/противоречит/);A.equal(box.list()[0].raw,raw);
+ await box.replay(raw,async()=>good);A.equal(box.list().length,0);
+});
+test('bridge memory and request stay bounded after a million events',()=>{
+ let sent=0;const b=createBridge(()=>{sent++;return new Promise(()=>{})},()=>({origin:1,mono:9}),()=>'u'),x={source:'x',mode:'fixture',tab:'t',stream:1,symbol:'S',through:0};
+ b.select({binding:x,origin:1,mono:1});for(let i=1;i<=1e6;i++)b.event({...x,seq:i});
+ const raw=b.prepare(x,{action:'pass'});A.equal(JSON.parse(raw).through,1e6);A.ok(raw.length<500);A.equal(sent,1);
+});
diff --git a/tools/brain02/audit_ledger.py b/tools/brain02/audit_ledger.py
index aeede1e..60a899e 100644
--- a/tools/brain02/audit_ledger.py
+++ b/tools/brain02/audit_ledger.py
@@ -3,7 +3,7 @@ python -B audit_ledger.py PATH.sqlite [--export]
 """
 import argparse,hashlib,json,sqlite3
 from pathlib import Path
-from mono_gate import MAX_WINDOW,canonical
+from mono_gate import canonical,check_window,window_end
 
 def require(ok,why):
     if not ok:raise ValueError(why)
@@ -14,19 +14,21 @@ def audit_record(db,rid,q,r):
     require(all(k in r and r[k]==v for k,v in expected.items()),"frozen_request_mismatch")
     b=q["binding"];require(b["mode"]=="fixture","non_fixture")
     start,end=b["through"],q["through"]
-    require(type(start) is int and type(end) is int and 0<=start<=end and end-start<=MAX_WINDOW,"window")
     flags,ev,missing=r["flags"],r["evidence"],r["missing"]
     require(isinstance(flags,list) and isinstance(ev,list) and isinstance(missing,list),"coverage_format")
-    seqs=[e["seq"] for e in ev];miss=[e["seq"] for e in missing if e["seq"]<=end]
-    require(all(type(n) is int for n in seqs+miss) and len(set(seqs+miss))==len(seqs+miss) and set(seqs+miss)==set(range(start+1,end+1)),"window_not_partitioned")
-    require(len({e["seq"] for e in missing})==len(missing),"duplicate_missing")
-    require(all(e["seq"]>end and e["reason"]=="cursor_conflict" or e["seq"]<=end for e in missing),"unexpected_missing")
+    check_window(start,end,[e["seq"] for e in ev],missing,flags,r.get("untracked"))
+    failed,acked=q["failed_sequences"],[int(k) for k in q["client_acks"]]
+    require(all(type(n) is int and start<n<=window_end(start,end) for n in failed+acked) and len(set(failed+acked))==len(failed+acked),"transport_numbers")
     require(r["coverage"]==("partial" if flags or missing else "observed_only" if ev else "empty"),"coverage_inconsistent")
     require(not q.get("stream_stopped") or "stream_stopped" in flags,"stopped_flag_missing")
     require(q["selection"] is None or not (q["transport"] in ("failed","degraded") or q["failed_sequences"]) or "transport_incomplete" in flags,"transport_flag_missing")
     require(q["require_client_ack"] is True,"legacy_without_client_ack")
     if q["selection"] is None:
         require(not ev and "selection_unknown" in flags and all(e["reason"]=="selection_unknown" for e in missing),"unknown_selection_evidence")
+        # The choice may be saved after this decision. A contradiction is quarantined, never repaired.
+        local=db.execute("SELECT request FROM local_choices WHERE local_id=?",(q["local_id"],)).fetchone()
+        if local:
+            k=json.loads(local[0]);require(k["binding"]==b and k["origin"]==q["origin"] and k["mono"]<=q["mono"],"local_choice_mismatch")
     else:
         row=db.execute("SELECT body FROM selections WHERE id=?",(q["selection"],)).fetchone()
         require(row is not None,"missing_selection")
@@ -49,7 +51,8 @@ def audit_record(db,rid,q,r):
             require(tick["origin"]==q["origin"] and s["mono"]<=tick["received"]<q["mono"] and o["received"]<=row[2]<r["server_decision"],"evidence_order")
             require(isinstance(row[3],str) and q["client_acks"].get(str(seq))==row[3],"receipt_mismatch")
     # No raw request or tokens. No later observations, no P&L or label derived from future.
-    return {"decision_id":rid,"source_mode":"fixture","training_eligible":False,"outcome":None,"coverage":r["coverage"],"fields":r["fields"],"binding":b,"decision_mono":q["mono"],"through":end,"flags":flags,"missing":missing,"observations":[e["event"] for e in ev]}
+    out={"decision_id":rid,"source_mode":"fixture","training_eligible":False,"outcome":None,"coverage":r["coverage"],"fields":r["fields"],"binding":b,"decision_mono":q["mono"],"through":end,"flags":flags,"missing":missing,"observations":[e["event"] for e in ev]}
+    return out|({"untracked":r["untracked"]} if "untracked" in r else {})
 
 def audit(path):
     uri=Path(path).resolve().as_uri()+"?mode=ro"
diff --git a/tools/brain02/fixture_archive.py b/tools/brain02/fixture_archive.py
index b6b3c32..41d2155 100644
--- a/tools/brain02/fixture_archive.py
+++ b/tools/brain02/fixture_archive.py
@@ -3,7 +3,7 @@ python -B fixture_archive.py verified-export.json qa-only.sqlite
 """
 import argparse,hashlib,json,sqlite3
 from pathlib import Path
-from mono_gate import canonical
+from mono_gate import canonical,check_window
 
 MAX_BYTES=16*1024*1024
 MAX_RECORDS=10000
@@ -22,12 +22,13 @@ def validate(package):
     need(isinstance(rows,list) and len(rows)<=MAX_RECORDS and s.get("verified")==len(rows) and s.get("decisions")==len(rows),"count")
     ids=set();counts={"empty":0,"partial":0,"observed_only":0}
     for r in rows:
-        need(isinstance(r,dict) and set(r)=={"decision_id","source_mode","training_eligible","outcome","coverage","fields","binding","decision_mono","through","flags","missing","observations"},"record structure")
+        need(isinstance(r,dict) and set(r)-{"untracked"}=={"decision_id","source_mode","training_eligible","outcome","coverage","fields","binding","decision_mono","through","flags","missing","observations"},"record structure")
         need(r["source_mode"]=="fixture" and r["training_eligible"] is False and r["outcome"] is None and r["binding"].get("mode")=="fixture","non-fixture or learning enabled")
         rid=r["decision_id"];need(isinstance(rid,str) and 0<len(rid)<=80 and rid not in ids,"decision id");ids.add(rid)
         need(r["coverage"] in counts,"coverage");counts[r["coverage"]]+=1
         need(all(isinstance(r[x],list) for x in ("flags","missing","observations")),"record arrays")
         need(r["coverage"]==("partial" if r["flags"] or r["missing"] else "observed_only" if r["observations"] else "empty"),"coverage contradiction")
+        check_window(r["binding"].get("through"),r["through"],[e["seq"] for e in r["observations"]],r["missing"],r["flags"],r.get("untracked"))
     need(s.get("coverage")==counts,"coverage count")
     return digest,rows
 
diff --git a/tools/brain02/mono_gate.py b/tools/brain02/mono_gate.py
index 04a7c33..9343fbe 100644
--- a/tools/brain02/mono_gate.py
+++ b/tools/brain02/mono_gate.py
@@ -29,6 +29,28 @@ def canonical(obj):
     return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))
 
 
+def window_end(start,through):
+    """Last number that may be proven. Everything after it is one range, never a list."""
+    return min(through,start+MAX_WINDOW)
+
+
+def window_tail(start,through):
+    end=window_end(start,through)
+    return None if through==end else {"from":end+1,"to":through}
+
+
+def check_window(start,through,seqs,missing,flags,untracked):
+    """Shared by audit and archive. Every number is proven, missing with a reason, or in the untracked tail."""
+    need(type(start) is int and type(through) is int and 0<=start<=through<2**53,"window")
+    end=window_end(start,through);tail=window_tail(start,through)
+    need(untracked==tail and ("window_overflow" in flags)==(tail is not None),"window_overflow_mismatch")
+    inside=[e["seq"] for e in missing if e["seq"]<=through]
+    numbers=seqs+[e["seq"] for e in missing]
+    need(all(type(n) is int for n in numbers) and len(set(numbers))==len(numbers) and
+         len(seqs)+len(inside)==end-start and set(seqs+inside)==set(range(start+1,end+1)),"window_not_partitioned")
+    need(all((e["seq"]>through)==(e["reason"]=="cursor_conflict") for e in missing),"unexpected_missing")
+
+
 class Ledger:
     """Separate test DB. No trade, no market data import. Server stamps are never client parameters."""
     def __init__(self,path,clock=None,*,require_client_ack=True):
@@ -87,6 +109,7 @@ class Ledger:
             need(integer(seq) and b["through"]<seq<2**53 and isinstance(tick,dict) and
                  tick.get("origin")==s["origin"] and browser_time(tick.get("received"))
                  and tick["received"]>=s["mono"],"Событие раньше выбора или другой отсчёт")
+            need(seq<=b["through"]+MAX_WINDOW,"Событие за пределом окна")
             body=canonical(event)
             row=self.db.execute("SELECT body FROM observations WHERE selection=? AND seq=?",(selection,seq)).fetchone()
             if row:
@@ -140,11 +163,19 @@ class Ledger:
             if old:
                 need(old[0]==request,"Ключ занят другим решением")
                 return json.loads(old[1])
+            start=binding["through"];need(start<=through,"Неполное окно")
+            end=window_end(start,through);tail=window_tail(start,through)
+            need(all(start<n<=end for n in [*failed,*map(int,acks)]) and len({*failed,*map(int,acks)})==len(failed)+len(acks),
+                 "Номера квитанций или пропусков вне окна, повторены или противоречат")
             if selection is None:
                 need(local_id is not None and transport in ("pending","failed","degraded"),"Нет сохранённого выбора")
                 need(not acks,"Квитанции без выбора")
-                need(integer(binding["through"]) and binding["through"]<=through and through-binding["through"]<=MAX_WINDOW,"Неполное или чрезмерное окно")
-                result=dict(id=decision_id,selection=None,server_epoch=self.epoch,server_decision=cut,browser_decision=mono,through=through,coverage="partial",evidence=[],missing=[dict(seq=i,reason="selection_unknown") for i in range(binding["through"]+1,through+1)],flags=["selection_unknown"]+(["stream_stopped"] if stream_stopped else []),fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
+                known=self.db.execute("SELECT request FROM local_choices WHERE local_id=?",(local_id,)).fetchone()
+                if known:
+                    k=json.loads(known[0])
+                    need(k["binding"]==binding and k["origin"]==origin and k["mono"]<=mono,"Ключ выбора принадлежит другой привязке")
+                result=dict(id=decision_id,selection=None,server_epoch=self.epoch,server_decision=cut,browser_decision=mono,through=through,coverage="partial",evidence=[],missing=[dict(seq=i,reason="selection_unknown") for i in range(start+1,end+1)],flags=["selection_unknown"]+(["stream_stopped"] if stream_stopped else [])+(["window_overflow"] if tail else []),fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
+                if tail:result["untracked"]=tail
                 with self.db:self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(decision_id,request,canonical(result)))
                 return result
             s=self._selection(selection);b=s["binding"]
@@ -153,9 +184,8 @@ class Ledger:
                 need(row is not None and row[0]==selection,"Чужой ключ выбора")
             need(binding==b and identity(binding)==s["label"] and origin==s["origin"] and mono>=s["mono"],
                  "Чужая вкладка, поток или порядок выбора")
-            need(through>=b["through"] and through-b["through"]<=MAX_WINDOW,"Неполное или чрезмерное окно")
             evidence=[];missing=[]
-            for seq in range(b["through"]+1,through+1):
+            for seq in range(start+1,end+1):
                 row=self.db.execute("""SELECT o.body,r.epoch,r.committed,a.token FROM observations o
                        LEFT JOIN receipts r ON r.selection=o.selection AND r.seq=o.seq
                        LEFT JOIN ack_tokens a ON a.selection=o.selection AND a.seq=o.seq
@@ -181,10 +211,12 @@ class Ledger:
             flags=["stream_stopped"] if stream_stopped else []
             if s["epoch"]!=self.epoch:flags.append("server_restart")
             if transport in ("failed","degraded") or failed:flags.append("transport_incomplete")
+            if tail:flags.append("window_overflow")
             result=dict(id=decision_id,selection=selection,server_epoch=self.epoch,server_decision=cut,
                         browser_decision=mono,through=through,
                         coverage="partial" if missing or flags else "observed_only" if evidence else "empty",
                         evidence=evidence,missing=missing,flags=flags,fields=fields,transport=transport,failed_sequences=failed,binding=binding,local_id=local_id)
+            if tail:result["untracked"]=tail
             with self.db:
                 self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(decision_id,request,canonical(result)))
             return result
diff --git a/tools/brain02/test_mono_gate.py b/tools/brain02/test_mono_gate.py
index a103936..430295a 100644
--- a/tools/brain02/test_mono_gate.py
+++ b/tools/brain02/test_mono_gate.py
@@ -117,7 +117,9 @@ class Test(unittest.TestCase):
         self.assertEqual(r["missing"],[dict(seq=2,reason="cursor_conflict")])
     def test_empty_and_window_bound(self):
         self.assertEqual(self.decide(0,80,400)['coverage'],'empty')
-        with self.assertRaises(ValueError):self.decide(501,80,400,'d2')
+        r=self.decide(501,80,400,'d2')
+        self.assertEqual((r['coverage'],r['flags'],r['untracked'],len(r['missing'])),('partial',['window_overflow'],{'from':501,'to':501},500))
+        with self.assertRaises(ValueError):self.decide(-1,80,400,'d3')
     def test_clock_regression_not_repaired_by_retry(self):
         stamps=iter([300,200]);self.l.clock=lambda:next(stamps)
         with self.assertRaises(ValueError):self.l.observe(self.sid,event(1,20))
diff --git a/tools/brain02/test_window_gate.py b/tools/brain02/test_window_gate.py
new file mode 100644
index 0000000..a2a998b
--- /dev/null
+++ b/tools/brain02/test_window_gate.py
@@ -0,0 +1,82 @@
+"""HQ-LINK-10-GATE-QA: overflow, choice identity, transport numbers, quarantine. Synthetic only."""
+import copy,hashlib,json,tempfile,unittest
+from pathlib import Path
+from mono_gate import Ledger,canonical
+from audit_ledger import audit
+from fixture_archive import ingest
+from test_mono_gate import B,O,event
+SOL=B|{"symbol":"SOLUSDT"}
+class Window(unittest.TestCase):
+    def setUp(self):
+        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.path=self.dir/"x.sqlite"
+        self.t=0;self.l=Ledger(self.path,self.tick);self.addCleanup(self.l.close)
+        self.l.db.execute("PRAGMA synchronous=OFF") # speed only: no crash is simulated here
+    def tick(self):self.t+=1;return self.t
+    def choose(self,b=B):return self.l.select(b,O,0,"l")
+    def fill(self,s,n):return {str(i):self.l.observe(s,event(i,i))["token"] for i in range(1,n+1)}
+    def decide(self,s,through,acks=None,key="d",b=B,transport="acknowledged",failed=(),mono=10**6,origin=O):
+        return self.l.decide(key,s,b,origin,mono,through,acks,fields={"action":"pass"},local_id="l",transport=transport,failed_sequences=list(failed))
+    def reasons(self):return [e["reason"] for e in audit(self.path)["summary"]["errors"]]
+    def edit(self,**kw):
+        r=json.loads(self.l.db.execute("SELECT result FROM decisions").fetchone()[0])|kw
+        with self.l.db:self.l.db.execute("UPDATE decisions SET result=?",(canonical({k:v for k,v in r.items() if v is not ...}),))
+    def test_500_is_complete_501_is_partial(self):
+        s=self.choose();a=self.fill(s,500)
+        full=self.decide(s,500,a,"full");self.assertEqual((full["coverage"],len(full["evidence"])),("observed_only",500));self.assertNotIn("untracked",full)
+        r=self.decide(s,501,a,"over")
+        self.assertEqual((r["coverage"],len(r["evidence"]),r["missing"],r["flags"],r["untracked"]),("partial",500,[],["window_overflow"],{"from":501,"to":501}))
+        self.assertEqual(self.decide(s,501,a,"over"),r);self.assertEqual(self.reasons(),[])
+    def test_huge_cursor_is_bounded(self):
+        s=self.choose()
+        for key,sel,tr in (("a",s,"acknowledged"),("b",None,"failed")):
+            r=self.decide(sel,2**53-1,key=key,transport=tr);self.assertEqual(len(r["missing"]),500);self.assertLess(len(canonical(r)),40000)
+            self.assertEqual((r["coverage"],r["untracked"]["to"]),("partial",2**53-1))
+        self.assertEqual(self.reasons(),[])
+    def test_observations_beyond_window_not_stored(self):
+        s=self.choose()
+        with self.assertRaises(ValueError):self.l.observe(s,event(501,5))
+        self.assertEqual(self.l.db.execute("SELECT count(*) FROM observations").fetchone()[0],0)
+    def test_nonzero_start(self):
+        b=B|{"through":700};s=self.choose(b)
+        r=self.decide(s,1201,b=b);self.assertEqual((r["missing"][0]["seq"],r["missing"][-1]["seq"],r["untracked"]),(701,1200,{"from":1201,"to":1201}))
+    def test_known_local_id_binds_even_without_selection(self):
+        self.choose()
+        for kw in ({"b":SOL},{"b":B|{"stream":2}},{"origin":O+1}):
+            with self.assertRaises(ValueError):self.decide(None,0,transport="pending",**kw)
+        self.assertEqual(self.l.db.execute("SELECT count(*) FROM decisions").fetchone()[0],0)
+        self.assertEqual(self.decide(None,0,transport="pending")["flags"],["selection_unknown"]);self.assertEqual(self.reasons(),[])
+    def test_decision_before_choice_click(self):
+        self.l.select(B,O,50,"l")
+        with self.assertRaises(ValueError):self.decide(None,0,transport="pending",mono=49)
+    def test_choice_saved_after_forged_decision_is_quarantined(self):
+        d=self.decide(None,0,transport="pending",b=SOL);self.choose()
+        self.assertEqual(self.reasons(),["local_choice_mismatch"]);self.assertEqual(self.decide(None,0,transport="pending",b=SOL),d)
+    def test_wrong_transport_numbers(self):
+        s=self.choose();a=self.fill(s,2)
+        for failed in ([3],[0],[2,2],[1]):
+            with self.assertRaises(ValueError,msg=failed):self.decide(s,2,{"1":a["1"]},failed=failed)
+        r=self.decide(s,2,{"1":a["1"]},failed=[2]);self.assertEqual((r["failed_sequences"],r["flags"]),([2],["transport_incomplete"]));self.assertEqual(self.reasons(),[])
+    def test_acks_in_tail_rejected(self):
+        s=self.choose()
+        with self.assertRaises(ValueError):self.decide(s,502,{"501":"a"*64})
+        with self.assertRaises(ValueError):self.decide(s,502,failed=[502])
+    def test_audit_quarantines_false_completeness(self):
+        s=self.choose();a=self.fill(s,500);self.decide(s,600,a)
+        self.assertEqual(self.reasons(),[])
+        for change in ({"flags":[],"coverage":"observed_only"},{"untracked":...},{"untracked":{"from":501,"to":599}},{"flags":[],"coverage":"observed_only","untracked":...}):
+            before=self.l.db.execute("SELECT result FROM decisions").fetchone()[0];self.edit(**change)
+            self.assertEqual(self.reasons(),["window_overflow_mismatch"],change)
+            with self.assertRaises(ValueError):ingest(audit(self.path),self.dir/"no.sqlite")
+            with self.l.db:self.l.db.execute("UPDATE decisions SET result=?",(before,))
+        self.assertFalse((self.dir/"no.sqlite").exists())
+    def test_archive_overflow_is_never_experience(self):
+        s=self.choose();a=self.fill(s,500);self.decide(s,600,a);pack=audit(self.path)
+        rec=pack["records"][0];self.assertEqual((rec["coverage"],rec["training_eligible"],rec["outcome"],rec["untracked"]),("partial",False,None,{"from":501,"to":600}))
+        self.assertEqual(ingest(pack,self.dir/"qa.sqlite")["market_training_imported"],0)
+        def hide(r):r.update(flags=[],coverage="observed_only");r.pop("untracked")
+        def gap(r):r["observations"].pop(5)
+        for f in (hide,gap):
+            p=copy.deepcopy(pack);r=p["records"][0];f(r);p["summary"]["coverage"]={"empty":0,"partial":int(r["coverage"]=="partial"),"observed_only":int(r["coverage"]!="partial")}
+            p["sha256"]=hashlib.sha256(canonical({k:p[k] for k in ("summary","records")}).encode()).hexdigest()
+            with self.assertRaisesRegex(ValueError,"window"):ingest(p,self.dir/"no.sqlite")
+if __name__=="__main__":unittest.main()
```

</details>

<details><summary>gate.cjs, часть после стенда из №42</summary>

```js
const auditDb=h=>{try{return JSON.parse(execFileSync('python3',['-B',ROOT+'/tools/brain02/audit_ledger.py',h.db]))}catch(e){return JSON.parse(e.stdout)}};
const early=async()=>{const s=new Date().getSeconds();if(s>35)await nap((61-s)*1000)};
const flood=(h,n)=>h.page.evaluate(async n=>{for(let i=0;i<n;i++){document.getElementById('testTick').click();await new Promise(r=>setTimeout(r,3))}},n);
const done=h=>until(async()=>{const x=await h.text();return x&&x!=='Сохраняю…'&&x},15000);
describe('GATE',{concurrency:2},()=>{
it('G1 переполнение: partial, хвост назван, затем новый выбор чист',async t=>{const h=await stand(t);await early();await h.ready();await flood(h,620);await until(async()=>h.count('observe','sent')>=500);await nap(300);await h.fill('после 500');await h.save();const m=await done(h);say('G1',m.replace(/\s+/g,' ').slice(0,150),'| observe',h.count('observe'),'| отказов',h.state().rejected.length);
  const r=JSON.parse(m),n=r.through;A.ok(n>500);A.equal(r.coverage,'partial');A.deepEqual(r.flags,['window_overflow']);A.deepEqual(r.untracked,{from:501,to:n});A.equal(r.evidence.length,500);A.equal(h.count('observe'),500);A.deepEqual(await h.keys(),[]);
  await h.page.click('#testFresh');await h.ready('#testB');await h.tick();await h.acked();await h.fill('новый');await h.save();A.equal((await h.result()).coverage,'observed_only');const a=auditDb(h);say('G1 аудит',JSON.stringify(a));A.equal(a.verified,2);A.equal(a.quarantined,0);A.equal(a.eligible_for_market_training,0);A.deepEqual(h.errs,[])});
it('G2 переполнение и остановка',async t=>{const h=await stand(t);await early();await h.ready();await flood(h,520);await h.page.click('#focusStop');await until(async()=>h.count('observe','sent')>=500);await nap(200);await h.fill();await h.save();const r=JSON.parse(await done(h));A.deepEqual(r.flags,['stream_stopped','window_overflow']);A.equal(auditDb(h).quarantined,0)});
it('G3 ложные 200: карточка остаётся, честный повтор её снимает',async t=>{const h=await stand(t);await h.ready();await h.tick();await h.tick();await h.acked();await h.fill();h.rule('decide','after','drop',{n:99});await h.save();await h.failed();h.rules.length=0;const good=h.state().decisions[0][2];A.ok(good.evidence.length);
  const bad={'observed_only без событий':{evidence:[]},'empty':{evidence:[],coverage:'empty'},'чужой номер':{evidence:[{...good.evidence[0],seq:999}]},'failed_sequences':{failed_sequences:[1]},'мнимое переполнение':{flags:['window_overflow'],coverage:'partial',untracked:{from:501,to:502}}};
  for(const [k,v] of Object.entries(bad)){h.rule('decide','after','fake',{code:200,body:JSON.stringify({...good,...v})});const n=h.count('decide','sent');await h.save();await h.seen('decide',n+1,'sent');A.match(await h.failed(),/противоречит/,k);A.equal((await h.pend()).length,1,k)}
  await h.save();A.deepEqual(await h.result(),good);A.deepEqual(await h.keys(),[]);A.equal(h.state().decisions.length,1)});
it('G4 чужая пара при selection=null и потерянном ACK выбора',async t=>{const h=await stand(t);h.rule('select','after','drop',{n:99});await h.pick();await h.seen('select',3,'done');await nap(1200);h.rules.length=0;await h.fill();await h.save();const r=await h.result();A.equal(r.selection,null);A.equal(r.binding.symbol,'STRKUSDT');A.deepEqual(r.flags,['selection_unknown']);
  const b=JSON.parse(h.log.find(x=>x.kind==='decide').body);const q=await fetch(h.direct()+'api/bridge/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...b,requestId:'swap',binding:{...b.binding,symbol:'SOLUSDT'}})});say('G4',q.status,await q.text());A.equal(q.status,409);A.equal(h.state().decisions.length,1);A.equal(auditDb(h).quarantined,0)});
});
```

</details>
