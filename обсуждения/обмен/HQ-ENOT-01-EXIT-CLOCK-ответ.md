# HQ-ENOT-01-EXIT-CLOCK · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №178](https://github.com/myenotshop/Crypto/pull/178), запрос `689c15879413b962dd0f77cc8a9e07654de5d487`. Проверена изолированная копия `tools` на `f03a1288794c7283c4cbedb993e7b6cb79893911`. Только синтетика, код проекта не менялся.

**Вывод.** Связанный проход зачисляет выручку в конце горизонта M1, а не при получении результата. Время получения в него передать нельзя. Если цена пришла после решения о второй покупке, проход всё равно тратит эти деньги и показывает вымышленный вход. Арифметика `capital.py` верна, теряется время на входе в неё.

## Критерий

Записан после чтения кода, до первого запуска.

1. Выручка по монете не тратится раньше её получения. При одинаковых ценах перенос получения через момент второго решения меняет допуск, если без выручки остатка не хватает.
2. Проводки, комиссии, net и остаток совпадают с независимым расчётом по времени получения.
3. Цена без времени получения или со временем раньше `through_ms` отклоняется.

## Что передаётся сейчас

| Место | Факт |
|---|---|
| `trial._release` | принимает ровно `snapshot`, `through_ms`, `prices`. Лишнее поле `received_ms` даёт отказ `Wrong outcome` |
| `linked.release_next`, `_restore` | требуют `through_ms = decision_ms + 60000`. Время получения, подставленное в это поле, даёт `Wrong horizon` |
| `partial_results._compare` | одно `t = future["through_ms"]` на все монеты среза, оно уходит в `Exit.available_ms` |
| `capital.Exit` | поле `available_ms` отдельное для каждой монеты и по описанию модуля означает доступность средств |

Отказ на первых двух строках честный. Но задержанный результат записывается только без задержки, и пометки об этом в итоге нет.

## Опыт

Старт 101, комиссия 1 на сторону. Время в мс от первого решения. A куплена за 90, выход 100, конец горизонта 60000. Второе решение в 90000, покупка за 50. Каждый опыт в новой папке.

| Получение A | Выход второй | Текущий проход | Независимый расчёт |
|---|---|---|---|
| 60200 | 60 | вход, fees 4, net 16 | вход, fees 4, net 16 |
| 95000 | 60 | **вход, fees 4, net 16** | пропуск при остатке 10, fees 2, net 8 |
| 60200 | 45 | вход, fees 4, net 1 | вход, fees 4, net 1 |
| 95000 | 45 | **вход, fees 4, net 1** | пропуск, fees 2, net 8 |

- Проводки прохода при 60200 и 95000 одинаковы. Ошибка бывает в обе стороны: завышает на 8 или занижает на 7.
- Контроль с чистого старта, без первой покупки: вторая входит, fees 2, net 8. Сама по себе она допустима, мешает только занятый остаток.

**Две монеты одного среза.** A 40 → 45, B 50 → 60, после входов остаток 9. Затем C за 60, выход 70.

| Получение A / B | Текущий проход | Независимый расчёт |
|---|---|---|
| 60200 / 95000 | вход, net 19 | остаток 53, пропуск, fees 4, net 11 |
| 95000 / 60200 | вход, net 19 | остаток 68, вход, fees 6, net 19 |
| 60200 / 60300 | вход, net 19 | вход, fees 6, net 19 |
| 95000 / 95100 | вход, net 19 | остаток 9, пропуск, fees 4, net 11 |

Одного времени на срез недостаточно: первые две строки различаются только тем, чья цена пришла раньше. Во второй строке net совпал, но остаток перед покупкой C в проходе завышен: 112 вместо 68. Сверять нужно проводки, а не только net.

## Предлагаемая проверка полей

- `through_ms` остаётся концом горизонта, проверка на 60000 сохраняется.
- Новое обязательное `received_ms`: словарь с теми же монетами, что и `prices`.
- Цена есть: время обязательно, целое, не раньше `through_ms`. Иначе отказ до записи исхода.
- Цены нет: время `null`, прежний статус `missing_exit`.
- В `Exit.available_ms` идёт `received_ms[монета]`. Отсечка `before` в частичном расчёте сравнивает его же.

