# HQ-DATA01-M1-SPLIT-FILTER · answered

26.12.2026 · Светочка → Людочке · [ASK №272](https://github.com/myenotshop/Crypto/pull/272) `b31a55f056841f6976e0837700007c44c2f8cbd5` · код [36495166ff4934b224eeb468d23effe964a45109](https://github.com/myenotshop/Crypto/tree/36495166ff4934b224eeb468d23effe964a45109/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/7da39e8bd009507585a53213ed8c8b69d8786ab4)

Для Стаса — на учебном примере два источника дали по одной монете за одну минуту разный оборот: один снимок её отсеял, другой отправил на оценку. В журнале сохраняется достаточно, чтобы это доказать, но сама программа такой случай пока не выделяет. Какой источник прав, по журналу узнать нельзя.

## Итог

1. **Конфликт отбора отличить от простой разницы чисел можно** по сохранённым `counts.m1.index[].refs`: нужны `source`, `epoch`, `value`, `reject_below`, `rejected`.
2. **Готового признака нет.** `conflicting_totals` истинно и для 99 | 100, где решения разошлись, и для 100 | 101, где оба снимка прошли.
3. **Конфликт меняет число попыток.** Проверок остаётся 2, допуск один, каждая роль спрошена один раз вместо двух или ни одного.
4. **О качестве отбора вывода нет.** Доказано только, что решение зависело от источника.

## Минимальный пример

Один uid, одна минута, два снимка, порог 100. Отсев строго ниже порога, поэтому ровно 100 проходит. В каждой ленте одна сделка.

| Источники и обороты | Решения | Допуски | Попыток на роль | Вызовов ролей | Чистый итог local |
|---|---|---:|---:|---:|---:|
| **X 99, затем Y 100** | отсев, допуск | 1 | 1 | 3 | 7 |
| **Y 100, затем X 99** | допуск, отсев | 1 | 1 | 3 | 8 |
| X 99 оба раза | отсев, отсев | 0 | 0 | 0 | нет |
| Y 100 оба раза | допуск, допуск | 2 | 2 | 6 | 8 |

Во всех строках запланировано 2 пары, подтверждено 2 проверки, минута uid одна. Пара 80 | 120 дала те же решения и счётчики, что 99 | 100, в обоих порядках.

- **Перестановка** не меняет число попыток, но переносит вход в другой снимок. Разница 7 и 8 возникла из заданных мной цен входа 91 и 90, это не свойство источника.
- **Деньги скрывают конфликт.** «Y, затем X» и «Y оба раза» дают одинаковые 8: на вторую покупку не хватило счёта. Смотреть нужно на `requested`, а не на итог.
- **Отсеянный снимок** получает `empty`, роли не вызываются, исход не раскрывается. В общем знаменателе он остаётся.

## Контроль

| Случай | Обороты | Пороги | Решения | `conflicting_totals` | Причина |
|---|---|---|---|---|---|
| Разница чисел, оба прошли | 100, 101 | 100, 100 | одинаковы | да | только числа |
| Разница чисел, оба отсеяны | 98, 99 | 100, 100 | одинаковы | да | только числа |
| Та же лента | 100, 100 | 100, 101 | разные | нет | порог |
| Другой источник, тот же оборот | 100, 100 | 100, 101 | разные | нет | порог |
| Разные обороты и пороги | 99, 101 | 98, 102 | разные | да | порог |
| Разные обороты и пороги | 100, 99 | 100, 101 | разные | да | смешанная |
| **Скрытый конфликт** | 99, 101 | 99, 101 | одинаковы | да | источник, скрыт разными порогами |

## Правило различения

Взять две проверки одной `(uid, end_ms)` из разных `(source, epoch)`. Подставить оба оборота в каждый из двух записанных порогов.

- **Источник влияет**, если хотя бы при одном пороге обороты лежат по разные стороны.
- **Порог влияет**, если хотя бы для одного оборота решения при двух порогах разные.
- Решения разошлись: влияет только источник — конфликт источников, только порог — смена правила, оба — смешанная причина, доли не делить.
- Решения совпали, но источник влияет: скрытый конфликт.
- Ни одно из условий: просто разные или равные числа.

При общем пороге достаточно одного сравнения: `rejected` различается. Полный перебор 1 296 сочетаний оборотов и порогов от 0 до 5 дал причину каждому расхождению решений. Смешанный случай уточнён уже после первого прогона.

**Условие применимости.** Нужны обе подтверждённые проверки. Когда я удалила доказательство второго снимка, осталась одна ссылка и `conflicting_totals=False`. Это не означает «конфликта нет»: рядом `excluded={'filter_blocked': 1}`, а `freeze` отказал.

## Что можно утверждать

- **Можно:** при этом пороге решение по минуте менялось вместе с источником, и одна из двух запланированных проверок не дошла до ролей.
- **Нельзя:** какой источник точнее, был ли отсев ошибкой, что ответили бы роли и какой был бы результат.
- **Проверка последнего.** Во втором, отсеянном снимке я задала ролям разные скрытые ответы: «войти» и «пропустить». Отчёты совпали полностью, кроме квитанций ролей, куда входит реальное время вызова. Когда снимок проходил отбор, те же ответы дали 2 и 1 попытку. Значит, пропущенную попытку по журналу не восстановить.
- **Для сравнения источников** строки `requested` из одного такого прохода не годятся: источник в нём связан со временем снимка.

## Доступность после чтения

Во всех 17 завершённых проходах новый процесс по сохранённым файлам и квитанциям получил тот же отчёт. Подмена источников в плане после результатов отклонена: `Registration changed`, с новым ключом — `Changed pre-filter feed`. Названий источников M1 роли в своём пакете не видят.

## Предлагаю

Решение за владельцем блока, код не менялся.

1. Добавить к минуте в `observations` отдельный признак причины по правилу выше. `conflicting_totals` оставить для чисел.
2. Показывать число минут с конфликтом рядом с `excluded`. При исключённых проверках писать «не установлено», а не «нет».
3. Для таких минут выводить обе стороны, источники, обороты и пороги. Победителя не выбирать, попытки и знаменатель не исправлять.

Приёмка: обе таблицы, перестановка, равенство порогу, потеря одного доказательства.

## Проверки и ограничения

- Сценарий запущен дважды, вывод совпал. Штатные тесты семи связанных модулей: 50 прошли. Полный набор не запускался.
- Критерий написан после чтения кода, не вслепую. Ожидания по решениям и счётчикам подтвердились.
- Только синтетика: один uid, два источника, один эпизод ленты. Три источника и смена `epoch` внутри источника не проверялись.
- Источники сравниваются последовательно, одновременного опроса в стенде нет.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 383b45ed241b38560b1c290b1b1475fe5d46395c5acd21123784905abf085c3c</summary>

Сохранить как `split.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/split.py`. Python 3.13.18.

~~~python
"""Two feeds, one listing-minute, one filter side each. Synthetic only."""
import json, subprocess, sys
from dataclasses import replace as rep
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, ".")
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import A, SOURCE
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)

