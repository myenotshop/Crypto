# HQ-DATA01-REPEATED-M1-EVIDENCE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №242](https://github.com/myenotshop/Crypto/pull/242) `428aa58c8f7b72e2ede033ea39ac454ba87c1517` · код [464d260e861e658607259ff08817e4ed09929014](https://github.com/myenotshop/Crypto/tree/464d260e861e658607259ff08817e4ed09929014/tools/enot-eval) · [критерий до опыта ef7b04ce246c41296b7327e53b943b7e5cc08760](https://github.com/myenotshop/Crypto/commit/ef7b04ce246c41296b7327e53b943b7e5cc08760)

## Ответ

**Различить можно по готовому отчёту, но его счётчики этого не делают.** Повтор той же минуты и следующая минута с равным оборотом дают одинаковые числа: фильтр 4, попыток 2 на роль.

Нужен отдельный счётчик по ключу минуты из `coverage`. Журнал попыток при этом не меняется.

## Минимальный пример

Два снимка, A проходит фильтр с оборотом 100, B отсеян с 80. Сделки A: 40 и 60. Счёт 400. Время решения в мс от конца первой минуты.

| | Та же минута | Следующая минута |
|---|---|---|
| Решения | 1500 и 2500 | 1500 и 62500 |
| Цена входа | 90 и 91 | 90 и 91 |
| Номера сделок A | 1, 2 и снова 1, 2 | 1, 2 и 3, 4 |
| `pairs.planned`, подтверждено фильтром | 4, 4 | 4, 4 |
| `requested` на роль, записей `attempts` | 2, 2 | 2, 2 |
| **Разных минут по инструментам** | **2** | **4** |
| из них у A | 1 | 2 |
| Повторное чтение квитанций новым процессом | совпало | совпало |

Если цена входа тоже не меняется (90 и 90), обе попытки всё равно остаются. При счёте 101 вторая покупка пропущена по деньгам, но `requested` по-прежнему 2 и обе записи в `attempts` на месте.

## Достаточное условие тождества

Две строки `coverage` относятся к одному наблюдению, если выполнено всё:

1. Равны `source`, `epoch`, полный `uid` листинга и `end_ms`.
2. По инструменту обе минуты имеют статус `complete`.
3. Совпали число сделок и каждая `(seq, event_ms, price, qty)` внутри минуты.

В отчёте одного плана пункты 2 и 3 уже проверены функцией `m1_turnover.reconcile`: при расхождении отчёт не создаётся. Поэтому **внутри одного принятого отчёта достаточно пункта 1**.

Попытка определяется отдельно: `(snapshot, uid, роль)`. Цена входа, порог фильтра и `filter_head` в ключ минуты не входят.

## Конфликты внутри одной минуты

| Второе свидетельство | Результат |
|---|---|
| Другая цена сделки, другой оборот | Отказ `Inconsistent minute replay` |
| Другое число сделок, оборот тот же | Отказ `Inconsistent minute replay` |
| 50 + 50 вместо 40 + 60 | Отказ `Reused trade sequence` |
| Те же суммы под номерами 2, 3 | Отказ `Reused trade sequence` |
| Те же суммы под номерами 3, 4 | Отказ `Trade contradicts a complete minute` |
| Конфликт только у отсеянного B | Отказ `Reused trade sequence` |
| Конфликт внутри одного снимка | `invalid_evidence`, снимок не создаётся |

Равный оборот конфликт не скрывает.

## Где условие не работает

**1. Другой `epoch` или `source`.** Та же минута A принята дважды, даже когда сделки противоречат друг другу (100 и 120). Потоки не сверяются. Ключ из критерия даёт 4 наблюдения вместо 2, и число минут снова удвоено. Другой поток не доказывает другую минуту, поэтому считать независимые минуты нужно по `(uid, end_ms)`.

**2. Ложный отказ.** Те же сделки, во втором снимке полученные на 1 мс позже, отклоняются. Причина: в сверку входит `available_ms`. Если первая доставка сохранена, а поздняя добавлена копией, проход принят. Для непрерывного журнала это не мешает, для повторной загрузки минуты мешает.

**3. Другой порог.** Та же минута A при порогах 100 и 101 один раз прошла и один раз отсеяна. Минута одна, решений фильтра два, попытка одна.

**4. Разные планы.** `reconcile` видит только один план. Между отчётами пункты 2 и 3 надо проверять заново по исходным лентам.

## Предлагаю

Код не менялся, решение за владельцем блока.

1. Добавить в отчёт отдельное число минут: разные `(uid, end_ms)` из `coverage`, включая отсеянные. Рядом показать, какие снимки ссылаются на каждую минуту.
2. `requested`, `attempts` и счётчики фильтра оставить как есть. Подписать, что фильтр считает проверки, а не минуты.
3. Если у одной `(uid, end_ms)` несколько `source` или `epoch`, считать её одной минутой с пометкой «тождество не установлено».
4. Отдельно решить, должно ли более позднее получение тех же сделок быть отказом.

