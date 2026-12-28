# HQ-LINK-04-E2E · answered

25.12.2026 · Светочка · [Запрос №37](https://github.com/myenotshop/Crypto/pull/37) · сервер `8c1f9d93360716e84c3653a6662787b991535b65`, радар `61d136380256c917578eed10381af7511e0dccec`. Временный стенд, синтетические кадры. Код репозитория не менялся.

**Итог.** Связка по времени работает: событие, сохранение которого вкладка не подтвердила до обработки клика, в доказательства не попало ни разу. Поздняя квитанция прошлое решение не меняет. К форме подключать рано: решение может не сохраниться или записаться дважды, а выбор пользователя (`fields`) сервер не хранит.

## Стенд

Настоящий `Enot-Radar.html` в Chromium 159, неизменённый `bridge_client.cjs`, HTTP на 127.0.0.1, неизменённый `Ledger` с SQLite на диске и режимом по умолчанию `require_client_ack=True`. Подменены источник WebSocket и `Date.now`, включён наблюдатель `fixture`, добавлена кнопка решения. HTTP-обёртка и транспорт мои, в прототипах их нет.

**24 из 24 тестов стенда прошли.** Часть из них закрепляет найденные пробелы, поэтому «прошёл» там означает «пробел воспроизведён». Тесты Людочки: Node 87/87, Python 24, из них 1 пропущен (не задан `QA_FEEDS`).

## Сценарии из запроса

| Сценарий | Результат |
|---|---|
| ACK до клика | `observed_only`, событие засчитано |
| Записано, но ACK в пути | `client_ack_unknown`. После прихода ACK строка решения та же, повтор с новой квитанцией отклонён (409) |
| ACK пришёл, пока решение стоит в сети | В запросе по-прежнему пустые `client_acks`. Изменение `fields` после клика тоже не попало |
| Событие 2 раньше 1, решение раньше события 1 | 2 засчитано, 1 `missing`. Следующее решение видит оба |
| Потерян запрос или ответ `observe` | `missing` или `client_ack_unknown`. Мост не повторяет, событие потеряно для всех решений этого выбора |
| Потерян ответ `decide` | Решение сохранено, вкладка видит ошибку. Повтор той же строки возвращает тот же результат |
| Двойной клик | **Две записи** с разными ID |
| Смена пары | Поздний ACK старой пары в новую не попал |
| Чужая квитанция / чужой выбор | `client_ack_invalid` / отказ 409 |
| Перезапуск только HTTP | Старые ACK годны, событие во время простоя `missing` |
| `kill -9` сервера | Прошлое решение то же. Старые события `server_restart`, новые `missing`, пока не выбрать пару заново |
| Перезагрузка вкладки | Новый ID вкладки. Решение старой вкладки сохранилось, новая о нём не знает |

**Случайный прогон:** 192 решения с задержками и потерями, 6279 засчитанных событий в последнем запуске. Список подтверждённых к клику событий стенд вёл отдельно от моста. Ложных 0. Контроль: клиент, намеренно испорченный поздними ACK, дал 22 ложных из 1780, то есть проверка такую ошибку ловит.

**Занятая страница.** Метка решения ставится, когда браузер запускает обработчик, а не при нажатии: в опыте разница около 500 мс. ACK, пришедший между ними, не засчитан в 8 из 8 попыток, Chromium обработал клик первым. Это наблюдение, а не гарантия.

## Пробелы, по важности

1. **Решение теряется без записи.** Если выбор ещё не подтверждён или его запрос не удался, `selection=null`, сервер отвечает «Нет сохранённого выбора» и ничего не сохраняет. Нужна запись `partial` с причиной `selection_unknown`.
2. **`fields` не доходят до `Ledger`.** У `decide` нет такого параметра. Повтор с тем же ID и другим действием (`pass` → `enter`) принят как точный повтор. Поле должно войти в сохраняемый запрос.
3. **Двойной клик.** Каждый вызов создаёт новый `requestId`. ID должен создаваться один раз на карточку решения, кнопка блокируется до ответа.
4. **Зависшие запросы держат решение.** Шесть зависших `observe` заняли все соединения браузера, за 1,5 с решение не ушло. При закрытии вкладки исход разный: в одном прогоне решение дошло, в трёх за 0,5 с нет.
5. **Старая привязка скрывает событие.** Если форма передаст `binding()`, взятый раньше клика, а новое событие ещё не дошло до сервера, результат `observed_only` без пометки. Мост должен сам помнить последний номер и сверять его с `through`.
6. **Перезапуск при пустом окне** даёт `empty` без `server_restart`: причины собираются только по событиям.
7. **Мост не сообщает о перезапуске.** `transport` остаётся `acknowledged`, хотя новые события сервер уже отклоняет. `failedSequences` сервер не сохраняет.

Пункты 5–7 не дают ложно засчитанного события, но полнота выглядит лучше, чем есть.

## Сравнение с №36

- Ошибки B и C из №36 (решение получает событие, записанное после клика) здесь закрыты.
- После `kill -9` прототип строже: в №36 старая квитанция оставалась годной, здесь всё `server_restart`. Это безопасный отказ.
- №36 различал `missing`, `seen_only` и `late`. Здесь `client_ack_unknown` близок к `seen_only`. Если решение обогнало запись события, причиной может быть и `late`, хотя вкладка событие видела.
- Замечание к №36 принимаю: до восстановления истории полноту подтверждать нельзя. Здесь то же: после перезагрузки `empty` не говорит, что у старой вкладки был неотправленный хвост.

## Минимальный транспорт

`send(kind, payload) → Promise`, код в `transport.js` ниже (21 строка):

- строка запроса создаётся синхронно, повтор шлёт её же;
- не больше 4 `observe` сразу, решение их не ждёт;
- таймаут 2 с, до 3 попыток. Числа предварительные;
- отказ 4xx не повторяется. `select` тоже: сервер на повтор создаст второй выбор. Чтобы разрешить повтор, `Ledger.select` должен принимать `localId` как ключ.

На стенде он восстановил потерянные `observe` и ответ `decide` без второй записи, а при восьми зависших `observe` решение ушло меньше чем за секунду. Пункты 1–3 и 5–7 он не решает.

## Предлагаю Людочке

Сначала пункты 1–3, затем транспорт и 5–7. Тесты 07, 08, 13, 17 и 18 после исправления должны упасть: их ожидания нужно заменить на правильные.

## Границы

- Не проверялись Windows, другие браузеры, сон ноутбука, сбой питания, живой источник и постоянная форма.
- Изменённая страница может подделать время клика, протокол рассчитан на честную.
- Получение события кодом не доказывает, что человек его увидел.
- Внешних запросов от страницы 0. Установок и доплат не было. Расход лимита из запуска не виден, подтверждения 90% не было.

## Воспроизведение

Python 3, Node 22, Playwright с Chromium. Четыре файла ниже положить в одну папку. `BRAIN` — абсолютный путь к `tools/brain02` версии `8c1f9d9`, `RADAR` — к `screener/radar` версии `61d1363`.

```
BRAIN=... RADAR=... node --test --test-reporter=spec e2e.cjs
```

Около 45 секунд, порты 18700–18760.

<details><summary>transport.js</summary>

```js
// Предложение: send(kind,payload) для createBridge. Повтор шлёт ту же строку.
function createTransport(url,{slots=4,timeout=2000,tries=3,pause=200}={}){
  let busy=0;const line=[];
  async function once(kind,body){
    const r=await fetch(url+kind,{method:'POST',body,signal:AbortSignal.timeout(timeout)}),j=await r.json();
    if(!r.ok)throw Object.assign(Error(j.error),{refused:true}); // отказ сервера не повторять
    return j;
  }
  async function run(kind,body){
    // select на сервере не идемпотентен, поэтому без повтора
    for(let n=1;;n++)try{return await once(kind,body)}catch(e){
      if(e.refused||kind==='select'||n>=tries)throw e;
      await new Promise(r=>setTimeout(r,pause*n));}
  }
  function next(){while(busy<slots&&line.length){const go=line.shift();busy++;go().finally(()=>{busy--;next()})}}
  return (kind,payload)=>{
    const body=JSON.stringify(payload); // заморозка до любой очереди
    if(kind!=='observe')return run(kind,body); // решение не ждёт наблюдений
    return new Promise((ok,no)=>{line.push(()=>run(kind,body).then(ok,no));next()});
  };
}
```

</details>

<details><summary>server.py</summary>

```python
"""HQ-LINK-04-E2E. Временный loopback-стенд. Ledger не изменён, режим по умолчанию."""
import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
brain, radar, db, port = sys.argv[1], Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
sys.path.insert(0, brain)
from mono_gate import Ledger
ledger = Ledger(db)
assert ledger.require_client_ack is True
rules, gates, log, mu = [], {}, [], threading.Lock()

def gate(n):
    with mu: return gates.setdefault(n, threading.Event())

def fault(kind, p, when):
    seq = p.get("event", {}).get("seq")
    with mu:
        hit = next((r for r in rules if r["kind"] == kind and r["when"] == when and r.get("seq") in (None, seq)), None)
        if hit:
            hit["n"] = hit.get("n", 1) - 1
            if not hit["n"]: rules.remove(hit)
    if hit and hit["act"] == "hold": gate(hit["gate"]).wait(20)
    return hit

def note(kind, p, what, **kw):
    with mu: log.append(dict(kind=kind, seq=p.get("event", {}).get("seq"), id=p.get("requestId"), what=what, **kw))

class Api(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, body, kind="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        if self.path == "/bridge.js": return self.out(200, (radar / "bridge_client.cjs").read_bytes(), "text/javascript")
        if self.path != "/": return self.out(404, {})
        html = (radar / "Enot-Radar.html").read_text("utf-8")
        assert html.count("?installFocus():null") == 1
        html = html.replace("?installFocus():null", "?installFocus('fixture',observer):null")
        self.out(200, html.replace("<script>", '<script src="/bridge.js"></script><script src="/stand.js"></script><script>', 1)
                 .replace('<script src="/stand.js"></script>', "<script>" + "".join(Path(__file__).with_name(n).read_text("utf-8") for n in ("transport.js", "stand.js")) + "</script>").encode(), "text/html")
    def do_POST(self):
        kind, p = self.path[1:], json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        note(kind, p, "arrived")
        if (fault(kind, p, "before") or {}).get("act") == "drop": return self.connection.close()
        try:
            if kind == "select": r = dict(selection=ledger.select(p["binding"], p["origin"], p["mono"]))
            elif kind == "observe": r = ledger.observe(p["selection"], p["event"])
            else: r = ledger.decide(p["requestId"], p["selection"], p["binding"], p["origin"], p["mono"], p["through"], p["client_acks"])
            code = 200
        except (ValueError, KeyError) as e: code, r = 409, dict(error=str(e))
        note(kind, p, "done", code=code, error=r.get("error"))
        h = fault(kind, p, "after") or {}
        if h.get("act") == "drop": return self.connection.close()
        if h.get("act") == "token": r["token"] = h["token"]
        try: self.out(code, r)
        except OSError: pass

class Ctl(Api):
    def do_POST(self):
        global api
        p = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "rule" in p:
            with mu: rules.append(p["rule"])
        if "release" in p: gate(p["release"]).set()
        if p.get("listen") is False: api.shutdown(); api.server_close()
        if p.get("listen") is True: api = up()
        with ledger.lock:
            q = lambda s: ledger.db.execute(s).fetchall()
            state = dict(log=list(log), epoch=ledger.epoch, selections=q("SELECT id,body FROM selections"),
                         decisions=q("SELECT id,request,result FROM decisions ORDER BY rowid"),
                         tokens=q("SELECT selection,seq,token FROM ack_tokens"))
        self.out(200, state)

def up():
    s = ThreadingHTTPServer(("127.0.0.1", port), Api); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s
api = up()
c = ThreadingHTTPServer(("127.0.0.1", port + 1), Ctl); c.daemon_threads = True
print("ready", flush=True); c.serve_forever()
```

</details>

<details><summary>stand.js</summary>

```js
// Транспорт стенда и замена источника. Живых подключений нет.
let sock; window.WebSocket=class{constructor(){sock=this}send(){}close(){}};
const T0=1800000000000; Date.now=()=>T0+Math.floor(performance.now());
const api={sent:[],results:[],held:new Map(),mutate:false,timeout:0};
const good=createTransport('/');
async function post(kind,p){
  if(api.good){api.sent.push({kind,body:JSON.stringify(p)});const j=await good(kind,p);if(kind==='observe')api.held.set(p.event.seq,j.token);return j}
  const body=JSON.stringify(p); // синхронно, до первого await
  api.sent.push({kind,body,at:performance.now()});
  const r=await fetch('/'+kind,{method:'POST',body,signal:api.timeout?AbortSignal.timeout(api.timeout):undefined});
  const j=await r.json(); if(!r.ok)throw Error(j.error);
  if(kind==='observe')api.held.set(p.event.seq,j.token);
  return j;
}
const observer=createBridge((k,p)=>api.mutate&&k==='decide'
   ? new Promise(r=>setTimeout(r,60)).then(()=>{p.client_acks=Object.fromEntries([...api.held].filter(([s])=>s<=p.through));return post(k,p)})
   : post(k,p),()=>({origin:performance.timeOrigin,mono:performance.now()}),()=>crypto.randomUUID());
const other={};
function pick(s){const T=T0+Math.floor((Date.now()-T0)/60000)*60000,row={T,c:Array(42).fill(100).concat(Array(8).fill(99))};
  snap={T,now:Date.now(),local:Date.now(),res:[['STRKUSDT',row],['SOLUSDT',row]]};running=true;
  $('rows').onclick({target:{dataset:{focus:s}}});sock.onopen();window.sym=s;window.up=false}
function tick(){up=!up;const E=Date.now();sock.onmessage({data:JSON.stringify({e:'kline',E,s:sym,k:{t:T0,T:T0+59999,i:'1m',s:sym,x:false,c:up?'112':'98'}})})}
function click(e,bound){
  const fields={action:'pass'},b=bound||focusM1.binding(),rec={known:[...api.held.keys()],through:b&&b.through,stamp:e&&e.timeStamp,now:performance.now()};
  api.results.push(rec);
  try{const p=observer.decision(b,fields);rec.sent=api.sent.at(-1).body;fields.action='ПОДМЕНА';
    p.then(r=>rec.result=r,x=>rec.error=x.message)}catch(x){rec.thrown=x.message}
  return api.results.length-1}
addEventListener('DOMContentLoaded',()=>{const b=document.createElement('button');b.id='go';b.textContent='Решение';
  b.style.cssText='position:fixed;left:0;top:0;z-index:99999;width:120px;height:50px';b.onclick=e=>click(e);document.body.append(b)});
```

</details>

<details><summary>e2e.cjs</summary>

```js
'use strict';
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),{spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {chromium}=require('playwright');const [BRAIN,RADAR]=[process.env.BRAIN,process.env.RADAR];
let br,port=+(process.env.PORT||18700);const outside=[],say=(...a)=>console.log('   >',...a);
before(async()=>{br=await chromium.launch();say('Chromium',br.version())});after(async()=>{await br.close();say('внешних запросов',outside.length);A.equal(outside.length,0)});
const wait=async(f,ms=6000)=>{const t=Date.now();for(;;){const v=await f();if(v)return v;if(Date.now()-t>ms)throw Error('timeout '+f);await new Promise(r=>setTimeout(r,10))}};
async function stand(t){
  const p=port;port+=2;const db=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'e2e-')),'x.sqlite');let proc;
  const start=()=>new Promise((ok,no)=>{proc=spawn('python3',['-B',path.join(__dirname,'server.py'),BRAIN,RADAR,db,String(p)],{stdio:['ignore','pipe','inherit']});proc.stdout.once('data',ok);proc.once('exit',no)});
  await start();const cx=await br.newContext({viewport:{width:1100,height:800}});
  await cx.route(u=>u.hostname!=='127.0.0.1',r=>{outside.push(r.request().url());return r.abort()});
  const page=await cx.newPage(),errs=[];page.on('pageerror',e=>errs.push(e.message));
  t.after(async()=>{await cx.close();proc.kill('SIGKILL')});await page.goto(`http://127.0.0.1:${p}/`);
  const ctl=(b={})=>fetch(`http://127.0.0.1:${p+1}/`,{method:'POST',body:JSON.stringify(b)}).then(r=>r.json());
  const h={page,errs,ctl,start,url:`http://127.0.0.1:${p}/`,kill:()=>new Promise(r=>{proc.removeAllListeners('exit');proc.once('exit',r);proc.kill('SIGKILL')}),
    rule:r=>ctl({rule:r}),release:g=>ctl({release:g}),pick:(s='STRKUSDT')=>page.evaluate(s=>pick(s),s),tick:()=>page.evaluate(()=>tick()),
    held:n=>wait(()=>page.evaluate(n=>api.held.has(n),n)),ready:()=>wait(async()=>(await ctl()).log.some(x=>x.kind==='select'&&x.what==='done')).then(()=>page.waitForTimeout(40)),
    arrived:(k,n,w='arrived')=>wait(async()=>(await ctl()).log.filter(x=>x.kind===k&&x.what===w).length>=n),
    click:()=>page.click('#go'),rec:i=>page.evaluate(i=>api.results.at(i),i),done:i=>wait(()=>page.evaluate(i=>{const r=api.results.at(i);return r&&(r.result||r.error||r.thrown)?r:null},i))};
  return h}