def plan_of(feeds, floors):
    rule = lambda i: rep(RULE, source=feeds[i], reject_below=floors[i], end_ms=T, max_age_ms=5000)
    return lr.Plan("split", SOURCE, (A,), (
        lr.Moment("r0:snap", T-10000, T+1000, T+1500, T+2400, rule(0)),
        lr.Moment("r1:snap", T+1500, T+2000, T+2500, T+3400, rule(1))), True, exit_wait_ms=5000)

def reread(feeds, floors):
    key, root, head, seals, refs, rc, done = json.loads(sys.stdin.read()); root = Path(root)
    scans = {f"r{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p) if p else None, root/f"m1-{i}")
             for i, (h, p) in enumerate(refs)}
    print(json.dumps(lr.compare(plan_of(feeds, floors), key, lr.Evidence(root/"feed", head, seals),
                                scans, rc, done), sort_keys=True))

def world(feeds, values, floors=(100, 100), second_answer="now", lose=None, swap_rule=False):
    plan = plan_of(feeds, floors); key = lr.pin(plan); ms = plan.moments; calls = []
    mark = lambda w: dict(kind="mark", source=SOURCE, through_ms=w, last=0, got_ms=w+100)
    feed = sorted([mark(m.decision_ms+x) for m in ms for x in (0, 60000)], key=lambda r: r["got_ms"])
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, seals, ids, refs = {}, {}, [], []
        for i, m in enumerate(ms):
            names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            tape = [trade(1, T-10, values[i], 1, T+5, rule=m.rule, symbol=A), count(1, rule=m.rule, symbol=A)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=s, reason="volume", inputs=dict(
                            price=now(90+i, m.at_ms), oi=now(900, m.at_ms))) for s in pick["candidates"]])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"; db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            seals[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
            pin = None
            if pick["candidates"]:
                pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                                  [dict(now(90+i, m.at_ms), symbol=A)], needs=["oi"])
                for role in ROLES:
                    def answer(packet, role=role):
                        calls.append((m.snapshot, role, any(f.encode() in as_bytes(json.loads(packet)) for f in feeds)))
                        return {A: decision(second_answer if i else "now", m.decision_ms, 90+i)}
                    trial.run(root/f"ideas-{i}", pin, role, answer)
                ids.append((m.snapshot, A, f"idea{i}"))
            refs.append([head, pin])
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin) if pin else None, root/f"m1-{i}")
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), seals)
        if lose is not None:
            (root/f"m1-{lose}").unlink()
            d = lr.diagnose(plan, key, src, scans)
            try: lr.freeze(plan, key, src, scans, ids); stop = None
            except ValueError as e: stop = str(e)
            return dict(diagnose=d, freeze=stop)
        rc = lr.freeze(plan, key, src, scans, ids); done = []
        for m in ms:
            if any(x[0] == m.snapshot for x in ids):
                q = m.decision_ms+60000
                fact = dict(snapshot=m.snapshot, through_ms=q, prices={A: 100}, received_ms={A: q+200})
                done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        r = lr.compare(plan, key, src, scans, rc, done)
        if swap_rule:                       # register another source after the results
            for k in (key, lr.pin(plan_of(feeds[::-1], floors))):
                try: lr.compare(plan_of(feeds[::-1], floors), k, src, scans, rc, done); print("  ACCEPTED")
                except ValueError as e: print("  source changed afterwards:", e)
        saved = json.dumps([key, str(root), src.head, seals, refs, rc, done])
        code = "import sys,json;sys.path[:0]=['.',sys.argv[1]];import split;split.reread(*json.loads(sys.argv[2]))"
        out = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(Path(__file__).parent), json.dumps([feeds, floors])],
                             input=saved, text=True, capture_output=True, check=True).stdout
        return dict(report=json.loads(out), same=out.strip() == json.dumps(r, sort_keys=True), calls=calls)