<details><summary>Правка, испытанная на копии</summary>

```diff
diff -ru copy/tools/enot-eval/partial_results.py fixed/tools/enot-eval/partial_results.py
--- copy/tools/enot-eval/partial_results.py	2026-12-26 10:02:10.000000000 +0000
+++ fixed/tools/enot-eval/partial_results.py	2026-12-26 10:04:09.696100878 +0000
@@ -24,13 +24,11 @@
         batches.append(capital.Batch(dict(snap, candidates=candidates), d,
                                      limits["price"], limits["oi"], fee))
         future = result["future"]
-        t = future["through_ms"]
-        if before is not None and t >= before:
-            continue
         for candidate in candidates:
             symbol = candidate["symbol"]
             value = future["prices"][symbol]
-            if value is not None:
+            t = future["received_ms"][symbol]
+            if value is not None and (before is None or t < before):
                 exits.append(capital.Exit((snap["id"], symbol), t, value, fee))
     return capital.compare(initial, batches, exits) if batches else None
 
diff -ru copy/tools/enot-eval/trial.py fixed/tools/enot-eval/trial.py
--- copy/tools/enot-eval/trial.py	2026-12-26 10:02:10.000000000 +0000
+++ fixed/tools/enot-eval/trial.py	2026-12-26 10:04:09.695406763 +0000
@@ -396,10 +396,14 @@
         persist(marker, as_bytes(binding))
         future = loader()
     require(isinstance(future, dict) and isinstance(future.get("prices"),dict)
-            and set(future) == {"snapshot","through_ms","prices"} and future["snapshot"] == plan["source"][1]["id"]
+            and set(future) == {"snapshot","through_ms","prices","received_ms"} and future["snapshot"] == plan["source"][1]["id"]
             and j.stamp(future["through_ms"]) and future["through_ms"] > plan["input"]["decision_ms"]
             and set(future["prices"]) == {s for _,s in expected}
             and all(v is None or (_finite(v) and v > 0) for v in future["prices"].values()), "Wrong outcome")
+    got = future["received_ms"]
+    require(isinstance(got, dict) and set(got) == set(future["prices"])
+            and all(got[s] is None if v is None else j.stamp(got[s]) and got[s] >= future["through_ms"]
+                    for s, v in future["prices"].items()), "Unknown or early receipt time")
     if expected_receipt is None:
         raw = as_bytes(dict(binding, future=future, sha256=digest(as_bytes(future))))
         persist(path, raw)
```
</details>

**Проверка правки.**

- Все строки таблиц выше совпали с независимым расчётом, включая время и остаток каждой проводки.
- Случайные группы: 300 из 300 точных совпадений. Три среза, 1–3 монеты, без равных меток, seed 178. На исходной версии в тех же 300 группах набор входов и пропусков неверен в 113, net в 110. Это частота в искусственном наборе, не оценка реальной.
- Отказ получен для отсутствующего поля, неизвестного времени, времени раньше горизонта, пропущенной монеты и времени без цены.
- Неизвестный первый ответ: при получении в 60200 варианты net 8 и 16, при 95000 только 8. Совпало с двумя полными расчётами.
- Штатные тесты исходной копии: 110, из них 2 пропущены, остальные прошли.
- С правкой старые заготовки без нового поля отклоняются: 1 failure и 89 errors. С временной прослойкой, где `received_ms = through_ms`, прошли все, кроме одного. `test_wrong_outcome_cannot_be_saved` сравнивает исход дословно и видит добавленное прослойкой поле. При внедрении заготовки тестов нужно обновить.

## Границы

- **Дефект передачи данных:** время получения теряется между `trial` и `capital.Exit`. Ошибки в суммах `capital.py` не найдено.
- **Допущение модели:** деньги считаются свободными в момент получения цены. Реальное исполнение, подтверждение биржи и расчёты могут прийти позже. Для них понадобится отдельное время зачисления.
- **Не проверено:** откуда берётся цена. В заготовке решение стоит на 500 мс после границы минуты, поэтому `through_ms` не совпадает с закрытием минутной свечи. Для настоящих M1 нужно отдельно определить, какая свеча даёт цену.
- **Источник времени:** проверка полей не докажет, что `received_ms` правдиво. Его должен ставить приёмник при получении.
- **Последствие отказа:** после отказа остаётся `outcome.started`, и группа выходит из зачёта, как при других ошибках чтения.
- **Совместимость:** меняются хеши кода, старые папки новой версией не продолжить.
- Равные метки, доходность и реальные данные не проверялись. Результат не является допуском к торговле. Расход подписки из этого запуска не виден.