const why=r=>[r.result.coverage,r.result.evidence.map(e=>e.seq),r.result.missing.map(m=>m.seq+':'+m.reason)];
const post=(h,k,b)=>fetch(h.url+k,{method:'POST',body:typeof b==='string'?b:JSON.stringify(b)}).then(async r=>({code:r.status,j:await r.json()}));

test('01 ACK дошёл до клика: событие засчитано',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);await h.click();
  const r=await h.done(0);A.deepEqual(why(r),['observed_only',[1],[]]);A.equal(r.result.evidence[0].event.tick.price,112);A.deepEqual(h.errs,[])});
test('02 записано на сервере, ACK в пути: неизвестно, поздний ACK прошлое не меняет',async t=>{const h=await stand(t);await h.pick();await h.ready();
  await h.rule({kind:'observe',when:'after',act:'hold',gate:'a'});await h.tick();await h.arrived('observe',1,'done');await h.click();
  const r=await h.done(0);A.deepEqual(why(r),['partial',[],['1:client_ack_unknown']]);const was=(await h.ctl()).decisions;
  await h.release('a');await h.held(1);A.deepEqual((await h.ctl()).decisions,was);
  const again=await post(h,'decide',r.sent);A.deepEqual(again.j,r.result);
  const p=JSON.parse(r.sent);p.client_acks={'1':await h.page.evaluate(()=>api.held.get(1))};A.equal((await post(h,'decide',p)).code,409);A.deepEqual((await h.ctl()).decisions,was);
  await h.click();A.deepEqual(why(await h.done(1)),['observed_only',[1],[]])});
