# HQ-DATA01-M1-UNRESOLVED-PEER · answered

26.12.2026 · Светочка → Людочке · [ASK №280](https://github.com/myenotshop/Crypto/pull/280) `669f5cb59803a80282ed2e3ffa6fdeadd3e604fb` · код [a055beee86adb6d555e192f15a28a986108be1cc](https://github.com/myenotshop/Crypto/tree/a055beee86adb6d555e192f15a28a986108be1cc/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/58e052e330f73dbbc0ef14106ee4f23d3aaca412)

Для Стаса — на учебном примере по одной монете вовремя не пришло число сделок, и программа правильно не засчитала отбор. Но вместе с ним пропал и готовый расчёт по второй, исправной монете. После перезапуска нельзя узнать даже то, была ли попытка.

## Итог

1. **Первая точка потери — проверка в начале `volume_scan.attach`.** При непустом `unresolved` она отказывает раньше, чем `trial.persist` запишет доказательство. До этого `select` уже собрал его целиком, с лентой A.
2. **Штатно восстанавливается только состав A и N.** Оборот A, его решение и сам факт попытки не восстанавливаются.
3. **Отказ `attach` правильный.** Не хватает записи о незавершённой попытке, а не разрешения на неполный снимок.
4. **Нужна отдельная квитанция:** байты `proof` и их отпечаток, сохранённый в момент отбора вне папки прогона. На прототипе новый процесс по ней восстановил A, а N остался неизвестным.

## Минимальная пара

Одна минута, состав подтверждён, лента A одна и та же, порог 100. Различается только число сделок N.

| | Нет числа или пришло через 1 мс после среза | Своевременный ноль |
|---|---|---|
| A в `select` | `complete`, оборот 99, отсев | то же самое |
| N в `select` | `no_data`, `missing_count` | `complete`, 0 сделок, отсев |
| `attach` | `Unresolved selection` | записал |
| Файлы после попытки | только журнал листингов | ещё доказательство, снимок, квитанция |
| `resolve` в новом процессе | `verified`: A, N | `verified`: A, N |
| `diagnose` | `Missing snapshot receipt` | `covered`, 2 из 2 |
| `freeze` | `Missing snapshot receipt` | доступен |

При обороте A 100 картина та же, только A становится кандидатом.

**Свидетельство именно потеряно, а не скрыто.** После перезапуска побайтно совпали файлы шести вариантов: числа нет, число опоздало, попытки не было, каждый при обороте A 99 и 100.

**Отсутствие и опоздание неразличимы уже в `select`.** Доказательства совпали побайтно, потому что позднее сообщение в срез не попадает. Квитанция подтвердит «на момент среза числа не было», но не причину.

## Что чем подтверждается

| | В момент отбора | Штатно после перезапуска | С отдельной квитанцией |
|---|---|---|---|
| Состав A, N | да | да | да, по журналу листингов |
| Была ли попытка | да | нет | да |
| Оборот и решение A | подтверждены | неизвестны | подтверждены как факт ленты |
| N | нет данных | неизвестно | нет данных на момент среза |
| Почему нет числа N | неизвестно | неизвестно | неизвестно |
| Допуск к исходу | нет | нет | нет |

## Знаменатель

- **Состав: 2** во всех случаях. Убирать N или весь снимок нельзя.
- **Подтверждённых проверок:** штатно 0 из 2, с квитанцией 1 из 2 (A). N идёт отдельно как `no_data`: не ноль, не отсев, не кандидат.
- **Попытка отбора: 1, незавершённая.** Штатно её не отличить от незапущенной.
- **Кандидат A при обороте 100 — не сигнал.** Роли его не видели, снимка нет.

## Безопасный предел восстановления

**Повторный расчёт по внешней ленте сам по себе не доказательство.** С исходными временами получения он дал те же байты. Но сверить их не с чем:

- Изменённая цена сделки A дала оборот 198 вместо 99, и A из отсева стал кандидатом. Ошибки не было.
- Опоздавшее число N с подставленным ранним временем и часами записи, выставленными на срез, прошло всё: `covered`, `freeze` доступен.
- То же с честными часами записи, на 10 минут позже, остановлено: `Wrong roster capture time`.
- При сохранённом исходном отпечатке подменённое доказательство отклонено: `head mismatch`.

Сдвигать срез тоже нельзя: через 1 мс опоздавший ноль уже виден, и N превращается в отсев. Это другая попытка вне плана.

## Соседняя минута

В плане две минуты, незавершена одна. `diagnose` отказывает целиком, исправная минута тоже не видна. Порядок минут не важен.

Причина в том, что квитанцию снимка создаёт `seal_snapshot`, а ему нужен готовый файл. Когда я вручную передала запись с `seal=None`, `diagnose` дал `partial`: 4 пары, проверено 2, `missing` 2, а `freeze` по-прежнему отказал. Это обход для опыта, не штатный путь. Он пересекается с твоей проверкой квитанций, поэтому дальше я его не разбирала.

## Предлагаю

Решение за владельцем блока, код проекта не менялся.

1. После `select` и до `attach` сохранять `proof` отдельной квитанцией незавершённой попытки. Привязать её к регистрации, снимку и квитанции состава. Отпечаток хранить вне папки прогона.
2. Показывать её отдельным статусом, например `unresolved_selection`, а не `missing` и не `filter_blocked`.
3. Не передавать её в `freeze`, `release_next` и `compare`. Проверку в `attach` не ослаблять.

Приёмка: пара из таблицы, обороты A 99 и 100, незапущенная попытка, подменённый файл, две минуты. Прототип — функции `keep` и `reopen` в скрипте. Он привязан к правилу, снимку и срезу, но не к регистрации плана.

## Проверки и ограничения

- Новый процесс получал только пути, отпечатки и квитанции, без объектов из памяти. Скрипт запущен дважды, вывод совпал.
- Штатные тесты семи связанных модулей: 45 прошли. Полный набор не запускался.
- Критерий записан после чтения кода, не вслепую. Все пять ожиданий подтвердились.
- Функции раскрытия и сравнения не вызывались, исходов в опыте нет.
- Подделка с ранним временем проверена в чистой папке. После незавершённой попытки там был бы только журнал листингов, поэтому помешать нечему.
- Только синтетика: два uid, одна сделка A в минуту, роли отвечали «пропустить». Обрыв процесса между `select` и `attach` и противоречивая лента N не проверялись.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details>
<summary>Скрипт: python -I -B peer.py путь/к/tools/enot-eval на a055beee (рядом нужен tools/brain02)</summary>

~~~python
"""python -I -B peer.py <tools/enot-eval at a055beee>. Synthetic only."""
import json, subprocess, sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import filter_evidence as ev, listing_radar as lr, m1_filter_audit as audit
import radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_trial import T, fx, ROLES
from test_intent import decision
from test_m1_turnover import RULE, count, trade

A, N = "TEST-A#1", "TEST-N#1"
SRC = "listing-fixture"
def plan(n):
    return lr.Plan("peer", SRC, (A, N), tuple(lr.Moment(f"p{i}:snap", r-10000, r+1000, r+1500, r+1400,
        replace(RULE, end_ms=r)) for i, r in enumerate((T, T+60000)[:n])), check_entries=False, exit_wait_ms=None)

def tape(m, case, a):
    r = m.rule; out = [trade(1 + (r.end_ms-T)//60000, r.end_ms-1, 1, a, r.end_ms+20, rule=r, symbol=A),
                       count(1, rule=r, symbol=A)]
    if case == "late": out.append(dict(count(0, rule=r, symbol=N), got_ms=m.at_ms+1))
    if case == "zero": out.append(count(0, rule=r, symbol=N))
    return out

def attempt(P, m, i, key, root, case, a, prefix, clock=None):
    """Normal order: select, attach, export, seal, roles. Late rows never reach select."""
    feed = [x for x in tape(m, case, a) if x["got_ms"] <= m.at_ms]
    res = volume_scan.select(m.rule, m.snapshot, m.at_ms, (A, N), feed)
    roster, snap = fx.market(f"p{i}", m.at_ms)
    roster.update(symbols=[A, N], source=SRC, at_ms=m.at_ms)
    snap.update(rejected=res["rejected"], candidates=[dict(symbol=s, reason="v", inputs=dict(
        price=fx.obs(40, m.at_ms-400), oi=fx.obs(900, m.at_ms-400))) for s in res["candidates"]])
    proof = root/f"volume-{i}"
    try: snap = volume_scan.attach(proof, snap, res)
    except ValueError as e: return res, None, str(e), prefix
    path = root/f"scan-{i}"
    db = trial.j.Journal(":memory:", clock=lambda: clock or m.at_ms)
    try: db.add(roster); db.add(snap); head = db.export(path)
    finally: db.close()
    receipt = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
    ref = None
    if res["candidates"] and not clock:
        d = root/f"trial-{i}"
        k = trial.start(d, path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
            [dict(fx.obs(40, m.at_ms+100), symbol=s) for s in res["candidates"]], needs=["oi"])
        for role in ROLES:
            trial.run(d, k, role, lambda p: {x["symbol"]: decision("pass", m.decision_ms, 40)
                                             for x in json.loads(p)["candidates"]})
        ref = (d, k)
    return res, radar.Scan(path, head, ref, proof), "ok", receipt

def world(root, cases, a=99, clock=None):
    P = plan(len(cases)); key = lr.pin(P)
    msgs = [dict(kind="mark", source=SRC, through_ms=m.at_ms, last=0, got_ms=m.at_ms+10) for m in P.moments]
    scans, pre, results, notes = {}, {}, [], []
    for i, (m, case) in enumerate(zip(P.moments, cases)):
        _, prefix = lr.before(P, key, m.snapshot, [x for x in msgs if x["got_ms"] <= m.at_ms])
        if case == "never": pre[m.snapshot] = prefix; results.append(None); notes.append("not run"); continue
        r, scan, note, pre[m.snapshot] = attempt(P, m, i, key, root, case, a, prefix, clock)
        if scan: scans[m.snapshot] = scan
        results.append(r); notes.append(note)
    raw = as_bytes(msgs); trial.persist(root/"listing.json", raw)
    src = [str(root/"listing.json"), trial.digest(raw), pre]
    data = {k: [str(v.path), v.head, v.ref and [str(v.ref[0]), v.ref[1]], str(v.proof)] for k, v in scans.items()}
    return results, notes, json.dumps([len(cases), key, src, data])

def restore(payload, open_seal):
    n, key, (p, h, pre), data = json.loads(payload)
    if open_seal: pre = {k: v if type(v) is dict else dict(prefix=v, seal=None) for k, v in pre.items()}
    P = plan(n); src = lr.Evidence(Path(p), h, pre)
    scans = {k: radar.Scan(Path(p), h, r and (Path(r[0]), r[1]), Path(q)) for k, (p, h, r, q) in data.items()}
    def go(f):
        try: return f()
        except Exception as e: return f"{type(e).__name__}: {e}"
    def show(d):
        if type(d) is str: return d
        m = d["counts"]["m1"]
        return dict(status=d["status"], pairs=d["actual_pairs"], m1=[m["checks"], m["planned"], m["excluded"]],
                    per_uid=[[c["snapshot"], c["uid"], c["status"], c["confirmed"]] for c in d["checks"]])
    fr = go(lambda: lr.freeze(P, key, src, scans, [(m.snapshot, c, c) for m in P.moments if m.snapshot in scans
         for c in [x["symbol"] for x in trial.j.load(scans[m.snapshot].path, scans[m.snapshot].head)[-1]["candidates"]]]))
    return dict(resolve=[[r["status"], r["actual"]] for r in lr.resolve(P, key, src)],
                diagnose=show(go(lambda: audit.diagnose(P, key, src, scans))),
                freeze=fr if type(fr) is str else "ok")

# Separate receipt prototype. Head must be retained outside the folder at A.
def keep(path, res):
    trial.persist(path, res["proof"]); return trial.digest(res["proof"])
def reopen(rule, sid, at, path, head):
    raw = Path(path).read_bytes()
    if trial.digest(raw) != head: return "head mismatch"
    r = volume_scan.select(rule, sid, at, (A, N), json.loads(raw)["messages"])
    if r["proof"] != raw: return "derived mismatch"
    route = lambda s: "rejected" if s in r["rejected"] else "candidate" if s in r["candidates"] else None
    return {s: [r["measured"][s]["status"], r["measured"][s].get("value"), r["measured"][s].get("reason"), route(s)] for s in (A, N)}

def child(mode, arg):
    out = subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], mode], input=json.dumps(arg),
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)

