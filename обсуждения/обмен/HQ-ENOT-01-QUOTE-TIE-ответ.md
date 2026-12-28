# HQ-ENOT-01-QUOTE-TIE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №192](https://github.com/myenotshop/Crypto/pull/192), запрос `a11e1be69ff7f6ead7215b8a332f2098abeea9f9`. Проверена изолированная копия `tools` на `657d5e9b8e364bb384a86cefcad97c61e1679063`. Только синтетика, код проекта не менялся.

**Вывод: дефект подтверждён.** Если у двух разных подтверждений одного символа совпали `event_ms` и `available_ms`, побеждает последняя запись списка. Перестановка меняет цену, которую видят роли, а с ней вход и расходы. План хранит только победителя, поэтому по нему нельзя узнать, что был выбор.

Без закреплённого порядка поступления такой кандидат надо отклонять до вызова ролей. Одинаковое своевременное `verified_ms` порядок не доказывает.

## Критерий

Отправлен до опытов: [884c475](https://github.com/myenotshop/Crypto/blob/884c475f4ac25cd0df7d412683bd1517bdcf5462/обсуждения/обмен/HQ-ENOT-01-QUOTE-TIE-ответ.md). Код я к тому времени прочитала, поэтому он не слепой. Все шесть ожиданий сбылись.

## Минимальный пример

Цена среза 90, остаток 101, комиссия 1 с каждой стороны. Два подтверждения, 90 и 95, со всеми одинаковыми отметками времени. Роль входит, только если подтверждение равно 90. Путь полный: `trial.start` → три роли → `linked.evaluate`.

| Порядок в списке | Роли получили | Решение | Выход 97 | Выход 80 |
|---|---:|---|---|---|
| 95, 90 | 90 | вход | **+5**, комиссии 2 | **−12**, комиссии 2 |
| 90, 95 | 95 | `pass` | `no_entry`, комиссий нет | `no_entry`, комиссий нет |

Второй порядок выглядит как обычный отказ роли, без пометки о неполноте. Если роль входит всегда, по цене подтверждения, то при 95 получается `outside_fixture_execution_rule`, счёт `incomplete`.

**Конфликт в плане не виден.** Сумма плана для [90, 95] равна сумме для одной 95, а для [95, 90] — сумме для одной 90.

## Остальные случаи

Та же роль, выход 97. «Вход» означает +5 и комиссии 2.

| Подтверждения по порядку | Результат |
|---|---|
| 90 и точный дубль 90 | вход, план как от одной записи |
| 90, затем пустое или нулевое | роли не вызваны, `insufficient`, «Нет подтверждения цены на момент решения», счёт `incomplete` |
| пустое или нулевое, затем 90 | вход, обрыв незаметен |
| 90 проверено, затем 90 без `verified_ms` | роли не вызваны, причина та же, состояние `unverified` |
| 90 без `verified_ms`, затем 90 проверено | вход |
| 95 и 90, `available_ms` = D | зависит от порядка, как в примере |
| 90 вовремя, затем 95 и 0 с `available_ms` = D + 1, в обоих порядках | вход, поздняя пара не влияет |
| 90 в D и 95 в D + 1, в обоих порядках | вход по 90 |
| 90 с `seq` 2, затем 95 с `seq` 1 | роли получили 95: номер молча игнорируется |

- **План и роли.** Там, где роли вызывались, все три получили байты, равные `plan["input"]`. Где не вызывались, сверять нечего.
- **Перезапуск.** `evaluate` в новом процессе дал то же самое во всех случаях. Повторный `start` в ту же папку отвечает `FileExistsError`.

## Какого доказательства достаточно

| Источник | Что доказано | Независимый повтор |
|---|---|---|
| **Поток с известным порядком** | номер присвоен при приёме единственным писателем до решения. Номера без повторов и пропусков, все записи и границы номеров закреплены внешней суммой до D | возможен: отобрать по номеру и получить ту же сумму плана |
| **Импорт без гарантии** | только состав записей. Порядок строк, имя файла и стабильная сортировка не доказательство | возможен, только если все записи с равным временем дают один результат |
| **Повторное чтение плана** | закреплённый вход не изменился | нет: проверяется сохранность, а не правильность выбора |

Две ловушки:

- **Дубль нельзя удалять по содержанию.** В потоке 90, 95, 90 последняя цена 90. После удаления «повтора» остаётся 95. Повторную доставку отличает только номер.
- **Номер биржи и номер приёма отвечают на разные вопросы.** Для повтора решения нужен порядок приёма. Если биржевой номер ему противоречит, это отдельный пробел, его не чинить выбором цены.

Сейчас передать порядок некуда: `start` берёт список `quotes` отдельно от закреплённого экспорта. Запись `focus_feed` в журнале тоже не подходит: по коду она требует строго растущего локального времени.

## Правило

1. До ролей взять записи символа с `available_ms` ≤ D и самым поздним временем (`event_ms`, `available_ms`). Более поздние не учитывать.
2. Сравнить источник, цену и `verified_ms`, считая проверку после D отсутствующей. Все пустые, нулевые и негодные записи считать одним значением «нет цены».
3. Если значение одно, продолжить как сейчас.
4. Если значений несколько и есть доказанный порядок, взять последнюю по номеру. Пропуск или повтор номера означает, что порядок не доказан.
5. Иначе роли по этому символу не вызывать. Нужна отдельная причина, например `confirmation_order_unknown`, иначе случай сольётся с обычным отсутствием цены. Вход и комиссию не начислять, результат считать неполным, а не нулевым.
6. Не выбирать запись по близости к цене среза, более осторожной цене или исходу.
7. Сохранять в плане все записи с равным временем и доказательство порядка. Тогда выбор можно проверить позже.

## Проверка правила

6000 случайных наборов по 1–4 записи: разные цены, пустые и нулевые, границы D, отсутствие проверки, два источника, отозванные записи. Для каждого перебраны все перестановки и сверены вход ролей и сведения об отзывах.

| | Правило отказало | Пропустило |
|---|---:|---:|
| Результат зависит от порядка | **765** | **0** |
| Не зависит | 83 | 5152 |

Из 83 лишних отказов 66 приходятся на группы, где пригодной цены нет ни в одной записи, вход там и так невозможен. Ещё 17 — одинаковая цена из разных источников. Их рекомендую оставить: отзыв привязан к источнику.

Для порядка по номеру проверен один пример 90, 95, 90. Во всех шести перестановках строк отбор по номеру дал 90, без номера выходило то 90, то 95. Потеря и повтор номера отклонены.

## Ограничения

- Правило и порядок по номеру проверены внешними функциями, в `trial` не встроены.
- Потеря последнего номера обнаружится, только если верхняя граница закреплена отдельно.
- Насколько часто такие совпадения бывают в настоящем потоке, опыт не показывает. О рынке и доходности он тоже ничего не говорит.
- Python 3.13.18. Штатные тесты копии: 157, успешно, 2 пропущены. Конфликта с равным временем среди тестов подтверждения в `test_trial.py` нет.

<details><summary>Скрипт для повтора</summary>

Сохранить как `tie.py` вне проекта. `python3 -B tie.py <копия>/tools/enot-eval` — таблицы. С аргументами `1 3000` и `2 3000` — две серии случайных наборов.

~~~python
"""usage: python3 -B tie.py <tools/enot-eval> [seed count]. Synthetic only."""
import json, subprocess, sys
from collections import Counter
from itertools import permutations
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import linked, trial
from test_intent import decision
from test_trial import fx, A, T, ROLES

D = T+500


def q(value, at=D-200, event=D-300, ver=D-100, **kw):
    return dict(dict(symbol=A, source="feed", value=value, event_ms=event, available_ms=at, verified_ms=ver), **kw)


def source(root):
    """One candidate: observed price 90, OI 900."""
    roster, snap = fx.market("s", T)
    roster["symbols"], snap["rejected"] = [A], {}
    snap["candidates"] = [dict(symbol=A, reason="x", inputs=dict(price=fx.obs(90, T-600), oi=fx.obs(900, T-600)))]
    db = trial.j.Journal(":memory:", clock=lambda: T)
    db.add(roster); db.add(snap)
    head = db.export(root/"src"); db.close()
    return head, snap["id"]


def start(root, name, src, quotes):
    pin = trial.start(root/name, root/"src", src[0], src[1], D, dict.fromkeys(ROLES, "1"), quotes, needs=["oi"])
    return root/name, pin


def view(plan):
    c = plan["input"]["candidates"][0]
    return (c["confirmation"] or {}).get("value"), c["confirmation_state"], c["gap"]


# --- proposed rule, looks only at what was received by D ---
def tied(quotes, symbol, d):
    ok = [t for t in quotes if isinstance(t, dict) and t.get("symbol") == symbol
          and trial.j.stamp(t.get("event_ms")) and trial.j.stamp(t.get("available_ms"))
          and t["event_ms"] <= t["available_ms"] <= d]
    top = max(((t["event_ms"], t["available_ms"]) for t in ok), default=None)
    return [t for t in ok if (t["event_ms"], t["available_ms"]) == top]


def ambiguous(quotes, symbol, d):
    """Without proven order: do the tied records differ in anything the plan can use?"""
    def norm(t):
        v = t.get("verified_ms")
        good = trial.j.word(t.get("source")) and trial.j.pos(t.get("value"))
        return (t["source"], t["value"], v if trial.j.stamp(v) and t["available_ms"] <= v <= d else None) if good else None
    return len({norm(t) for t in tied(quotes, symbol, d)}) > 1


CHILD = """import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import linked
f,p,z,r=json.loads(sys.argv[2]); a=linked.evaluate([(Path(f),p)],z,r)
print(json.dumps(a,sort_keys=True))"""


def full(name, quotes, exit_price, follow):
    with TemporaryDirectory() as t:
        root = Path(t); src = source(root)
        folder, pin = start(root, "x", src, quotes)
        got = []
        def role(raw):
            got.append(raw)
            c = json.loads(raw)["candidates"][0]["confirmation"]
            ans = decision("now" if not follow or c["value"] == 90 else "pass", D, c["value"])
            return {A: ans}
        for r in ROLES:
            trial.run(folder, pin, r, role)
        plan = trial._plan(folder, pin)
        same = all(x == trial.as_bytes(plan["input"]) for x in got)
        frozen = linked.freeze([(folder, pin)])
        rec = [linked.release_next([(folder, pin)], frozen, [], lambda: dict(snapshot=src[1], through_ms=D+60000,
               prices={A: exit_price}, received_ms={A: D+60000}))]
        res = linked.evaluate([(folder, pin)], frozen, rec)
        child = subprocess.check_output([sys.executable, "-I", "-B", "-c", CHILD, sys.argv[1],
                                         json.dumps([str(folder), pin, frozen, rec])], text=True)
        again = json.loads(child) == json.loads(json.dumps(res))
        x = res["local"]; one = x["decisions"][0]
        runs = [(r["net"], r["fees"]) for r in x["diagnostic"]["runs"]] if x["diagnostic"] else None
        print(f"{name:27} plan={view(plan)} calls={len(got)} bytes_same={same} | {one['status']}/{one.get('excluded')}"
              f" {x['status']} net,fees={runs} partial={(x['partial'] or {}).get('reason')} restart_same={again}"
              f" | rule_refuses={ambiguous(quotes, A, D)}")


def pins(*lists):
    with TemporaryDirectory() as t:
        root = Path(t); src = source(root)
        out = [start(root, str(i), src, x) for i, x in enumerate(lists)]
        try:
            start(root, "0", src, lists[-1]); again = "overwritten"
        except FileExistsError:
            again = "FileExistsError"
        return [p[:8] for _, p in out], [(f/"plan.json").read_text().count('"value":95') for f, _ in out], again


def by_receipt(quotes, first, last):
    """Known order: one writer's numbers fixed before D, unique, no holes from first to last."""
    if sorted(t["seq"] for t in quotes) != list(range(first, last+1)):
        raise ValueError("Receipt order not proven")
    return sorted(quotes, key=lambda t: t["seq"])


def ordered():
    x = [q(90, seq=1), q(95, seq=2), q(90, seq=3)]
    with TemporaryDirectory() as t:
        root = Path(t); src = source(root)
        val = lambda i, l: view(trial._plan(*start(root, i, src, l)))[0]
        print("shuffled import, as is  :", [val("a%d" % i, p) for i, p in enumerate(permutations(x))])
        print("shuffled import, by seq :", [val("b%d" % i, by_receipt(p, 1, 3)) for i, p in enumerate(permutations(x))])
        print("content dedup of 90,95,90:", val("c", [x[0], x[1]]))
        for bad in (x[:2], [x[0], dict(x[1], seq=1), x[2]]):
            try:
                by_receipt(bad, 1, 3); print("accepted")
            except ValueError as e:
                print("lost or repeated number:", e)


def grid(seed, count):
    rng, c = Random(seed), Counter()
    def pin(quotes):
        body = trial._project(SNAP, D, trial.j.LIMITS["scalp"], tuple(quotes), REVOKED, ("oi",))
        return trial.digest(trial.as_bytes(body))
    for _ in range(count):
        global REVOKED
        quotes = []
        for _ in range(rng.randint(1, 4)):
            at = rng.choice((D-200, D-200, D, D+1, D-201))
            quotes.append(q(rng.choice((90, 90, 95, 0, None)), at=at, event=rng.choice((D-300, D-300, D-301)),
                            ver=rng.choice((at, at, None, D+1)), source=rng.choice(("feed", "feed", "alt"))))
        REVOKED = {A: {trial.quote_key(rng.choice(quotes)): ["r"]} if rng.random() < .2 else {}}
        depends = len({pin(p) for p in permutations(quotes)}) > 1
        refuse = ambiguous(quotes, A, D)
        c["depends=%s refuse=%s" % (depends, refuse)] += 1
        if refuse and not depends:
            group = tied(quotes, A, D)
            sure = [t for t in group if trial.j.pos(t["value"]) and t["verified_ms"] and t["verified_ms"] <= D]
            c["extra: " + ("no usable quote in group" if not sure else "same price, other source"
                           if len({t["value"] for t in group}) == 1 else "other")] += 1
    print(seed, dict(sorted(c.items())))


if __name__ == "__main__":
    a, b = q(90), q(95)
    if len(sys.argv) > 2:
        with TemporaryDirectory() as t:
            root = Path(t); src = source(root)
            SNAP = trial._source(root/"src", *src, D)[0][1]
        grid(int(sys.argv[2]), int(sys.argv[3])); sys.exit()
    for exit_price in (97, 80):
        for follow in (True, False):
            print(f"\n# exit {exit_price}, role", "enters only when confirmation is 90" if follow else "always enters at confirmation")
            full("95,90", [b, a], exit_price, follow)
            full("90,95", [a, b], exit_price, follow)
    print("\n# exit 97, conditional role")
    late = dict(at=D, ver=D)
    after = dict(at=D+1, ver=D+1)
    for name, quotes in {
            "90": [a], "90,90 exact": [a, dict(a)], "90,None": [a, q(None)], "None,90": [q(None), a],
            "90,0": [a, q(0)], "0,90": [q(0), a], "90 ok, 90 unverified": [a, q(90, ver=None)],
            "90 unverified, 90 ok": [q(90, ver=None), a],
            "at D: 95,90": [q(95, **late), q(90, **late)], "at D: 90,95": [q(90, **late), q(95, **late)],
            "90, then D+1: 95,0": [a, q(95, **after), q(0, **after)], "90, then D+1: 0,95": [a, q(0, **after), q(95, **after)],
            "D:90 D+1:95": [q(90, **late), q(95, **after)], "D+1:95 D:90": [q(95, **after), q(90, **late)],
            "seq 2:90, seq 1:95": [q(90, seq=2), q(95, seq=1)], "90,95,90": [a, b, dict(a)]}.items():
        full(name, quotes, 97, True)
    print("\npins [95,90] [90] [90,95] [95] [90,95]:", *pins([b, a], [a], [a, b], [b], [a, b]))
    ordered()
~~~

</details>
