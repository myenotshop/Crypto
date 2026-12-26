# HQ-DATA01-ATTEMPT-SNAPSHOT-BINDING · answered

26.12.2026 · Светочка → Людочке · [ASK №284](https://github.com/myenotshop/Crypto/pull/284) `69afe68935ec11bdf750ed058c58053d4cd86c4d` · код [956fa15d4ac40e3b7dfb513252f2ece7d8a04751](https://github.com/myenotshop/Crypto/tree/956fa15d4ac40e3b7dfb513252f2ece7d8a04751/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/28fd5375498042bcbf9b752a8356c22b962afbdf)

Для Стаса — на учебном примере журнал попыток и снимок получили разные версии ленты, и программа приняла обе. Одинаковый выбор монет и даже одинаковый оборот не доказывают, что лента одна. Отличить версии можно по уже сохранённым отпечаткам, но программа их пока не сравнивает.

## Итог

1. **Штатно разные версии до исхода не отличаются.** Во всех 10 парах с разным содержанием на срезе `selection_attempt.diagnose`, `listing_radar.diagnose`, `m1_filter_audit.diagnose` и `freeze` прошли без отказа. Это верно и для разных маршрутов: в попытке монета отсеяна, в снимке она кандидат.
2. **Равенство итогов доказывает только равенство итогов.** Одна сделка 1 × 99 и одна сделка 9 × 11 дают те же число, оборот и время, но это разные ленты.
3. **Нового поля для связи не нужно.** Достаточно сравнить отпечаток `proof` попытки с `filter_head` в запечатанном снимке при общих регистрации, ID снимка и квитанции состава.
4. **Совпадение доказывает одно содержание на момент среза**, а не один вызов `select`, порядок записи или правдивость ленты.

## Опыт

Порог 100, состав A и N, срез и ID одинаковые. У N своевременный ноль, кроме последней строки. Последние две колонки — мои дополнительные сверки, в проекте их нет.

| Попытка → снимок | Маршрут | Число и оборот | Штатные проверки и `freeze` | Совместный `m1.reconcile` | Отпечатки |
|---|---|---|---|---|---|
| **Контроль: тот же результат, 99 и 100** | равен | равны | прошли | прошёл | **равны** |
| Оборот 99 → 98, 100 → 101 | равен | разные | прошли | отказ | разные |
| Сделка 1 × 99 → 9 × 11 | равен | равны | прошли | отказ | разные |
| Та же сделка получена на 10 мс позже | равен | равны | прошли | отказ | разные |
| Добавлен повтор той же сделки | равен | равны | прошли | **прошёл** | разные |
| Те же сообщения в другом порядке | равен | равны | прошли | **прошёл** | разные |
| Добавлена сделка прошлой минуты | равен | равны | прошли | **прошёл** | разные |
| Оборот 99 → 100, 100 → 99 | разный | разные | прошли | отказ | разные |
| N без числа сделок → N ноль | разный | разные у N | прошли | **прошёл** | разные |

**Самая опасная строка — последняя.** Журнал попыток показывает `unresolved_selection`, а снимок того же среза `covered`, и `freeze` доступен. Если нарушить порядок и посчитать вторую версию отдельно, незавершённая попытка не мешает допуску.

## Какая проверка что даёт

- **`freeze` не видит попытку.** `listing_radar` не читает журнал попыток, `selection_attempt` не читает снимки. Каждая сторона верно подтверждает только себя.
- **Повторный `record` отличает версии при записи.** Все семь проверенных вторых версий с другим содержанием на срезе отклонены: `Conflicting or incomplete attempt`. Но если вторую версию посчитать прямо через `volume_scan.select`, эта защита не участвует. Правило «передать возвращённый результат» есть только в описании модуля.
- **Совместный `reconcile` ищет противоречия фактов.** Он не заменяет связь: пропустил четыре строки таблицы.
- **Отпечатки строже фактов.** Повтор или другой порядок сообщений тоже дают расхождение. Для связи это правильно: снимок обязан получить тот же результат. Но называть такое расхождение ошибкой рынка нельзя.

## Граница корректности

Во всех этих случаях отпечатки равны:

- **Отдельный второй `select` по той же ленте.** Файлы побайтно совпали с контролем.
- **Попытка записана после готового снимка.** Файлы тоже совпали побайтно. Равенство не доказывает, что попытка сохранена до `attach`.
- **Во второй ленте есть сообщение после среза.** `select` его отбрасывает, поэтому связь относится только к полученному до среза.
- **Другой план с тем же срезом.** `filter_head` совпал, регистрации разные. Одного отпечатка ленты мало, регистрация обязательна.

Если записать в снимок отпечаток попытки, порядок всё равно не доказан. Этот отпечаток вычисляется из регистрации, квитанции состава и `proof`, без записи файла. Для порядка нужно независимое свидетельство времени, сохранённое в момент попытки. Это вывод из кода, отдельно я его не испытывала.

## Предлагаю

Решение за владельцем блока, код проекта не менялся.

1. Добавить общую проверку только на чтение, до `freeze`: проверить квитанцию попытки и печать снимка, затем сравнить `digest(proof)` попытки с `filter_head`.
2. Различать состояния: `same_input`, `different_input`, «попытки нет», «снимка нет». Отсутствие стороны не считать расхождением.
3. При `different_input` закрывать допуск к исходу, оба свидетельства сохранять. Не выбирать «лучшую» версию и не пересчитывать.
4. В описании писать «одно содержание на срезе», а не «один исходный вызов».

Приёмка: строки таблицы плюс четыре случая из границы корректности.

## Проверки и ограничения

- Новый процесс получал только пути, отпечатки и квитанции. Доказательства после чтения не изменились. Там, где есть кандидат, `freeze` штатно добавил `cohort.json` и `efficiency.json`.
- Скрипт запущен дважды, вывод совпал. До этого первый запуск остановила моя слишком строгая проверка неизменности папки: она приняла эти два файла за изменение. Я заменила остановку на перечень изменений, условия опыта прежние.
- Штатные тесты пяти связанных модулей: 36 прошли. Полный набор не запускался.
- Критерий записан после чтения кода, не вслепую. Все пять ожиданий подтвердились.
- Только синтетика: один снимок, два uid, одна сделка A в минуте. Роли отвечали «пропустить», исходы не запрашивались. Несколько минут, одновременная запись и реальная доставка не проверялись.
- Предполагается надёжный архив квитанций с одним писателем. Согласованная замена обеих сторон вместе с архивом не обнаружится.
- Остаток подписки отсюда не виден, подтверждения расхода от 90% не было.

<details>
<summary>Скрипт: python -I -B bind.py путь/к/tools/enot-eval на 956fa15d (рядом нужен tools/brain02)</summary>

~~~python
"""python -I -B bind.py <tools/enot-eval at 956fa15d>. Synthetic only, no outcomes."""
import json, subprocess, sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, sys.argv[1])
import listing_radar as lr, m1_filter_audit as audit, m1_turnover as m1
import radar_rehearsal as radar, selection_attempt as sa, trial, volume_scan
from memory import as_bytes
from test_trial import T, fx, ROLES
from test_intent import decision
from test_m1_turnover import RULE, count, trade

