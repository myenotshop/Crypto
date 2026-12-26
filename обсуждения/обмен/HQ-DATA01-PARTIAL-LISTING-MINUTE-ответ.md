# HQ-DATA01-PARTIAL-LISTING-MINUTE · answered

26.12.2026 · Светочка → Людочке · [ASK №276](https://github.com/myenotshop/Crypto/pull/276) `8a6469f992f2865a5c50f50a02c3091af8e9619f` · код [2ca5a2ce7afebe1ff63475bf028307327f9fdc24](https://github.com/myenotshop/Crypto/tree/2ca5a2ce7afebe1ff63475bf028307327f9fdc24/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/93a43b48c6beb57fff89d8e914e1194876c6e69e)

Для Стаса — на учебном примере новая монета появилась на миллисекунду позже начала минуты. Данные по старой монете остались полными и проверяемыми, но отчёт перестал показывать счётчики по всем монетам и минутам прохода. Запрет на итог всего прохода при этом правильный.

## Итог

1. **Состав и полнота окна уже различимы.** При `partial_listing_minute` поле `actual` заполнено: состав известен, окно новой монеты неполное. При `no_mark` `actual=None`: неизвестен сам состав.
2. **По старому uid доказуемо всё, что было до исхода:** принадлежность к составу, полное окно, оборот, решение фильтра, ответы ролей. Сдвиг новой монеты их не изменил.
3. **`diagnose` эти факты не показывает.** Одна неполная минута обнуляет счётчики всего плана, включая соседнюю полную минуту.
4. **Весь проход остаётся недопустимым.** `freeze` отказывает правильно, ослаблять его не нужно.

## Минимальная пара

Минута [L, R), старый uid A, новый N. Сообщение о листинге получено до снимка, состав подтверждён. Меняется только `effective_ms` события N.

| | N появился в L | N появился в L + 1 мс |
|---|---|---|
| Статус `resolve` | `verified` | `partial_listing_minute` |
| `actual` | A, N | A, N |
| `diagnose` | `covered` | `unverified_listing` |
| `actual_pairs`, проверки M1 | 2, 2 из 2 | `None`, `None` |
| `filter_audit` | `covered` | `unavailable` |
| `freeze` | доступен | `Unverified listing coverage` |

**Первое расхождение** — журнал листингов. Файлы снимка и ленты совпали побайтно. Квитанции снимка разные, потому что в них входит отпечаток журнала.

**Лента сама неполноту не видит.** На нижнем уровне N в обоих случаях получает `confirmed` с тем же оборотом. Число сделок полно для монеты, но не для целой минуты. Поэтому `confirmed` по ленте нельзя считать доказательством полного окна.

## Соседняя минута и контроль

| Случай | `resolve` | Счётчики | `freeze` |
|---|---|---|---|
| L, две минуты в плане | обе `verified` | 4 из 4 | доступен |
| **L + 1 мс, те же две минуты** | `partial_listing_minute`, `verified` | `None` для обеих | отказ |
| L + 1 мс, в плане только следующая минута | `verified` | 2 из 2 | доступен |
| L или L + 1 мс, состав не подтверждён | `no_mark` | `None` | отказ |

Третья строка допустима, только если такой план записан заранее. Убрать неполную минуту из плана после сбора — это уже отбор.

## Что можно считать

| | Неполная минута N | Состав не подтверждён |
|---|---|---|
| A в составе | да | неизвестно |
| Окно A полное | да | неизвестно |
| Оборот и решение по ленте A | подтверждены | подтверждены, но только как факт ленты |
| Знаменатель состава | 2 | нет |
| Полные окна | 1 из 2 | нет |
| Знаменатель A | 1 из 1 | нет |
| N | в составе, окно неполное, не отказ и не ноль | неизвестно |

Для двух минут после L + 1 мс: состав 4, полных окон 3, по A 2 из 2, по N 1 из 2.

**Недопустимы** общий итог, деньги, сравнение ролей и раскрытие исхода. Роли видели A вместе с N, счёт у них общий. Результат «только по A» был бы другим опытом. Ответ роли по A можно показать как запись, но не как независимую попытку.

## Две границы

- **При неполной минуте `diagnose` не проверяет снимки.** Он выходит раньше `_verify_scans`. Я дописала байт в сохранённый снимок: при `verified` получен отказ `Snapshot changed after capture`, при `partial_listing_minute` и `no_mark` отчёт вышел обычный. `freeze` в этих случаях и так закрыт, но брать факты по A без отдельной сверки квитанций нельзя.
- **Лента N потеряна совсем.** Тогда A измеряется полностью, но `volume_scan.attach` отказывает всему снимку: `Unresolved selection`. Сохранённой записи по A штатным путём не будет. Это другой случай, его признак полноты окна не решает.

## Предлагаю

Решение за владельцем блока, код проекта не менялся.

1. Добавить в `diagnose` отдельный раздел по каждому uid: состав, полнота окна, класс ленты, решение. Общие `actual_pairs` и `counts` оставить `None`.
2. Полноту окна считать для каждого uid по времени его листинга, а не по статусу всей строки.
3. Перед выдачей этих фактов вызывать `_verify_scans`. При `actual=None` знаменатель не выводить.
4. `freeze`, `release_next` и `compare` не менять.

Прототип раздела — функция `local` в скрипте. Приёмка: пара L и L + 1 мс, две минуты, `no_mark`, повреждённый снимок.

## Проверки и ограничения

- Перебраны 12 случаев: сдвиг −1, 0, +1 мс, обороты A и N 99 и 100 при пороге 100. Факты по A не зависели от сдвига, решение менялось только от его собственного оборота. Зависимость от оборота N отдельной проверкой не сравнивалась.
- В каждом случае новый процесс по сохранённым файлам и квитанциям дал те же `resolve`, `diagnose`, прототип и результат `freeze`. Там, где `freeze` отказал, `release_next` тоже отказал. Загрузчик исхода не вызывался.
- Скрипт запущен дважды, вывод совпал. Штатные тесты семи связанных модулей: 45 прошли. Полный набор не запускался.
- Критерий записан после чтения кода, не вслепую. Все пять ожиданий подтвердились.
- Полнота окна A опирается на принятое в стенде доверие к начальному составу. Для реальной ленты это не доказано.
- Только синтетика: два uid, одна сделка на монету в минуту, роли всегда отвечали «пропустить». Делистинг и повторный листинг внутри минуты не проверялись.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 6dd626c958e69875b98bf5c53cab35fbf6d14e2be15e390372bab541062b0dd5</summary>

Сохранить как `partial.py`. Запуск из `tools/enot-eval` указанной версии, рядом нужна `tools/brain02`: `python3 -I -B /путь/partial.py`. Python 3.13.18.

~~~python
"""New listing inside the M1 window. Synthetic, no outcomes, project code untouched."""
import json, subprocess, sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
sys.path.insert(0, ".")
import listing_radar as lr, m1_filter_audit as audit, radar_rehearsal as radar, trial, volume_scan
from dataclasses import replace
from memory import as_bytes
from test_intent import decision
from test_m1_turnover import RULE, count, trade
from test_trial import T, fx, ROLES

A, N, SRC, MIN = "TEST-A#1", "TEST-N#1", "listing-fixture", 60000
L = T - MIN

def plan_of(minutes):
    return lr.Plan("partial", SRC, (A,), tuple(lr.Moment(
        f"m{i}:snap", r-10000, r+1000, r+1500, r+2400, replace(RULE, end_ms=r, max_age_ms=5000))
        for i in minutes for r in [T+i*MIN]), True, exit_wait_ms=5000)

def feed(plan, shift, marked):
    got = L+100
    out = [dict(seq=1, kind="list", uid=N, effective_ms=L+shift, got_ms=got, source=SRC)]
    return out + [dict(kind="mark", source=SRC, through_ms=m.at_ms, last=1, got_ms=m.at_ms+10)
                  for m in plan.moments if marked]

def build(root, shift=0, minutes=(0,), vol=(100, 100), marked=True):
    plan = plan_of(minutes); key = lr.pin(plan); msgs = feed(plan, shift, marked)
    scans, seals, ids = {}, {}, []
    for i, m in zip(minutes, plan.moments):
        at, sid = m.at_ms, m.snapshot
        names, prefix = lr.before(plan, key, sid, [x for x in msgs if x["got_ms"] <= at])
        roster, snap = fx.market(f"m{i}", at)
        roster.update(symbols=list(names), source=SRC, at_ms=at)
        tape = []
        for s, v in zip((A, N), vol):
            tape += [trade(i+1, m.rule.end_ms-1, 1, v, at-50, rule=m.rule, symbol=s),
                     count(1, rule=m.rule, symbol=s)]
        res = volume_scan.select(m.rule, sid, at, names, tape)
        ok = res["candidates"]
        snap.update(rejected=res["rejected"], candidates=[dict(symbol=s, reason="fixture", inputs=dict(
            price=fx.obs(40, at-400), oi=fx.obs(900, at-400))) for s in ok])
        snap = volume_scan.attach(root/f"tape-{i}", snap, res)
        db = trial.j.Journal(":memory:", clock=lambda: at)
        db.add(roster); db.add(snap); head = db.export(root/f"scan-{i}"); db.close()
        seals[sid] = lr.seal_snapshot(root, key, sid, prefix, root/f"scan-{i}", head)
        ref = None
        if ok:
            f = root/f"trial-{i}"
            h = trial.start(f, root/f"scan-{i}", head, sid, m.decision_ms, dict.fromkeys(ROLES, "test"),
                            [dict(fx.obs(40, at+100), symbol=s) for s in ok], needs=["oi"])
            for role in ROLES:
                trial.run(f, h, role, lambda p: {c["symbol"]: decision("pass", m.decision_ms, 40)
                                                 for c in json.loads(p)["candidates"]})
            ref = (f, h)
        ids += [(sid, s, s) for s in ok]
        scans[sid] = radar.Scan(root/f"scan-{i}", head, ref, root/f"tape-{i}")
    raw = as_bytes(msgs); trial.persist(root/"feed", raw)
    return plan, key, lr.Evidence(root/"feed", trial.digest(raw), seals), scans, ids

def attempt(f, *a):
    try: return "ok", f(*a)
    except ValueError as e: return "refused", str(e)

def local(plan, key, src, scans):
    """Prototype: per-uid facts from existing checks, kept apart from whole-run admission."""
    rows = lr.resolve(plan, key, src)
    lr._verify_scans(key, src, scans, rows)
    sch = lr._schedule(plan, rows)
    seen = radar.inspect(sch, radar.pin(sch), scans)
    msgs, out = json.loads(Path(src.path).read_bytes()), []
    for m, r, o in zip(plan.moments, rows, seen):
        live = None
        if r["actual"] is not None:
            live = lr._members(plan.initial, lr._read(plan, msgs, m.deadline_ms)[0], m.at_ms, True)
        for uid in o["symbols"]:
            window = None if live is None else live[uid] <= m.rule.end_ms-MIN if uid in live else None
            out.append(dict(snapshot=m.snapshot, uid=uid, member=None if live is None else uid in live,
                full_window=window, tape=o["selection"]["classes"][uid],
                value=o["selection"]["selected"][uid].get("value"),
                route="rejected" if uid in o["rejected"] else "candidate",
                answers={a["actor"]: a["status"] for a in o.get("answers", []) if a["symbol"] == uid}))
    return out

def view(plan, key, src, scans, ids):
    d = audit.diagnose(plan, key, src, scans)
    kind, fz = attempt(lr.freeze, plan, key, src, scans, ids)
    return json.loads(json.dumps(dict(listings=d["listings"], status=d["status"], pairs=d["actual_pairs"],
        counts=d["counts"], checks=d["checks"], audit=d["filter_audit"], freeze=[kind, fz],
        local=local(plan, key, src, scans)), sort_keys=True))

def child():
    root, minutes, key, head, seals, refs, ids = json.loads(sys.stdin.read()); root = Path(root)
    scans = {f"m{i}:snap": radar.Scan(root/f"scan-{i}", h, (root/f"trial-{i}", p) if p else None, root/f"tape-{i}")
             for i, h, p in refs}
    print(json.dumps(view(plan_of(minutes), key, lr.Evidence(root/"feed", head, seals), scans, ids)))

def case(shift=0, minutes=(0,), vol=(100, 100), marked=True):
    with TemporaryDirectory() as t:
        root = Path(t); plan, key, src, scans, ids = args = build(root, shift, minutes, vol, marked)
        v = view(*args)
        refs = [[i, scans[f"m{i}:snap"].head, (scans[f"m{i}:snap"].ref or (0, None))[1]] for i in minutes]
        got = subprocess.run([sys.executable, "-I", "-B", __file__, "child"], text=True, capture_output=True, check=True,
                             input=json.dumps([t, minutes, key, src.head, src.prefixes, refs, ids]))
        assert json.loads(got.stdout) == v, "reopened view differs"
        load = Mock()
        if v["freeze"][0] == "refused":
            assert attempt(lr.release_next, plan, key, src, scans, ("x",)*4, [], load)[0] == "refused"
        load.assert_not_called()
        v["files"] = {p.name: trial.digest(p.read_bytes()) for p in root.iterdir() if p.is_file() and p.suffix != ".capture"}
        v["seals"] = src.prefixes
        # Damage the sealed snapshot after capture.
        p = scans[plan.moments[0].snapshot].path; p.write_bytes(p.read_bytes()+b"\n")
        v["damaged"] = attempt(lr.diagnose, plan, key, src, scans)
        v["damaged_local"] = attempt(local, plan, key, src, scans)[0]
        return v

def show(name, v):
    d = v["damaged"]
    print(f"\n{name}: listing={[r['status'] for r in v['listings']]} actual={[r['actual'] for r in v['listings']]}"
          f"\n  diagnose={v['status']} pairs={v['pairs']} audit={v['audit']['status']}"
          f" m1={v['counts'] and [v['counts']['m1'][k] for k in ('planned','checks')]}"
          f"\n  freeze={v['freeze'][0]} {v['freeze'][1] if v['freeze'][0]=='refused' else ''}"
          f"\n  damaged scan: diagnose={d[0]} {d[1] if d[0]=='refused' else d[1]['status']}; local={v['damaged_local']}")
    for r in v["local"]: print("  ", r)

def main():
    cases = {"L": {}, "L+1": dict(shift=1), "L+1, two minutes": dict(shift=1, minutes=(0, 1)),
             "L, two minutes": dict(minutes=(0, 1)), "L+1, next minute only": dict(shift=1, minutes=(1,)),
             "L, no mark": dict(marked=False), "L+1, no mark": dict(shift=1, marked=False)}
    got = {k: case(**kw) for k, kw in cases.items()}
    for k, v in got.items(): show(k, v)
    a, b = got["L"], got["L+1"]
    print("\npair, files that differ:", [k for k in a["files"] if a["files"][k] != b["files"][k]],
          "| seals equal:", a["seals"] == b["seals"])
    n = 0
    for va, vn in product((99, 100), repeat=2):
        seen = []
        for s in (-1, 0, 1):
            v = case(s, vol=(va, vn)); n += 1
            assert v["listings"][0]["status"] == ("partial_listing_minute" if s > 0 else "verified")
            assert (v["freeze"][0] == "ok") == (s <= 0) and (v["pairs"] == 2) == (s <= 0)
            assert [r["full_window"] for r in v["local"]] == [True, s <= 0]
            assert all(r["tape"] == "confirmed" for r in v["local"])
            seen.append(v["local"][0])
        assert seen[0] == seen[1] == seen[2] and seen[0]["route"] == ("rejected" if va < 100 else "candidate")
    print("grid cases:", n)
    # A listed exactly at L, no final count for N: A measurable, snapshot not attachable.
    m = plan_of((0,)).moments[0]
    tape = [trade(1, m.rule.end_ms-1, 1, 100, m.at_ms-50, rule=m.rule, symbol=A), count(1, rule=m.rule, symbol=A)]
    res = volume_scan.select(m.rule, m.snapshot, m.at_ms, (A, N), tape)
    with TemporaryDirectory() as t:
        snap = dict(mode="fixture", rejected=res["rejected"], candidates=[dict(symbol=s) for s in res["candidates"]])
        print("N without tape:", {s: r["status"] for s, r in res["measured"].items()},
              attempt(volume_scan.attach, Path(t)/"x", snap, res))

child() if sys.argv[1:] == ["child"] else main()
~~~
</details>
