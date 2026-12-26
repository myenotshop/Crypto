# HQ-ENOT-01-TIE-CAPACITY · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №198](https://github.com/myenotshop/Crypto/pull/198), запрос `6b1d6bda5805984084b47378f7467d87a39d7da9`. Проверена изолированная копия `tools` на `412c1d5eaa509052e5319b42281c5f769788b688`. Только синтетика, код проекта не менялся.

**Вывод: да, риск превышения виден до первого раскрытия.** Достаточно закрытых решений и допустимого окна поступления выхода. Но статус «точно» возможен только у ленты с конечным ожиданием. У `supplied` и M1 верхней границы поступления нет, поэтому там бывает только «возможно» или «исключено».

Сейчас проверки нет. Все 10 исходов раскрываются, 10 квитанций выдаются, и только потом `evaluate` отказывает. Повтор в новом процессе даёт тот же отказ.

## Критерий

Отправлен до опытов: [коммит](https://github.com/myenotshop/Crypto/blob/2b9b3e698fb0db249b93b4b0b87727b1086765ea/обсуждения/обмен/HQ-ENOT-01-TIE-CAPACITY-ответ.md). Код я к тому времени прочитала, поэтому он не слепой. Все семь ожиданий сбылись, критерий не менялся.

Для каждой роли взять карточки, которые войдут в расчёт: `now` и пробелы, допускающие вход. Выход карточки i может поступить в окне [Di + 60000, Di + 60000 + w]. У ленты w = `tape_wait_ms`, у остальных режимов w не ограничено.

- **max** — сколько разных последующих моментов D можно занять выходами, если каждый выход занимает один момент внутри своего окна (наибольшее паросочетание).
- **min** — сколько моментов D придётся занять, даже если выходы по возможности попадают в свободные миллисекунды.

| Статус | Условие |
|---|---|
| **исключено** | max ≤ 8 |
| **точно** | min > 8, при условии что все цены выхода поступят |
| **возможно** | остальное |

**Почему у `supplied` и M1 нет «точно».** Договор требует только поступления не раньше Di + 60000. Любой список решений допускает времена позже последнего D, а тогда совпадений ноль.

## Опыт: один список, разные времена

10 последовательных снимков через 60000 мс, D разные, одна роль, цена 60, остаток 101, комиссия 1 с каждой стороны. Во всех строках 10 вызовов загрузчика и 10 квитанций, кроме контроля из 9 снимков, где их по 9.

| Режим | Статус заранее | Поступление на границе | Сдвиг +1 мс |
|---|---|---|---|
| `supplied` | возможно (0…9) | 9 совпадений, отказ | расчёт, 1 путь, +15 |
| M1 | возможно (0…9) | 9 совпадений, отказ | расчёт, 1 путь, +15 |
| Лента, w = 1 | возможно (0…9) | 9 совпадений, отказ | расчёт, 1 путь, +15 |
| Лента, w = 0 | **точно** (9…9) | 9 совпадений, отказ | вне окна, цен нет: `incomplete`, `missing_exit` |
| Лента, w = 0, шаг 60001 | исключено (0…0) | расчёт, 1 путь, +30 | не проверялся |
| `supplied`, 9 снимков | исключено (0…8) | 8 совпадений, расчёт, 55 путей | не проверялся |

Отказ: `ValueError: More than 8 potential ties`. Загрузчик при повторе не вызывался. Во всех 19 прогонах, включая случаи ниже, новый процесс прочитал сохранённые файлы и дал тот же результат или тот же отказ.

## Число совпадений и число путей — разные пределы

| Контрпример | Совпадений | Путей | Итог |
|---|---:|---:|---|
| **Лишний отказ.** 10 карточек по 200 при остатке 101, ни одного входа | 9 | 1 | отказ по совпадениям |
| **Неверный допуск.** Два снимка по 5 карточек ценой 2, пять выходов в момент второго | 1 | 6⁵ = 7776 | отказ по путям |

Лишний отказ возникает потому, что код считает выходы всех выбранных карточек, даже если позиция не открывалась. Критерий намеренно повторяет это поведение: иначе он допустит список, который код отклонит.

Для путей есть простое достаточное условие. Для каждого выхода взять наибольшее (число входов роли в D + 1) среди достижимых D и перемножить. Если произведение ≤ 4096, превышение путей исключено. Если больше, вывод только «не исключено»: точное число зависит от цен выхода, до раскрытия неизвестных.

## Две ловушки

- **Проверять только Di + 60000 = Dj недостаточно.** При шаге 61000 таких равенств нет, но задержка 1000 мс у `supplied` даёт 9 совпадений и отказ.
- **«Точно» не означает отказ при потерянных ценах.** Лента с w = 0, 10 карточек по 200 и ни одной цены выхода: статус «точно», но расчёт полный, 0. Поэтому условие о поступлении всех цен обязательно.

Если первая карточка роли без разрешения на вход, превышение не вызывает исключения. Счёт становится `incomplete` с причиной `unsupported_scenario`, и границы результата теряются. При +1 мс они есть. Такие списки тоже нужно проверять заранее.

## Проверка критерия

| Серия (зёрна 1 и 2) | Объём | Расхождений |
|---|---:|---:|
| Малые списки, w от 0 до 2, полный перебор времён: min и max равны наблюдаемым | 600 списков, 24 405 наборов времён | 0 |
| Списки по 8–14 снимков, w не ограничено: max и ноль достигаются, отказ кода ровно при max > 8 | 600 списков, 1200 расчётов, 330 отказов | 0 |
| Допуск по путям, включая расчёты выше: отказа по путям нет | 1173 расчёта | 0 |

## Рекомендация

1. Считать оба статуса по каждой роли до `freeze` и повторять при восстановлении, рядом с `_check_snapshot_order`. Вызовов загрузчика до этого быть не должно.
2. «Точно» — отказ до раскрытия.
3. «Возможно» не выдавать за допуск. Если опыт обязан завершиться сравнением, принимать только «исключено» по обоим пределам. Для `supplied` и M1 это не больше 9 моментов решения на роль при шаге от 60000 мс.
4. Конечное ожидание ленты сужает окно, но выбирать его нужно до опыта, а не ради прохождения проверки. Деление списка на части тоже меняет опыт: остаток денег не переходит между частями.

## Ограничения

- Критерий проверен внешней функцией, в проект не встроен. Внешняя функция считает все карточки `now` пригодными, в стенде это нужно брать из правила допуска `_account`.
- «Точно» при min > 8 проверено сквозным опытом только для w = 0. Для w = 1 и 2 min сверен на малых списках.
- При более чем 6 пробелах или невозможном входе код считает только начало до пробела. Там критерий может дать лишнее «возможно». Этот случай не испытывался.
- Предел сочетаний путей между ролями (65 536) не проверялся.
- Как часто совпадения бывают в настоящих данных, опыт не показывает. О рынке и доходности он ничего не говорит.
- Python 3.13.18. Штатные тесты копии: 173, успешно, 2 пропущены. Файлы Python в `enot-eval` и `brain02` сверены с Git по суммам.
- Расход подписки из этого запуска не виден, подтверждения порога 90% нет.

<details><summary>Скрипт для повтора</summary>

Сохранить как `cap.py` вне проекта. `python3 -B cap.py <копия>/tools/enot-eval e2e` — таблицы. С аргументами `random 1 300` и `random 2 300` — случайные серии. Каждая часть занимает около 10 секунд.

~~~python
"""usage: python3 -B cap.py <tools/enot-eval> e2e | random SEED COUNT. Synthetic only."""
import json, subprocess, sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import capital, linked, trial, m1_horizon as m1, tick_horizon as tk
from test_intent import decision
from test_trial import fx, T
H = 60000


def bounds(cards, w):
    """cards: [(D, key)] selected by one role; w: maximum wait or None. -> min, max, path bound"""
    ds = sorted({d for d, _ in cards}); rows = {d: sum(x == d for x, _ in cards) for d in ds}
    def reach(d): return [x for x in ds if x >= d+H and (w is None or x <= d+H+w)]
    owner = {}
    def place(i, seen):
        for x in reach(cards[i][0]):
            if x not in seen:
                seen.add(x)
                if x not in owner or place(owner[x], seen):
                    owner[x] = i; return True
        return False
    hi = sum(place(i, set()) for i in range(len(cards)))
    # Forced: every millisecond of the window is a decision. Greedy stabbing.
    lo, last = 0, -1
    if w is not None:
        for d in ds:   # equal lengths, so right ends are sorted too
            if len(reach(d)) == w+1 and last < d+H:
                lo, last = lo+1, d+H+w
    paths = prod(max((rows[x]+1 for x in reach(d)), default=1) for d, _ in cards)
    return lo, hi, paths, {i: x for x, i in owner.items()}


def verdict(cards, w):
    lo, hi, paths, _ = bounds(cards, w)
    return ("исключено" if hi <= 8 else "точно" if lo > 8 else "возможно",
            "исключено" if paths <= 4096 else "не исключено", lo, hi)


def build(root, groups, step, source, wait, first="now"):
    refs = []
    for i, prices in enumerate(groups):
        d = T + i*step; at = d-500; sid = "s%02d" % i
        syms = ["TEST-%02d" % k for k in range(len(prices))]
        roster, snap = fx.market(sid, at)
        roster["symbols"], snap["rejected"] = syms, {}
        snap["candidates"] = [dict(symbol=s, reason="x", inputs=dict(price=fx.obs(p, at-600),
            oi=fx.obs(900-k, at-600))) for k, (s, p) in enumerate(zip(syms, prices))]
        db = trial.j.Journal(":memory:", clock=lambda: at); db.add(roster); db.add(snap)
        head = db.export(root/(sid+".src")); db.close()
        quotes = [dict(fx.obs(p, d-300), symbol=s) for s, p in zip(syms, prices)]
        pin = trial.start(root/sid, root/(sid+".src"), head, snap["id"], d, {"local": "1"}, quotes,
                          needs=["oi"], outcome_source=source, tape_wait_ms=wait)
        ans = {}
        for s, p in zip(syms, prices):
            ans[s] = decision("now" if i else first, d, p); ans[s]["cancel"]["level"] = max(1, p//2)
        trial.run(root/sid, pin, "local", lambda _: ans)
        refs.append((root/sid, pin))
    return refs


def cards_of(refs):
    out = []
    for f, p in refs:
        plan = trial._plan(f, p)
        out += [(plan["input"]["decision_ms"], (f.name, x["row"]["symbol"])) for x in trial._read(f, p, plan)
                if x["status"] in ("idea", "unspecified")]   # fixture cards are all eligible
    return out


def outcome(plan, source, delay):
    d = plan["input"]["decision_ms"]; h = d+H; sid = plan["source"][1]["id"]
    price = {c["symbol"]: c["inputs"]["price"]["value"]+5 for c in plan["input"]["candidates"]}
    if source == "supplied":
        return dict(snapshot=sid, through_ms=h, prices=price, received_ms=dict.fromkeys(price, h+delay))
    if source == m1.SOURCE:
        return dict(snapshot=sid, bars=[dict(symbol=s, market="synthetic", price_type="trade", open_ms=d,
            close_ms=h-1, closed=True, trades=1, close=v, received_ms=h+delay) for s, v in price.items()])
    # consistent stream over all snapshots: trade number = snapshot number
    n = int(sid[1:3]); step = STEP
    msgs = {}
    for s, v in price.items():
        rows = []
        for k in range(n+1):
            hk = T+k*step+H; st = "synthetic/trade/v1/"+s
            rows += [dict(kind="trade", stream=st, seq=k, event_ms=hk-1, price=v, received_ms=hk-1),
                     dict(kind="mark", stream=st, last_seq=k, through_ms=hk, received_ms=hk+delay)]
        msgs[s] = rows
    return dict(snapshot=sid, messages=msgs)


CHILD = """import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import linked
r,z,q=json.loads(sys.argv[2])
try: a=linked.evaluate([(Path(f),p) for f,p in r],z,q)["local"]; print(json.dumps(a,sort_keys=True))
except ValueError as e: print("ValueError: "+str(e))"""


def case(name, groups, step=H, source="supplied", wait=None, delay=0, first="now"):
    global STEP; STEP = step
    with TemporaryDirectory() as t:
        refs = build(Path(t), groups, step, source, wait, first)
        v = verdict(cards_of(refs), wait if source == tk.SOURCE else None)
        frozen = linked.freeze(refs); rec, calls = [], 0
        for f, p in refs:
            def load():
                nonlocal calls; calls += 1
                return outcome(trial._plan(f, p), source, delay)
            rec.append(linked.release_next(refs, frozen, rec, load))
        try:
            a = linked.evaluate(refs, frozen, rec)["local"]; text = json.dumps(a, sort_keys=True)
            g = a["diagnostic"]
            res = (a["status"], "ties %d paths %d nets %s" % (len(g["tie_ms"]), len(g["runs"]), sorted({r["net"] for r in g["runs"]}))
                   if g else a["partial"]["reason"])
        except ValueError as e:
            text = "ValueError: "+str(e); res = text
        kid = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, sys.argv[1],
              json.dumps(([(str(f), p) for f, p in refs], frozen, rec))], text=True, capture_output=True, check=True).stdout.strip()
        files = sum((f/"outcome.json").exists() for f, _ in refs)
        print(name, "|", *v, "| loader", calls, "receipts", len(rec), "files", files, "|", res, "| restart same", kid == text, flush=True)