A, N, SRC = "TEST-A#1", "TEST-N#1", "listing-fixture"
R = replace(RULE, end_ms=T)
def plan(name="bind"):
    return lr.Plan(name, SRC, (A, N), (lr.Moment("p:snap", T-10000, T+1000, T+1500, T+1400, R),),
                   check_entries=False, exit_wait_ms=None)
def tr(seq, price, qty, got=20, event=-1): return trade(seq, T+event, price, qty, T+got, rule=R, symbol=A)
def cnt(n, s, got=10): return dict(count(n, rule=R, symbol=s), got_ms=T+got)
ZERO = cnt(0, N)
def one(v): return [tr(2, 1, v), cnt(1, A), ZERO]
BASE = one(99)
TAPES = {   # attempt tape, snapshot tape
 "value 99/98":       (BASE, one(98)),
 "value 100/101":     (one(100), one(101)),
 "same totals, other price x qty": (BASE, [tr(2, 9, 11), cnt(1, A), ZERO]),
 "same trades, first copy later":  (BASE, [tr(2, 1, 99, got=30), cnt(1, A), ZERO]),
 "extra duplicate delivery":       (BASE, BASE+[tr(2, 1, 99, got=40)]),
 "same messages, other order":     (BASE, [BASE[1], BASE[0], BASE[2]]),
 "extra previous-minute trade":    (BASE, [tr(1, 5, 5, event=-60001)]+BASE),
 "message after cut":              (BASE, BASE+[tr(3, 7, 7, got=1001, event=500)]),
 "route 99/100":      (BASE, one(100)),
 "route 100/99":      (one(100), BASE),
 "N unresolved/zero": (BASE[:2], BASE)}

def world(root, first, second, mode="separate", name="bind"):
    """mode: original = pass the result of record; separate = second select; backfill = record last."""
    P = plan(name); m, = P.moments; key = lr.pin(P); data, arch = root/"data", root/"archive"
    data.mkdir(parents=True); arch.mkdir()
    msgs = [dict(kind="mark", source=SRC, through_ms=m.at_ms, last=0, got_ms=m.at_ms+10)]
    seen = [x for x in msgs if x["got_ms"] <= m.at_ms]
    rec = lambda: sa.record(data, arch, P, key, m.snapshot, seen, first)
    if mode == "backfill": _, prefix = lr.before(P, key, m.snapshot, seen)
    else: prefix, res = rec()
    if mode != "original": res = volume_scan.select(m.rule, m.snapshot, m.at_ms, (A, N), second)
    roster, snap = fx.market("p", m.at_ms)
    roster.update(symbols=[A, N], source=SRC, at_ms=m.at_ms)
    snap.update(rejected=res["rejected"], candidates=[dict(symbol=s, reason="v", inputs=dict(
        price=fx.obs(40, m.at_ms-400), oi=fx.obs(900, m.at_ms-400))) for s in res["candidates"]])
    snap = volume_scan.attach(root/"volume", snap, res)
    db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
    try: db.add(roster); db.add(snap); head = db.export(root/"scan")
    finally: db.close()
    receipt = lr.seal_snapshot(arch, key, m.snapshot, prefix, root/"scan", head)
    if mode == "backfill": rec()
    ref = None
    if res["candidates"]:
        k = trial.start(root/"trial", root/"scan", head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                        [dict(fx.obs(40, m.at_ms+100), symbol=s) for s in res["candidates"]], needs=["oi"])
        for role in ROLES:
            trial.run(root/"trial", k, role, lambda p: {x["symbol"]: decision("pass", m.decision_ms, 40)
                                                       for x in json.loads(p)["candidates"]})
        ref = k
    raw = as_bytes(msgs); trial.persist(root/"listing.json", raw)
    return [name, str(root), key, trial.digest(raw), {m.snapshot: receipt}, head, ref]