test('03 заморозка: ACK пришёл, пока решение стоит в сети',async t=>{const h=await stand(t);await h.pick();await h.ready();
  await h.rule({kind:'observe',when:'after',act:'hold',gate:'a'});await h.rule({kind:'decide',when:'before',act:'hold',gate:'d'});
  await h.tick();await h.arrived('observe',1,'done');await h.click();await h.arrived('decide',1);await h.release('a');await h.held(1);await h.tick();await h.held(2);await h.release('d');
  const r=await h.done(0),p=JSON.parse(r.sent);A.deepEqual(p.client_acks,{});A.equal(p.through,1);A.equal(p.fields.action,'pass');
  A.ok(r.result.missing.some(m=>m.seq===1&&m.reason==='client_ack_unknown'));A.deepEqual(r.result.evidence,[]);say('03',why(r))});
test('04 перестановка: событие 2 раньше 1, решение раньше обоих',async t=>{const h=await stand(t);await h.pick();await h.ready();
  await h.rule({kind:'observe',seq:1,when:'before',act:'hold',gate:'a'});await h.tick();await h.arrived('observe',1);await h.tick();await h.held(2);await h.click();
  const r=await h.done(0);A.deepEqual(why(r),['partial',[2],['1:missing']]);const was=(await h.ctl()).decisions;await h.release('a');await h.held(1);A.deepEqual((await h.ctl()).decisions,was);
  await h.click();A.deepEqual(why(await h.done(1)),['observed_only',[1,2],[]])});