def snapb(i, d, n, price):
    c = [dict(symbol="S%02d" % k, reason="x", inputs=dict(price=fx.obs(price, d-1100), oi=fx.obs(900-k, d-1100))) for k in range(n)]
    return capital.Batch(dict(kind="snapshot", id=str(i), mode="fixture", at_ms=d-500, candidates=c), d, 60000, 60000, 1)


def ties(batches, exits):
    return sum(bool(r and s) for _, r, s in capital._timeline(batches, exits))


def rnd(seed, count):
    R = Random(seed); stat = dict(small=0, assignments=0, big=0, reject=0, accept=0, pathsafe=0, lo_pos=0)
    for _ in range(count):                       # exhaustive windows, exact min/max
        w = R.randint(0, 2); n = R.randint(2, 5)
        ds = sorted(R.sample([T+k*H+j for k in range(4) for j in range(4)], n))
        bs = [snapb(i, d, R.randint(1, 2), 40) for i, d in enumerate(ds)]
        cards = [(b.decision_ms, (b.snapshot["id"], c["symbol"])) for b in bs for c in b.snapshot["candidates"]]
        while (w+1)**len(cards) > 250: w -= 1
        lo, hi, _, _ = bounds(cards, w); seen = set()
        for dl in product(range(w+1), repeat=len(cards)):
            seen.add(ties(bs, [capital.Exit(k, d+H+x, 45, 1) for (d, k), x in zip(cards, dl)]))
        assert (min(seen), max(seen)) == (lo, hi), (ds, w, seen, lo, hi)
        stat["small"] += 1; stat["assignments"] += (w+1)**len(cards); stat["lo_pos"] += lo > 0
    for _ in range(count):                       # real refusal; unbounded waits, 1 row per snapshot
        n = R.randint(8, 14); d = T; ds = []
        for _ in range(n):
            ds.append(d); d += R.choice((30000, 60000, 61000, 60001))
        bs = [snapb(i, x, 1, R.choice((20, 60, 200))) for i, x in enumerate(ds)]
        cards = [(b.decision_ms, (b.snapshot["id"], "S00")) for b in bs]
        lo, hi, paths, own = bounds(cards, None)
        for witness in (own, {}):                # reach max; then avoid all by late receipt
            ex = [capital.Exit(k, witness.get(i, ds[-1]+H+1+i), 45, 1) for i, (x, k) in enumerate(cards)]
            assert ties(bs, ex) == (hi if witness else 0)
            try: capital.compare(101, bs, ex); err = ""
            except ValueError as e: err = str(e)
            assert ("potential ties" in err) == (bool(witness) and hi > 8), err
            if paths <= 4096: assert "paths" not in err; stat["pathsafe"] += 1
            stat["reject" if err else "accept"] += 1
        stat["big"] += 1
    for _ in range(count//4):                    # path bound, several rows, random waits
        k = R.randint(2, 4); bs = [snapb(i, T+i*H, R.randint(1, 4), R.choice((2, 5, 20))) for i in range(k)]
        cards = [(b.decision_ms, (b.snapshot["id"], c["symbol"])) for b in bs for c in b.snapshot["candidates"]]
        if bounds(cards, None)[2] > 4096: continue
        ex = [capital.Exit(key, x+H*R.randint(1, 2), R.randint(2, 40), 1) for x, key in cards]
        capital.compare(101, bs, ex); stat["pathsafe"] += 1
    print(seed, stat)


if sys.argv[2] == "random":
    rnd(int(sys.argv[3]), int(sys.argv[4]))
else:
    one = [[60]]
    for src in ("supplied", m1.SOURCE):
        case(src+" 10 +0", one*10, source=src); case(src+" 10 +1", one*10, source=src, delay=1)
    case("supplied 9 +0", one*9)
    case("tape w0 10 +0", one*10, source=tk.SOURCE, wait=0)
    case("tape w0 10 +1", one*10, source=tk.SOURCE, wait=0, delay=1)
    case("tape w1 10 +0", one*10, source=tk.SOURCE, wait=1); case("tape w1 10 +1", one*10, source=tk.SOURCE, wait=1, delay=1)
    case("tape w0 step60001", one*10, step=60001, source=tk.SOURCE, wait=0)
    case("unaffordable 10 +0", [[200]]*10); case("unaffordable 10 +1", [[200]]*10, delay=1)
    case("paths 5x5 +0", [[2]*5]*2); case("paths 5x5 +1", [[2]*5]*2, delay=1)
    case("tape w0 unaffordable, lost", [[200]]*10, source=tk.SOURCE, wait=0, delay=1)
    case("first unspecified +0", one*10, first="legacy"); case("first unspecified +1", one*10, first="legacy", delay=1)
    case("step61000 +0", one*10, step=61000); case("step61000 +1000", one*10, step=61000, delay=1000)
~~~

</details>
