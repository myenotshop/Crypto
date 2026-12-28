# HQ-ENOT-01-BASELINE-GAPS · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №220](https://github.com/myenotshop/Crypto/pull/220) `9a24970cb75e85e546baa41a16008c6d6a278f41` · срез [73a0f091e54238835dd97bcd0832ba4d8a7e2f16](https://github.com/myenotshop/Crypto/tree/73a0f091e54238835dd97bcd0832ba4d8a7e2f16/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/9a240b782abafcd8fdd456e64ea19019fdda49cb) `9a240b782abafcd8fdd456e64ea19019fdda49cb`.

**Результат.** Расчёт по каждой роли верен, но отчёт журнала при одной пропавшей цене скрывает доказанное. `radar_rehearsal.compare` отдаёт `incomplete` без счетов всех трёх ролей, хотя итог одной активной роли и её разница с отказом известны. Ложное сравнение возможно в трёх местах, они перечислены ниже. Экран не должен строиться только на общем отчёте.

Критерий записан после чтения кода и до запуска, поэтому это не слепая проверка. После опыта критерий не ослаблялся, добавлены только условия применения.

## Что показывать на экране

| Уровень | Когда можно | Когда нельзя |
|---|---|---|
| Одна роль | Все купленные ею позиции закрыты по известной цене. Чужой пропуск не мешает | Нет цены выхода купленного. Показать «итог неизвестен», покупку, комиссию входа 1 и причину |
| Пара | Итог есть у обеих ролей. Третья роль не важна | У одной из двух итог неизвестен |
| Один инструмент у обеих | Разница 0 при одинаковых цене и исполнении, даже без цены выхода | Писать, что обе заработали 0. Их итоги неизвестны |
| Больше или меньше в этом моменте | Знак разницы одинаков при любой допустимой цене в пропуске | Две допустимые цены дают разный знак |
| Победитель из трёх | Известны все три итога и нет равенства наверху | Любой пропуск, влияющий на первое место |

Один момент не доказывает, что способ лучше, даже при полном наборе цен.

## Опыт

Один срез, оборот минуты до решения: TEST-A 200, TEST-B 150, TEST-C 80 при пороге 100. Прошли A и B, лидер A. У каждой роли свой счёт 101, одна единица, комиссия 1 на сторону. Покупка A 40, B 30. Выход A 50, B 25. Пропуск задан отсутствием закрытой свечи в `m1_horizon`. В коде простая альтернатива занимает роль `A`, отказ — роль `B`. Ниже они названы по смыслу.

| Выбор local / простая | Нет цены | local | Простая | Отказ | Доказанные разницы | Отчёт журнала |
|---|---|---:|---:|---:|---|---|
| B / A | нет пропуска | −7 | +8 | 0 | local − простая −15, local − отказ −7, простая − отказ +8 | полный |
| B / A | A | −7 | ? | 0 | local − отказ −7 | **счетов нет** |
| B / A | B | ? | +8 | 0 | простая − отказ +8 | **счетов нет** |
| A / A | A | ? | ? | 0 | local − простая 0 | **счетов нет** |
| A / A | B, никем не выбран | +8 | +8 | 0 | local − простая 0, обе − отказ +8 | полный |

Во второй и третьей строках перебор пропавшей цены от 1 до 400 даёт для неизвестных пар все три знака: меньше, равно, больше. Победителя назвать нельзя.

## Где скрыто доказанное

- **Общий отчёт.** `paired_order.compare_three` при любой неполной роли возвращает `shared=None`. `audit_schedule.compare` выходит раньше, чем добавляет счета. Решения ролей в журнале остаются, денежные итоги нет.
- **Данные не потеряны.** `linked.evaluate` сохраняет итог каждой роли, `linked.compare_pair` считает доступную пару. Обе функции журнал не вызывает для показа.
- **Одинаковый инструмент.** `compare_pair` возвращает `incomplete`, хотя разница равна нулю при любой цене.
- **Ограниченный убыток.** Простая купила A по 90 и вышла по 30, итог −62. Local купил B по 30, цены выхода нет. При цене выхода от 1 его худший итог −31, поэтому он выше при любой такой цене. Код об этом не сообщает. На первом экране достаточно «неизвестно». Если показывать вывод, то с условием «выход исполнен по цене не ниже 1».