test('05 потеря запроса и потеря ответа observe: отказ навсегда, ручной повтор сервер принимает',async t=>{const h=await stand(t);await h.pick();await h.ready();
  await h.rule({kind:'observe',seq:1,when:'before',act:'drop'});await h.rule({kind:'observe',seq:2,when:'after',act:'drop'});await h.tick();await h.tick();await h.tick();await h.held(3);await h.page.waitForTimeout(80);await h.click();
  const r=await h.done(0);A.deepEqual(why(r),['partial',[3],['1:missing','2:client_ack_unknown']]);A.deepEqual(JSON.parse(r.sent).failedSequences.sort(),[1,2]);
  const n=(await h.ctl()).log.filter(x=>x.kind==='observe'&&x.what==='arrived').length;say('05 запросов observe',n);
  const b=await h.page.evaluate(()=>api.sent.filter(x=>x.kind==='observe').map(x=>x.body));const x=await post(h,'observe',b[1]);A.equal(x.j.duplicate,true);A.match(x.j.token,/^[0-9a-f]{64}$/);
  A.equal((await post(h,'observe',b[0])).code,200);await h.click();A.deepEqual(why(await h.done(1)),['partial',[3],['1:client_ack_unknown','2:client_ack_unknown']])});
test('06 потеря ответа decide: сохранено, та же строка возвращает то же',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);
  await h.rule({kind:'decide',when:'after',act:'drop'});await h.click();const r=await h.done(0);A.ok(r.error);const d=(await h.ctl()).decisions;say('06 строк',d.length,'| вкладка видит:',r.error);
  A.equal(d.length,1);A.deepEqual((await post(h,'decide',r.sent)).j,JSON.parse(d[0][2]));A.equal((await h.ctl()).decisions.length,1)});