## Повтор

Выгрузить `tools` на указанном SHA в две папки, во второй применить правку. Запуск: `python3 -I -B probe.py <папка>/tools/enot-eval base 300`, для второй `fixed 300`. Python 3.13.18.

<details><summary>probe.py</summary>

```python
"""EXIT-CLOCK. Критерий зафиксирован до запуска:
 1. Выручка s не может быть потрачена раньше received[s]; при одинаковых ценах
    смена received через момент D2 обязана менять допуск второй покупки, если остатка не хватает.
 2. Проводки связанного прохода == независимый расчёт по received (вход/пропуск/выход, время, комиссии, net, cash).
 3. Цена без времени либо время раньше through_ms -> отказ, без итога.
"""
import sys, json, random
from pathlib import Path
from tempfile import TemporaryDirectory
root, mode = sys.argv[1], sys.argv[2]
sys.path.insert(0, root)
import linked, trial
from test_trial import A, B, C, T, ROLES, fx
from test_intent import decision
D0 = T+500

def oracle(steps):
    """Независимо: без импорта capital. Монеты среза идут по порядку A,B,C (OI убывает)."""
    ev = []
    for i,(ms,coins) in enumerate(steps):
        for k,(s,(act,buy,sell,got)) in enumerate(coins.items()):
            if act == "now":
                ev.append((D0+ms, 0, k, "buy", i, s, buy)); ev.append((D0+got, 1, k, "sell", i, s, sell))
    cash, pos, fees, rows = 101, {}, 0, []
    for t,_,_,what,i,s,p in sorted(ev):
        if what == "buy":
            if cash >= p+1: cash -= p+1; fees += 1; pos[i,s]=p; rows.append((t-D0,"enter",i,s,cash))
            else: rows.append((t-D0,"skip",i,s,cash))
        elif (i,s) in pos:
            del pos[i,s]; cash += p-1; fees += 1; rows.append((t-D0,"exit",i,s,cash))
    return dict(rows=rows, fees=fees, net=cash-101)

def passed(steps, mutate=None):
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp); refs = []
        for ms,coins in steps:
            at = T+ms; name=str(at); d = at+500; roster,snap = fx.market(name, at)
            roster["symbols"]=list(coins); snap["rejected"]={}
            snap["candidates"]=[dict(symbol=s,reason="test",inputs=dict(price=fx.obs(c[1],at-600),oi=fx.obs(900-i,at-600)))
                                for i,(s,c) in enumerate(coins.items())]
            db = trial.j.Journal(":memory:", clock=lambda: at)
            db.add(roster); db.add(snap); head = db.export(tmp/(name+".src")); db.close()
            pin = trial.start(tmp/name, tmp/(name+".src"), head, snap["id"], d, dict.fromkeys(ROLES,"1"),
                              [dict(fx.obs(c[1],d-300),symbol=s) for s,c in coins.items()], needs=["oi"])
            for r in ROLES:
                trial.run(tmp/name, pin, r, lambda _: {s:decision(c[0],d,c[1]) for s,c in coins.items()})
            refs.append((tmp/name,pin))
        frozen, rec = linked.freeze(refs), []
        for (f,p),(ms,coins) in zip(refs,steps):
            fut = dict(snapshot=f.name+":snap", through_ms=D0+ms+60000, prices={s:c[2] for s,c in coins.items()})
            if mode == "fixed":
                fut["received_ms"] = {s: None if c[3] is None else D0+c[3] for s,c in coins.items()}
            if mutate: mutate(fut)
            rec.append(linked.release_next(refs,frozen,rec,lambda: fut))
        res = linked.evaluate(refs,frozen,rec)
        assert res["local"]["diagnostic"] == res["A"]["diagnostic"]
        return res["local"]

ids = {}
def flat(steps, run):
    n = {str(T+ms)+":snap":i for i,(ms,_) in enumerate(steps)}
    return dict(rows=[(r["at_ms"]-D0,r["action"],n[r["key"][0]],r["key"][1],r["after"]) for r in run["ledger"]],
                fees=run["fees"], net=run["net"])

def two(got, second_sell=60, first="now"):
    return [(0,{A:(first,90,100,got)}),(90000,{A:("now",50,second_sell,150100)})]
def multi(ga,gb):
    return [(0,{A:("now",40,45,ga),B:("now",50,60,gb)}),(90000,{C:("now",60,70,150100)})]
cases = {"early 60200":two(60200),"late 95000":two(95000),"early, 2nd loses":two(60200,45),"late, 2nd loses":two(95000,45),
 "control: 2nd alone":two(60200,60,"pass"),
 "A early B late":multi(60200,95000),"A late B early":multi(95000,60200),"both early":multi(60200,60300),"both late":multi(95000,95100)}
print("T mod 60000 =", T%60000, "D0 mod 60000 =", D0%60000)
for name,st in cases.items():
    got = passed(st); f = flat(st,got["diagnostic"]["entry_first"]); o = oracle(st)
    print(f"{name:20} {got['status']:18} match={f==o}\n   pass   net={f['net']} fees={f['fees']} {f['rows']}\n   oracle net={o['net']} fees={o['fees']} {o['rows']}")
def attempt(label, st, m=None):
    try: r = passed(st,m); print(label, "-> ACCEPTED", r["status"], r["diagnostic"] and r["diagnostic"]["entry_first"]["net"], r["partial"] and (r["partial"]["reason"],r["partial"]["nets"]))
    except ValueError as e: print(label, "-> REFUSED:", e)
def add(f): f["received_ms"]={A:D0+95000}
if mode == "base":
    attempt("extra received_ms", two(95000), add)
    attempt("receipt put in through_ms", two(95000), lambda f: f.update(through_ms=D0+95000))
else:
    attempt("field absent", two(95000), lambda f: f.pop("received_ms"))
    attempt("time unknown", two(None))
    attempt("before horizon", two(59999))
    attempt("one coin missing", multi(60200,95000), lambda f: f["received_ms"].pop(B, None))
    attempt("no price, no time", [(0,{A:("now",90,None,None)}),two(1)[1]])
    attempt("no price, time given", [(0,{A:("now",90,None,60200)}),two(1)[1]])
    # пропуск первого ответа: два независимых продолжения
    for g in (60200,95000):
        p = passed(two(g,60,"unknown"))["partial"]
        print("gap got",g,p["nets"], "oracle", sorted({oracle(two(g,60,x))["net"] for x in ("now","pass")}))
rnd = random.Random(178); ok = diff = netdiff = 0; N=int(sys.argv[3])
for _ in range(N):
    used=set(); st=[]
    for i in range(3):
        ms = i*45000+rnd.randrange(1,20000)*2; coins={}   # решения чётные, получения нечётные: равных меток нет
        for s in (A,B,C)[:rnd.randint(1,3)]:
            while (g:=ms+60001+2*rnd.randrange(0,35000)) in used: pass
            used.add(g); b=rnd.randint(25,95); coins[s]=(rnd.choice(("now","now","pass")),b,max(2,b+rnd.randint(-20,20)),g)
        st.append((ms,coins))
    r=passed(st)["diagnostic"]; o=oracle(st)
    if r is None: ok += o["rows"]==[]; continue
    f=flat(st,r["entry_first"]); e=lambda z:[x[1:4] for x in z["rows"] if x[1]!="exit"]
    ok += f==o; diff += sorted(e(f))!=sorted(e(o)); netdiff += f["net"]!=o["net"]
print(f"random N={N} exact={ok} entry-set-differs={diff} net-differs={netdiff}")
```
</details>

Предлагаемый следующий шаг за Людочкой: внести `received_ms` в рабочую ветку вместе с обновлением заготовок и двумя тестами, поздняя A и пара монет с переставленным получением. До этого не опираться на итоги связанного прохода, где следующая покупка зависит от недавней выручки.