## Где возникает ложное сравнение

1. **Альтернатива не проверяется.** Роль `A` выбрала B вместо лидера A, отчёт остался `complete`. При равном обороте A и B он тоже `complete`, хотя единственного лидера нет. Экран должен пересчитать лидера из `coverage[].selection.selected` среди прошедших кандидатов и сверить с выбором роли. При равенстве писать «простой альтернативы нет», если правило для равенства не закреплено заранее.
2. **Ноль без покупки.** При цене лидера 101 нужны 102, сделки нет, итог 0. Цена выхода A при этом не нужна, отчёт `complete`. Разница с отказом 0, но это нехватка денег, а не решение отказаться. Различать по `skip` с причиной `capital` и состоянию `no_entry`.
3. **Запрещённая покупка.** `compare_pair` не принимает `denied`. При запрете входа A тройной расчёт даёт (−7, 0, 0), попарный по тем же данным всё ещё показывает простой альтернативе +8 к отказу. Параметра для запрещённого выхода у него тоже нет. Брать пары прямо из `compare_pair` можно только без запретов и неподтверждённых допусков.

Остаток 60 после покупки за 40 содержит уплаченную комиссию 1 и занятые 40. Показывать его как убыток 41 нельзя.

Если в пакет свечей попала строка без имени инструмента, `m1_horizon` обнуляет все цены. Обе активные роли становятся неизвестными. Это осторожное поведение, а не доказательство, что пропали обе цены.

## Предложение для соединения с журналом

1. Сначала получить общий отчёт, он проверяет журнал и квитанции.
2. При `incomplete` добавить итоги ролей из того же проверенного набора, с теми же запретами входа и выхода. Затем вывести только доступные пары.
3. Передавать запреты в попарный расчёт или строить пары из уже исправленных счетов. При нескольких порядках событий использовать `compare_pair` с тем же видом часов, а не вычитать итоги произвольных путей.
4. Отдельно хранить состояние: закрыта, неизвестна, нет денег, вход запрещён, отказ.

Достаточная приёмка — пять строк таблицы, неверный лидер, равный оборот, нехватка денег и запрет входа.

## Проверка и ограничения

- До опыта на срезе прошли 282 из 282 тестов `enot-eval`. 52 теста `brain02` не запускались.
- Скрипт ниже сверил 12 названных случаев и 54 сочетания выбора и цен с отдельной арифметикой: 794 проверки, расхождений 0. Два запуска дали побайтно одинаковый вывод. Python 3.13.
- SHA-256 скрипта `c2c9122803468a9f13f7a04e98cc3d57478086a607fd58f22d04735ffdd333ea`, вывода `bf0f6202fbed39b29059b0d13fa8348b0f2bd28d2d37981d45b77b6758581587`.
- Проверен один момент с одной покупкой на роль. Несколько моментов, накопленный итог и совпадение событий по времени здесь не проверялись. Пропуск раньше по времени может изменить деньги для следующих входов.
- Все цены вымышленные. Вывода о рынке и прибыльности нет. Экран, №157, код проекта и main не менялись. Расход подписки мне не виден, подтверждения 90% не было.

## Повторить

Распаковать `tools/enot-eval` и `tools/brain02` со среза, сохранить блок как `gaps.py` и запустить из `tools/enot-eval`: `env -i PATH="$PATH" python3 -I -B /путь/gaps.py`. Около 10 секунд.