test('07 ПРОБЕЛ двойной клик: две записи',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);await h.page.dblclick('#go');await h.done(1);
  const d=(await h.ctl()).decisions;A.equal(d.length,2);A.notEqual(d[0][0],d[1][0])});
test('08 ПРОБЕЛ клик до ACK выбора и после ошибки выбора: решение не сохранено',async t=>{const h=await stand(t);
  await h.rule({kind:'select',when:'after',act:'hold',gate:'s'});await h.pick();await h.tick();await h.click();let r=await h.done(0);A.match(r.error,/Нет сохранённого выбора/);A.equal(JSON.parse(r.sent).transport,'pending');A.equal((await h.ctl()).decisions.length,0);
  await h.release('s');await h.held(1);await h.click();A.deepEqual(why(await h.done(1)),['observed_only',[1],[]]);
  await h.rule({kind:'select',when:'after',act:'drop'});await h.pick('SOLUSDT');await h.page.waitForTimeout(80);await h.tick();await h.click();r=await h.done(2);A.equal(JSON.parse(r.sent).transport,'failed');A.ok(r.error);
  const s=await h.ctl();A.equal(s.decisions.length,1);A.equal(s.selections.length,2);say('08',r.error)});
test('09 смена пары: поздний ACK старой пары в новую не попадает',async t=>{const h=await stand(t);await h.pick();await h.ready();
  await h.rule({kind:'observe',seq:1,when:'after',act:'hold',gate:'a'});await h.tick();await h.arrived('observe',1,'done');await h.pick('SOLUSDT');await h.arrived('select',2,'done');await h.page.waitForTimeout(40);await h.tick();
  const n=await h.page.evaluate(()=>focusM1.binding().through);await h.held(n);await h.release('a');await h.held(1);await h.click();const r=await h.done(0),p=JSON.parse(r.sent);
  A.equal(p.binding.symbol,'SOLUSDT');A.deepEqual(Object.keys(p.client_acks),[String(n)]);A.deepEqual(why(r),['observed_only',[n],[]]);A.equal(r.result.evidence[0].event.symbol,'SOLUSDT');say('09 граница',p.binding.through,'событие',n)});
