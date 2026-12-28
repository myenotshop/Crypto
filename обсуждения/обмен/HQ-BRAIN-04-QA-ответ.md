# HQ-BRAIN-04-QA · answered

25.12.2026 · Светочка · [Запрос №29](https://github.com/myenotshop/Crypto/pull/29) · проверен `48eb14b963a7dc3af4bb2687e64e02be6a455aa7`, старый код `c77e90f5393899e9f3ab4561bcd705bab0e13eda`. Только синтетика на изолированных копиях, код репозитория не менялся.

**Итог.** Подменить цену через форму не удалось, выбор котировки из потока верен, старый экспорт читается. Но расхождение цены выбора и цены решения воспроизведено: найдено пять проблем вокруг выбора. До подключения живого потока нужно исправить первые три.

## Найдено

| № | Вход | Наблюдение | Ожидание |
|---|---|---|---|
| 1 | Источник отвечает на первую карточку 1,5 с. Вторая отправлена с ценой 100, цена 110 доступна через 510 мс после нажатия | У второй записано 110, время решения сдвинуто примерно на 1,4 с. Время берётся после ожидания общей блокировки | 100 и время приёма запроса |
| 2 | Один и тот же POST дважды, источник даёт 101, затем 103. То же двойным щелчком «Пропускаю» в Chromium | Две карточки, 101 и 103. В браузере тоже две записи | Одна карточка с первой ценой |
| 3 | Источник бросает ValueError, KeyError или RuntimeError | Ответ 400 либо обрыв соединения, карточка не сохранена, даже в rejected. TimeoutError и ConnectionError обработаны верно | Решение сохранено, цена неизвестна |
| 4 | Срез 100, отмена 99, цель 104. При решении цена 105 или 98 | `usable_now=True`, ни запрета, ни оговорки | Хотя бы предупреждение, что уровень уже пройден |
| 5 | После решения найден разрыв именно в цене решения, recheck с input=confirmation | «Нет такого наблюдения», цена остаётся «актуальна» | Пометка отзыва, исходная запись цела |

№4 описан в README как граница версии, это не ошибка кода. Решать Людочке и Стасу: предлагаю предупреждение без запрета.

## Подтверждено

- 20 000 случайных потоков сверены с отдельно написанным эталоном: поздние, старые, переставленные, чужая монета, поздняя проверка полноты. Расхождений нет.
- Котировка с рыночной меткой минутной давности, полученная за 1 мс до решения, помечается stale и не вытесняет более новую. Доступная на 1 мс позже решения не берётся. Граница возраста 2000/2001 мс верна.
- Форма: 14 лишних полей с ценой 777 по настоящему HTTP. Всегда записано 101 от источника, в срезе 100, числа 777 в карточках нет.
- Экспорт, созданный старым кодом: 3 карточки legacy, остальной разбор совпал полностью. Старая база продолжена новым кодом, точный повтор через `Journal.add` не дублируется, перезапуск и новый экспорт совпали. Старый код читает новый экспорт, но цену решения не показывает.

**Счёт.** Штатные тесты 41 из 41. Свои сверки: 20 013 из 20 013. Контрольный набор ниже: 6 тестов, на 48eb14b проходит 1 (подмена), 5 падают. С правкой ниже на копии: 41 из 41, 6 из 6, 20 013 из 20 013, двойной щелчок даёт одну запись.

## Не проверено

- Живой поток, Binance, VPS и Windows. Истинность `available_ms`: если источник поставит неверное время получения, выбор этого не заметит. Время должен ставить приёмник.
- Время нажатия в браузере: правка фиксирует приём запроса сервером, задержка до него остаётся.
- Импорта экспорта обратно в журнал в коде нет, проверены только чтение и продолжение старой базы.
- Правка не испытана под нагрузкой. Медленный источник по-прежнему держит блокировку, нужен тайм-аут или чтение из готового буфера.
- Расход лимита из этого запуска не виден.

## Воспроизведение

Сохранить как `qa_bad.py`, запустить из `tools/brain02`: `python3 -B путь/qa_bad.py`. Нужен только Python.

<details><summary>qa_bad.py</summary>

```python
import sys,os,json,threading,time,unittest,urllib.request,urllib.error
sys.path.insert(0,os.getcwd())
import app,fixture as f
from journal import Journal,with_confirmation
from review import review
def Q(v,e,a,ver=None):return dict(symbol="TEST-A",source="x",value=v,event_ms=e,available_ms=a,verified_ms=ver)
class B(unittest.TestCase):
    def ui(s,feed):
        v=app.make(":memory:",0,feed);threading.Thread(target=v.serve_forever,daemon=True).start()
        s.addCleanup(lambda:(v.shutdown(),v.server_close(),v.journal.close()));s.v=v
        s.snap=s.post("new",{})[1]["id"]
    def post(s,p,b):
        r=urllib.request.Request(f"http://127.0.0.1:{s.v.server_port}/api/{p}",json.dumps(b).encode(),{"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(r,timeout=20) as x:return x.status,json.load(x)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
        except OSError as e:return type(e).__name__,None
    def idea(s,**k):
        return dict(dict(snapshot=s.snap,symbol="TEST-A",action="idea",style="intraday",side="long",trigger=["",100.5],cancel=["",99],
            target=["",104],minutes="15",reason="r",needs=[]),**k)
    def cards(s):return [r for r in s.v.journal.rows() if r["kind"]=="card"]
    def test_form_injection(s):                      # подмена
        s.ui(lambda n,y,at:[Q(101,at-50,at-40,at-30)])
        fake=Q(777,1,1,1)
        for k in ("confirmation","price","value","inputs","observations","at_ms","now","candidates","limits","versions","id","session","mode","_recorded_ms"):
            code,r=s.post("card",s.idea(**{k:fake}))
            s.assertEqual((code,r["card"]["confirmation"]["value"],r["card"]["original"]["inputs"]["price"]["value"]),(200,101,100.0))
        s.assertNotIn("777",json.dumps(s.cards()))
    def test_retry(s):                               # повтор POST после потерянного ответа
        p=iter((101,103));s.ui(lambda n,y,at:[Q(next(p),at-50,at-40,at-30)])
        b=s.idea(key="same-click");s.post("card",b);s.post("card",b)
        s.assertEqual([c["confirmation"]["value"] for c in s.cards()],[101])
    def test_feed_errors(s):                         # пропуск источника
        for e in (TimeoutError,ConnectionError,ValueError,KeyError,RuntimeError):
            with s.subTest(e.__name__):
                def feed(*a):raise e("feed")
                s.ui(feed);code,_=s.post("card",s.idea())
                s.assertEqual((code,len(s.cards())),(200,1))
    def test_queue(s):                               # цена пришла ПОСЛЕ нажатия, пока запрос ждал блокировку
        t={}
        def feed(n,y,at):
            if "slow" not in t:t["slow"]=1;gate.set();time.sleep(1.5);return []
            return [q for q in (Q(100,t["press"]-50,t["press"]-40),Q(110,t["press"]+500,t["press"]+510)) if q["available_ms"]<=at]
        gate=threading.Event();s.ui(feed)
        a=threading.Thread(target=s.post,args=("card",s.idea()));a.start();gate.wait()
        t["press"]=time.time_ns()//10**6+100;time.sleep(.1)
        r=s.post("card",s.idea())[1]["card"];a.join()
        s.assertEqual(r["confirmation"]["value"],100,f"решение сдвинуто на {r['original']['at_ms']-t['press']} мс")
    def view(s,qs,extra=()):
        T=f.T;j=Journal(":memory:",lambda:T+1005);s.addCleanup(j.close)
        for r in f.market("t",T)+[with_confirmation(f.card("t","TEST-A",T+1000),qs),*extra]:j.add(r)
        return review(j.rows())["cards"][0]
    def test_levels(s):                              # выбор 100, при решении цель 104 / отмена 99 уже пройдены
        for p in (105,98):
            with s.subTest(price=p):
                c=s.view([Q(p,f.T+900,f.T+910,f.T+920)])
                s.assertTrue([w for w in c["warnings"]+c["blocked"] if "passed" in w],f"usable_now={c['usable_now']} blocked={c['blocked']} warnings={c['warnings']}")
    def test_gap_in_confirmation(s):                 # позже нашли разрыв именно в цене решения
        g=f.base("t","recheck","g",f.T+1001,card="t:card-TEST-A",input="confirmation",verdict="gap",evidence_ref="x")
        s.assertNotEqual(s.view([Q(101,f.T+900,f.T+910,f.T+920)],[g])["confirmation"]["state"],"ok")
if __name__=="__main__":unittest.main()
```
</details>

<details><summary>Сверка потока и старого формата, qa_ok.py</summary>

Из нового `tools/brain02`: `OLD=<старый tools/brain02> python3 -B путь/qa_ok.py`

```python
# запуск из tools/brain02: OLD=<старый brain02> python3 -B qa_ok.py
import sys,os,random,subprocess,tempfile,json,sqlite3
sys.path.insert(0,os.getcwd())
from pathlib import Path
import fixture as f
from journal import *
from review import *
from review import confirmed_price
n=0
def ok(c,m):
    global n;n+=1
    assert c,m
T=f.T;at=T+1000;R=random.Random(4)
def Q(v,e,a,ver=None,s="TEST-A"):return dict(symbol=s,source="x",value=v,event_ms=e,available_ms=a,verified_ms=ver)
# 1. случайные потоки против независимого эталона
for i in range(20000):
    qs=[]
    for k in range(R.randrange(8)):
        e=at+R.randrange(-3000,300);a=e+R.randrange(-20,900);v=R.choice([None,a+R.randrange(-10,500)])
        qs.append(Q(100+k,e,a,v,R.choice(["TEST-A"]*4+["TEST-B"])))
    good=[(q["event_ms"],q["available_ms"],i) for i,q in enumerate(qs) if q["symbol"]=="TEST-A" and q["event_ms"]<=q["available_ms"]<=at]
    c=with_confirmation(f.card("t","TEST-A",at),iter(qs));got=c["confirmation"];check(c)
    if not good: ok(got is None and confirmed_price(c)["state"]=="missing",qs)
    else:
        w=qs[max(good)[2]];v=w["verified_ms"];known=v is not None and w["available_ms"]<=v<=at
        st="stale" if at-w["event_ms"]>2000 else "ok" if known else "unverified"
        ok(got["value"]==w["value"] and got["verified_ms"]==(v if known else None) and confirmed_price(c)["state"]==st,qs)
print("поток",n)
# 2. старая метка, пришла только что / на 1 мс позже решения / граница возраста
for q,want in ((Q(90,at-60000,at-1,at),"stale"),(Q(90,at-10,at+1),"missing"),(Q(90,at-10,at,at),"ok"),
               (Q(90,at-2000,at-1,at),"ok"),(Q(90,at-2001,at-1,at),"stale")):
    ok(confirmed_price(with_confirmation(f.card("t","TEST-A",at),[q]))["state"]==want,want)
c=with_confirmation(f.card("t","TEST-A",at),[Q(101,at-100,at-90,at-80),Q(90,at-60000,at-1,at)])
ok(c["confirmation"]["value"]==101,"опоздавшая вытеснила новую")
# 3. старый экспорт и база, созданные старым кодом
old=os.environ["OLD"]
with tempfile.TemporaryDirectory() as d:
    db=d+"/o.sqlite";o=subprocess.run([sys.executable,"-B","app.py",db,"--demo"],cwd=old,capture_output=True,text=True,check=True)
    head=o.stdout.split("Последний хеш: ")[1].strip()
    before=json.loads(subprocess.run([sys.executable,"-B","review.py",db+".jsonl","--head",head,"--json"],cwd=old,capture_output=True,text=True,check=True).stdout)
    new=review(load(db+".jsonl",head))
    ok([x["confirmation"] for x in new["cards"]]==[dict(state="legacy")]*3,"legacy")
    for x in new["cards"]:x.pop("confirmation")
    ok(json.loads(json.dumps(new))==before,"старый разбор изменился")
    j=Journal(db,lambda:at+5)
    for r in f.market("n",T):j.add(r)
    c=with_confirmation(f.card("n","TEST-A",at),[Q(101,at-100,at-90,at-80)]);j.add(c);ok(j.add(c) is False,"повтор")
    h2=j.export(d+"/n.jsonl");a=review(j.rows());j.close();j=Journal(db)
    ok(review(j.rows())==a==review(load(d+"/n.jsonl",h2)),"перезапуск")
    ok(a["cards"][-1]["confirmation"]["value"]==101,"цена")
    r=subprocess.run([sys.executable,"-B","review.py",d+"/n.jsonl","--head",h2],cwd=old,capture_output=True,text=True);ok(r.returncode==0,"старый код читает новый экспорт")
    # прямого импорта в журнал нет: строки load() не принимаются
    k=Journal(":memory:")
    try:k.add(load(db+".jsonl",head)[0]);ok(False,"?")
    except ValueError:ok(True,"")
print("всего",n)
```
</details>

<details><summary>Предлагаемая правка, проверена только на копии</summary>

```diff
--- a/tools/brain02/app.py
+++ b/tools/brain02/app.py
@@ -61,6 +61,7 @@
         act = {"/api/begin": self.begin, "/api/new": self.new, "/api/card": self.card, "/api/reveal": self.reveal}.get(self.path)
         if not act:
             return self.send(404, dict(error="Нет такого действия"))
+        self.pressed = self.server.journal.clock()  # до очереди на блокировку
         try:
             with self.server.lock:
                 self.send(200, act(json.loads(raw)))
@@ -83,24 +84,32 @@
         j = self.server.journal
         need(q["snapshot"].endswith(":snap"), "Нет среза")
         j.begin(q["snapshot"], q["symbol"])
-        now, s = j.clock(), q["snapshot"][:-5]
+        now, s = getattr(self, "pressed", None) or j.clock(), q["snapshot"][:-5]
         minutes = str(q["minutes"]).strip().replace(",", ".")
         idea = q["action"] == "idea"
         plan = dict(side=q["side"] or None, expires_ms=now + int(float(minutes) * 60000) if minutes else None,
                     **{k: level(q[k]) for k in ("trigger", "cancel", "target")}) if idea else fx.EMPTY
-        key = "card-" + uuid.uuid4().hex[:8]
+        key = "card-" + str(q.get("key") or uuid.uuid4().hex[:8])
+        old = j._get(f"{s}:{key}")
+        if old:  # повтор того же нажатия: вернуть записанное, цену не выбирать заново
+            same = dict(symbol=q["symbol"], action=q["action"], style=q["style"], reason=q["reason"], needs=q["needs"], **{k: v for k, v in plan.items() if k != "expires_ms"})
+            need(all(old[k] == v for k, v in same.items()), "Ключ уже занят другим решением")
+            return Handler.shown(self, old["id"])
         card=fx.card(s,q["symbol"],now,key=key,action=q["action"],style=q["style"],reason=q["reason"],needs=q["needs"],**plan)
         # Local fixture only. Never trust values supplied by the form.
         snap=next((r for r in j.rows() if r["id"]==q["snapshot"] and r["kind"]=="snapshot"),None)
         need(snap is not None,"Нет среза")
         try:
             row=with_confirmation(card,self.server.observations(snap,q["symbol"],now))
-        except (OSError, TimeoutError):
+        except Exception:
             # Connection loss must not discard the user's decision.
             row=with_confirmation(card,())
         j.add(row)
-        rows = j.rows()
-        view = card_view(next(r for r in rows if r["id"] == f"{s}:{key}"), rows)
+        return Handler.shown(self, row["id"])
+
+    def shown(self, cid):
+        rows = self.server.journal.rows()
+        view = card_view(next(r for r in rows if r["id"] == cid), rows)
         # Показываем то, что прочитано из журнала, а не то, что пришло из формы.
         text = show(dict(cards=[view], flags=[])).split("\n\nПРОВЕРКА ЗАПИСИ")[0].strip()
         return dict(progress=progress(rows), card=view, why=[explain(x) for x in view["blocked"]], text=text)
--- a/tools/brain02/journal.py
+++ b/tools/brain02/journal.py
@@ -230,7 +230,7 @@
                 need(p["card"] == r["card"], "Попытка от другой карточки")
             if kind == "recheck":
                 snap = self._get(p["snapshot"])
-                need(any(c["symbol"] == p["symbol"] and r["input"] in c["inputs"] for c in snap["candidates"]), "Нет такого наблюдения")
+                need(r["input"] == "confirmation" and p.get("confirmation") or any(c["symbol"] == p["symbol"] and r["input"] in c["inputs"] for c in snap["candidates"]), "Нет такого наблюдения")
 
     def export(self, path):
         """Переносимый файл. Последний хеш храни отдельно: без него не видно обрезанного хвоста."""
--- a/tools/brain02/page.html
+++ b/tools/brain02/page.html
@@ -35,7 +35,7 @@
  $("progress").textContent="Решение записано для "+p.decided+" из "+p.total+" карточек"+
    (names?" · Без решения: "+p.pending.length+" (последние: "+names+"). Текст до отправки не сохраняется.":"");
 }
-let begins=new Map();
+let begins=new Map(),lastRaw,lastKey;
 f.addEventListener("input",()=>{
  if(!snap||!sym||begins.has(sym)||done[sym])return;
  const s=sym,id=snap.id,cache=begins;
@@ -51,6 +51,7 @@
 f.onsubmit=async e=>{e.preventDefault();const v=n=>f.elements[n].value,a=e.submitter?e.submitter.value:"idea",s=sym;
  const id=snap.id;
  try{const body={snapshot:id,symbol:s,action:a,style:v("style"),side:v("side"),trigger:[v("trigger"),v("triggerN")],cancel:[v("cancel"),v("cancelN")],target:[v("target"),v("targetN")],minutes:v("minutes"),reason:v("reason"),needs:f.elements.oi.checked?["oi"]:[]};
+ const raw=JSON.stringify(body);if(raw!==lastRaw){lastRaw=raw;lastKey=crypto.randomUUID()}body.key=lastKey;
  await begins.get(s);
  const r=await api("/api/card",body);
  if(snap.id!==id)return;
--- a/tools/brain02/review.py
+++ b/tools/brain02/review.py
@@ -16,6 +16,7 @@
     "expired": "срок уже прошёл", "levels_order": "отмена, условие и цель стоят не по порядку",
     "target_passed": "цель уже пройдена", "cancel_passed": "отмена уже пройдена",
     "after_reveal": "записано после открытия продолжения", "recorded_late": "внесено задним числом",
+    "confirmation_target_passed": "при решении цель уже пройдена", "confirmation_cancel_passed": "при решении отмена уже пройдена",
     "data_revoked": "позже в данных нашли разрыв",
 }
 
@@ -98,6 +99,12 @@
     revoked = [r["input"] for r in mine if r["kind"] == "recheck" and r["verdict"] == "gap"]
     now_block = block + (["data_revoked"] if any(n == "price" or n in card["needs"] for n in revoked) else [])
     attempts = [attempt_view(r, rows) for r in mine if r["kind"] == "attempt"]
+    quote = confirmed_price(card)
+    if "confirmation" in revoked:
+        quote["state"] = "revoked"
+    if quote["state"] == "ok" and card["action"] == "idea" and card["side"] and None not in lv.values():
+        p, z = quote["value"], 1 if card["side"] == "long" else -1
+        warn += ["confirmation_target_passed"] * (z * p >= z * lv["target"]) + ["confirmation_cancel_passed"] * (z * p <= z * lv["cancel"])
     later = []
     if [a["n"] for a in attempts] != list(range(1, len(attempts) + 1)):
         later.append("attempt_gap")
@@ -105,7 +112,7 @@
         later.append("attempt_without_valid_idea")
     return dict(
         id=card["id"], session=card["session"], mode=card["mode"], symbol=card["symbol"], actor=card["actor"],
-        confirmation=confirmed_price(card),
+        confirmation=quote,
         original=dict(action=card["action"], style=card["style"], side=card["side"], trigger=card["trigger"],
                       cancel=card["cancel"], target=card["target"], expires_ms=card["expires_ms"], reason=card["reason"],
                       at_ms=at, recorded_ms=card["_recorded_ms"], clock=card["_clock"], versions=card["versions"],
@@ -240,7 +247,7 @@
                 f"  попала в список: {o['picked_because']}", f"  причина: {o['reason']}"]
         q=c["confirmation"]
         labels={"legacy":"старая запись без отдельной цены", "missing":"неизвестна", "ok":"актуальна",
-                "stale":"устарела","unverified":"полнота не проверена"}
+                "stale":"устарела","unverified":"полнота не проверена", "revoked":"позже найден разрыв"}
         shown=(str(q["value"])+" · "+q["source"]+" · "+str(q["age_ms"])+" мс · ") if "value" in q else ""
         out.append("  цена при решении · "+shown+labels[q["state"]])
         if o["action"] == "idea":
```
</details>