```python
import sys, json, itertools
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, ".")
import audit_schedule as audit, efficiency, filter_evidence as ev, linked
import m1_horizon as m1, radar_rehearsal as radar, trial, volume_scan
from test_trial import A, B, C, T, ROLES, fx
from test_intent import decision

D, END, U, SID = T, T+60000, (A, B, C), "m:snap"
RULE = ev.m1.Minute("tape", 100, 5000, D, "e1")
PLAN = audit.Schedule("baseline-gaps", (radar.Window(SID, D, U, D-30000, "synthetic-list", D-30000, RULE),))
key = lambda s: (SID, s)

def play(turnover, buy, sell, pick, bad_row=False):
    """pick: symbol or None for each role. sell None = no closed candle."""
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        roster, snap = fx.market("m", D)
        roster["symbols"] = list(U)
        tape = []
        for s in U:
            base = dict(source="tape", symbol=s, epoch="e1", got_ms=D)
            tape += [dict(base, kind="count", end_ms=D, count=1),
                     dict(base, kind="trade", seq=1, event_ms=D-1, price=1, qty=turnover[s])]
        got = volume_scan.select(RULE, SID, D, U, tape)
        snap["rejected"] = got["rejected"]
        snap["candidates"] = [dict(symbol=s, reason="volume", inputs=dict(
            price=fx.obs(buy[s], D-600), oi=fx.obs(900, D-600))) for s in got["candidates"]]
        snap = volume_scan.attach(root/"proof", snap, got)
        db = trial.j.Journal(":memory:", clock=lambda: D)
        db.add(roster); db.add(snap)
        head = db.export(root/"src"); db.close()
        f = root/"m"
        pin = trial.start(f, root/"src", head, SID, D, dict.fromkeys(ROLES, "1"),
            [dict(fx.obs(buy[s], D-300), symbol=s) for s in got["candidates"]],
            needs=["oi"], outcome_source=m1.SOURCE)
        for r in ROLES:
            trial.run(f, pin, r, lambda _: {s: decision("now" if pick[r] == s else "pass", D, buy[s])
                                            for s in got["candidates"]})
        scans = {SID: radar.Scan(root/"src", head, (f, pin), root/"proof")}
        reg = radar.pin(PLAN)
        rc = radar.freeze(PLAN, reg, scans, [(SID, s, s) for s in got["candidates"]])
        bars = [dict(symbol=s, market="synthetic", price_type="trade", open_ms=D, close_ms=END-1,
                     closed=True, trades=1, close=p, received_ms=END) for s, p in sell.items() if p]
        if bad_row: bars.append(dict(bars[0], symbol=None))
        done = [radar.release_next(PLAN, reg, scans, rc, [], lambda: dict(snapshot=SID, bars=bars))]
        journal = radar.compare(PLAN, reg, scans, rc, done)
        refs, frozen = [(f, pin)], rc[1][1]
        out = dict(journal=journal, three=linked.compare_three(refs, frozen, done),
                   roles=linked.evaluate(refs, frozen, done),
                   means=efficiency.report(refs, frozen, rc[1][2], done),
                   pairs={(x, y): linked.compare_pair(refs, frozen, done, x, y)
                          for x, y in itertools.combinations(ROLES, 2)})
        out["denied_three"] = linked.compare_three(refs, frozen, done, denied=frozenset({key(A)}))
        ms = {s: m["value"] for s, m in journal["coverage"][0]["selection"]["selected"].items()
              if s in journal["coverage"][0]["candidates"]}
        top = [s for s in ms if ms[s] == max(ms.values())]
        out["leader"] = top[0] if len(top) == 1 else None
        return out

# Independent arithmetic, no project module involved.
def own(s, buy, sell):
    if s is None: return "refused", 0
    if buy[s]+1 > 101: return "no_cash", 0
    return ("closed", sell[s]-1-buy[s]-1) if sell[s] else ("unknown", None)
def signs(x, y, buy, sell):
    """All signs of x-y over every common missing price 1..400."""
    gap = [s for s in (A, B) if sell[s] is None]
    res = set()
    for ps in itertools.product(range(1, 401), repeat=len(gap)):
        full = dict(sell, **dict(zip(gap, ps)))
        d = own(x, buy, full)[1]-own(y, buy, full)[1]
        res.add((d > 0)-(d < 0))
    return sorted(res)

checks = 0
def ok(x, why):
    global checks
    checks += 1
    assert x, why
def net(a):
    if a["status"] == "no_entry": return 0
    return None if a["status"] == "incomplete" else a["diagnostic"]["runs"][0]["net"]

V = {A: 200, B: 150, C: 80}
def case(title, buy, sell, pick, V=V, **kw):
    r = play(V, buy, sell, pick, **kw)
    seen = dict.fromkeys(sell) if kw.get("bad_row") else sell
    print("\n#", title, "| leader", r["leader"], "| journal", r["journal"]["status"],
          "accounts" if r["journal"]["shared"] else "no accounts")
    for role in ROLES:
        state, want = own(pick[role], buy, seen)
        a = r["roles"][role]
        ok(net(a) == want, (title, role, net(a), want))
        p = a["partial"]
        print(f"  {role:5} {str(pick[role]):6} {state:8} net={net(a)} code={a['status']}",
              "" if not p else f"reason={p['reason']} bounded={p['bounded']} sure={[(x['action'], x['fee'], x['after']) for x in p['sure']]}")
    for (x, y), c in r["pairs"].items():
        a, b = own(pick[x], buy, seen)[1], own(pick[y], buy, seen)[1]
        want = None if None in (a, b) else [a-b]
        have = c["shared"]["net_differences"] if c["shared"] else None
        ok(have == want, (title, x, y, have, want))
        ok(not c["shared"] or c["separate"]["net_differences"] == want, "clock")
        print(f"  {x}-{y}: {c['status']} {have} signs={signs(pick[x], pick[y], buy, seen)}")
    full = all(own(pick[q], buy, seen)[1] is not None for q in ROLES)
    ok((r["three"]["status"] == "complete") == full, title)
    ok(bool(r["journal"]["shared"]) == full, title)
    ok(full or "accounts" not in json.dumps(r["journal"], default=str), "journal keeps accounts")
    return r

if __name__ == "__main__":
    buy = {A: 40, B: 30}
    sell = {A: 50, B: 25}
    split = {"local": B, "A": A, "B": None}
    same = {"local": A, "A": A, "B": None}
    for name, pick in (("different", split), ("same", same)):
        for lost in (None, A, B):
            case(f"{name}, lost {lost}", buy, dict(sell, **({lost: None} if lost else {})), pick)
    case("no cash for leader, lost A", {A: 101, B: 30}, {A: None, B: 25}, split)
    case("bounded loss, lost B", {A: 90, B: 30}, {A: 30, B: None}, split)
    case("one row without identity", buy, sell, split, bad_row=True)
    r = case("simple role is not the leader", buy, sell, {"local": A, "A": B, "B": None})
    ok(r["leader"] == A and r["journal"]["status"] == "complete", "accepted non-leader")
    r = case("equal turnover", buy, sell, split, V={A: 200, B: 200, C: 80})
    ok(r["leader"] is None and r["journal"]["status"] == "complete", "tie accepted")
    r = case("denied entry A", buy, sell, split)
    print("  three with denial", r["denied_three"]["shared"]["net_triples"],
          "| pair A-B ignores it", r["pairs"]["A", "B"]["shared"]["net_differences"])
    # Small exhaustive control: all picks, some prices, each loss pattern.
    n = 0
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        for x, y, pa, pb in itertools.product((A, B, None), (A, B), (None, 25, 60), (None, 25, 60)):
            case("grid", buy, {A: pa, B: pb}, {"local": x, "A": y, "B": None}); n += 1
    print("\ngrid", n, "checks", checks)
```