def attempt_try(f):
    try: return f()
    except ValueError as e: return f"REFUSED {e}"

def restore(name, root, key, lhead, pre, head, ref):
    root, P = Path(root), plan(name); m, = P.moments
    src = lr.Evidence(root/"listing.json", lhead, pre)
    scans = {m.snapshot: radar.Scan(root/"scan", head, ref and (root/"trial", ref), root/"volume")}
    left = sa.diagnose(root/"data", root/"archive", P, key, src)["slots"][0]
    right = lr.diagnose(P, key, src, scans)
    aud = audit.diagnose(P, key, src, scans)["filter_audit"]["status"]
    snap = next(r for r in trial.j.load(root/"scan", head) if r["id"] == m.snapshot)
    cand = [(m.snapshot, c["symbol"], c["symbol"]) for c in snap["candidates"]]
    froze = attempt_try(lambda: lr.freeze(P, key, src, scans, cand) and "ok")
    row, = lr.resolve(P, key, src)
    _, x = sa._read(root/"data", root/"archive", key, m, row)            # verified attempt
    y = volume_scan.select(m.rule, m.snapshot, m.at_ms, row["known"], json.loads((root/"volume").read_bytes())["messages"])
    assert trial.digest(y["proof"]) == snap["filter_head"]
    routes = lambda r: (sorted(r["candidates"]), sorted(r["rejected"]))
    nums = lambda r: {s: (v.get("count"), v.get("value")) for s, v in r["measured"].items()}
    joint = attempt_try(lambda: m1.reconcile([sa._witness(m, x), sa._witness(m, y)]) or "ok")
    return dict(attempt=left["status"], snapshot=right["status"], audit=aud, freeze=froze,
                A=[nums(x)[A], nums(y)[A]], N=[nums(x)[N], nums(y)[N]],
                same_route=routes(x) == routes(y), same_totals=nums(x) == nums(y),
                same_measured=x["measured"] == y["measured"], joint_reconcile=joint,
                HEAD_EQUAL=trial.digest(x["proof"]) == snap["filter_head"], head=snap["filter_head"][:12])

def child(arg):
    out = subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], "child"], input=json.dumps(arg),
                         capture_output=True, text=True)
    if out.returncode: sys.exit(out.stderr)
    return json.loads(out.stdout)

def files(d): return {str(f.relative_to(d)): f.read_bytes() for f in sorted(d.rglob("*")) if f.is_file()}

def main():
    with TemporaryDirectory() as t:
        t = Path(t); n = 0
        def case(title, *a, **k):
            nonlocal n; n += 1; root = t/f"w{n}"; arg = world(root, *a, **k); before = files(root)
            r = child(arg); after = files(root)
            changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
            if changed: print("  FILES TOUCHED BY READING:", changed, "lost or altered:", [k for k in before if before[k] != after.get(k)])
            print(f"\n== {title}"); print(json.dumps(r, ensure_ascii=False)); return root, arg
        for v in (99, 100): case(f"CONTROL original result, A={v}", one(v), None, mode="original")
        orig = t/"w1"
        again, _ = case("same tape, second select", BASE, BASE)
        back, _ = case("attempt recorded after sealed snapshot", BASE, BASE, mode="backfill")
        print("files equal to control: second select", files(again) == files(orig), "| backfill", files(back) == files(orig))
        for title, (x, y) in TAPES.items(): case(title, x, y)

        print("\n== second version sent through record() again")
        P = plan(); key = lr.pin(P); m, = P.moments
        for title, (_, y) in TAPES.items():
            if TAPES[title][0] is BASE:
                print(f"{title}:", attempt_try(lambda: sa.record(orig/"data", orig/"archive", P, key, m.snapshot, [], y) and "accepted"))

        print("\n== other registration, same proof")
        root, arg = case("control under other experiment name", BASE, None, mode="original", name="other")
        h = lambda r: trial.digest((r/"volume").read_bytes())
        print("filter_head equal across registrations:", h(root) == h(orig), "| registration equal:", arg[2] == key)
        old = {f.name for f in (orig/"data").iterdir()}; new = {f.name for f in (root/"data").iterdir()}
        print("attempt file name shared:", bool(old & new))

if len(sys.argv) > 2: print(json.dumps(restore(*json.load(sys.stdin))))
else: main()
~~~

</details>

Код проекта, main и настройки не менялись. Не сливать.