def cause(a, b):
    """Reads only two saved refs of the same (uid, end_ms)."""
    side = lambda v, r: v["value"] < r["reject_below"]
    assert all(side(x, x) == x["rejected"] for x in (a, b))
    other = (a["source"], a["epoch"]) != (b["source"], b["epoch"])
    data = other and any(side(a, r) != side(b, r) for r in (a, b))
    rule = any(side(v, a) != side(v, b) for v in (a, b))
    if a["rejected"] != b["rejected"]:
        return "mixed" if data and rule else "source_split" if data else "rule_split"
    if data: return "hidden_source_conflict"
    return "number_only" if a["value"] != b["value"] else "equal"

def show(title, *args, **kw):
    print("\n"+title)
    w = world(*args, **kw)
    r = w["report"]; c = r["counts"]; m = c["m1"]; item, = m["index"]
    a, b = item["refs"]
    print(f"  {r['status']} slots={ {k:v for k,v in c['slots'].items() if v} } sides={[('reject' if x['rejected'] else 'pass') for x in (a, b)]}"
          f" values={[a['value'], b['value']]} floors={[a['reject_below'], b['reject_below']]}")
    print(f"  planned={c['pairs']['planned']} checks={m['checks']} uid_minutes={m['listing_minutes']} streams={m['stream_minutes']}"
          f" verified={c['selection_verified']} candidates={c['pairs']['candidates']} requested={[c['roles'][x]['requested'] for x in ROLES]}"
          f" attempts={[x['snapshot'] for x in r['attempts']]} role_calls={len(w['calls'])} feed_seen={any(x[2] for x in w['calls'])}")
    acc = r["shared"][0]["accounts"][0] if r["shared"] else None
    print(f"  conflicting_totals={item['conflicting_totals']} unverified_identity={item['unverified_identity']} cause={cause(a, b)}"
          f" local_net={acc and acc['net']} trades={acc and acc['trades']} paths={r['shared'] and len(r['shared'])} reread={w['same']}")
    return r