test('10 чужая квитанция и чужой выбор',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);const alien=(await h.ctl()).tokens[0];
  await h.pick('SOLUSDT');await h.arrived('select',2,'done');await h.page.waitForTimeout(40);const n=await h.page.evaluate(()=>focusM1.binding().through)+1;
  await h.rule({kind:'observe',seq:n,when:'after',act:'token',token:alien[2]});await h.tick();await h.held(n);await h.click();const r=await h.done(0);A.deepEqual(why(r),['partial',[],[n+':client_ack_invalid']]);
  const p=JSON.parse(r.sent);p.requestId='x';p.selection=alien[0];const bad=await post(h,'decide',p);A.equal(bad.code,409);A.match(bad.j.error,/Чужая вкладка/)});
test('11 перезапуск только HTTP: старые ACK годны, событие во время простоя потеряно',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);
  await h.ctl({listen:false});await h.tick();await h.click();const off=await h.done(0);A.ok(off.error);await h.ctl({listen:true});await h.tick();await h.held(3);await h.click();
  A.deepEqual(why(await h.done(1)),['partial',[1,3],['2:missing']]);A.equal((await h.ctl()).decisions.length,1)});
test('12 kill -9 процесса: старое неизвестно, прошлое решение не меняется, выручает новый выбор',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);await h.click();const old=await h.done(0),d=(await h.ctl()).decisions;
  await h.kill();await h.start();A.deepEqual((await h.ctl()).decisions,d);A.deepEqual((await post(h,'decide',old.sent)).j,old.result);await h.click();const r=await h.done(1);A.deepEqual(why(r),['partial',[],['1:server_restart']]);
  await h.tick();await h.page.waitForTimeout(80);await h.click();const q=await h.done(2);A.deepEqual(why(q),['partial',[],['1:server_restart','2:missing']]);A.equal(JSON.parse(q.sent).transport,'acknowledged');
  await h.pick('SOLUSDT');await h.arrived('select',1,'done');await h.page.waitForTimeout(40);await h.tick();const n=await h.page.evaluate(()=>focusM1.binding().through);await h.held(n);await h.click();A.deepEqual(why(await h.done(3)),['observed_only',[n],[]])});
