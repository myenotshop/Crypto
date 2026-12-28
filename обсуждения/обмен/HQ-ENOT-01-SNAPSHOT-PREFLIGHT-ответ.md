# HQ-ENOT-01-SNAPSHOT-PREFLIGHT · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №190](https://github.com/myenotshop/Crypto/pull/190), запрос `1738ac86ab73010410b6a10e55bea0d24f1b43f0`. Проверена изолированная копия `tools` на `fa62c0302b302193fd040d9c0e533d92e94ab0a1`. Только синтетика, код проекта не менялся.

**Вывод: дефект подтверждён.** Одна роль может разрешить входы из двух снимков одной миллисекунды, пройти `freeze` и открыть оба исхода. Только потом `evaluate` отказывает: `Need explicit snapshot sequence`. Всё нужное для отказа известно до первого вызова загрузчика. Проверку надо ставить в начало `freeze`, до записи `cohort.json`.

## Критерий

Отправлен до опытов: [e6eaf25](https://github.com/myenotshop/Crypto/blob/e6eaf254a454594055396babfe8fb75c597f4d57/обсуждения/обмен/HQ-ENOT-01-SNAPSHOT-PREFLIGHT-ответ.md). Код я к тому времени прочитала, поэтому он не слепой. Ожидания по трём основным случаям сбылись.

## Опыт

Два снимка, остаток 101, комиссия 1 с каждой стороны. Первый: A 60→90, второй: B 60→50 (вход → выход). Денег хватает на один вход.

| Случай | `freeze` | Вызовов загрузчика | Итог `evaluate` |
|---|---|---:|---|
| **Одна роль, оба входа, время одно** | проходит | **2** | `ValueError: Need explicit snapshot sequence` |
| Разные роли, время одно | проходит | 2 | расчёт полный: local +28, A −12 |
| Одна роль, второй снимок на 1 мс позже | проходит | 2 | расчёт полный: +28 |
| Одна роль, первый снимок на 1 мс позже | проходит | 2 | расчёт полный: −12 |
| Одна роль, время одно, денег хватает на оба входа (A 30→40, B 30→45) | проходит | 2 | та же ошибка, хотя оба порядка дают +21 |
| Одна роль, время одно, во втором ответе не указано, входить ли сразу | проходит | 2 | ошибки нет: `incomplete`, `unsupported_scenario` |

Повторный вызов и чтение из нового процесса во всех случаях дали то же самое.

**Почему порядок нельзя выбрать потом.** В первом случае порядок «первый, второй» даёт +28, обратный −12. После раскрытия выбор порядка равен выбору результата.

**Ошибка одной роли закрывает расчёт всем.** `evaluate` не отдаёт ни одного счёта. При этом `compare_pair` для A и B на той же группе завершается, то есть часть результатов остаётся доступной.

## Что записано на диск

Число папок из двух, в которых есть файл. Одинаково для всех случаев таблицы.

| Момент | `cohort.json` | `seal.json`, `brain.jsonl` | `outcome.started`, `outcome.json` | Квитанции исхода |
|---|---:|---:|---:|---:|
| До `freeze` | 0 | 0 | 0 | 0 |
| После `freeze`, до загрузчика | **2** | 0 | 0 | 0 |
| После двух раскрытий, до и после отказа | 2 | 2 | 2 | 2 |

**Возможность повтора теряется в два шага.**

1. **Уже после `freeze`.** Исходы закрыты, но группу в этих папках не изменить: другой состав или порядок ссылок даёт `Cannot replace a sealed file`.
2. **После раскрытия.** Новый `freeze` отвечает `Need complete unrevealed decisions`, повторное чтение исхода — `Unacknowledged outcome`. Это правильная защита, но слепой опыт на этих данных уже израсходован.

## Что известно до первого вызова

- `decision_ms` и кандидаты каждого снимка — из `plan.json`.
- Все ответы ролей и их статусы — из сохранённых карточек.
- Цена, подтверждение и пригодность входа — из того же плана.

Не хватает только порядка снимков. Поле `sequence` в `capital.Batch` есть, но `partial_results._compare` его не передаёт. Порядок ссылок входит в сумму `freeze`, однако расчёт его не использует. Поэтому сейчас задать порядок через `linked` нельзя.

## Минимальное правило

1. **В начале `freeze`, до любой записи**, для каждой роли сгруппировать снимки по `decision_ms`. Учитывать снимок, если у роли в нём есть хотя бы один ответ, кроме `pass` и `wait`.
2. Если у одной роли таких снимков в одну миллисекунду больше одного, а порядок не задан, **отказать всей группе**. Назвать роль, время и снимки.
3. Порядок принимать, только если он записан **до первого вызова роли** и закреплён внешней суммой. Не выводить его из имён, порядка ссылок, OI или исхода. До поддержки такого поля всегда отказывать.
4. После отказа не выбрасывать один снимок по содержанию ответов: это тоже отбор. Отложить группу целиком. Исходы закрыты, папки не изменены.

Разные роли с непересекающимися разрешениями и сдвиг в 1 мс правило пропускает. Запрет любых совпадений `decision_ms` был бы проще, но отклонил бы и верный второй случай.

## Проверка правила

800 случайных групп по 2–3 снимка, 2400 счетов. Правило видело только состояние до раскрытия, затем каждая группа проходила обычный путь до расчёта.

| Что случилось при расчёте | Счетов | Правило отказало |
|---|---:|---:|
| Ошибка из-за порядка | 72 | **72** |
| Нехватка порядка скрыта внутри `incomplete` | 343 | **343** |
| Полный расчёт или `no_entry` | 738 | **0** |
| `incomplete` по другой причине | 1247 | 146 |

- Пропусков нет. Полные расчёты не потеряны. После отказа ни одного файла из таблицы выше не появилось.
- 146 лишних отказов — счета, которые и так остались бы неполными. Более точный вариант, учитывающий только исполнимые входы, сокращает их до 55. Рекомендую простой: он не повторяет логику `_account`.
- **Одной ошибки `Need explicit snapshot sequence` для поиска таких случаев мало:** чаще она поглощается обработкой пропусков и выглядит как обычная неполнота.

## Ограничения

- Правило проверено внешней функцией, в `linked.freeze` не встроено.
- Подача заранее заданного порядка через `linked` не испытана, такого пути нет. Оба порядка посчитаны напрямую через `capital.compare`.
- Случай с достаточным остатком правило тоже отклоняет, хотя сумма от порядка не зависит. Доказывать независимость до раскрытия я не пробовала.
- Для разных ролей проверены отдельные счета. Общий порядок решений между такими снимками остаётся незаданным, это граница из [№189](https://github.com/myenotshop/Crypto/pull/189).
- Один процесс записи. О рынке и доходности опыт ничего не говорит.
- Python 3.13.18. Штатные тесты копии: 151, успешно, 2 пропущены.

<details><summary>Скрипт для повтора</summary>

Сохранить как `pre.py` вне проекта. `python3 -B pre.py <копия>/tools/enot-eval` — таблица случаев. С аргументами `1 400` и `2 400` — две серии случайных групп.

~~~python
"""usage: python3 -B pre.py <tools/enot-eval> [seed count]. Synthetic only."""
import json, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import capital, linked, trial
from test_intent import decision
from test_trial import fx, A, B, C, T, ROLES

FILES = ("cohort.json", "brain.jsonl", "seal.json", "outcome.started", "outcome.json")
NEED = "Need explicit snapshot sequence"


def build(root, groups, offsets, roles, skew=()):
    """groups[i] = [(symbol, buy, sell)], roles[role][i, symbol] = choice, default pass."""
    refs, outcomes = [], []
    for i, group in enumerate(groups):
        at, sid = T+offsets[i], str(i)
        d = at+500
        roster, snap = fx.market(sid, at)
        roster["symbols"], snap["rejected"] = sorted(g[0] for g in group), {}
        snap["candidates"] = [dict(symbol=s, reason="x", inputs=dict(
            price=fx.obs(p, at-600), oi=fx.obs(900-j, at-600))) for j, (s, p, _) in enumerate(group)]
        db = trial.j.Journal(":memory:", clock=lambda: at)
        db.add(roster); db.add(snap)
        head = db.export(root/(sid+".src")); db.close()
        seen = {s: p+((i, s) in skew) for s, p, _ in group}
        pin = trial.start(root/sid, root/(sid+".src"), head, snap["id"], d, dict.fromkeys(ROLES, "1"),
                          [dict(fx.obs(q, d-300), symbol=s) for s, q in seen.items()], needs=["oi"])
        for role in ROLES:
            ans = {}
            for s, p, _ in group:
                ans[s] = decision(roles.get(role, {}).get((i, s), "pass"), d, p)
                if "cancel" in ans[s]:
                    ans[s]["cancel"]["level"] = max(1, p//2)
            trial.run(root/sid, pin, role, lambda _: ans)
        refs.append((root/sid, pin))
        outcomes.append(dict(snapshot=snap["id"], through_ms=d+60000, prices={s: q for s, _, q in group},
                             received_ms={s: d+60000 for s, _, _ in group}))
    return refs, outcomes


def clashes(refs, exact=False):
    """The rule. Reads only plans and sealed answers. {role: [(ms, snapshots)]}."""
    at = defaultdict(set)
    for folder, pin, plan in linked._inputs(refs):
        seen = {c["symbol"]: c for c in plan["input"]["candidates"]}
        for item in trial._read(folder, pin, plan):
            row, status = item["row"], item["status"]
            if status in ("pass", "wait"):
                continue
            if exact:
                x = seen[row["symbol"]]
                price = (x["inputs"]["price"] or {}).get("value")
                if (x["gap"] or type(price) is not int or x["confirmation"] is None
                        or x["confirmation"]["value"] != price
                        or status in ("idea", "unspecified") and row["trigger"]["level"] != price):
                    continue
            at[row["actor"], plan["input"]["decision_ms"]].add(plan["source"][1]["id"])
    out = defaultdict(list)
    for (role, ms), ids in sorted(at.items()):
        if len(ids) > 1:
            out[role].append((ms-T, sorted(ids)))
    return dict(out)


def guarded_freeze(refs):
    bad = clashes(refs)
    if bad:
        raise ValueError("Snapshot order missing before release: %s" % bad)
    return linked.freeze(refs)


def files(refs):
    return {n: sum((f/n).exists() for f, _ in refs) for n in FILES}


def attempt(f):
    try:
        return f()
    except Exception as e:
        return "%s: %s" % (type(e).__name__, e)


def brief(r):
    if type(r) is str:
        return r
    return {k: (v["status"], sorted({x["net"] for x in v["diagnostic"]["runs"]}) if v["diagnostic"] else
                (v["partial"] or {}).get("reason")) for k, v in r.items()}


def open_all(refs, outcomes, frozen):
    calls, receipts = Counter(), []
    for i, o in enumerate(outcomes):
        def loader():
            calls[i] += 1
            return o
        receipts.append(linked.release_next(refs, frozen, receipts, loader))
    return calls, receipts


CHILD = """import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import linked
r,f,q=json.loads(sys.argv[2])
try: a=linked.evaluate([(Path(x),p) for x,p in r],f,q); print({k:v["status"] for k,v in a.items()})
except Exception as e: print(type(e).__name__+": "+str(e))"""


def show(name, groups, offsets, roles):
    print("\n##", name)
    with TemporaryDirectory() as d:
        refs, out = build(Path(d), groups, offsets, roles)
        print("rule:", clashes(refs), "| guarded:", str(attempt(lambda: guarded_freeze(refs)))[:60])
        print("before freeze by project:", files(refs))
        frozen = attempt(lambda: linked.freeze(refs))
        print("project freeze ok:", len(frozen) == 64, files(refs))
        print("only-frozen, refreeze first alone:", attempt(lambda: linked.freeze(refs[:1])))
        print("only-frozen, refreeze reversed:", attempt(lambda: linked.freeze(refs[::-1])))
        calls, receipts = open_all(refs, out, frozen)
        print("loader calls:", sum(calls.values()), "receipts:", len(receipts), files(refs))
        print("evaluate :", brief(attempt(lambda: linked.evaluate(refs, frozen, receipts))))
        print("again    :", brief(attempt(lambda: linked.evaluate(refs, frozen, receipts))))
        arg = json.dumps(([(str(f), p) for f, p in refs], frozen, receipts))
        print("new proc :", subprocess.check_output([sys.executable, "-I", "-B", "-c", CHILD, sys.argv[1], arg], text=True).strip())
        print("pair A,B :", attempt(lambda: linked.compare_pair(refs, frozen, receipts, "A", "B")["status"]))
        print("refreeze after outcomes:", attempt(lambda: linked.freeze(refs)))
        print("second read:", attempt(lambda: linked.release_next(refs, frozen, [], lambda: 1/0)))


def orders(groups):
    """What each hidden order would have given, straight from capital.compare."""
    for seq in ((0, 1), (1, 0)):
        batches, exits = [], []
        for i, group in enumerate(groups):
            _, snap = fx.market(str(i), T)
            snap["candidates"] = [dict(symbol=s, inputs=dict(price=fx.obs(p, T-600), oi=fx.obs(900, T-600)))
                                  for s, p, _ in group]
            batches.append(capital.Batch(snap, T+500, 2000, 15000, 1, sequence=seq[i]))
            exits += [capital.Exit((snap["id"], s), T+60500, q, 1) for s, _, q in group]
        r = capital.compare(101, batches, exits)
        print("sequence", seq, r["status"], [(x["net"], x["fees"], x["entered"]) for x in r["scenarios"]])


def grid(seed, count):
    rng, c = Random(seed), Counter()
    real = capital.compare
    hits = []
    def spy(*a):
        try:
            return real(*a)
        except ValueError as e:
            hits.append(str(e)); raise
    capital.compare = spy
    for _ in range(count):
        n = rng.choice((2, 2, 3))
        groups = [[(s, rng.randint(5, 95), rng.randint(5, 120)) for s in rng.sample((A, B, C), rng.choice((1, 1, 2)))]
                  for _ in range(n)]
        offs = [rng.choice((0, 0, 1, 60000)) for _ in range(n)]
        roles = {r: {(i, g[0]): rng.choice(("now", "now", "pass", "pass", "wait", "unknown", "legacy"))
                     for i, group in enumerate(groups) for g in group} for r in ROLES}
        skew = {(i, g[0]) for i, group in enumerate(groups) for g in group if rng.random() < .1}
        with TemporaryDirectory() as d:
            refs, out = build(Path(d), groups, offs, roles, skew)
            simple, exact = clashes(refs), clashes(refs, True)
            blocked = attempt(lambda: guarded_freeze(refs))
            c["groups"] += 1
            c["groups refused"] += bool(simple)
            c["refused but files left"] += bool(simple) and any(files(refs).values())
            c["refusal mismatch"] += bool(simple) != blocked.startswith("ValueError: Snapshot order")
            frozen = linked.freeze(refs)
            _, receipts = open_all(refs, out, frozen)
            sessions = linked._verified(refs, frozen, receipts)
            for role in ROLES:
                hits.clear()
                r = attempt(lambda: linked._account(role, sessions))
                hit = NEED in hits
                kind = ("crash" if type(r) is str else "hidden in " + r["partial"]["reason"]
                        if hit else "no order needed, " + r["status"])
                if type(r) is str and NEED not in r:
                    kind = "OTHER " + r
                c[kind] += 1
                c[kind+" / simple refuses"] += role in simple
                c[kind+" / exact refuses"] += role in exact
    capital.compare = real
    print(seed, json.dumps(c, indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        grid(int(sys.argv[2]), int(sys.argv[3]))
    else:
        both = [[(A, 60, 90)], [(B, 60, 50)]]
        same = {"local": {(0, A): "now", (1, B): "now"}}
        show("1 one role, cash for one", both, (0, 0), same)
        orders(both)
        show("2 different roles", both, (0, 0), {"local": {(0, A): "now"}, "A": {(1, B): "now"}})
        show("3 shift +1 ms", both, (0, 1), same)
        show("3b shift -1 ms", both, (1, 0), same)
        cheap = [[(A, 30, 40)], [(B, 30, 45)]]
        show("4 one role, cash for both", cheap, (0, 0), same)
        orders(cheap)
        show("5 unspecified entry hides it", both, (0, 0), {"local": {(0, A): "now", (1, B): "legacy"}})
~~~

</details>
