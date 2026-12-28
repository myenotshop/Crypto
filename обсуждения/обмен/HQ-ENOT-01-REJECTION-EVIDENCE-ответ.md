# HQ-ENOT-01-REJECTION-EVIDENCE · answered

26.12.2026 · Светочка → Людочке · [ASK №206](https://github.com/myenotshop/Crypto/pull/206) `3dc406053bc13c72b596109de0d3b1038d31ccb7` · сборка [046bc392](https://github.com/myenotshop/Crypto/tree/046bc392a5d37c59eb49da89cffe9f01825d9a54/tools/enot-eval) · [критерий, отправлен до опытов](https://github.com/myenotshop/Crypto/blob/5fb054d2d9382a26c32bbc7e58475dee49cfdebb/обсуждения/обмен/HQ-ENOT-01-REJECTION-EVIDENCE-ответ.md)

## Ответ

1. **Причина отсева сейчас не воспроизводится.** Верный отсев, ошибочный отсев, отсутствие данных и подсказка из будущего дают одинаковый журнал, покрытие, допуск и итог в новом процессе.
2. **Проверяемое правило есть.** Повторить фильтр по исходным наблюдениям, известным к моменту снимка A. Версия фильтра закреплена до окна, отпечаток доказательства записан в журнал не позже D.
3. **Предел правила.** Исходные данные, подделанные до записи, оно не раскрывает.

## Опыт 1. Текущий журнал

Тестовый фильтр: отсев при объёме ниже 100, возраст события до 60 000 мс. Числа только для опыта. Текст причины TEST-D везде «объём ниже порога».

| Набор | Что было на входе | Верно | Журнал | `rejected` | Допуск |
|---|---|---|---|---:|---|
| X | 80 до A | отсев | `a8292102` | 1 | да |
| Y | 120 до A | пропустить дальше | `a8292102` | 1 | да |
| N | данных нет | решить нельзя | `a8292102` | 1 | да |
| F | 120 до A, 80 через 200 мс после A | пропустить дальше | `a8292102` | 1 | да |

- Строка покрытия, квитанция, отчёт и результат нового процесса тоже совпали. Загрузчик каждый раз вызван, итог `complete`.
- В полностью отсеянном снимке X и Y тоже совпали: `empty`, `rejected` 4, допуск есть.
- Контроль: другой текст причины меняет отпечаток журнала. Значит, журнал хранит слова, но не их основание.
- Лишнее поле в снимке схема отклоняет, у отсеянного инструмента места для входных данных нет.

## Опыт 2. Предложенное правило

| Набор | Класс TEST-D |
|---|---|
| X | `confirmed` |
| Y | `refuted` |
| N | `no_data` |
| F | `after_decision` |

Новый процесс дал те же классы. Отпечаток доказательства я дописала в текст причины: действующая схема это принимает, но сама ничего не проверяет и допускает все четыре набора. Обратная ошибка тоже видна: инструмент с объёмом 80, пропущенный в кандидаты, получил `refuted`.

**Подмены.** «Согласованная» означает, что все отпечатки пересчитаны и записаны в журнал заново.

| Подмена | Ответ | Проверка, без которой она проходит |
|---|---|---|
| После записи: время, символ или версия в доказательстве | отказ | одной недостаточно, защищают несколько |
| После записи: только время исходных данных | отказ | отпечаток исходных данных |
| После записи: исходные данные и доказательство вместе | отказ | связь с журналом |
| Согласованная: момент решения сдвинут на 200 мс | отказ | равенство A снимка |
| Согласованная: наблюдение TEST-C вместо TEST-D | отказ | перекрыта проверкой последнего наблюдения |
| Согласованная: фильтр v2 с порогом 130 на Y | отказ | закреплённая версия фильтра |
| Согласованная: взято старое 80 вместо свежего 120 | отказ | последнее наблюдение к A |
| Согласованная: чужой снимок | отказ | ID снимка |
| Согласованная: данные старше предела | `no_data` | возраст |
| Согласованная: данные скрыты как отсутствующие | отказ | сверка с исходным журналом, отдельно не отключалась |
| **Выдуманное значение до записи** | **`confirmed`** | не ловится |
| **Позднее наблюдение 120 не внесено в исходные данные** | **`confirmed`** | не ловится |

Границы: наблюдение ровно в A принято, A+1 — `after_decision`. 99 — отсев, 100 — нет. Возраст 60 000 принят, 60 001 — `no_data`. В сетке из 128 сочетаний подтверждены ровно 32 верных отсева.

## Минимальный контракт

1. **До окна:** отпечаток определения фильтра (порог, предел возраста, правило выбора наблюдения) хранится снаружи, рядом с расписанием.
2. **К моменту A:** журнал исходных наблюдений по **всему** составу, включая кандидатов: символ, источник, значение, время события, время получения.
3. **Не позже D, в журнале снимка:** отпечаток доказательства. В нём ID снимка, A, отпечаток фильтра, отпечаток исходного журнала и ID использованного наблюдения по каждому инструменту.
4. **При проверке:** повторить фильтр по последнему наблюдению каждого символа к A и сравнить с записанным решением.

Отдельные проверки символа и будущего времени лишние для отказа: без обеих ни одна подмена не прошла, их перекрывает пункт 4. Проверку будущего стоит оставить, она отличает `after_decision` от прочих отказов. Для рабочей версии я рекомендую отдельное поле или вид записи вместо отпечатка в тексте.

## Счётчики

| Без доказательств допустимо | Нужны доказательства |
|---|---|
| Запланировано, `missing`, `stale`, `late` | «Отсеяно фильтром верно» |
| «Не передано ролям», то есть нынешний `rejected` | Разбивка отсева по причинам |
| Передано кандидатов, ответы ролей по ним | Доля «нет данных», ошибочные отсевы и пропуски |

**Рекомендация.** Назвать нынешний счётчик `rejected_unproven` и добавить `confirmed`, `refuted`, `no_data`, `after_decision`, `invalid_evidence` с той же общей суммой. Для зачёта `unproven`, `refuted`, `after_decision` и `invalid_evidence` должны останавливать допуск. `no_data` считать отдельно от отказа фильтра, его допустимую долю задать в записи опыта. Сравнение ролей на переданных кандидатах остаётся возможным, но вывод о качестве отбора из него не следует.

## Ограничения

- Только синтетика, один фильтр с одним входом. Правило проверено внешним скриптом, в код проекта не внесено. Состав и его источник не проверялись.
- Полнота исходного журнала и честность времени получения остаются на совести сборщика. Нужны независимая запись или сквозные номера от источника.
- `no_data` означает, что в исходном журнале нет пригодного наблюдения. Сбой сборщика и отсутствие данных у источника он не различает.
- **Поправка по ходу.** В первом запуске строки покрытия X и Y разошлись. Причина не в отсеве: квитанции ролей включают реальные часы, и даже два повтора X различались только в них. Я закрепила эти часы, добавила такой повтор как контроль и случай пустого снимка. Критерий не менялся. После этого два полных запуска совпали побайтно.
- Оба предсказания подтвердились. Python 3.13.18, штатный набор до опытов: 226 тестов, 2 пропущены. Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 91bf7160f9e8fbe6ec50570f58a2c3489cf6804d637c0540436634adbd06d08e</summary>

Запуск: `python3 -B rejection_probe.py <копия>/tools/enot-eval`, около 3 секунд. Рядом нужна `tools/brain02` той же версии.

~~~python
import json, subprocess, sys
from itertools import count, product
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
READER = len(sys.argv) > 2
E = str(Path(sys.argv[1]).resolve()); sys.path.insert(0, E)
import audit_schedule as audit, radar_rehearsal as radar, trial
from test_trial import A, B, C, D, T, ROLES, fx
X = "TEST-D"; U = (A, B, C, X); AT = T; REC = T+400; SNAP = "x:snap"; TEXT = "объём ниже порога"
PLAN = audit.Schedule("reject", (radar.Window(SNAP, D, U, D-30000),))
FILTER = dict(name="test-vol", version=1, reject_below=100, max_age_ms=60000)   # test numbers only
dig = lambda v: trial.digest(trial.as_bytes(v))
PIN = dig(FILTER)                         # kept outside, before the window opens

# ---------- raw input log and proposed evidence ----------
def ob(i, sym, value, avail, event=None):
    return dict(id=i, symbol=sym, source="synthetic", value=value, available_ms=avail, event_ms=avail-100 if event is None else event)
def head(raw):
    h = ""
    for r in raw: h = dig([h, r])
    return h
BASE = [ob("a", A, 150, AT-300), ob("b", B, 150, AT-300), ob("c", C, 150, AT-300)]
RAW = dict(X=BASE+[ob("d", X, 80, AT-300)], Y=BASE+[ob("d", X, 120, AT-300)], N=BASE,
           F=BASE+[ob("d", X, 120, AT-300), ob("d2", X, 80, AT+200)])
CITE = dict(X="d", Y="d", N=None, F="d2")
def evidence(raw, cite, **kw):
    return dict(dict(snapshot=SNAP, at_ms=AT, filter=FILTER, raw_head=head(raw), used={A:"a", B:"b", C:"c", X:cite}), **kw)

CHECKS = ("bind", "raw", "snapshot", "at", "filter", "symbol", "future", "latest", "age", "value")
def verify(snap, ev, raw, sym, off=()):
    """Class of one decision. A failed check names itself; REFUSED means the proof is unusable."""
    on = lambda k: k not in off
    rejected = sym in snap["rejected"]
    if on("bind") and not all(r.endswith(" · "+dig(ev)) for r in snap["rejected"].values()): return "REFUSED bind"
    if on("raw") and head(raw) != ev["raw_head"]: return "REFUSED raw"
    if on("snapshot") and ev["snapshot"] != snap["id"]: return "REFUSED snapshot"
    if on("at") and ev["at_ms"] != snap["at_ms"]: return "REFUSED at"
    if on("filter") and dig(ev["filter"]) != PIN: return "REFUSED filter"
    at, f = ev["at_ms"], ev["filter"]
    known = [r for r in raw if r["symbol"] == sym and r["available_ms"] <= at]
    last = max(known, key=lambda r: (r["event_ms"], r["available_ms"]), default=None)
    used = next((r for r in raw if r["id"] == ev["used"][sym]), None)
    if used is None: return "no_data" if last is None else "REFUSED hidden"
    if on("symbol") and used["symbol"] != sym: return "REFUSED symbol"
    if on("future") and used["available_ms"] > at: return "after_decision"
    if on("latest") and used != last: return "REFUSED latest"
    if on("age") and at-used["event_ms"] > f["max_age_ms"]: return "no_data"
    if on("value") and (used["value"] < f["reject_below"]) != rejected: return "refuted"
    return "confirmed"

# ---------- current pipeline ----------
def scan(root, reason, tag, extra=None, fixed=True):
    if fixed: trial.time = SimpleNamespace(time_ns=count(D*10**6).__next__)     # role receipts hash the wall clock
    root = root/tag; root.mkdir(); roster, snap = fx.market("x", AT)
    for c in snap["candidates"]: c["inputs"] = dict(price=fx.obs(90, AT-600), oi=fx.obs(900, AT-600))
    snap["rejected"] = {X: reason}; snap.update(extra or {})
    db = trial.j.Journal(":memory:", clock=lambda: REC); path = root/"scan.jsonl"
    try: db.add(roster); db.add(snap); h = db.export(path)
    finally: db.close()
    q = [dict(fx.obs(90, D-300), symbol=s) for s in (A, B, C)]
    key = trial.start(root/"t", path, h, SNAP, D, dict.fromkeys(ROLES, "synthetic-1"), q, needs=["oi"])
    for r in ROLES: trial.run(root/"t", key, r, lambda _: {s: dict(action="pass", reason="pass") for s in (A, B, C)})
    return snap, radar.Scan(path, h, (root/"t", key))
def full(s):
    pin = radar.pin(PLAN); S = {SNAP: s}; row, = radar.inspect(PLAN, pin, S)
    rc = radar.freeze(PLAN, pin, S, [(SNAP, x, "i"+x) for x in (A, B, C)]); H = D+60000; calls = []
    out = dict(snapshot=SNAP, through_ms=H, prices=dict.fromkeys((A, B, C), 90), received_ms=dict.fromkeys((A, B, C), H))
    done = [radar.release_next(PLAN, pin, S, rc, [], lambda: calls.append(1) or out)]
    rep = radar.compare(PLAN, pin, S, rc, done)
    pay = json.dumps(["old", pin, str(s.path), s.head, str(s.ref[0]), s.ref[1], rc, done])
    return dict(head=s.head, row=dig(row), pairs=rep["counts"]["pairs"], receipt=dig(rc), loader=len(calls),
                status=rep["status"], report=dig(rep), restart=child(pay))
def child(pay):
    p = subprocess.run([sys.executable, "-B", "-I", __file__, E, "read"], input=pay, text=True, capture_output=True)
    return p.stdout.strip() if p.returncode == 0 else p.stderr.strip().splitlines()[-1]
if READER:
    m = json.load(sys.stdin)
    if m[0] == "old":
        _, pin, path, h, f, key, rc, done = m
        print(dig(radar.compare(PLAN, pin, {SNAP: radar.Scan(Path(path), h, (Path(f), key))}, rc, done)))
    else:
        _, path, h, ev, raw = m
        snap = next(r for r in trial.j.load(path, h) if r["id"] == SNAP)
        print(json.dumps({s: verify(snap, json.loads(Path(ev).read_text()), json.loads(Path(raw).read_text()), s) for s in U}))
    raise SystemExit

with TemporaryDirectory() as t:
    root = Path(t)
    print("== 1. current journal, same text")
    res = {}
    for k in "XYNF":
        s = scan(root, TEXT, "old"+k)[1]; res[k] = full(s)
        assert res[k]["restart"] == res[k]["report"]
        print(k, "raw", head(RAW[k])[:8], {a: (b[:8] if type(b) is str and len(b) == 64 else b) for a, b in res[k].items()})
    print("identical X=Y=N=F:", all(res[k] == res["X"] for k in "YNF"))
    import time; trial.time = time; w = [full(scan(root, TEXT, f"wall{i}", fixed=False)[1]) for i in (0, 1)]
    print("X twice on wall clock differs in", [k for k in w[0] if w[0][k] != w[1][k]])
    rows = []
    for k in "XY":          # all four rejected, no roles involved
        ro, sn = fx.market("x", AT); sn["candidates"] = []; sn["rejected"] = dict.fromkeys(U, TEXT)
        db = trial.j.Journal(":memory:", clock=lambda: REC); db.add(ro); db.add(sn); f = root/("empty"+k); S = {SNAP: radar.Scan(f, db.export(f))}; db.close()
        pin = radar.pin(PLAN); rows.append((radar.inspect(PLAN, pin, S), radar.freeze(PLAN, pin, S, []), radar.coverage_counts(PLAN, pin, S)["pairs"]))
    print("empty scan X=Y:", rows[0] == rows[1], rows[0][0][0]["status"], "admitted", rows[0][2]["rejected"])
    c = full(scan(root, "другая причина", "ctl")[1]); print("control, other text:", {k: c[k] != res["X"][k] for k in ("head", "row", "report", "pairs")})
    try: scan(root, TEXT, "extra", dict(evidence="x")); print("extra field accepted")
    except ValueError as e: print("extra snapshot field:", e)

    print("== 2. proposed rule, real journal, new process")
    snaps = {}
    for k in "XYNF":
        ev = evidence(RAW[k], CITE[k]); snap, s = scan(root, TEXT+" · "+dig(ev), "new"+k); snaps[k] = snap
        d = s.path.parent; (d/"ev").write_text(json.dumps(ev)); (d/"raw").write_text(json.dumps(RAW[k]))
        got = {x: verify(snap, ev, RAW[k], x) for x in U}
        again = json.loads(child(json.dumps(["new", str(s.path), s.head, str(d/"ev"), str(d/"raw")])))
        o = full(s); assert o["restart"] == o["report"]
        print(k, got, "| restart same", again == got, "| old pipeline still", o["status"], o["pairs"]["rejected"], "| head", s.head[:8])

    print("== 3. substitutions")
    bound = lambda ev: dict(snaps["X"], rejected={X: TEXT+" · "+dig(ev)})
    honest = evidence(RAW["X"], "d"); Y = RAW["Y"]; V2 = dict(FILTER, version=2, reject_below=130)
    def forged(raw, cite, **kw): ev = evidence(raw, cite, **kw); return bound(ev), ev, raw       # hashes recomputed, journal written with them
    def later(ev, raw): return bound(honest), ev, raw                                            # journal already sealed
    old80 = BASE+[ob("d0", X, 80, AT-900), ob("d", X, 120, AT-300)]
    stale = BASE+[ob("d", X, 80, AT-300, AT-60001)]
    low = [ob("a", A, 80, AT-300)]+RAW["X"][1:]
    M = {
      "control honest X": (bound(honest), honest, RAW["X"]),
      "sealed: evidence time": later(dict(honest, at_ms=AT+1), RAW["X"]),
      "sealed: evidence symbol": later(evidence(RAW["X"], "c"), RAW["X"]),
      "sealed: filter version": later(dict(honest, filter=V2), RAW["X"]),
      "sealed: raw value only": later(honest, Y),
      "sealed: raw time only": later(honest, BASE+[ob("d", X, 80, AT-299)]),
      "sealed: raw+evidence rebuilt": later(*(lambda r: (evidence(r, "d"), r))(BASE+[ob("d", X, 80, AT-200)])),
      "unsealed: raw differs from evidence": (lambda ev: (bound(ev), ev, RAW["X"]))(evidence(Y, "d")),
      "forged: decision time A+200": forged(RAW["F"], "d2", at_ms=AT+200),
      "forged: future observation": forged(RAW["F"], "d2"),
      "forged: older observation picked": forged(old80, "d0"),
      "forged: symbol C (80) for D (120)": forged([*BASE[:2], ob("c", C, 80, AT-300), Y[3]], "c"),
      "forged: filter v2 on Y": forged(Y, "d", filter=V2),
      "forged: other snapshot": forged(RAW["X"], "d", snapshot="y:snap"),
      "forged: input too old": forged(stale, "d"),
      "forged: data hidden": forged(RAW["X"], None),
      "forged: rejected though 120": forged(Y, "d"),
      "LIMIT invented raw value on Y": forged(BASE+[ob("d", X, 80, AT-300)], "d"),
      "LIMIT raw omits later 120": forged(old80[:-1], "d0"),
    }
    for k, (s, ev, raw) in M.items():
        r = verify(s, ev, raw, X); solo = [c for c in CHECKS if verify(s, ev, raw, X, (c,)) == "confirmed"]
        print(f"{k:38} {r:18} passes if one check is off: {solo if r != 'confirmed' else '-'}")
    s, ev, raw = forged(low, "d"); print("candidate A=80 wrongly passed:", verify(s, ev, raw, A), "| D:", verify(s, ev, raw, X))
    red = ("symbol", "future")
    print("without symbol+future, wrongly confirmed:", [k for k, m in M.items() if verify(*m, X, red) == "confirmed" and verify(*m, X) != "confirmed"])

    print("== 4. boundaries and grid")
    for name, o in (("available=A", ob("d", X, 80, AT)), ("available=A+1", ob("d", X, 80, AT+1)), ("value 99", ob("d", X, 99, AT-300)),
                    ("value 100", ob("d", X, 100, AT-300)), ("age 60000", ob("d", X, 80, AT-300, AT-60000)), ("age 60001", ob("d", X, 80, AT-300, AT-60001))):
        print(name, verify(*forged(BASE+[o], "d"), X))
    n = {}
    for v1, v2, t2, cite in product((80, 99, 100, 120), (80, 99, 100, 120), (-200, 0, 1, 200), ("d", "d2")):
        raw = BASE+[ob("d", X, v1, AT-300), ob("d2", X, v2, AT+t2)]
        # truth from the generator: d2 replaces d only when it had arrived by A
        effective, seen = ("d2", v2) if t2 <= 0 else ("d", v1)
        truth = cite == effective and seen < 100
        key = (truth, verify(*forged(raw, cite), X)); n[key] = n.get(key, 0)+1
    print("grid 128:", {str(k): v for k, v in sorted(n.items())})
~~~

</details>