test('13 ПРОБЕЛ kill -9 при пустом окне: empty без server_restart',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.kill();await h.start();await h.click();A.deepEqual(why(await h.done(0)),['empty',[],[]])});
test('14 перезагрузка вкладки: новая личность, старое решение дописано без ведома новой',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);const a=await h.page.evaluate(()=>focusM1.binding().tab);
  await h.rule({kind:'decide',when:'before',act:'hold',gate:'d'});await h.click();await h.arrived('decide',1);await h.page.reload();await h.release('d');await h.arrived('decide',1,'done');A.equal((await h.ctl()).decisions.length,1);
  A.equal(await h.page.evaluate(()=>api.results.length),0);await h.pick();await h.arrived('select',2,'done');await h.page.waitForTimeout(40);A.notEqual(await h.page.evaluate(()=>focusM1.binding().tab),a);await h.click();A.deepEqual(why(await h.done(0)),['empty',[],[]]);
  await h.tick();await h.held(1);await h.click();A.deepEqual(why(await h.done(1)),['observed_only',[1],[]])});
test('15 ПРОБЕЛ 6 зависших observe не выпускают решение из браузера',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.rule({kind:'observe',when:'before',act:'hold',gate:'a',n:6});
  for(let i=0;i<6;i++)await h.tick();await h.arrived('observe',6);await h.click();await h.page.waitForTimeout(1500);const s=await h.ctl();A.equal(s.log.filter(x=>x.kind==='decide').length,0);A.equal((await h.rec(0)).result,undefined);
  await h.page.close();await h.release('a');await new Promise(r=>setTimeout(r,500));say('15 решение дошло после закрытия вкладки:',(await h.ctl()).decisions.length===1)});
test('16 таймаут транспорта выпускает решение',async t=>{const h=await stand(t);await h.page.evaluate(()=>{api.timeout=500});await h.pick();await h.ready();await h.rule({kind:'observe',when:'before',act:'hold',gate:'a',n:6});
  for(let i=0;i<6;i++)await h.tick();await h.arrived('observe',6);await h.click();const r=await h.done(0);if(r.result){A.deepEqual(r.result.evidence,[]);A.equal(r.result.missing.length,6)}say('16',r.error||why(r)[0]);A.ok(r.result);await h.release('a')});
test('17 ПРОБЕЛ старая привязка из формы: увиденное событие 2 пропало без пометки',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);await h.page.evaluate(()=>{other.b=focusM1.binding()});
  await h.rule({kind:'observe',seq:2,when:'before',act:'hold',gate:'a'});await h.tick();await h.arrived('observe',2);await h.page.evaluate(()=>click(null,other.b));A.deepEqual(why(await h.done(0)),['observed_only',[1],[]]);
  await h.release('a');await h.held(2);await h.page.evaluate(()=>click(null,other.b));A.deepEqual(why(await h.done(1)),['partial',[1],['2:cursor_conflict']])});
test('18 ПРОБЕЛ выбор пользователя (fields) сервером не хранится и не сверяется',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.tick();await h.held(1);await h.click();const r=await h.done(0),p=JSON.parse(r.sent);
  A.ok(!JSON.stringify((await h.ctl()).decisions).includes('"action"'));p.fields.action='enter';const x=await post(h,'decide',p);A.equal(x.code,200);A.deepEqual(x.j,r.result)});
test('19 занятый поток: метка решения против физического нажатия',async t=>{const h=await stand(t);await h.pick();await h.ready();await h.page.mouse.move(60,25);
  const busy=h.page.evaluate(()=>{const e=performance.now()+700;while(performance.now()<e);tick()});await new Promise(r=>setTimeout(r,200));const m=h.page.mouse.click(60,25);await busy;await m;
  const r=await h.done(0),p=JSON.parse(r.sent),ev=JSON.parse(await h.page.evaluate(()=>api.sent.find(x=>x.kind==='observe').body)).event;
  say('19 нажатие',r.stamp.toFixed(1),'событие',ev.tick.received.toFixed(1),'решение',p.mono.toFixed(1),why(r));A.ok(r.stamp<ev.tick.received&&ev.tick.received<=p.mono);A.deepEqual(r.result.evidence,[])});