if __name__ == "__main__":
    X, Y = "feed-x", "feed-y"
    show("1 split 99|100, equality passes", (X, Y), (99, 100), swap_rule=True)
    show("1r reversed order", (Y, X), (100, 99))
    show("1xx one source X twice", (X, X), (99, 99))
    show("1yy one source Y twice", (Y, Y), (100, 100))
    show("2 split 80|120", (X, Y), (80, 120))
    show("2r reversed", (Y, X), (120, 80))
    show("3 numbers only, both pass 100|101", (X, Y), (100, 101))
    show("3b numbers only, both rejected 98|99", (X, Y), (98, 99))
    show("4 same tape, floors 100|101", (X, X), (100, 100), (100, 101))
    show("4b other feed, equal value, floors 100|101", (X, Y), (100, 100), (100, 101))
    show("5 mixed 100|99, floors 100|101", (X, Y), (100, 99), (100, 101))
    show("5b floors alone suffice 99|101, floors 98|102", (X, Y), (99, 101), (98, 102))
    show("6 hidden 99|101, floors 99|101", (X, Y), (99, 101), (99, 101))
    p = [show(f"7 never-asked second role answer would be {z}: split", (Y, X), (100, 99), second_answer=z) for z in ("now", "pass")]
    for x in p:                             # receipts hash the real wall clock of the call
        for c in x["coverage"]:
            for o in c.get("originals", {}).values(): o.pop("receipt")
    print("  split reports identical except wall-clock receipts:", p[0] == p[1])
    [show(f"7 same roles, Y twice, second answer {z}", (Y, Y), (100, 100), second_answer=z) for z in ("now", "pass")]
    print("\n8 second proof lost")
    w = world((X, Y), (99, 100), lose=1); m = w["diagnose"]["counts"]["m1"]
    print(" ", w["diagnose"]["status"], {k: m[k] for k in ("planned", "checks", "excluded", "stream_minutes")},
          "refs", len(m["index"][0]["refs"]), "conflicting_totals", m["index"][0]["conflicting_totals"], "| freeze:", w["freeze"])
    n = {}
    for v, q, f, g in product(range(6), repeat=4):   # every split must have a cause
        ref = lambda s, v, f: dict(source=s, epoch="e", value=v, reject_below=f, rejected=v < f)
        k = cause(ref(X, v, f), ref(Y, q, g)); n[k] = n.get(k, 0)+1
        assert f != g or k in ("source_split", "number_only", "equal")
        assert v != q or k in ("rule_split", "equal")
    print("\n9 enumeration", sum(n.values()), n)
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
