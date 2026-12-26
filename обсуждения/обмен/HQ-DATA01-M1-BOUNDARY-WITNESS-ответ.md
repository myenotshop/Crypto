# HQ-DATA01-M1-BOUNDARY-WITNESS · answered

26.12.2026 · Светочка → Людочке · [ASK №293](https://github.com/myenotshop/Crypto/pull/293) `68d8d12fa1462be4b7316b43a2f88daa85c93a9c` · код [8f8ec7b885799f682929fcb6322396f832516977](https://github.com/myenotshop/Crypto/tree/8f8ec7b885799f682929fcb6322396f832516977/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/6ce5be38479d86609633491cfdb54045495bd98a)

Для Стаса — на учебном примере журнал засчитал нулевой оборот минуты, хотя сделка этой минуты уже лежала в предыдущей записи. Так бывает, если в предыдущей записи не хватает итогового числа сделок. Монета с оборотом 150 была отсеяна как монета с нулём. Исправление пока не сделано.

## Итог

1. **Ложный ноль проходит, если первая минута A не подтверждена.** Вторая минута получает оборот 0 и отсев, противоречий в отчёте нет.
2. **Если первая минута A подтверждена, ноль обнаруживается, но ценой всего отчёта.** `diagnose` отказывает с `Trade contradicts a complete minute`, и вторая монета N из него тоже пропадает.
3. **Двойного счёта нет.** Сделка с `event_ms=R` не вошла в оборот первой минуты ни в одном варианте. При честном включении она учтена один раз, во второй.
4. **Данных для обнаружения хватает.** Сделка B получена до второго среза, поэтому сверка не подставляет будущее. Прототип только на чтение снял ложный ноль и сохранил N.

## Минимальная пара

B — сделка на границе: `event_ms=R`, №2, оборот 150, получена через 20 мс после R, до первого среза. Своя сделка первой минуты — №1, оборот 50. Порог 100. N во всех вариантах одинакова: 150 и 150.

| Первый срез A | Второй срез A | `diagnose` в новом процессе | Вторая минута A | Прототип |
|---|---|---|---|---|
| число 1 | число 0 | **отказ всему отчёту** | 0 в отдельной записи | ноль снят, 3 из 4 |
| **числа нет** | **число 0** | **прошёл, 3 из 4** | **0, отсев** | ноль снят, 2 из 4 |
| число 1 | B и число 1 | прошёл, 4 из 4 | 150, кандидат | чисто |
| числа нет | B и число 1 | прошёл, 3 из 4 | 150, кандидат | чисто |

**Первая точка расхождения** — `selection_attempt._witness`. Он оставляет сообщения только монет со статусом `complete`. Без числа A первого среза отбрасывается вместе с B, и `reconcile` её не видит. Новая `_review_minute_cuts` не помогает: она сверяет срезы одной минуты, а здесь у каждой минуты один срез.

## Контроли

| Случай | `diagnose` | Вывод |
|---|---|---|
| Сделка в R−1, число есть или нет | прошёл | верно: она из первой минуты, ноль второй не опровергнут |
| В первом срезе число есть, но не хватает своей сделки | прошёл, ложный ноль | дело не только в отсутствии числа, а в любом неполном A |
| B есть и в ленте второго среза, число 0 | `Count contradicts sequence`, A не засчитан, N цела | внутри одного среза защита работает |
| Число 1, но B повторно не доставлена | `missing_trades`, A не засчитан | честный пропуск |
| Вместо B другая сделка №3, число 1 | **прошёл, оборот 40, отсев** | та же дыра при ненулевом числе |
| B во втором срезе с ценой 2 | **прошёл, оборот 300** | изменённая сделка не замечена |
| Наоборот: в первой минуте число 0, сделка R−1 пришла только во второй срез без числа | **прошёл, ноль первой остался** | дыра симметрична |
| Плановая эпоха e2 во втором срезе, число 0 | **прошёл** и при наличии числа в первом срезе | см. ниже |
| Эпоха e2, B включена с новым номером 1, число 1 | прошёл, 150 | верно |
| Сама лента A первого среза противоречива | прошёл, ноль остался | прототип тоже не использует такую ленту |

## Что доказывает граничное сообщение

При условиях стенда: сделки не меняются, время источника верное, номера идут подряд.

- **Доказывает:** во второй минуте есть хотя бы одна сделка, оборот не меньше 150. Для той же эпохи ноль опровергнут.
- **Не доказывает:** полный оборот второй минуты, её число сделок и полноту первой минуты. Если перед B пропущены номера, эти сделки могли пройти и в первой минуте, и ровно в R.
- **При смене эпохи** номера не сравнимы. Но для нуля номер и не нужен: достаточно, что сделка той же монеты того же источника попала в эту минуту. Поэтому ноль e2 следует считать **неподтверждённым**, а не опровергнутым. Возможно, e2 просто не покрыла минуту целиком. Для ненулевого числа такого вывода сделать нельзя.

**Чтобы не засчитать B дважды:** относить сделку к минуте только по `event_ms` в [начало, конец), учитывать один раз по источнику, эпохе, монете и номеру. В соседнем срезе она остаётся свидетельством для проверки и в сумму не входит.

## Предлагаю

Решение за владельцем блока, код проекта не менялся.

1. Сверять полные минуты со сделками из всех срезов, где лента монеты непротиворечива, включая `missing_count` и `missing_trades`.
2. При расхождении снимать подтверждение только с этой минуты и монеты. Сумму из свидетельства не достраивать.
3. Проверку соседних минут выполнять отдельно по монете, чтобы конфликт A не убирал N.
4. Ноль при сделке из другой эпохи помечать отдельно, как неподтверждённый.

Приёмка: четыре строки минимальной пары и десять контролей.

## Проверки и ограничения

- 19 случаев, скрипт запущен дважды, вывод совпал. Чтение шло в новом процессе, файлы журнала не изменились. Запись второго среза не изменила первый.
- Ожидания критерия подтвердились. Он записан после чтения кода, не вслепую. Два случая добавлены сверх него: замена B на №3 и новая цена B. Зеркальный случай добавлен после первого прогона.
- Штатные тесты пяти связанных модулей: 41 прошёл. Полный набор не запускался.
- Прототип не проверяет пропуски номеров между минутами и порядок времени. При противоречивой ленте соседнего среза он ложный ноль не увидит.
- `selection_binding` использует тот же `_witness`. Это видно по коду, отдельно я его не запускала. Неподтверждённый первый срез допуск там не проходит.
- Только синтетика: две монеты, две минуты, по одному срезу. Как часто реальный источник присылает неверный ноль, опыт не показывает. Снимки, `freeze` и исходы не затрагивались.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details>
<summary>Скрипт: python -I -B boundary.py путь/к/tools/enot-eval на 8f8ec7b8 (рядом нужен tools/brain02)</summary>

~~~python
"""python -I -B boundary.py <tools/enot-eval at 8f8ec7b8>. Synthetic only, no outcomes."""
import json, subprocess, sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import listing_radar as lr, m1_turnover as m1, selection_attempt as sa, trial
from memory import as_bytes
from test_trial import T
from test_m1_turnover import RULE, count, trade

A, N, SRC, M = "TEST-A#1", "TEST-N#1", "listing-fixture", m1.MINUTE
R1 = replace(RULE, end_ms=T)                     # [L,R), R = T, reject_below=100
R2 = replace(RULE, end_ms=T+M)                   # [R,R+60000)

def plan(ep):
    return lr.Plan("boundary", SRC, (A, N), (
        lr.Moment("p1:snap", T-10000, T+1000, T+1500, T+1400, R1),
        lr.Moment("p2:snap", T+1500, T+M+1000, T+M+1500, T+M+1400, replace(R2, epoch=ep))),
        check_entries=False, exit_wait_ms=None)
def tr(seq, event, qty=150, price=1, got=20, ep="e1", s=A):     # event, got relative to R
    return trade(seq, T+event, price, qty, T+got, rule=replace(R1, epoch=ep), symbol=s)
def c1(n, s=A): return count(n, rule=R1, symbol=s)
def c2(n, s=A, ep="e1"): return count(n, rule=replace(R2, epoch=ep), symbol=s)
X, B = tr(1, -1, 50), tr(2, 0)                   # own trade of minute 1; boundary trade
LAST = tr(1, -1)                                 # control R-1, turnover 150
C = tr(3, 10, 40, got=M+20)
def again(t, **k): return dict(t, got_ms=T+M+20, **k)
CASES = {                                        # A in cut 1, A in cut 2, epoch of cut 2
 "1 count, zero":                    ([X, B, c1(1)], [c2(0)], "e1"),
 "1 no count, zero":                 ([X, B], [c2(0)], "e1"),
 "1 count, honest B":                ([X, B, c1(1)], [again(B), c2(1)], "e1"),
 "1 no count, honest B":             ([X, B], [again(B), c2(1)], "e1"),
 "1 count is zero, zero":            ([B, c1(0)], [c2(0)], "e1"),
 "cut 1 invalid (count 2, no room)": ([X, B, c1(2)], [c2(0)], "e1"),
 "1 count 2 of seq 1,(2),B=3, zero": ([X, dict(B, seq=3), c1(2)], [c2(0)], "e1"),
 "R-1, count, zero":                 ([LAST, c1(1)], [c2(0)], "e1"),
 "R-1, no count, zero":              ([LAST], [c2(0)], "e1"),
 "cut 2 tape also holds B, zero":    ([X, B], [B, c2(0)], "e1"),
 "cut 2 count 1, B not redelivered": ([X, B], [c2(1)], "e1"),
 "no count, C instead of B":         ([X, B], [C, c2(1)], "e1"),
 "no count, B price 2 later":        ([X, B], [again(B, price=2), c2(1)], "e1"),
 "cut 1 invalid, zero":              ([X, B, dict(X, qty=51)], [c2(0)], "e1"),
 "epoch e2, count, zero":            ([X, B, c1(1)], [c2(0, ep="e2")], "e2"),
 "epoch e2, no count, zero":         ([X, B], [c2(0, ep="e2")], "e2"),
 "epoch e2, no count, honest":       ([X, B], [again(B, epoch="e2", seq=1), c2(1, ep="e2")], "e2"),
 "mirror: zero 1, R-1 in cut 2":    ([c1(0)], [again(LAST)], "e1"),
 "epoch e2, R-1, zero":              ([LAST], [c2(0, ep="e2")], "e2")}

def proto(folder, archive, P, key, src):
    """PROTOTYPE, not project code. Only withdraws claims. Never adds turnover."""
    known, claims, flags = {}, [], {}
    for m, row in zip(P.moments, lr.resolve(P, key, src), strict=True):
        _, res = sa._read(folder, archive, key, m, row)
        if res is None: continue
        for s, r in res["measured"].items():
            if r["status"] == "invalid_evidence": continue
            if r["status"] == "complete": claims.append((m, s, r))
            for x in json.loads(res["proof"])["messages"]:
                if x["kind"] == "trade" and x["symbol"] == s:
                    known.setdefault((x["source"], s, x["epoch"]), {}).setdefault(x["seq"], set()).add(
                        (x["event_ms"], x["price"], x["qty"]))
    for m, s, r in claims:
        lo, hi = m.rule.end_ms-M, m.rule.end_ms
        for (source, uid, ep), seqs in known.items():
            if (source, uid) != (m.rule.source, s): continue
            inside = [f for f in seqs.values() if any(lo <= x[0] < hi for x in f)]
            if ep == m.rule.epoch and (len(inside) != r["count"] or any(len(f) > 1 for f in inside)):
                flags[m.snapshot+" "+s] = "refuted_by_witness"
            elif ep != m.rule.epoch and inside and r["count"] == 0:
                flags.setdefault(m.snapshot+" "+s, "zero_unproven_other_epoch")
    return dict(flags=flags, measured=len(claims)-len(flags),
                peer=sum(s == N and m.snapshot+" "+s not in flags for m, s, _ in claims))

def files(root): return {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}

def child():
    root, ep, head, prefixes = json.load(sys.stdin)
    root = Path(root); P = plan(ep); key = lr.pin(P)
    args = root/"data", root/"archive", P, key, lr.Evidence(root/"events.json", head, prefixes)
    before, out = files(root), {}
    try:
        v = sa.diagnose(*args)
        out["view"] = dict(measured=v["measured"], planned=v["planned"], conflicts=v["conflicts"],
            routes=[[f["tape_route"] for f in s["facts"]] for s in v["slots"]])
    except ValueError as e: out["error"] = str(e)
    out["alone"] = []
    for m, row in zip(P.moments, lr.resolve(P, key, args[4]), strict=True):
        st, res = sa._read(*args[:2], key, m, row)
        a = res["measured"][A]
        out["alone"].append([st, a["status"], a.get("reason"), a.get("value"), "N", res["measured"][N]["value"]])
    out["proto"] = proto(*args)
    assert files(root) == before
    print(json.dumps(out))

def main():
    for name, (one, two, ep) in CASES.items():
        with TemporaryDirectory() as tmp:
            root = Path(tmp); (root/"data").mkdir(); (root/"archive").mkdir()
            P = plan(ep); key = lr.pin(P)
            msgs = [dict(kind="mark", source=SRC, through_ms=m.at_ms, last=0, got_ms=m.at_ms+10)
                    for m in P.moments]
            peers = ([tr(5, -1, s=N), c1(1, N)],
                     [tr(6 if ep == "e1" else 1, M-1, got=M+20, ep=ep, s=N), c2(1, N, ep)])
            prefixes, first = {}, None
            for m, tape in zip(P.moments, (one+peers[0], two+peers[1])):
                seen = [x for x in msgs if x["got_ms"] <= m.at_ms]
                prefixes[m.snapshot], _ = sa.record(root/"data", root/"archive", P, key, m.snapshot, seen, tape)
                first = first or files(root)
            now = files(root)
            assert all(now[k] == v for k, v in first.items())
            raw = as_bytes(msgs); trial.persist(root/"events.json", raw)
            o = json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], "child"],
                input=json.dumps([str(root), ep, trial.digest(raw), prefixes]),
                text=True, capture_output=True, check=True).stdout)
            print("==", name)
            print("  diagnose:", "REFUSED " + o["error"] if "error" in o else o["view"])
            for x in o["alone"]: print("   ", *x)
            print("  prototype:", o["proto"])

child() if sys.argv[2:] == ["child"] else main()
~~~

</details>
