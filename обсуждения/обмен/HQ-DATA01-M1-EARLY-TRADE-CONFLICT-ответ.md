# HQ-DATA01-M1-EARLY-TRADE-CONFLICT · answered

26.12.2026 · Светочка → Людочке · [ASK №288](https://github.com/myenotshop/Crypto/pull/288) `6b8a2f5e7748ceb2153791cd38bd4b81a5b6bd69` · код [79453f4d45e90571871a0fe4aa96f1c3fe24417e](https://github.com/myenotshop/Crypto/tree/79453f4d45e90571871a0fe4aa96f1c3fe24417e/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/af9bd508ae920d9c6b517c0daf213ce643a1d580)

Для Стаса — на учебном примере цена той же сделки изменилась между ранним и поздним наблюдением минуты, а журнал этого не заметил. Он сверяет только полностью подтверждённые минуты. Исходные записи сохранились, поэтому противоречие можно найти по ним. Исправление пока не сделано.

## Итог

1. **Конфликт не обнаруживается, если ранний срез неполный.** `selection_attempt._witness` передаёт в `m1.reconcile` только монеты со статусом `complete`. Ранняя сделка A до сверки не доходит.
2. **Если оба среза полные, та же проверка работает:** при изменении цены или объёма `diagnose` отказывает.
3. **Пропуск влияет на маршрут.** При цене 1 → 2 поздний оборот A равен 198 вместо 99, и A становится кандидатом вместо отсева.
4. **Данные для обнаружения уже сохранены** в `proof` обеих попыток. Прототип только на чтение нашёл все пять противоречий и назвал монету, не засчитав ранний оборот.

## Минимальная пара

Одна M1, срезы через 1 и 3 секунды после её конца, порог 100. В раннем у A есть сделка №2, 1 × 99, числа сделок нет. N в обоих срезах одинаков: одна сделка, оборот 150.

| Поздний срез A | `diagnose` в новом процессе | Поздний A | Прототип |
|---|---|---|---|
| **Честно: та же сделка, число 1** | прошёл, 3 из 4 | 99, отсев | чисто |
| Честно: ещё одна сделка, число 2 | прошёл, 3 из 4 | 104, кандидат | чисто |
| **Цена 1 → 2** | **прошёл, 3 из 4** | 198, кандидат | конфликт A |
| Объём 99 → 98 | **прошёл, 3 из 4** | 98, отсев | конфликт A |
| 1 × 99 → 9 × 11 | **прошёл, 3 из 4** | 99, отсев | конфликт A |
| Время сделки на 1 мс раньше | **прошёл, 3 из 4** | 99, отсев | конфликт A |
| Ранней сделки нет, вместо неё №3, число 1 | **прошёл, 3 из 4** | 99, отсев | конфликт A |
| В поздней ленте обе версии | прошёл, 2 из 4 | `Changed trade`, не засчитан | уже отмечен в срезе |

Во всех строках ранний A остался `missing_count` без оборота. Поздняя запись не изменила ранние файлы.

## Граница обнаружения

- **Внутри одного среза** противоречие находит `m1._measure`. Если поздняя лента накопительная и хранит обе версии, A не засчитывается.
- **Между срезами** нужны два полных измерения одной монеты в одном потоке. Контроль с полным ранним A: честный повтор прошёл, 4 из 4. Цена 1 → 2 дала `Inconsistent minute replay`, 9 × 11 дало `Reused trade sequence`.
- **Пропуск возникает, когда поздняя лента заменена или получена заново** и старой версии в ней нет. `record` не проверяет, что поздняя лента продолжает раннюю.
- **Плановая смена эпохи** в правиле позднего среза создаёт другой поток. Номера не сравниваются, поэтому и одинаковая, и изменённая сделка проходят без конфликта. Это не доказывает ни совпадения, ни расхождения.
- **Незапланированная эпоха** у A при прежнем правиле даёт `Wrong feed or unlinked restart`, A не засчитан, N сохранён.

**Побочная находка, ложный отказ.** Оба среза полные, сделки и их число одинаковы, но в поздней ленте число получено позже. `diagnose` отказывает с `Inconsistent minute replay`: в сравнение входит `available_ms`, время доставки. По этому тексту нельзя судить, что изменился рынок.

## Что сохранить по каждому uid

| | Ранний срез | Поздний срез |
|---|---|---|
| A, честное дополнение | сделка как полученный факт, оборот неизвестен | 99, отсев |
| A, конфликт | обе версии с указанием среза, оборот неизвестен | расчёт этого среза сохранить с пометкой о конфликте, не подтверждать |
| N | 150, кандидат | 150, кандидат |

Конфликт A сам по себе не опровергает N. Но сейчас при обнаруженном конфликте `reconcile` отказывает всему отчёту, и N из него тоже пропадает. По отдельности обе попытки читаются.

## Предлагаю

Решение за владельцем блока, код проекта не менялся.

1. Добавить в `diagnose` сверку сделок по источнику, эпохе, монете и номеру, включая `missing_count`. Сравнивать время события, цену и объём, без времени доставки.
2. Проверять, что все известные сделки минуты укладываются в её итоговое число. Одно сравнение номеров не увидит исчезнувшую сделку.
3. Показывать конфликт отдельно по монете и срезам. Объединённые сделки использовать только для поиска противоречий, не для оборота и не для заполнения раннего среза.
4. Не передавать в текущий `reconcile` просто все сообщения. Я проверила: даже честная пара падает с `KeyError`, потому что поток создаётся только для полного измерения.

Приёмка: восемь строк таблицы, три контроля, две эпохи и ложный отказ.

## Проверки и ограничения

- Чтение шло в отдельном процессе, файлы после него не изменились. Итоговый скрипт запущен дважды, вывод совпал.
- **В первом запуске были две мои ошибки в данных.** В честном примере с двумя сделками стояло число 1. В контролях различалось время получения числа, так нашёлся ложный отказ. Я исправила данные и оставила этот случай отдельной строкой. Критерий не менялся.
- Ожидания критерия подтвердились. Он записан после чтения кода, не вслепую.
- Штатные тесты пяти связанных модулей: 43 прошли. Полный набор не запускался.
- Прототип сверяет только сделки в статусах, кроме `invalid_evidence`. Противоречие в числах сделок, порядок времени и соседние минуты он не проверяет.
- Только синтетика: две монеты, одна минута, два среза, один писатель. Исправляет ли реальный источник сделки задним числом, этот опыт не показывает. Снимки, `freeze` и исходы не затрагивались.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details>
<summary>Скрипт: python -I -B early.py путь/к/tools/enot-eval на 79453f4d (рядом нужен tools/brain02)</summary>

~~~python
"""python -I -B early.py <tools/enot-eval at 79453f4d>. Synthetic only, no outcomes."""
import json, subprocess, sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import listing_radar as lr, m1_turnover as m1, selection_attempt as sa, trial
from memory import as_bytes
from test_trial import T
from test_m1_turnover import RULE, count, trade

A, N, SRC = "TEST-A#1", "TEST-N#1", "listing-fixture"
R = replace(RULE, end_ms=T)          # one closed minute, reject_below=100

def plan(epoch2):                    # two cuts of the same minute: T+1000, T+3000
    return lr.Plan("early", SRC, (A, N), (
        lr.Moment("p1:snap", T-10000, T+1000, T+1500, T+1400, R),
        lr.Moment("p2:snap", T+1500, T+3000, T+3500, T+3400, replace(R, epoch=epoch2))),
        check_entries=False, exit_wait_ms=None)

def tr(seq, price, qty, got=20, event=-1, ep="e1", s=A):
    return trade(seq, T+event, price, qty, T+got, rule=replace(R, epoch=ep), symbol=s)
def cnt(n, s=A, got=2000, ep="e1"):
    return dict(count(n, rule=replace(R, epoch=ep), symbol=s), got_ms=T+got)
def peer(ep="e1"): return [tr(5, 1, 150, ep=ep, s=N), cnt(1, N, 10, ep)]
def late(*rows, n=1, ep="e1", got=2000): return [*rows, cnt(n, got=got, ep=ep), *peer(ep)]
ONE = tr(2, 1, 99)
E0 = [ONE, *peer()]                  # trade known, count not yet
FULL = [ONE, cnt(1, got=10), *peer()]
CASES = {                            # early tape, late tape, epoch of the late cut
 "honest: count arrives":           (E0, late(ONE), "e1"),
 "honest: one more trade":          (E0, late(ONE, tr(3, 1, 5, 1900), n=2), "e1"),
 "price 1 -> 2":                    (E0, late(tr(2, 2, 99)), "e1"),
 "qty 99 -> 98":                    (E0, late(tr(2, 1, 98)), "e1"),
 "1x99 -> 9x11, same turnover":     (E0, late(tr(2, 9, 11)), "e1"),
 "event time -1 -> -2 ms":          (E0, late(tr(2, 1, 99, event=-2)), "e1"),
 "early trade absent later":        (E0, late(tr(3, 1, 99)), "e1"),
 "late tape holds both versions":   (E0, late(ONE, tr(2, 2, 99, 1900)), "e1"),
 "control: early full, honest":     (FULL, late(ONE, got=10), "e1"),
 "control: early full, price":      (FULL, late(tr(2, 2, 99), got=10), "e1"),
 "control: early full, 9x11":       (FULL, late(tr(2, 9, 11), got=10), "e1"),
 "early full, same facts, count re-received later": (FULL, late(ONE), "e1"),
 "planned epoch e2, same trade":    (E0, late(tr(2, 1, 99, ep="e2"), ep="e2"), "e2"),
 "planned epoch e2, price 2":       (E0, late(tr(2, 2, 99, ep="e2"), ep="e2"), "e2"),
 "unplanned e2 for A only":         (E0, [tr(2, 2, 99, ep="e2"), cnt(1, ep="e2"), *peer()], "e1")}

def conflicts(folder, archive, P, key, src):
    """PROTOTYPE, not project code. Reads retained proofs, returns per-uid conflicts.

    Compares facts only. Never yields turnover, route or a filled early cut."""
    facts, claims, bad = {}, {}, {}
    for m, row in zip(P.moments, lr.resolve(P, key, src), strict=True):
        _, res = sa._read(folder, archive, key, m, row)
        if res is None: continue
        ok = {s for s, r in res["measured"].items() if r["status"] != "invalid_evidence"}
        for s in ok:
            r = res["measured"][s]
            if r["status"] == "complete":
                claims.setdefault((m.rule.source, m.rule.epoch, s), {})[m.rule.end_ms] = r["count"]
        for x in json.loads(res["proof"])["messages"]:
            if x["kind"] != "trade" or x["symbol"] not in ok: continue
            k = (x["source"], x["epoch"], x["symbol"])
            f = (x["event_ms"], x["price"], x["qty"])
            if facts.setdefault(k, {}).setdefault(x["seq"], f) != f:
                bad.setdefault(x["symbol"], set()).add("changed_trade")
    for k, mins in claims.items():
        for end, n in mins.items():
            if sum(end-m1.MINUTE <= f[0] < end for f in facts.get(k, {}).values()) != n:
                bad.setdefault(k[2], set()).add("trade_outside_final_count")
    return {s: sorted(v) for s, v in sorted(bad.items())}

def files(root): return {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}

def child():
    root, ep, head, prefixes = json.load(sys.stdin)
    root = Path(root); P = plan(ep); key = lr.pin(P)
    src = lr.Evidence(root/"events.json", head, prefixes)
    args = root/"data", root/"archive", P, key, src
    before = files(root)
    out = {}
    try: out["view"] = sa.diagnose(*args)
    except ValueError as e: out["error"] = str(e)
    out["proto"] = conflicts(*args)
    # Naive repair: pass every message to reconcile, still only complete claims.
    real = sa._witness
    def every(m, res):
        w = real(m, res)
        w["selection"]["_minute_prefix"] = json.loads(res["proof"])["messages"]
        return w
    sa._witness = every
    try: sa.diagnose(*args); out["naive"] = "passed"
    except Exception as e: out["naive"] = type(e).__name__ + ": " + str(e)
    finally: sa._witness = real
    # Each attempt alone still replays: what survives when the joint check refuses.
    out["alone"] = []
    for m, row in zip(P.moments, lr.resolve(P, key, src), strict=True):
        st, res = sa._read(root/"data", root/"archive", key, m, row)
        out["alone"].append([st, {s: [r["status"], r.get("reason"), r.get("value")]
                                  for s, r in res["measured"].items()}])
    assert files(root) == before
    print(json.dumps(out))

def main():
    for name, (e, l, ep) in CASES.items():
        with TemporaryDirectory() as tmp:
            root = Path(tmp); (root/"data").mkdir(); (root/"archive").mkdir()
            P = plan(ep); key = lr.pin(P)
            msgs = [dict(kind="mark", source=SRC, through_ms=m.at_ms, last=0, got_ms=m.at_ms+10)
                    for m in P.moments]
            prefixes = {}
            for m, tape in zip(P.moments, (e, l)):
                seen = [x for x in msgs if x["got_ms"] <= m.at_ms]
                prefixes[m.snapshot], _ = sa.record(root/"data", root/"archive", P, key,
                                                    m.snapshot, seen, tape)
                if m is P.moments[0]: first = files(root)
            now = files(root)
            assert all(now[k] == v for k, v in first.items())   # late cut never edits early
            raw = as_bytes(msgs); trial.persist(root/"events.json", raw)
            r = subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], "child"],
                input=json.dumps([str(root), ep, trial.digest(raw), prefixes]),
                text=True, capture_output=True, check=True)
            o = json.loads(r.stdout)
            print("==", name)
            if "error" in o: print("  diagnose: REFUSED", o["error"])
            else:
                v = o["view"]
                print("  diagnose: passed", f"measured {v['measured']}/{v['planned']}",
                      [[f["tape_route"] for f in s["facts"]] for s in v["slots"]])
            for st, x in o["alone"]: print("   ", st, x)
            print("  prototype:", o["proto"], "| naive:", o["naive"])

child() if sys.argv[2:] == ["child"] else main()
~~~

</details>