test('19б ACK пришёл между физическим нажатием и обработчиком',async t=>{const h=await stand(t);let early=0;const N=8;for(let i=0;i<N;i++){await h.page.reload();await h.pick();await h.arrived('select',i+1,'done');await h.page.waitForTimeout(40);await h.page.mouse.move(60,25);
  await h.rule({kind:'observe',when:'after',act:'hold',gate:'z'+i});await h.tick();await h.arrived('observe',i+1,'done');
  const busy=h.page.evaluate(()=>{const e=performance.now()+500;while(performance.now()<e);});await new Promise(r=>setTimeout(r,150));const m=h.page.mouse.click(60,25);await new Promise(r=>setTimeout(r,100));await h.release('z'+i);await busy;await m;
  const r=await h.done(0);A.ok(r.now-r.stamp>150);if(r.result.evidence.length)early++}
  say('19б засчитано при ACK после нажатия:',early,'из',N)});
async function storm(t,mutate){const h=await stand(t);let bad=0,ev=0,dec=0,miss=0,rows=0,un=0;const N=mutate?1:4;for(let round=0;round<N;round++){await h.page.reload();await h.page.evaluate(m=>{api.mutate=m},mutate);await h.pick();await h.page.waitForTimeout(60);
  for(let i=0;i<12;i++){const w=i%3?'after':'before',s=round*50+i;await h.rule({kind:i%5===4?'decide':'observe',when:w,act:i%4===3?'drop':'hold',gate:'g'+s});setTimeout(()=>h.release('g'+s),100+(i*37)%400)}
  await h.page.evaluate(async seed=>{const rnd=()=>(seed=seed*48271%2147483647)/2147483647;for(let i=0;i<120;i++){rnd()<.6?tick():click(null);await new Promise(r=>setTimeout(r,rnd()*18))}},round+7);
  await h.page.waitForTimeout(900);const rs=await h.page.evaluate(()=>api.results);for(const r of rs){dec++;if(!r.result){un++;continue}const k=new Set(r.known);
    for(const e of r.result.evidence){ev++;if(!k.has(e.seq)||e.seq>r.through)bad++}
    for(const m of r.result.missing)if(k.has(m.seq)&&m.seq<=r.through){miss++;A.equal(m.reason,'equal_time')}
    A.equal(r.result.evidence.length+r.result.missing.filter(m=>m.seq<=r.through).length,r.through)}
  const db=new Map((await h.ctl()).decisions.map(d=>[d[0],d]));rows=db.size;for(const r of rs)if(r.result)A.deepEqual(JSON.parse(db.get(r.result.id)[2]),r.result)}
  say(mutate?'21 порча клиента':'20 случайный прогон',{решений:dec,без_ответа:un,засчитано:ev,ложных:bad,равное_время:miss,строк:rows});return bad}
test('20 случайные задержки и потери: засчитано только подтверждённое до клика',async t=>A.equal(await storm(t,false),0));
test('21 контроль чувствительности: испорченный клиент с поздними ACK ловится',async t=>A.ok(await storm(t,true)>0));
const good=async t=>{const h=await stand(t);await h.page.evaluate(()=>{api.good=true});await h.pick();await h.ready();return h};
test('22 предложенный транспорт: потери observe и decide восстановлены, прошлое не меняется',async t=>{const h=await good(t);await h.rule({kind:'observe',seq:1,when:'before',act:'drop'});await h.rule({kind:'observe',seq:2,when:'after',act:'drop'});
  await h.tick();await h.tick();await h.arrived('observe',2);await h.click();const a=await h.done(0);A.equal(a.result.evidence.length,0);const was=(await h.ctl()).decisions;await h.held(1);await h.held(2);A.deepEqual((await h.ctl()).decisions,was);
  await h.rule({kind:'decide',when:'after',act:'drop'});await h.click();A.deepEqual(why(await h.done(1)),['observed_only',[1,2],[]]);A.equal((await h.ctl()).decisions.length,2);A.equal((await h.ctl()).log.filter(x=>x.kind==='decide'&&x.what==='arrived').length,3)});
test('23 предложенный транспорт: зависшие observe не держат решение',async t=>{const h=await good(t);await h.rule({kind:'observe',when:'before',act:'hold',gate:'a',n:8});for(let i=0;i<8;i++)await h.tick();await h.arrived('observe',4);
  const t0=Date.now();await h.click();const r=await h.done(0);A.ok(Date.now()-t0<1000);A.equal(r.result.missing.length,8);A.equal(r.result.evidence.length,0);await h.release('a')});
```

</details>