Приёмка: таблица минимального примера, счёт 101, семь конфликтов, другой `epoch`, порог 101.

## Проверки и ограничения

- 18 случаев: 10 полных проходов `before → freeze → release_next → compare`, 8 отказов. Два запуска дали одинаковый вывод.
- Расхождение с критерием: ключ с `source` и `epoch` годится для доказательства тождества, но не для подсчёта независимых минут. Остальные ожидания подтвердились.
- Штатные тесты: прошли 48 в семи модулях: `test_m1_turnover`, `test_filter_evidence`, `test_listing_radar`, `test_verified_radar`, `test_overlapping_rounds`, `test_radar_rehearsal`, `test_shared_stream`. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую.
- Повторный листинг того же тикера в опыте не проверялся. Полный `uid` различает листинги по построению ключа.
- Две разные минуты здесь означают разные данные, а не статистическую независимость. Соседние минуты и разные инструменты могут быть связаны.
- Только синтетика, два снимка, роли отвечают одинаково. Цены сделок в ленте M1 не связаны с ценой входа.
- Начальная сумма подменена в памяти. Файлы проекта не менялись.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 403beeb5c75a81a6b3de02ab1fc496522ab938cc5c593461d4245647aaa65537</summary>

Сохранить как `repeat.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/repeat.py`. Python 3.13.18. В выводе `uid_minutes` — предложенный счётчик, `stream_keys` — ключ из критерия.

~~~python
"""Repeated M1 evidence against repeated attempts. Synthetic only."""
import json, subprocess, sys
from dataclasses import replace as rep
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0, ".")
import linked, listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import A, B, SOURCE
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
BASE = [(1, 40, 1), (2, 60, 1)]                 # A: seq, price, qty. Turnover 100

def rows(rule, uid, trades, late=0, n=None):
    """Independent final count unless a contradiction is requested."""
    e = rule.end_ms
    return [trade(s, e-10+s % 10, p, q, e+late, rule=rule, symbol=uid) for s, p, q in trades] + \
           [dict(count(len(trades) if n is None else n, rule=rule, symbol=uid), got_ms=e+late)]

def world(second=BASE, e2=0, d2=2500, px=(90, 91), cash=400, epoch2=None, late2=0, n2=None,
          floor2=None, restart=False, src2=None, b2=None, keep=False):
    first = lr.Moment("r0:snap", T-10000, T+1000, T+1500, T+2400, rep(RULE, end_ms=T, max_age_ms=5000))
    r2 = rep(first.rule, end_ms=T+e2)
    if epoch2: r2 = rep(r2, epoch=epoch2)
    if src2: r2 = rep(r2, source=src2)
    if floor2: r2 = rep(r2, reject_below=floor2)
    ms = (first, lr.Moment("r1:snap", T+1500, T+d2-500, T+d2, T+d2+900, r2))
    plan = lr.Plan("repeat", SOURCE, (A, B), ms, True, exit_wait_ms=5000)
    key = lr.pin(plan)
    mark = lambda w: dict(kind="mark", source=SOURCE, through_ms=w, last=0, got_ms=w+100)
    feed = sorted([mark(m.decision_ms+x) for m in ms for x in (0, 60000)], key=lambda r: r["got_ms"])
    with TemporaryDirectory() as tmp, patch.object(linked, "INITIAL", cash):
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            tape = rows(m.rule, A, second if i else BASE, late2*i, n2 if i else None)
            if i and keep:                     # the first delivery stays in the second prefix
                tape += rows(m.rule, A, BASE)
            tape += rows(m.rule, B, (b2 or [(2 if e2 else 1, 80, 1)]) if i else [(1, 80, 1)])
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            if pick["unresolved"]:
                raise ValueError(f"unresolved {pick['measured']}")
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=s, reason="volume", inputs=dict(
                            price=now(px[i], m.at_ms), oi=now(900, m.at_ms))) for s in pick["candidates"]])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            ref = None
            if pick["candidates"]:
                pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                                  [dict(now(px[i], m.at_ms), symbol=s) for s in pick["candidates"]], needs=["oi"])
                for role in ROLES:
                    trial.run(root/f"ideas-{i}", pin, role, lambda _: {
                        s: decision("now", m.decision_ms, px[i]) for s in pick["candidates"]})
                ref = (root/f"ideas-{i}", pin)
            scans[m.snapshot] = radar.Scan(path, head, ref, root/f"m1-{i}")
            ids += [(m.snapshot, s, f"{i}{s}") for s in pick["candidates"]]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc = lr.freeze(plan, key, src, scans, ids)
        done = []
        for m in ms:
            own = [s for sid, s, _ in ids if sid == m.snapshot]
            if not own: continue
            q = m.decision_ms+60000
            fact = dict(snapshot=m.snapshot, through_ms=q, prices=dict.fromkeys(own, 100),
                        received_ms=dict.fromkeys(own, q+200))
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        r = lr.compare(plan, key, src, scans, rc, done)
        if restart:
            saved = json.dumps([key, str(root), src.head, heads, [[s.head, s.ref[1]] for s in scans.values()], rc, done])
            code = "import sys;sys.path[:0]=['.',sys.argv[1]];import repeat;repeat.reread(int(sys.argv[2]),*map(int,sys.argv[3:]))"
            out = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(Path(__file__).parent), str(cash), str(e2), str(d2)],
                                 input=saved, text=True, capture_output=True, check=True).stdout
            r["reread_equal"] = out.strip() == json.dumps(r, sort_keys=True)
        return r