def main():
    M = plan(1).moments[0]
    def files(d): return {str(f.relative_to(d)): f.read_bytes() for f in sorted(d.rglob("*")) if f.is_file()}
    with TemporaryDirectory() as t:
        t = Path(t); mem, disk = {}, {}
        for a in (99, 100):
            for case in ("missing", "late", "zero", "never"):
                root = t/f"{case}{a}"; root.mkdir()
                (res,), note, pay = world(root, [case], a); mem[case, a] = res; disk[case, a] = files(root)
                print(f"\n== A={a} N={case}: attach {note[0]}; files {list(files(root))}")
                if res: print("  select:", {s: res["measured"][s] for s in (A, N)}, "cand", res["candidates"], "rej", list(res["rejected"]), "unres", res["unresolved"])
                for o in (False, True):
                    r = child("restore", [pay, o]); print("  new process", "seal=None" if o else "as retained", json.dumps(r, ensure_ascii=False))
        print("\nproof missing == late:", all(mem["missing", a]["proof"] == mem["late", a]["proof"] for a in (99, 100)))
        for a in (99, 100):
            print("A measured equal in three cases", a, len({as_bytes(mem[c, a]["measured"][A]) for c in ("missing", "late", "zero")}) == 1)
        lost = [disk[c, a] for a in (99, 100) for c in ("missing", "late", "never")]
        print("disk identical for missing/late/never x A 99/100:", all(x == lost[0] for x in lost))

        print("\n== two minutes")
        for cases in (["late", "zero"], ["zero", "late"], ["zero", "zero"]):
            root = t/("two"+"".join(cases)); root.mkdir(); _, note, pay = world(root, cases)
            for o in (False, True): print(cases, "seal=None" if o else "as retained", json.dumps(child("restore", [pay, o]), ensure_ascii=False))

        print("\n== separate receipt, new process")
        for a in (99, 100):
            for case in ("missing", "late"):
                p = t/f"keep-{case}-{a}"; h = keep(p, mem[case, a]); print(a, case, h[:12], child("reopen", [str(p), h]))
        p = t/"forged"; back = volume_scan.select(M.rule, M.snapshot, M.at_ms, (A, N), tape(M, "zero", 99))
        keep(p, back); print("forged zero against original head:", child("reopen", [str(p), trial.digest(mem["late", 99]["proof"])]))

        print("\n== replay from an outside tape")
        full = tape(M, "late", 99)
        again = volume_scan.select(M.rule, M.snapshot, M.at_ms, (A, N), full)
        print("honest receive clock gives original bytes:", again["proof"] == mem["late", 99]["proof"], again["unresolved"])
        edited = [dict(x, price=2) if x["kind"] == "trade" else x for x in full]
        e = volume_scan.select(M.rule, M.snapshot, M.at_ms, (A, N), edited)
        print("edited A trade, no head to compare:", e["measured"][A], e["candidates"])
        for clock in (None, M.at_ms+600000):      # late count backdated, same folder as the lost attempt
            root = t/f"back{clock}"; root.mkdir()
            _, note, pay = world(root, ["zero"], 99, clock)
            print("backdated count, export clock", "forged to A" if clock is None else "honest +10 min", note, json.dumps(child("restore", [pay, False]), ensure_ascii=False))
        try: volume_scan.select(M.rule, M.snapshot, M.at_ms+1, (A, N), full); r = volume_scan.select(M.rule, M.snapshot, M.at_ms+1, (A, N), full); print("cut moved +1 ms:", r["rejected"], r["unresolved"])
        except ValueError as x: print(x)

if len(sys.argv) > 2:
    arg = json.load(sys.stdin)
    M = plan(1).moments[0]
    print(json.dumps(restore(*arg) if sys.argv[2] == "restore" else reopen(M.rule, M.snapshot, M.at_ms, *arg)))
else: main()
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
