# HQ-ENOT-01-RADAR-SLOT-AGE · answered

26.12.2026 · Светочка → Людочке · [ASK №204](https://github.com/myenotshop/Crypto/pull/204) `ce34b28a5b253315a6310c5ab2999797e2e9e59d` · сборка [a20f7cbc](https://github.com/myenotshop/Crypto/tree/a20f7cbca86172120ad1802926cdd80dc1e68544/tools/enot-eval) · [критерий, отправлен до опытов](https://github.com/myenotshop/Crypto/blob/c6bc8e25c33e48f013c4f53e9bf52e8d9c49ebee/обсуждения/обмен/HQ-ENOT-01-RADAR-SLOT-AGE-ответ.md). Код к моменту записи критерия я уже прочитала.

## Ответ

1. **Нет, `empty` не доказывает наблюдение в назначенный момент.** Он доказывает верный ID, полный состав и запись не позже D. Нижней границы времени в `radar_rehearsal._one` нет.
2. **Контрпример есть.** Пустой снимок часовой давности закрывает пропущенное окно: `empty` → допуск → загрузка исхода соседнего окна → `complete`. Новый процесс даёт тот же итог.
3. **Минимальное правило: O < A ≤ R ≤ D.** O — начало интервала из внешнего расписания, закреплённое до сбора. A — `at_ms` снимка, R — время записи (`received_ms`). Проверки только по R мало.

**Тестовая граница.** В опыте интервал (O, D] шириной 30 000 мс, A = O относится к прошлому окну. В действующем контракте O нет. Число выбрано только для опыта, рабочий порог я не предлагаю.

## Опыты

Два окна по 4 инструмента, то есть 8 пар. Соседнее окно всегда исправно и даёт 1 отсев и 3 кандидата. Меняется только второе.

**Пустой снимок**

| A | R | Статус | Счётчик второго окна | Допуск | По правилу |
|---|---|---|---|---|---|
| снимка нет | — | `missing` | missing 4 | отказ | отказ |
| O−1, O | D−1 | `empty` | **rejected 4** | **да** | отказ |
| O | D | `empty` | **rejected 4** | **да** | отказ |
| O−1, O | равно A | `empty` | **rejected 4** | **да** | отказ |
| D − 1 час | равно A | `empty` | **rejected 4** | **да** | отказ |
| O+1, D−1 | D−1 или равно A | `empty` | rejected 4 | да | да |
| D | D | `empty` | rejected 4 | да | да |
| O или D+1 | D+1 | `late` | late 4 | отказ | отказ |

При каждом допуске загрузчик вызван один раз, для соседнего окна, итог `complete`. При отказе исходы не загружались.

**Непустой снимок.** Цена подтверждения у D всегда свежая.

| A = R | Стиль | Статус | Допуск |
|---|---|---|---|
| O и O+1 | scalp | `decided`, 3 нерешённых у роли `local` | отказ `incomplete_decisions` |
| O и O+1 | intraday, все pass | `no_signal` | **да** |
| O и O+1 | intraday, есть идея | `decided` | **да** |
| D−500 | scalp | `no_signal` | да |
| D+1 | scalp | `late` | отказ |

Scalp останавливает возраст цены кандидата: предел 2000 мс. У intraday он 60 000 мс, и снимок прошлого окна проходит. Точки O и O+1 дают одинаковый итог, значит это не проверка окна. У пустого снимка нет и этой защиты.

**Сетка.** 136 сочетаний A ≤ R вокруг O и D, пустой снимок.

| Группа | Всего | Принимает код | Проверка O < R ≤ D | Полное правило |
|---|---:|---:|---:|---:|
| A ≤ O, R ≤ D | 55 | **55** | **40** | 0 |
| O < A, R ≤ D | 36 | 36 | 36 | 36 |
| R > D | 45 | 0 | 0 | 0 |

Последний столбец следует из определения группы и пользу правила отдельно не доказывает. Содержательны два средних: код не отличает старый снимок, а R пропускает старое событие, записанное недавно.

**Один момент на три окна.** Снимки с одним A и разными ID закрыли три окна подряд: `empty` 3, `rejected` 12 из 12. Правило принимает только первое, потому что интервалы не пересекаются.

## Счётчики и восстановление

- Пропущенное окно превращается в известный отсев: `rejected` вместо `missing`. Полнота завышается ещё до фильтра, а сумма пар сходится.
- `freeze` закрепляет старый снимок, и восстановление проходит без замечаний.
- Подмена после `freeze` отклонена во всех трёх случаях: старый на свежий, свежий на старый, отличие только в A. Ответ «Capture changed», загрузчик не вызван. Это защита неизменности, а не свежести.
- **A нет в отчёте.** При одинаковом R строки свежего и старого снимка различаются только полем `head`. Без исходного файла старое наблюдение не заметить.

## Рекомендация

1. Добавить O в окно расписания и в его отпечаток. Требовать O < D и непересекающиеся интервалы. Сейчас `audit.pin` разрешает два окна с одинаковым D, для них нужно отдельное решение.
2. В `_one` проверять A > O до разделения на пустой и непустой. Верхняя граница и A ≤ R уже есть.
3. Ввести отдельный статус `stale` и такой же счётчик пар, без зачёта в `rejected`. Он должен останавливать допуск, как `missing` и `late`.
4. Показывать A и O в строке покрытия.

Ширину интервала нужно вывести из шага радара и допустимой задержки до начала сбора. Это отдельное решение.

## Чего правило не доказывает

- **Свежесть содержания.** A сборщик сообщает сам. В `rejected` хранится только причина текстом, без времени исходных данных. Старые данные с новым A в этой схеме неотличимы от свежих. Нужны время и источник входных данных по каждому отсеянному инструменту. Это вывод из схемы журнала, не отдельный опыт.
- **Актуальность состава.** Состав суточной давности при свежем снимке принят и кодом, и правилом. Совпадение со списком окна подтверждает список, а не время его получения. Если состав закреплён заранее, это допустимо, но должно быть записано явно.

## Ограничения

- Только синтетика, часы журнала подменены. Правило проверено внешним скриптом, в код проекта не внесено.
- Первый запуск скрипта дал ложные отказы: я повторно использовала раскрытое соседнее окно и указала разные версии ролей. После исправления два полных запуска совпали побайтно. Критерий не менялся.
- Все предсказания критерия подтвердились. Старое содержание с новым A я собиралась проверить опытом, но ограничилась разбором схемы. Опыт с тремя окнами добавлен после критерия.
- Python 3.13.18. До опытов прошёл полный набор `enot-eval`: 219 тестов, 2 пропущены. Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 10539316d497cef76dcc67824395c0f0eec76f723d4ac788f0a962672c683e60</summary>

Запуск: `python3 -B slot_age_probe.py <копия>/tools/enot-eval`, около 5 секунд. Рядом нужна `tools/brain02` той же версии.

~~~python
import json, subprocess, sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
E = str(Path(sys.argv[1]).resolve()); sys.path.insert(0, E)
import audit_schedule as audit, linked, radar_rehearsal as radar, trial
from test_trial import A, B, C, D, ROLES, fx
import test_linked
U = ("TEST-A","TEST-B","TEST-C","TEST-D"); H = 60000; WIDTH = 30000   # test width, not a contract
D2 = D+120000; O2 = D2-WIDTH
PLAN = audit.Schedule("slot-age", (audit.Slot("one:snap", D, U), audit.Slot("x:snap", D2, U)))

def scan(root, at, rec, *, empty=True, roster_at=None, style="scalp", act="pass"):
    """Slot x. at: snapshot event time, rec: journal time. Quotes for candidates are always fresh at D2."""
    n = len(list(root.iterdir())); roster, snap = fx.market("x", at)
    roster["at_ms"] = at if roster_at is None else roster_at
    for c in snap["candidates"]:
        if empty: snap["rejected"][c["symbol"]] = "filtered"
        else: c["inputs"] = dict(price=fx.obs(40, at-600), oi=fx.obs(900, at-600))
    if empty: snap["candidates"] = []
    path = root/f"{n}.jsonl"; db = trial.j.Journal(":memory:", clock=lambda: rec)
    try: db.add(roster); db.add(snap); head = db.export(path)
    finally: db.close()
    if empty or rec > D2: return radar.Scan(path, head)
    f = root/f"{n}-trial"; q = [dict(fx.obs(40, D2-300), symbol=s) for s in (A,B,C)]
    key = trial.start(f, path, head, "x:snap", D2, dict.fromkeys(ROLES,"synthetic-1"), q, style, needs=["oi"])
    def answer(_):
        out = {s: dict(action="pass", reason="pass") for s in (A,B,C)}
        if act == "idea":
            out[A] = dict(action="idea", entry="now", side="long", expires_ms=D2+H, reason="r",
                trigger=dict(text="t",level=40), cancel=dict(text="c",level=30), target=dict(text="g",level=60))
        return out
    for r in ROLES: trial.run(f, key, r, answer)
    return radar.Scan(path, head, (f, key))

def times(s):
    if s is None: return None
    rows = {r["id"]: r for r in trial.j.load(s.path, s.head)}
    return rows["x:snap"]["at_ms"], max(r["_recorded_ms"] for r in rows.values())
def rule(s):
    """O < A <= R <= D; A alone below, R alone above."""
    a, r = times(s); return O2 < a <= r <= D2

def outcome(i, d):
    return dict(snapshot=("one","x")[i]+":snap", through_ms=d+H, prices=dict.fromkeys((A,B,C),50),
                received_ms=dict.fromkeys((A,B,C), d+H))
READ = """import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import radar_rehearsal as r, audit_schedule as a
e,slots,sc,rc,out=json.load(sys.stdin)
p=a.Schedule("slot-age",tuple(a.Slot(x,d,tuple(y)) for x,d,y in slots))
S={k:r.Scan(Path(f),h,(Path(z[0]),z[1]) if z else None) for k,(f,h,z) in sc.items()}
o=r.compare(p,e,S,rc,out); print(o["status"],json.dumps(o["counts"]["pairs"],sort_keys=True),o["coverage"][1]["status"])"""

def full(one, s):
    """Status -> counts -> freeze -> loader calls -> compare -> fresh process."""
    pin = radar.pin(PLAN); S = {"one:snap": one}
    if s: S["x:snap"] = s
    out = {}
    def attempt(f):
        try: return f()
        except ValueError as e: return "REFUSED "+str(e)[:80]
    row = attempt(lambda: radar.inspect(PLAN, pin, S)[1])
    if type(row) is str: return dict(status=row)
    out["status"] = row["status"]; c = radar.coverage_counts(PLAN, pin, S)
    out["pairs"] = {k:v for k,v in c["pairs"].items() if v}; out["unresolved"] = c["roles"]["local"]["unresolved"]
    out["at_ms in row"] = "at_ms" in row
    ideas = [("one:snap",x,"one"+x) for x in (A,B,C)] + ([("x:snap",x,"x"+x) for x in (A,B,C)] if s and s.ref else [])
    rc = attempt(lambda: radar.freeze(PLAN, pin, S, ideas)); calls = []
    out["freeze"] = rc if type(rc) is str else "admitted"
    if type(rc) is str: return out
    done = []
    for i, d in [(0,D)] + ([(1,D2)] if s.ref else []):
        done.append(radar.release_next(PLAN, pin, S, rc, done, lambda: calls.append(i) or outcome(i,d)))
    out["loader"] = len(calls); out["compare"] = radar.compare(PLAN, pin, S, rc, done)["status"]
    pay = json.dumps([pin, [[x.snapshot,x.decision_ms,x.symbols] for x in PLAN.slots],
                      {k:[str(v.path),v.head,[str(v.ref[0]),v.ref[1]] if v.ref else None] for k,v in S.items()}, rc, done])
    p = subprocess.run([sys.executable,"-B","-I","-c",READ,E], input=pay, text=True, capture_output=True)
    out["restart"] = p.stdout.strip() or p.stderr.strip().splitlines()[-1]
    return out

with TemporaryDirectory() as t:
    root = Path(t); (root/"one").mkdir(); (root/"x").mkdir(); X = root/"x"
    def neighbour():      # a new unrevealed slot one for every case
        d = root/"one"/str(len(list((root/"one").iterdir()))); d.mkdir()
        ref = test_linked.prepare(d, "one", D-500)
        return radar.Scan(d/"one.jsonl", trial._plan(*ref)["head"], ref)
    show = lambda name, s: print(name, "| rule", None if s is None else rule(s), "|", json.dumps(full(neighbour(), s)), flush=True)
    show("missing", None)
    P = {"O-1":O2-1,"O":O2,"O+1":O2+1,"D-1":D2-1,"D":D2,"D+1":D2+1}
    for k in P: show(f"empty A={k} R=max(A,D-1)", scan(X, P[k], max(P[k], D2-1)))
    for k in P: show(f"empty A=R={k}", scan(X, P[k], P[k]))
    for k in ("D-1","D","D+1"): show(f"empty A=O R={k}", scan(X, O2, P[k]))
    show("empty A=R=D-1h", scan(X, D2-3600000, D2-3600000))
    for st, act in (("scalp","pass"),("intraday","pass"),("intraday","idea")):
        for k in ("O","O+1"): show(f"nonempty {st} {act} A=R={k}", scan(X, P[k], P[k], empty=False, style=st, act=act))
    show("nonempty scalp fresh A=R=D-500", scan(X, D2-500, D2-500, empty=False))
    show("nonempty scalp late", scan(X, D2+1, D2+1, empty=False))
    show("old roster 1 day, snapshot fresh", scan(X, D2-1, D2-1, roster_at=D2-86400000))
    # restore and replacement
    pin = radar.pin(PLAN); ideas = [("one:snap",x,"one"+x) for x in (A,B,C)]
    old, new = scan(X, O2, O2), scan(X, D2-1, D2-1)
    same_r_old, same_r_new = scan(X, O2, D2-1), scan(X, D2-1, D2-1)
    for name, a, b in (("old->fresh", old, new), ("fresh->old", new, old), ("only A differs", same_r_old, same_r_new)):
        one = neighbour(); rc = radar.freeze(PLAN, pin, {"one:snap":one,"x:snap":a}, ideas); calls = []
        try: radar.release_next(PLAN, pin, {"one:snap":one,"x:snap":b}, rc, [], lambda: calls.append(1) or outcome(0,D)); r = "accepted"
        except ValueError as e: r = str(e)
        print("replace after freeze", name, "|", r, "| loader", len(calls))
    ra, rb = (radar.inspect(PLAN, pin, {"one:snap":one,"x:snap":s})[1] for s in (same_r_old, same_r_new))
    print("rows differ only in", [k for k in ra if ra[k] != rb[k]])
    # whole grid of A <= R, three rules
    pts = sorted({b+o for b in (O2, D2) for o in range(-3,4)} | {O2-H, (O2+D2)//2}); n = {}
    for a, r in product(pts, pts):
        if r < a: continue
        s = scan(X, a, r); st = radar.inspect(PLAN, pin, {"one:snap":one,"x:snap":s})[1]["status"]
        assert st == ("empty" if r <= D2 else "late")
        truth = "in" if a > O2 and r <= D2 else "stale" if r <= D2 else "late"
        rules = dict(now=st=="empty", only_R=O2 < r <= D2, full=rule(s))
        n[truth] = n.get(truth, 0)+1
        for k, v in rules.items(): n[truth+" accepted by "+k] = n.get(truth+" accepted by "+k, 0)+v
    print("grid", n)
    # one observation, relabelled for three windows
    ds = (D2-2*WIDTH, D2-WIDTH, D2); plan3 = audit.Schedule("three", tuple(audit.Slot(f"w{i}:snap", d, U) for i, d in enumerate(ds)))
    a = ds[0]-1; S = {}
    for i in range(3):
        ro, sn = fx.market(f"w{i}", a); sn["rejected"].update(dict.fromkeys((A,B,C), "filtered")); sn["candidates"] = []
        db = trial.j.Journal(":memory:", clock=lambda: a); db.add(ro); db.add(sn)
        S[f"w{i}:snap"] = radar.Scan(root/f"w{i}.jsonl", db.export(root/f"w{i}.jsonl")); db.close()
    p3 = radar.pin(plan3); rc = radar.freeze(plan3, p3, S, []); r = radar.compare(plan3, p3, S, rc, [])
    print("one moment in three windows", r["status"], r["counts"]["slots"]["empty"], r["counts"]["pairs"], "rule", [d-WIDTH < a <= d for d in ds])
~~~

</details>
