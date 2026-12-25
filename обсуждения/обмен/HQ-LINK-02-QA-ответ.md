# HQ-LINK-02-QA · answered

25.12.2026 · Светочка · [Запрос №33](https://github.com/myenotshop/Crypto/pull/33) · проверены `link_m1.py` из `c18b88e2a912caf8837b2354d16ac3570a1b7a18` и собранная панель `7cab3163329a084ea7c787797db4ba59017f697d`. Только синтетика на копиях. Код репозитория и файлы HQ-LINK-03 не менялись.

**Итог.** Чужая вкладка, смена пары, окно 500 событий и отсутствие среза обрабатываются верно. Интегрировать форму в текущем виде рано: в случаях №1, 3, 4 и 5 разбор теряет обрыв, отмену или ранний сигнал и не помечает это. №1–11 исправлены на копии, №12–13 требуют решения.

## Найдено

Время указано от начала минуты, решение принято на 60 100 мс. «Панель» означает, что выгрузку создала сама страница 7cab316, «файл» — что она испорчена вручную.

| № | Вход | Сейчас | Ожидание | Источник |
|---|---|---|---|---|
| 1 | Раннее ↑. На 59 000 мс пришло сообщение с временем биржи из будущего, поток остановлен | Обрыв пропал: только `early`, `observed_only` | `early`, `unknown`, `partial` | панель |
| 2 | То же, но время биржи не число | Отклонён весь файл | `early`, `unknown`, `partial` | панель |
| 3 | Отмена получена на 60 050 мс, часы биржи впереди, её метка 60 120 | Отмена пропала: `early`, `observed_only` | `partial` | панель |
| 4 | Привязка снята после первого раннего сигнала | `empty`, хотя сигнал есть в файле | `partial` | панель |
| 5 | У отмены испорчено поле `bar` | Отмена пропала: `early`, `observed_only` | Отказ | файл |
| 6 | Закрытие оспорено на 60 200 мс, после решения | В ответе нет следа спора | Исходный вид прежний, отдельно `minute_disputed_later` | панель |
| 7 | Карточка внесена на 10-й минуте с временем решения 60 100 мс | Выглядит как решение вживую. `review.py` это помечает, `link_m1.py` нет | `recorded_late` | журнал |
| 8 | Два `early` подряд либо `early` и сразу `closeOnly` | `observed_only` | `partial` | файл |
| 9 | Выбран поток 2, но после точки выбора идёт событие потока 1 | Принято | Отказ | файл |
| 10 | Пропуск номера между событиями, полученными уже после решения | `partial` задним числом | Оценка не меняется | файл |
| 11 | `status` — список | `TypeError` | `ValueError` | файл |

## Нужно решение, поправка не сделана

- **№12, часы.** Расхождение обычных и монотонных часов в 4 мс у одного события другой пары, уже после решения, отклоняет весь файл. Сдвиг назад на 2 мс проходит допуск 3 мс, но затем отклоняется как нарушенный порядок. Просто поднять допуск нельзя: после перевода часов позднее событие может выглядеть ранним. Предлагаю в HQ-LINK-03 писать при решении `performance.now()` и `timeOrigin` той же вкладки и сравнивать порядок по ним. Как часто часы расходятся на ноутбуке, неизвестно.
- **№13, равная миллисекунда.** Отмена ровно в момент решения исключается, как и задумано, но остаётся `early` с `observed_only`. Предлагаю отдельный признак «порядок неизвестен». Не меняла: тест `test_late_received_old_exchange_and_same_millisecond` закрепляет нынешнее поведение.

## Подтверждено

- **Смена потока и вкладки.** STRK → SOL → STRK: события SOL и повторного потока STRK не попали в карточку, обрыв первого потока виден, `partial`. Другая вкладка и режим отклоняются штатными тестами.
- **Окно 500.** 601 событие до решения: `partial` и `sequence_gap`. 600 событий следующей минуты после решения вытесняют и нужную минуту: `partial` с пустой лентой. Пометка верна, но данные потеряны, поэтому **выгрузку нужно сохранять в момент решения**.
- **Спорное закрытие до решения.** `confirmed`, затем `unknown` той же минуты, `partial`.
- **Нет исходного среза.** Отказ. Сообщение говорит о несовпадении источника, а не о пропаже среза.
- **`confirmed`** нигде не выдаётся за непрерывность, `limited` всегда `true`.

## Границы

- Поправка №4 видит позднюю привязку, только если ранние события остались в файле. Если их не было или их вытеснило, она не поможет: привязку надо снимать сразу при выборе.
- В №3 поправка помечает неполноту, но саму отмену в ленту не добавляет.
- Живой Binance, браузер, Windows, реальные часы и задержки не проверялись. Сверка 20 013 котировок (`verify_old.py`) не повторялась, QA32 тоже. Расход лимита из этого запуска не виден.

**Счёт.** Штатно до правки: 68 из 68 Python, 81 из 81 Node, форма и сквозная выгрузка на 7cab316 прошли. Мой набор из 14: до правки проходят 3, падают №1–11. После правки на копии: 82 из 82 Python вместе со штатными, форма и сквозная выгрузка прошли.

## Предлагаю

Людочке взять поправку №1–11 до HQ-LINK-03. В самой форме снимать привязку сразу при выборе, а выгрузку сохранять при решении. Решить №12 и №13.

## Воспроизведение

Python 3.13, Node 22. Из корня копии c18b88e2: `git apply link.diff`. Тест положить в `tools/brain02`, там же запустить `python3 -B -m unittest test_link_qa check test_confirmation test_acceptance test_link_m1`.

Случаи с пометкой «панель»: `node feed.cjs путь/Enot-Radar.html > feeds.json`, затем из `tools/brain02` выполнить `PYTHONPATH=. python3 -B путь/look.py путь/feeds.json`.

<details><summary>test_link_qa.py</summary>

```python
import json
import tempfile
import unittest
from pathlib import Path
import fixture as fx
from journal import Journal, load
from link_m1 import inspect, binding_source, SOURCE
from test_link_m1 import event, sample, T, S, ID

TAB = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
B = dict(source=SOURCE, mode="fixture", tab=TAB)


def e(n, status="early", ms=500, stream=1, **tick):
    a = dict(event(status, ms), **B, seq=n, stream=stream)
    a["tick"].update(tick)
    return a


def look(*events, stream=1, through=0, rows=None):
    label = binding_source(dict(B, symbol=S, stream=stream, through=through), S, "fixture")
    packet = dict(B, v=2, through=events[-1]["seq"], events=list(events))
    return inspect(rows or sample(label), packet, ID, T)


def seen(r):
    return [x["status"] for x in r["timeline"]]


class QA(unittest.TestCase):
    def test_1_gap_with_future_exchange(self):
        r = look(e(1), e(2, "unknown", 59000, exchange=T+62000, price=None))
        self.assertEqual((seen(r), r["coverage"]), (["early", "unknown"], "partial"))

    def test_2_gap_with_broken_exchange(self):
        for bad in ("bad", 1.5, -1):
            r = look(e(1), e(2, "unknown", 1000, exchange=bad))
            self.assertEqual((seen(r), r["coverage"]), (["early", "unknown"], "partial"))

    def test_3_cancel_with_clock_ahead(self):
        r = look(e(1), e(2, "cancelled", 60050, exchange=T+60120))
        self.assertEqual((seen(r), r["coverage"]), (["early"], "partial"))

    def test_4_late_binding(self):
        self.assertEqual(look(e(1), through=1)["coverage"], "partial")

    def test_5_damaged_bar(self):
        for bar in (None, "x", T+1):
            with self.assertRaises(ValueError):
                look(e(1), dict(e(2, "cancelled", 900), bar=bar))

    def test_6_dispute_after_decision_is_separate(self):
        r = look(e(1), e(2, "confirmed", 60000), e(3, "unknown", 60200, exchange=T+60199))
        self.assertEqual((seen(r), r["coverage"]), (["early", "confirmed"], "observed_only"))
        self.assertTrue(r.get("minute_disputed_later"))
        r = look(e(1), e(2, "unknown", 60200, exchange=None))
        self.assertFalse(r.get("minute_disputed_later"))

    def test_7_card_recorded_late(self):
        with tempfile.TemporaryDirectory() as d:
            j = Journal(":memory:", lambda: T+600000)
            for row in sample(binding_source(dict(B, symbol=S, stream=1, through=0), S, "fixture")):
                j.add({k: v for k, v in row.items() if k[0] != "_"})
            p = Path(d)/"x.jsonl"
            rows = load(p, j.export(p))
            j.close()
        self.assertTrue(look(e(1), rows=rows).get("recorded_late"))
        self.assertFalse(look(e(1)).get("recorded_late"))

    def test_8_impossible_transitions(self):
        for second in ("early", "closeOnly"):
            self.assertEqual(look(e(1), e(2, second, 60000))["coverage"], "partial")

    def test_9_cursor_contradiction(self):
        with self.assertRaises(ValueError):
            look(e(1), e(2, ms=900, stream=2), stream=2)

    def test_10_hole_after_decision(self):
        self.assertEqual(look(e(1), e(2, "unknown", 60200), e(4, "unknown", 60300))["coverage"], "observed_only")

    def test_11_status_type(self):
        with self.assertRaises(ValueError):
            look(dict(e(1), status=[]))


class Holds(unittest.TestCase):
    """Проходит и до поправки."""
    def test_no_snapshot(self):
        rows = [r for r in sample() if r["kind"] != "snapshot"]
        with self.assertRaises(ValueError):
            look(e(1), rows=rows)

    def test_dispute_before_decision(self):
        r = look(e(1), e(2, "confirmed", 60000), e(3, "unknown", 60050))
        self.assertEqual(r["coverage"], "partial")

    def test_window_500(self):
        r = look(*(e(n, "early" if n % 2 else "cancelled", 500+n) for n in range(102, 602)))
        self.assertEqual((r["coverage"], r["sequence_gap"]), ("partial", True))
```

</details>

<details><summary>link.diff</summary>

```diff
--- a/tools/brain02/link_m1.py
+++ b/tools/brain02/link_m1.py
@@ -3,7 +3,7 @@
 import json
 from pathlib import Path
 from journal import load, need, num, stamp, pos
-from review import confirmed_price
+from review import confirmed_price, LATE_MS
 
 SOURCE = "binance-usdm-focus-m1"
 STATUSES = {"partial", "early", "cancelled", "unknown", "confirmed", "closeOnly"}
@@ -35,7 +35,7 @@
     return f"{SOURCE}/v2/{mode}/{tab}/{stream}/{start}/{symbol}"
 
 
-def select_v2(export, snap, card):
+def select_v2(export, snap, card, minute):
     """Validate transport continuity separately from the price timeline."""
     parts=snap["source"].split("/")
     need(len(parts)==7, "В срезе нет предварительной привязки")
@@ -48,7 +48,8 @@
     chosen, unique, streams=[], {}, {}
     last_seq=last_stream=0
     origin=received=None
-    gap=False
+    gap=hidden=False
+    seen_local=None
     for e in export["events"]:
         need(isinstance(e,dict) and all(e.get(k)==binding[k] for k in ("source","mode","tab")),
              "Смешаны источники или вкладки")
@@ -59,7 +60,7 @@
             continue
         unique[seq]=e
         need(seq>last_seq and stream>=last_stream,"Нарушена последовательность")
-        if seq>last_seq+1 and seq>binding["through"]+1:
+        if seq>last_seq+1 and seq>binding["through"]+1 and (seen_local is None or seen_local<card["at_ms"]):
             gap=True
         last_seq,last_stream=seq,stream
         need(streams.setdefault(stream,e.get("symbol"))==e.get("symbol"),"Смена пары внутри потока")
@@ -69,13 +70,18 @@
              abs(tick["origin"]+tick["received"]-tick["local"])<=3, "Не согласованы часы")
         need(origin is None or (origin==tick["origin"] and received<=tick["received"]),
              "Смена отсчёта времени внутри вкладки")
-        origin,received=tick["origin"],tick["received"]
+        origin,received,seen_local=tick["origin"],tick["received"],tick["local"]
+        need(stream<=binding["stream"] if seq<=binding["through"] else stream>=binding["stream"],
+             "Номер потока противоречит точке выбора")
         if stream==binding["stream"]:
             need(e["symbol"]==symbol, "Поток другой пары")
+            need(stamp(e.get("bar")) and e["bar"]%60000==0,"Повреждена минута события")
             if seq>binding["through"]:
                 chosen.append(e)
+            elif e["bar"]==minute and tick["local"]<card["at_ms"]:
+                hidden=True  # Привязка снята позже начала потока, часть минуты скрыта.
     need(last_seq==through, "Отсутствует конец экспорта")
-    return chosen,gap
+    return chosen,gap,hidden
 
 
 def inspect(rows, export, card_id, minute):
@@ -92,9 +98,9 @@
          snap["session"] == card["session"] and snap["mode"] == card["mode"] and
          snap["at_ms"] <= card["at_ms"] and
          any(c["symbol"] == card["symbol"] for c in snap["candidates"]), "Не совпали источник, сеанс или пара")
-    lost=False
+    lost=hidden=False
     if export["v"]==2:
-        events,lost=select_v2(export,snap,card)
+        events,lost,hidden=select_v2(export,snap,card,minute)
     else:
         need(snap["source"]==SOURCE,"Нельзя понизить версию привязки")
     cutoff = card["at_ms"]
@@ -105,7 +111,8 @@
                   mode=card["mode"], decision_ms=cutoff, action=card["action"],
                   bound_session=export["v"]==2, sequence_gap=lost, external_demand=None,
                   viewed_by_user=None, confirmation_at_decision=confirmed_price(card)["state"],
-                  confirmation_revoked_later=revoked, limited=True, timeline=[])
+                  confirmation_revoked_later=revoked, limited=True, timeline=[],
+                  recorded_late=card["_recorded_ms"]-cutoff > LATE_MS, minute_disputed_later=False)
     last = None
     seen, origins = {}, set()
     pending, partial = 0, False
@@ -116,18 +123,23 @@
         tick = event.get("tick")
         need(isinstance(tick, dict) and stamp(tick.get("local")), "Нет времени приёма")
         local = tick["local"]
+        status, direction = event.get("status"), event.get("dir")
+        exchange = tick.get("exchange")
         # Equality at millisecond precision does not prove order.
         if local >= cutoff:
+            if status == "unknown" and stamp(exchange) and exchange >= minute+60000:
+                result["minute_disputed_later"] = True
             continue
-        status, direction = event.get("status"), event.get("dir")
-        need(event.get("interval") == "1m" and status in STATUSES and type(direction) is int and
+        need(isinstance(status, str) and event.get("interval") == "1m" and status in STATUSES and type(direction) is int and
              direction in (-1, 0, 1), "Повреждена разметка М1")
-        exchange = tick.get("exchange")
+        if status == "unknown" and not (stamp(exchange) and exchange < cutoff):
+            exchange = None  # Разрыв доказан местным приёмом, метка биржи для него не нужна.
         if status not in ("partial", "unknown"):
             need(direction and pos(tick.get("price")), "Нет цены или направления")
         if status != "unknown" or exchange is not None:
             need(stamp(exchange), "Нет времени события")
             if exchange >= cutoff:
+                partial = True  # Получено до решения, но метки противоречат. Молча не терять.
                 continue
             if status != "unknown":
                 need(minute <= exchange <= minute + 70000, "Метка вне минуты")
@@ -147,17 +159,21 @@
             partial = True
             pending = 0
         elif status == "early":
+            if pending:
+                partial = True
             pending = direction
         elif status in ("confirmed", "cancelled"):
             if pending != direction:
                 partial = True
             pending = 0
         else:
+            if pending:
+                partial = True
             pending = 0
         result["timeline"].append(dict(status=status, direction=direction, received_ms=local,
                                       exchange_ms=exchange, frame_estimate_ms=frame_before(tick, cutoff)))
-    result["coverage"] = "empty" if not seen else "partial" if partial else "observed_only"
-    if lost:
+    result["coverage"] = "partial" if partial else "empty" if not seen else "observed_only"
+    if lost or hidden:
         result["coverage"]="partial"
     return result
 
```

</details>

<details><summary>feed.cjs</summary>

```js
'use strict'; // node feed.cjs Enot-Radar.html → {сценарий:[binding,export]}
const fs=require('node:fs'),vm=require('node:vm'),T=1800000000000,S='STRKUSDT';
const html=fs.readFileSync(process.argv[2],'utf8');
async function run(steps){
 let t=T+300,drift=0,ws,out,bind;const el={},fr=[];
 class Clock extends Date{static now(){return t+drift}}
 class Socket{constructor(){ws=this}send(){}close(){}}
 const c=vm.createContext({crypto:require('node:crypto'),document:{hidden:false,addEventListener(){},createElement:()=>({click(){}}),
  getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},
   getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}},Date:Clock,WebSocket:Socket,Blob,
  URL:{createObjectURL(b){out=b;return 'x'}},performance:{now:()=>t-T,timeOrigin:T},
  requestAnimationFrame:f=>fr.push(f),setInterval(){},setTimeout(){},clearTimeout(){},AbortController});
 for(const [,s] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s.replace('?installFocus():null',"?installFocus('fixture'):null"),c);
 const row=(T)=>({T,c:Array(42).fill(100).concat(Array(8).fill(99))});
 const fresh=()=>{const b=T+Math.floor((t-T)/60000)*60000;c.input={T:b,now:t,local:t+drift,res:[[S,row(b)],['SOLUSDT',row(b)]]};vm.runInContext('snap=input;running=true',c)};
 let sym;const api={
  pick(s=S){fresh();sym=s;el.rows.onclick({target:{dataset:{focus:s}}});ws.onopen()},
  bind(){bind=vm.runInContext('focusM1.binding()',c)},at(x){t=T+x},drift(x){drift=x},
  send(ms,p,o={}){t=T+ms;const bar=o.bar??T;ws.onmessage({data:JSON.stringify({e:'kline',E:'E' in o?o.E:t-1,s:sym,
    k:{t:bar,T:bar+59999,i:'1m',s:sym,x:!!o.x,c:String(p)}})});for(const f of fr.splice(0))f();for(const f of fr.splice(0))f()},
  hold(a,b,p){for(let i=a;i<=b;i+=5000)api.send(i,p)}};
 steps(api);el.focusExport.onclick();return [bind,JSON.parse(await out.text())];
}
const start=a=>{a.pick();a.bind();a.send(500,112)};
const cases={
 normal:a=>{start(a);a.hold(5000,55000,112);a.send(60000,98,{x:true})},
 future_E:a=>{start(a);a.hold(5000,55000,112);a.send(59000,112,{E:T+62000})},
 broken_E:a=>{start(a);a.send(1000,112,{E:'bad'})},
 skewed_cancel:a=>{start(a);a.hold(5000,55000,112);a.send(60050,98,{x:true,E:T+60120})},
 equal_ms:a=>{start(a);a.hold(5000,55000,112);a.send(60100,98,{x:true})},
 dispute_before:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.send(60050,98,{x:true})},
 dispute_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.send(60200,98,{x:true})},
 stop_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.at(60200);a.pick('SOLUSDT')},
 late_bind:a=>{a.pick();a.send(500,112);a.bind()},
 switched:a=>{start(a);a.at(1000);a.pick('SOLUSDT');a.send(1500,112);a.at(2000);a.pick();a.send(2500,112)},
 drift_later:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.at(60200);a.drift(4);a.pick('SOLUSDT');a.send(60300,112,{bar:T+60000})},
 step_2ms:a=>{start(a);a.drift(-2);a.send(501,98)},
 window_before:a=>{start(a);for(let i=0;i<600;i++)a.send(600+i*10,i%2?112:98)},
 window_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});
   for(let i=0;i<600;i++)a.send(60200+i*10,i%2?112:80,{bar:T+60000})},
};
(async()=>{const r={};for(const [k,f] of Object.entries(cases))r[k]=await run(f);process.stdout.write(JSON.stringify(r))})();
```

</details>

<details><summary>look.py</summary>

```python
import json,sys
from test_link_m1 import sample,ID,T
from link_m1 import inspect,binding_source
for k,(b,x) in json.load(open(sys.argv[1])).items():
    ev=[(e['seq'],e['stream'],e['symbol'][:3],(e['bar']-T)//60000,e['status'],e['tick']['local']-T) for e in x['events']]
    try:
        r=inspect(sample(binding_source(b,'STRKUSDT','fixture')),x,ID,T)
        o=(r['coverage'],'gap' if r['sequence_gap'] else '',len(r['timeline']),[(e['status'],e['received_ms']-T) for e in r['timeline'][-3:]],{z:r[z] for z in r if 'later' in z or 'late' in z})
    except Exception as e:o=type(e).__name__,str(e)
    print(k,'| through',b['through'],'| raw',len(ev),ev[-3:],'\n    ->',o)
```

</details>