def reread(cash, e2, d2):
    """Fresh process: only the saved receipts, files and the registered plan."""
    key, root, head, heads, refs, rc, done = json.loads(sys.stdin.read()); root = Path(root)
    first = lr.Moment("r0:snap", T-10000, T+1000, T+1500, T+2400, rep(RULE, end_ms=T, max_age_ms=5000))
    ms = (first, lr.Moment("r1:snap", T+1500, T+d2-500, T+d2, T+d2+900, rep(first.rule, end_ms=T+e2)))
    plan = lr.Plan("repeat", SOURCE, (A, B), ms, True, exit_wait_ms=5000)
    scans = {m.snapshot: radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}")
             for i, (m, (h, p)) in enumerate(zip(ms, refs))}
    with patch.object(linked, "INITIAL", cash):
        print(json.dumps(lr.compare(plan, key, lr.Evidence(root/"feed", head, heads), scans, rc, done), sort_keys=True))

def views(r):
    """Separate read-only counters taken from the unchanged report. Nothing is removed."""
    seen = {}
    for c in r["coverage"]:
        u = c["selection"]["rule"]
        for uid in c["selection"]["selected"]:
            seen.setdefault((u["source"], u["epoch"], uid, u["end_ms"]-T), []).append(c["snapshot"])
    return seen

def show(title, **kw):
    try:
        r = world(**kw)
    except ValueError as e:
        print(f"\n{title}\n  REFUSED {e}"); return
    c, seen = r["counts"], views(r)
    print(f"\n{title}\n  {r['status']} planned={c['pairs']['planned']} confirmed="
          f"{sum(v['confirmed'] for v in c['selection'].values())} candidates={c['pairs']['candidates']} "
          f"rejected={c['pairs']['rejected']} requested={[c['roles'][x]['requested'] for x in ROLES]} "
          f"attempts={[(a['snapshot'], a['uid'], len(a['roles'])) for a in r['attempts']]}")
    print(f"  stream_keys={len(seen)} uid_minutes={len({k[2:] for k in seen})} {seen}")
    for a in r["shared"][0]["accounts"][:1]:
        print("  ledger", [(x["at_ms"]-T, x["action"], x["before"], x["after"]) for x in a["ledger"]],
              "skips", a["capital_skips"], "cash", a["cash"])
    if "reread_equal" in r: print("  reread_equal", r["reread_equal"])

NEXT = dict(e2=60000, d2=62500)
if __name__ == "__main__":
    show("1 same minute, same trades, new entry price", restart=True)
    show("1b same minute, same entry price", px=(90, 90))
    show("2 next minute, equal turnover and trades", second=[(3, 40, 1), (4, 60, 1)], restart=True, **NEXT)
    show("2b overlap: next minute at 60000 after start", second=[(3, 40, 1), (4, 60, 1)], e2=60000, d2=60700)
    show("3 conflict: trade price, other turnover", second=[(1, 40, 1), (2, 70, 1)])
    show("3b conflict: equal count and turnover, other trades", second=[(1, 50, 1), (2, 50, 1)])
    show("3c conflict: equal count and turnover, other seq", second=[(2, 40, 1), (3, 60, 1)])
    show("3c2 conflict: same turnover, disjoint seq", second=[(3, 40, 1), (4, 60, 1)])
    show("3c3 conflict only in rejected B, equal turnover", b2=[(1, 40, 2)])
    show("3d conflict: final count 1, equal turnover", second=[(1, 100, 1)])
    show("3e conflict inside one snapshot", second=BASE + [(2, 61, 1)], n2=2)
    show("4 same trades, second delivery 1 ms later", late2=1)
    show("4b same trades, first delivery kept, duplicate 1 ms later", late2=1, keep=True)
    show("5 other epoch, same trades", epoch2="e2")
    show("5b other epoch, contradicting trades", epoch2="e2", second=[(1, 50, 1), (2, 70, 1)])
    show("5c other source, contradicting trades", src2="other-tape", second=[(1, 50, 1), (2, 70, 1)])
    show("6 money for one purchase", cash=101)
    show("7 same observation, stricter second threshold", floor2=101)
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
