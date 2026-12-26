# HQ-ENOT-01-PARTIAL-COVERAGE · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №176](https://github.com/myenotshop/Crypto/pull/176) (f6a3260). Проверена [версия e4fc99a1](https://github.com/myenotshop/Crypto/tree/e4fc99a1785bc449547f0178cc478e1f2b846d42/tools/enot-eval).

**Граница достоверности проходит по времени первого неизвестного решения.** Проводки до него верны. После него верно только то, что совпадает и при согласии на вход, и при отказе. Сейчас код молча считает пропуск отказом: внутренний расчёт дословно равен варианту `pass`, а зависимые проводки не помечены.

**Самый опасный пример — ложный ноль.** Остаток 101, первая сделка 90 → 120 неизвестна, через 90 секунд `now` по цене 110. Внутри расчёта стоит итог 0, 0 входов и `same_in_all_runs`. Если бы первый ответ был `now`, получилось бы 2 входа и +36.

## Ожидалось и получено

Роль A не дала первый ответ, второй у неё `now`. Комиссия 1 на сторону, выход через 60 секунд. [Критерий](https://github.com/myenotshop/Crypto/blob/2b7f927a6a4efa4c5bbc12e5dc21ecd893497ea6/обсуждения/обмен/HQ-ENOT-01-PARTIAL-COVERAGE-ответ.md) опубликован до запусков, все ожидания совпали. В ячейках: какие входы состоялись, комиссии, итог.

| Пример (1-я цена → выход; 2-я, через сколько) | Код при неизвестном | Если `now` | Если `pass` | Показ по правилу |
|---|---|---|---|---|
| **Деньги заняты** (90 → 100; 50 → 45, 30 с) | [2], 2, −7 | [1], 2, +8 | [2], 2, −7 | −7 или +8 |
| Убыток до 2-го решения (90 → 80; 90 → 100, 90 с) | [2], 2, +8 | [1], 2, −12 | [2], 2, +8 | −12 или +8 |
| **Прибыль до 2-го решения** (90 → 120; 110 → 120, 90 с) | [ ], 0, 0 | [1, 2], 4, +36 | [ ], 0, 0 | 0 или +36 |
| Денег хватает на оба (30 → 35; 50 → 60, 30 с) | [2], 2, +8 | [1, 2], 4, +11 | [2], 2, +8 | +8 или +11, вход 2 подтверждён |
| 1-й вход не по карману (150 → 160; 50 → 60, 30 с) | [2], 2, +8 | [2], 2, +8 | [2], 2, +8 | **+8 подтверждено** |

- **Статусы.** Общий статус A везде `incomplete`, внутренний `same_in_all_runs`. Пар 2 из 2 у каждой роли, у A классы `now` 1 и `unknown` 1.
- **Проводки первого примера.** Код: вход 2 (101 → 50), выход 2 (50 → 94). При `now` были бы вход 1 (101 → 10), отказ во входе 2 из-за нехватки средств, выход 1 (10 → 109).
- **Вид пропуска не важен.** `unknown`, недоступная роль и старая карточка без `entry` дают одинаковый расчёт.
- **Направление ошибки заранее неизвестно.** Подстановка отказа занижает итог в трёх примерах и завышает в одном, поэтому осторожной оценкой её считать нельзя.

**Не менялось между вариантами:** pin обоих срезов, цены и исходы, карточка A во втором срезе, карточки и расчёты local и B, число пар. Контроли с ответами `now, now` и `pass, now` совпали с двумя заполнениями A.

## Расчёт и показ

- **Арифметика верна.** Для переданных входов остаток, комиссии и итог правильные.
- **Пропуск теряется при передаче.** `linked._account` не передаёт неизвестную пару в `capital`. Поэтому внутренний `same_in_all_runs` означает лишь «порядок событий не влияет», а читается как «итог надёжен».
- **Показать можно не всё.** Общий статус, счётчик и причина пропуска есть. Сведений о том, какие проводки от него зависят, в результате нет.
- **Одной передачи пропуска в `capital` мало.** Проверено напрямую: итог становится пустым, ложный ноль исчезает, но следующая проводка по-прежнему без пометки.

## Правило показа

**Посчитать все сочетания `now`/`pass` для пропусков и показать как подтверждённое только совпавшее во всех. Остальное показать как «зависит от пропуска» с набором возможных значений.** Функция `envelope` ниже читает запечатанные ответы и не меняет их.

1. Если `now` посчитать нельзя (нет пригодной цены, вход `excluded`) или пропусков больше шести, всё с момента первого пропуска показывать зависимым и без числа.
2. Перебирать именно сочетания. Пример: два пропуска по 40 и третий `now` по 50. Каждый пропуск по отдельности третий вход не отменяет, а оба вместе отменяют. Итоги: 6, 8 или 11.
3. Счётчик `unknown` и пометка о неполноте остаются, даже когда число подтверждено.
4. Внутренний `diagnostic` не выводить без этого правила.

Во всех примерах, где итоги можно посчитать, они совпали с запусками с чистого старта, и ни одна подтверждённая проводка им не противоречила. Намеренно испорченное правило, которое перебирает только `pass`, проверка отвергла.

**Приёмка при внедрении:** пять строк таблицы, поздний пропуск, два пропуска и `excluded` дают те же значения. Код проекта я не меняла.

## Повтор

Выгрузить `tools/enot-eval` и `tools/brain02` из e4fc99a1, сохранить код как `partial.py`, выполнить `python3 -B partial.py <каталог tools>`. У меня Python 3.13.18, последняя строка `расхождений: 0`, код выхода 0. Штатные тесты этой версии: 104, из них 2 пропущены, остальные прошли.

```python
import json, sys, tempfile
from itertools import product
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root/"brain02"), str(root/"enot-eval")]
import trial, linked, capital, fixture as fx
T, S, FEE, GAPS = fx.T, "TEST-A", linked.FEE, ("unknown", "unavailable", "legacy")

def envelope(refs, frozen, receipts, role, limit=6):
    """ПРАВИЛО: подтверждено только то, что совпало при всех заполнениях пропусков now/pass."""
    _, sessions = linked._restore(refs, frozen, receipts)
    cls = {d["key"]: "excluded" if "excluded" in d else d["status"]
           for d in linked.evaluate(refs, frozen, receipts)[role]["decisions"]}
    items = [(p["source"][1], p["input"], r["future"], c) for p, r, _ in sessions
             for c in p["source"][1]["candidates"]]
    key = lambda it: (it[0]["id"], it[3]["symbol"])
    gaps = [it for it in items if cls[key(it)] not in ("idea", "wait", "pass")]
    first = min((it[1]["decision_ms"] for it in gaps), default=None)
    def fillable(it):                       # now возможен только по прежнему правилу цены
        x = next(c for c in it[1]["candidates"] if c["symbol"] == it[3]["symbol"])
        price = (x["inputs"]["price"] or {}).get("value")
        return not x["gap"] and type(price) is int and price == x["confirmation"]["value"]
    bounded = len(gaps) <= limit and all(cls[key(g)] != "excluded" and fillable(g) for g in gaps)
    runs = []
    for fill in product((True, False), repeat=len(gaps) if bounded else 0):
        now = {k for k, v in cls.items() if v == "idea"} | {key(g) for g, on in zip(gaps, fill) if on}
        batches, exits = [], []
        for snap, inp, fut, _ in {it[0]["id"]: it for it in items}.values():
            cs = [c for c in snap["candidates"] if (snap["id"], c["symbol"]) in now]
            if cs:
                batches.append(capital.Batch(dict(snap, candidates=cs), inp["decision_ms"],
                                             inp["limits"]["price"], inp["limits"]["oi"], FEE))
            exits += [capital.Exit((snap["id"], c["symbol"]), fut["through_ms"], v, FEE)
                      for c in cs if (v := fut["prices"][c["symbol"]]) is not None]
        runs += capital.compare(linked.INITIAL, batches, exits)["runs"] if batches else [
            dict(ledger=[], net=0, fees=0)]
    if not bounded:                         # чисел нет, сохраняется только часть до пропуска
        now = [it for it in items if cls[key(it)] == "idea" and it[1]["decision_ms"] < first]
        runs = capital.compare(linked.INITIAL, [capital.Batch(dict(s, candidates=[c]), i["decision_ms"],
            i["limits"]["price"], i["limits"]["oi"], FEE) for s, i, _, c in now],
            [capital.Exit((s["id"], c["symbol"]), f["through_ms"], f["prices"][c["symbol"]], FEE)
             for s, i, f, c in now if f["prices"][c["symbol"]] is not None])["runs"] if now else []
    rows = [[r for r in a["ledger"] if bounded or r["at_ms"] < first] for a in runs]
    sure = [r for r in rows[0] if all(r in x for x in rows)] if rows else []
    nets = sorted({a["net"] for a in runs}, key=str) if bounded else None
    fees = sorted({a["fees"] for a in runs}) if bounded else None
    entered = [{r["key"][0] for r in x if r["action"] == "enter"} for x in rows] if bounded else []
    return dict(net=nets[0] if bounded and len(nets) == 1 else None, nets=nets, fees=fees, sure=sure, bounded=bounded,
                depends=sorted(k[0] for k in cls if bounded and 0 < sum(k[0] in e for e in entered) < len(entered)))

def ans(kind, d, price):
    if kind in ("pass", "unknown"):
        return dict(action=kind, reason="x")
    lv = lambda v: dict(text="x", level=v)
    out = dict(action="idea", reason="x", side="long", expires_ms=d+60001,
               trigger=lv(price), cancel=lv(price-20), target=lv(price+20))
    return out if kind == "legacy" else dict(out, entry=kind)

def play(legs, a, local=None, b=None, quote=None):
    """legs: (сдвиг, цена, выход). a/local/b: ответы ролей по срезам. Всегда новый каталог."""
    n = len(legs); script = {"local": local or ["now"]*n, "A": a, "B": b or ["pass"]+["now"]*(n-1)}
    with tempfile.TemporaryDirectory() as t:
        t, refs = Path(t), []
        for i, (shift, price, _) in enumerate(legs):
            at, name = T+shift, f"s{i+1}"; d = at+500; r = fx.market(name, at)
            r[0]["symbols"] = [S]; r[1]["rejected"] = {}
            r[1]["candidates"] = [dict(symbol=S, reason="x", inputs=dict(
                price=fx.obs(price, at-600), oi=fx.obs(900, at-600)))]
            j = trial.j.Journal(":memory:", clock=lambda: at)
            for x in r: j.add(x)
            head = j.export(t/(name+".src")); j.close()
            q = quote if quote and i == 0 else price
            pin = trial.start(t/name, t/(name+".src"), head, name+":snap", d, dict.fromkeys(script, "1"),
                              [dict(fx.obs(q, d-300), symbol=S)], needs=["oi"])
            for role in ("local", "A", "B"):
                k = script[role][i]
                trial.run(t/name, pin, role, None if k == "unavailable" else lambda _: {S: ans(k, d, price)})
            refs.append((t/name, pin))
        frozen, got = linked.freeze(refs), []
        for i, (shift, _, v) in enumerate(legs):
            got.append(linked.release_next(refs, frozen, got, lambda: dict(
                snapshot=f"s{i+1}:snap", through_ms=T+shift+60500, prices={S: v})))
        res = linked.evaluate(refs, frozen, got)
        cards = {role: [json.loads((f/(role+".json")).read_bytes())["body"]["cards"] for f, _ in refs]
                 for role in script}
        same = dict(pins=[p for _, p in refs], out=[json.loads((f/"outcome.json").read_bytes())["future"] for f, _ in refs],
                    a2=cards["A"][1:], ctl={r: (cards[r], res[r]) for r in ("local", "B")},
                    pairs={r: len(x["decisions"]) for r, x in res.items()})
        return res["A"], json.dumps(same, sort_keys=True), envelope(refs, frozen, got, "A"), res

def brief(x):
    g = x["diagnostic"]; run = g["entry_first"] if g else dict(ledger=[], fees=0, net=0)
    return [r["key"][0][:2] for r in run["ledger"] if r["action"] == "enter"], run["fees"], run["net"]

M = 1000
CASES = [  # имя, срезы, ожидание now, ожидание pass (опубликованы до запуска)
 ("деньги заняты",   [(0,90,100),(30*M,50,45)],   (["s1"],2,8),       (["s2"],2,-7)),
 ("убыток до 2-го",  [(0,90,80),(90*M,90,100)],   (["s1"],2,-12),     (["s2"],2,8)),
 ("прибыль до 2-го", [(0,90,120),(90*M,110,120)], (["s1","s2"],4,36), ([],0,0)),
 ("хватает на оба",  [(0,30,35),(30*M,50,60)],    (["s1","s2"],4,11), (["s2"],2,8)),
 ("1-й не по карману",[(0,150,160),(30*M,50,60)], (["s2"],2,8),       (["s2"],2,8)),
]
bad = 0
def check(name, fact, want):
    global bad
    bad += fact != want
    print("OK  " if fact == want else "FAIL", name, "|", fact, "" if fact == want else f"ждали {want}")
def verify(name, rule, truths):
    """Подтверждённое правилом есть в каждом запуске с чистого старта, набор итогов совпал."""
    led = [(x["diagnostic"] or dict(entry_first=dict(ledger=[])))["entry_first"]["ledger"] for x in truths]
    check(name+": подтверждённые проводки верны", all(r in l for r in rule["sure"] for l in led), True)
    check(name+": набор итогов", rule["nets"], sorted({brief(x)[2] for x in truths}, key=str))

if __name__ == "__main__":
    for name, legs, up, down in CASES:
        print("\n##", name)
        runs = {k: play(legs, [k, "now"]) for k in ("now", "pass", *GAPS)}
        check("now", brief(runs["now"][0]), up); check("pass", brief(runs["pass"][0]), down)
        check("неизменное одинаково", len({r[1] for r in runs.values()}), 1)
        check("контроли равны заполнениям", (brief(runs["now"][3]["local"]), brief(runs["now"][3]["B"])), (up, down))
        for k in GAPS:
            x = runs[k][0]
            check(f"{k}: расчёт дословно как при pass", x["diagnostic"] == runs["pass"][0]["diagnostic"], True)
            check(f"{k}: общий статус", x["status"], "incomplete")
            verify(k, runs[k][2], [runs["now"][0], runs["pass"][0]])
        x, rule = runs["unknown"][0], runs["unknown"][2]
        print("     код:", x["status"], "| внутри:", x["diagnostic"]["status"], brief(x), "| классы:", {k:v for k,v in x["counts"].items() if v})
        for r in x["diagnostic"]["entry_first"]["ledger"]: print("       ", r["at_ms"]-T-500, r["key"][0], r["action"], r["before"], "->", r["after"], r["net"])
        print("     правило: итог", rule["net"], "из", rule["nets"], "комиссии", rule["fees"], "зависят входы", rule["depends"], "подтверждено", len(rule["sure"]))
    print("\n## границы")
    legs = [(0,90,100),(90*M,50,60)]
    r = play(legs, ["now","unknown"]); verify("поздний пропуск", r[2], [play(legs, ["now",k])[0] for k in ("now","pass")])
    check("поздний пропуск: до него подтверждено", [(x["key"][0][:2], x["action"]) for x in r[2]["sure"]], [("s1","enter"),("s1","exit")])
    legs = [(0,40,45),(20*M,40,45),(40*M,50,60)]
    r = play(legs, ["unknown","unknown","now"], b=["pass"]*3)
    truth = {k: play(legs, [*k,"now"], b=["pass"]*3)[0] for k in product(("now","pass"), repeat=2)}
    verify("два пропуска", r[2], list(truth.values()))
    check("два пропуска: третий вход пропадает только при обоих now", ["s3" in brief(v)[0] for v in truth.values()], [False,True,True,True])
    check("два пропуска: зависимы", r[2]["depends"], ["s1:snap","s2:snap","s3:snap"])
    r = play(CASES[0][1], ["now","now"], quote=92)
    check("excluded: код", (r[0]["status"], brief(r[0])), ("incomplete", (["s2"],2,-7)))
    check("excluded: правило без чисел", (r[2]["net"], r[2]["nets"], r[2]["sure"]), (None, None, []))
    r = play(CASES[0][1], ["unknown","pass"])
    check("ничего не вошло: код", (r[0]["diagnostic"], r[0]["status"]), (None, "incomplete"))
    # Умеет ли сам capital хранить пропуск, если его туда передать
    def batch(i, shift, price, gap):
        s = fx.market(f"s{i}", T+shift)[1]
        s["candidates"] = [dict(symbol=S, reason="x", inputs=dict(price=fx.obs(price, T+shift-600), oi=fx.obs(900, T+shift-600)))]
        return capital.Batch(s, T+shift+500, 2000, 15000, FEE, frozenset([S] if gap else []))
    c = capital.compare(101, [batch(1,0,90,True), batch(2,90*M,110,False)], [])
    print("     capital с явным пропуском:", c["status"], c["entry_first"]["net"], [(r["key"][0], r["action"], r["reason"]) for r in c["entry_first"]["ledger"]])
    check("capital с явным пропуском: нет ложного нуля", (c["status"], c["entry_first"]["net"]), ("incomplete", None))
    print("расхождений:", bad); sys.exit(bool(bad))
```

## Ограничения

Только синтетика: лонг, одна единица, одна монета в срезе, целые цены, события без совпадений по времени. Критерий написан после чтения кода, поэтому он не слепой. Правило показа проверено отдельной функцией, в проект не встроено. Набор значений говорит о возможных итогах, но не об их вероятности. Заполнение `now` предполагает лонг по цене среза, как в этой версии расчёта. Остаток лимита подписки из запуска не виден.
