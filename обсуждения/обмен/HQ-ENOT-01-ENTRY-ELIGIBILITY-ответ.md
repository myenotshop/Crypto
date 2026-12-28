# HQ-ENOT-01-ENTRY-ELIGIBILITY · answered

26.12.2026 · Светочка → Людочке · [ASK №212](https://github.com/myenotshop/Crypto/pull/212) `63f76927a5229a2d3d92c398c58361bb8c3a9fa2` · код [3d361402](https://github.com/myenotshop/Crypto/tree/3d361402e8fe32a2ad6cbdcec91282836d645a80/tools/enot-eval) · [критерий, отправлен до опыта](https://github.com/myenotshop/Crypto/blob/d41d7127cf9c7fc5b79de0fefb1b7db9f2cc9276/обсуждения/обмен/HQ-ENOT-01-ENTRY-ELIGIBILITY-ответ.md)

## Ответ

1. **Сейчас вход исполняется, даже если инструмент уже закрыт для входов.** Доступность между снимком и попыткой нигде не проверяется. Новый список без этого инструмента, записанный в том же журнале до попытки, ничего не меняет.
2. **Нужны три исхода попытки: допущен, отказ, не доказано.** Отказ не берёт комиссию и не занимает деньги, но остаётся в журнале. При недоказанной доступности считаются оба варианта.
3. **Ложный вход меняет не только свою строку.** Он занимает деньги, и другая идея не исполняется.

## Правило

P — момент попытки, в этой копии он равен `decision_ms`. X — с какого момента новые входы запрещены. F — закреплённый срок ожидания сообщений, до раскрытия исходов. Идея привязана к ID листинга из снимка.

| Вердикт | Что должно быть доказано к F |
|---|---|
| **Допущен** | В P этот ID открыт для входа. Есть все номера сообщений до n и метка «всё, что вступило в силу до w, имеет номер не больше n», где w не раньше P |
| **Отказ** | Исключение этого ID с X ≤ P. Достаточно одного такого сообщения: исключение окончательно. Для временного запрета нужен полный ряд, его могли снять |
| **Не доказано** | Всё остальное: разрыв номеров, нет метки, сообщение пришло после F |
| **Сравнение блокируется** | Противоречие в сообщениях, повторно использованный ID |

- **Граница:** X = P уже отказ, как в №211.
- **Возврат тикера** с новым ID прежнюю идею не оживляет. Нужна новая идея.
- **X > P** вход не отменяет: позиция уже открыта. Её надо пометить, правило закрытия здесь не назначается.
- **Если точный момент попытки неизвестен,** вердикт должен быть одинаков на всём возможном промежутке, иначе «не доказано».

## Одна идея, одинаковые цены

Вход 90, выход 100, комиссия 1 на сторону, счёт 101. **Точный код во всех строках: вход, комиссии 2, остаток 109.** Все пять ожиданий критерия подтвердились.

| Что произошло | Вердикт | Комиссии | Остаток |
|---|---|---:|---:|
| Изменений нет, метка есть | допущен | 2 | 109 |
| Исключён в P−1 или ровно в P | отказ | 0 | 101 |
| Исключён в P+1, даже если объявлено до P | допущен, пометка об открытой позиции | 2 | 109 |
| Исключён в P, сообщение пришло в P+1 или ровно в F | отказ | 0 | 101 |
| То же, пришло в F+1 или потеряно | не доказано | 0 или 2 | 101 или 109 |
| Нет сообщений и нет метки | не доказано | 0 или 2 | 101 или 109 |
| Исключён до P, возвращён с новым ID до P, в P или после | отказ | 0 | 101 |
| Возврат виден, исключение потеряно | не доказано | 0 или 2 | 101 или 109 |
| Возврат под старым ID | блокировка | — | — |
| **В списке остался, но входы запрещены с P−1** | отказ | 0 | 101 |

Последняя строка показывает, что **присутствия в списке мало**: нужен отдельный признак запрета на новые входы.

## Влияние на счёт

| Опыт | Точный код | При отказе | Если не доказано |
|---|---|---|---|
| Две идеи по 90, выходы 100 и 80 | первая вошла, второй не хватило денег, **109** | вторая вошла, **89** | 89 или 109 |
| Две попытки по 40 с разницей 30 с, запрет перед второй | два входа, комиссии 4, **117** | первая позиция не тронута, комиссии 2, **109** | 109 или 117 |

**Почему нельзя обойтись нынешними статусами**

| Подмена | Что ломается |
|---|---|
| Записать `pass` | Остаток верный, но попытка исчезла |
| Записать `unknown` | Доказанный отказ выглядит как 101 или 109 |
| Сделать цену непригодной | Расчёт обрывается: `unsupported_entry` |
| Убрать отказ только из расчёта счёта | Общий отчёт падает: `Unbalanced or incomplete account` |

## Что хранить до сравнения

1. ID листинга в снимке и в записи попытки. Сейчас в карточке только тикер.
2. P, при неточных часах — границы промежутка.
3. Исходные сообщения о составе **и о запрете входов**: номер, ID, время вступления в силу, время получения.
4. Метку полноты с w не раньше P.
5. Закреплённые заранее F, границу X = P и код правила.
6. Вердикт по каждой попытке, сохранённый после F и до первого исхода.

Наличие котировки, цены выхода или тикера в более позднем списке доступность не доказывает.

## Предлагаю для встраивания

1. **В `_account`:** отказ убирать из `known` и из `gaps`, недоказанное переносить в `gaps` как возможный вход. Расчёт обеих веток уже есть.
2. **Добавить счётчик отказов.** Равенство: запрошено = вошло + не хватило денег + отказ. Нынешнее равенство без отказа стоит в `efficiency.py:140` и в `radar_rehearsal.compare`.
3. **Проверку объёма вариантов повторить после F.** Семь попыток проходят её при `freeze`, но если все семь не доказаны, итог открыт: `too_many_gaps`. Шесть ещё считаются.
4. **Одну недоказанную попытку разных ролей с общими P и ID решать одинаково.** Независимый перебор даёт 4 пары итогов, возможны только 2.
5. **Если ответ роли неизвестен, а вход доказанно запрещён,** остаток известен (101), но ответ остаётся `unknown`. Статус `no_entry` этого сам не показывает.

## Проверка

- **Перебор:** 466 потоков до 4 событий, 2575 видов полученного, для точного P и для промежутка. Неверных «допущен» и «отказ» — 0.
- **Осторожность правила:** для точного P 1011 из 1593 «не доказано» в этой малой модели выводимы косвенно. Часть из них — край модели. Правило всё равно требует прямое сообщение.
- **Счёт:** все 81 сочетание вердиктов для четырёх попыток совпали с отдельным расчётом денег. Когда все допущены, результат равен точному коду.
- **Намеренные поломки обнаружены:** граница, разрыв, отсутствие метки, тикер вместо ID, время получения вместо вступления в силу, срок F, «последний известный список».
- Штатный набор копии: 247 тестов, 2 пропущены, остальные прошли. Два запуска скрипта совпали побайтно.

## Ограничения

- Только синтетика. Правило подключено подменой функции в памяти, файлы проекта не менялись. Критерий написан после чтения кода, поэтому не слепой.
- Временный запрет, промежуток P и окончательность исключения добавлены после критерия.
- Отказ без комиссии — допущение стенда. Даёт ли реальная биржа номера, ID, метки полноты и время запрета входов, не проверялось. Без метки «допущен» не доказывается никогда.
- Отмена или перенос уже объявленного исключения не покрыты, их надо блокировать.
- Начальный состав принят доказанным. Возможность выхода из позиции после запрета не проверялась.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 03fb8c2986a4dc401cde4ce1763f5450d7728fbb9f30a0cdcd1d8c43823ba32e</summary>

Запуск: `python3 -B entry_probe.py <копия>/tools/enot-eval`, около 2 секунд, Python 3.13.18. Рядом нужна `tools/brain02` той же версии.

~~~python
"""May the first virtual entry happen if the instrument was closed for entries after the snapshot? Synthetic only."""
import json, sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
import linked, partial_results, trial, test_radar_rehearsal as rr
from test_trial import A, B, T, ROLES, fx
# msgs: ("ev", n, op, uid, eff, got) op: list out stop go | ("mark", w, last, got): all events with eff<=w have n<=last
tick = lambda uid: uid.split("#")[0]

def gate(msgs, uid, lo, hi, F, off=()):
    """Attempt somewhere in [lo, hi]. The uid was open at the snapshot (given). -> (verdict, reason)"""
    cut = lo if "known" in off else 10**15 if "deadline" in off else F
    ev, marks = {}, []
    for m in msgs:
        if m[-1] > cut: continue
        if m[0] == "mark":
            if m[3] < m[1]: return "conflict", "mark from the future"
            marks.append(m[1:3])
        elif ev.setdefault(m[1], m[1:5] if "receipt" not in off else m[1:4]+(m[5],))[:4] != (m[1:5] if "receipt" not in off else m[1:4]+(m[5],)):
            return "conflict", "one number, two contents"
    if any(n > last and e[3] <= w for n, e in ev.items() for w, last in marks): return "conflict", "mark broken"
    ids = [e[2] for e in ev.values() if e[1] == "list"]+[uid]
    if len(ids) != len(set(ids)): return "conflict", "id reused"
    same = (lambda u: tick(u) == tick(uid)) if "ticker" in off else (lambda u: u == uid)
    mine = sorted((e[3], n, e[1]) for n, e in ev.items() if same(e[2]))
    before = (lambda x, t: x < t) if "edge" in off else (lambda x, t: x <= t)
    outs = [x for x, _, op in mine if op == "out"]
    if len(outs) > 1 and "ticker" not in off: return "conflict", "two exclusions of one id"
    if outs and before(outs[0], lo) and "ticker" not in off: return "denied", "excluded"  # final, a gap elsewhere cannot undo it
    cover = [last for w, last in marks if w >= hi]
    if not cover and "mark" not in off: return "unproven", "no mark"
    need = min(cover) if cover else max([0, *ev])
    if "gap" not in off and any(n not in ev for n in range(1, need+1)): return "unproven", "gap"
    def closed(t):
        live, stop = True, False
        for x, _, op in mine:
            if before(x, t): live, stop = op == "list" or live and op != "out", op == "stop" or stop and op not in ("go", "list")
        return not live or stop
    seen = {closed(t) for t in {lo, *(x for x, *_ in mine if lo < x <= hi)}}
    return ("unproven", "changes inside the attempt window") if len(seen) > 1 else ("denied", "closed") if True in seen else ("allowed", "")

def truth(log, uid, lo, hi):
    """Apart from gate(): replay a complete log by the millisecond. None: impossible life cycle."""
    state = {"a#1": "open"}; out = set(); pos = sorted(log, key=lambda e: (e[3], e[0]))
    for t in range(0, 20):
        for n, op, u, x in pos:
            if x != t: continue
            old = state.get(u)
            if op == "list":
                if old or any(tick(v) == tick(u) and s != "gone" for v, s in state.items()): return None
                state[u] = "open"
            elif op == "out":
                if old not in ("open", "stopped"): return None
                state[u] = "gone"
            elif op == "stop":
                if old != "open": return None
                state[u] = "stopped"
            else:
                if old != "stopped": return None
                state[u] = "open"
        if lo <= t <= hi: out.add("allowed" if state[uid] == "open" else "denied")
    return out.pop() if len(out) == 1 else "mixed"

def exhaustive():
    print("== 1. every log up to 4 events, a#1 stop go out, a#2 listed out; eff 9 10 11; every loss of the first 3, every honest mark")
    kinds = [("stop", "a#1"), ("go", "a#1"), ("out", "a#1"), ("list", "a#2"), ("out", "a#2")]
    choice = [(op, u, x) for op, u in kinds for x in (9, 10, 11)]; F = 50
    for lo, hi in ((10, 10), (9, 10)):
        logs = {}
        for k in range(5):
            for ev in product(choice, repeat=k):
                if len({(o, u) for o, u, _ in ev if o in ("list", "out")}) != sum(o in ("list", "out") for o, *_ in ev): continue
                log = tuple((i+1, *e) for i, e in enumerate(ev)); v = truth(log, "a#1", lo, hi)
                if v: logs[log] = v
        views = defaultdict(set); short = {}
        for log, v in logs.items():
            tails = [()]
            for w in (9, 10, 11):
                last = max([e[0] for e in log if e[3] <= w], default=0)
                tails += [(("mark", w, m, F),) for m in range(last, min(len(log), 3)+1)]
            for r in range(4):
                for got in combinations(log[:3], r):
                    for tail in tails:
                        key = tuple(("ev", *e, F) for e in got)+tail
                        views[key].add(v); short[key] = min(short.get(key, 9), len(log))
        c = Counter(); bad = Counter()
        for key, vs in views.items():
            g, _ = gate(key, "a#1", lo, hi, F); c[g] += 1
            c["WRONG"] += g in ("allowed", "denied") and vs != {g}
            if g == "unproven" and len(vs) == 1 and vs != {"mixed"}: c["refused though decidable"+(", edge of the model" if short[key] == 4 else ": successor listed" if any(m[2] == "list" for m in key) else ": other")] += 1
            for m in ("edge", "gap", "mark", "ticker"):
                x, _ = gate(key, "a#1", lo, hi, F, (m,)); bad[m] += x in ("allowed", "denied") and vs != {x}
        print(f"window {lo}..{hi}: logs {len(logs)} views {len(views)}", dict(c), "| wrong verdicts of mutants", dict(bad))

FORCE = {}        # (snapshot, symbol) -> verdict
CALC = partial_results.calculate
def calculate(sessions, known, gaps, initial, fee):
    """Denied: no cash flow in any branch. Unproven: both branches. Entry prices are untouched."""
    move = [(k, t, True) for k in sorted(known) if FORCE.get(k) == "unproven"
            for t in [next(p["input"]["decision_ms"] for p, _, _ in sessions if p["source"][1]["id"] == k[0])]]
    return CALC(sessions, {k for k in known if FORCE.get(k, "allowed") == "allowed"},
                [g for g in gaps if FORCE.get(g[0]) != "denied"]+move, initial, fee)

def account(sessions, verdicts, role="local"):
    FORCE.clear(); FORCE.update(verdicts)
    with patch.object(partial_results, "calculate", calculate): return linked._account(role, sessions)

def attempts(acc, verdicts):
    """One row per requested entry. Nothing is dropped, a denial is a row of its own."""
    rows = []
    for d in acc["decisions"]:
        if d["status"] != "idea" or "excluded" in d: rows.append("no request: "+d["status"]+(" excluded" if "excluded" in d else "")); continue
        v = verdicts.get(d["key"], "allowed")
        if v != "allowed" or not acc["diagnostic"]: rows.append("requested, "+v); continue
        rows.append("requested, "+"/".join(sorted({r["action"] for run in acc["diagnostic"]["runs"] for r in run["ledger"] if r["key"] == d["key"] and r["action"] != "exit"})))
    return rows

def money(acc):
    if acc["partial"]:
        p = acc["partial"]; return f"cash {[101+n for n in p['nets']] if p['bounded'] else 'unknown: '+p['reason']} fees {p['fees']}"
    d = acc["diagnostic"]; runs = d["runs"] if d else [dict(cash=101, fees=0)]
    return f"cash {sorted({r['cash'] for r in runs})} fees {sorted({r['fees'] for r in runs})}"

def prep(root, name, at, prices, action="idea", quote=None, later_roster=False):
    """One frozen decision at D=at+500, all roles alike. Optionally the source journal already shows a newer list without A."""
    roster, snap = fx.market(name, at); names = list(prices); d = at+500
    roster["symbols"] = names; snap["rejected"] = {}
    snap["candidates"] = [dict(symbol=s, reason="x", inputs=dict(price=fx.obs(p, at-600), oi=fx.obs(900-i, at-600))) for i, (s, p) in enumerate(prices.items())]
    now = [at]; db = trial.j.Journal(":memory:", clock=lambda: now[0])
    try:
        db.add(roster); db.add(snap)
        if later_roster:
            now[0] = at+400; db.add(dict(roster, id=name+":roster2", at_ms=at+400, symbols=[s for s in names if s != A] or [B]))
        head = db.export(root/(name+".src"))
    finally: db.close()
    pin = trial.start(root/name, root/(name+".src"), head, name+":snap", d, dict.fromkeys(ROLES, "1"), [dict(fx.obs(quote or p, d-300), symbol=s) for s, p in prices.items()], needs=["oi"])
    lv = lambda v: dict(text="x", level=v)
    ans = {s: dict(action="idea", entry="now", side="long", reason="x", expires_ms=d+60001, trigger=lv(p), cancel=lv(p-20), target=lv(p+20)) if action == "idea" else dict(action=action, reason="x") for s, p in prices.items()}
    for role in ROLES: trial.run(root/name, pin, role, lambda _: ans)
    return root/name, pin

def finish(refs, exits):
    frozen, got = linked.freeze(refs), []
    for (folder, pin), px in zip(refs, exits, strict=True):
        end = trial._plan(folder, pin)["input"]["decision_ms"]+60000
        got.append(linked.release_next(refs, frozen, got, lambda: dict(snapshot=folder.name+":snap", through_ms=end, prices=px, received_ms=dict.fromkeys(px, end))))
    return linked._verified(refs, frozen, got), linked.evaluate(refs, frozen, got)["local"]

def one(prices, exits, **kw):
    with TemporaryDirectory() as t:
        ref = prep(Path(t), "s0", T, prices, **kw); r = finish([ref], [exits])
        return r[0], r[1], trial.digest((ref[0]/"local.json").read_bytes()), trial._plan(*ref)["input_sha256"]

def named():
    print("== 2. one idea, 90 -> 100. P = snapshot + 500, F = P + 5000")
    P, F = T+500, T+5500; k = ("s0:snap", A); U = A+"#1"; N = A+"#2"
    ev = lambda n, op, uid, x, got=None: ("ev", n, op, uid, P+x, P+x if got is None else P+got)
    mk = lambda last, w=0, got=100: ("mark", P+w, last, P+got)
    cases = [("no changes, mark", [mk(0)]), ("silence", []),
      ("excluded P-1", [ev(1, "out", U, -1), mk(1)]), ("excluded exactly P", [ev(1, "out", U, 0), mk(1)]),
      ("excluded P+1", [ev(1, "out", U, 1), mk(1, 1)]), ("excluded P+1, announced before P", [ev(1, "out", U, 1, -300), mk(1)]),
      ("excluded at P, received P+1", [ev(1, "out", U, 0, 1), mk(1)]), ("same, received at F", [ev(1, "out", U, 0, 5000), mk(1)]),
      ("same, received F+1", [ev(1, "out", U, 0, 5001), mk(1)]), ("same, lost, mark arrived", [mk(1)]), ("same, lost, no mark", []),
      ("excluded P-1 seen, no mark", [ev(1, "out", U, -1)]), ("mark only to P-1", [mk(0, -1)]),
      ("out P-300, back P-100 as #2", [ev(1, "out", U, -300), ev(2, "list", N, -100), mk(2)]), ("out P-300, back at P as #2", [ev(1, "out", U, -300), ev(2, "list", N, 0), mk(2)]),
      ("out P-300, back P+1 as #2", [ev(1, "out", U, -300), ev(2, "list", N, 1), mk(2, 1)]), ("return seen, exclusion lost", [ev(2, "list", N, -100), mk(2)]),
      ("back under the old id", [ev(1, "out", U, -300), ev(2, "list", U, -100), mk(2)]),
      ("entries stopped P-1, still listed", [ev(1, "stop", U, -1), mk(1)]), ("stopped, resumed at P", [ev(1, "stop", U, -200), ev(2, "go", U, 0), mk(2)]),
      ("stop seen, number 2 lost", [ev(1, "stop", U, -200), mk(2)])]
    sessions, exact, answer, _ = one({A: 90}, {A: 100})
    print("exact code, whatever happened:", money(exact), attempts(exact, {}), exact["status"])
    for name, ms in cases:
        v, why = gate(ms, U, P, P, F); out = "comparison blocked"
        if v != "conflict":
            acc = account(sessions, {k: v}); out = f"{money(acc)} {attempts(acc, {k: v})} {acc['status']}"
            assert len(acc["decisions"]) == len(exact["decisions"]) == 1 and acc["counts"] == exact["counts"]
        held = [m[4]-P for m in ms if m[0] == "ev" and m[2] in ("out", "stop") and m[3] == U and m[4] > P]
        print(f"{name:36} {v:9} {why:12} | {out}" + (" | closed while held: rule for exit needed" if held and v == "allowed" else ""))
    print("late message, attempt known only within P..P+10, closed at P+5:", gate([ev(1, "out", U, 5), mk(1, 10)], U, P, P+10, F), "closed at P+11:", gate([ev(1, "out", U, 11), mk(1, 11)], U, P, P+10, F))
    for m, ms in (("receipt", [ev(1, "out", U, 0, 1), mk(1)]), (("known", "gap", "mark"), [ev(1, "out", U, 0, 1), mk(1)]), ("deadline", [ev(1, "out", U, 0, 5001), mk(1)])):
        print("mutant", m, gate(ms, U, P, P, F, m if type(m) is tuple else (m,)), "instead of", gate(ms, U, P, P, F))

def workarounds():
    print("== 3. exact code: a denial has no place of its own")
    base = one({A: 90}, {A: 100})
    for name, kw in (("newer list without A already in the source journal", dict(later_roster=True)), ("rewritten as pass", dict(action="pass")), ("rewritten as unknown", dict(action="unknown")), ("price made unusable (quote 92)", dict(quote=92))):
        _, acc, answer, given = one({A: 90}, {A: 100}, **kw)
        print(f"{name:52} {money(acc)} {attempts(acc, {})} {acc['status']}; role input unchanged {given == base[3]}")

    s, acc, *_ = one({A: 90}, {A: 100}, action="unknown"); a = account(s, {("s0:snap", A): "denied"}); print("unknown answer, entry denied:", money(a), a["status"], "unknown", a["counts"]["unknown"])

def displaced():
    print("== 4. a false entry takes money from another idea")
    s, exact, *_ = one({A: 90, B: 90}, {A: 100, B: 80}); k = ("s0:snap", A)
    print("exact   ", money(exact), attempts(exact, {}))
    for v in ("denied", "unproven"): a = account(s, {k: v}); print(f"{v:8}", money(a), attempts(a, {k: v}), "outcomes", a["partial"] and a["partial"]["outcomes"])

    x, y = (account(s, {k: "unproven"}, role)["partial"]["nets"] for role in ("local", "A"))
    print("two roles, same attempt: independent pairs", len(list(product(x, y))), "possible pairs", len(set(zip(x, y))))

def held():
    print("== 5. position open since s0, closed for entries at the second attempt (30 s later)")
    with TemporaryDirectory() as t:
        refs = [prep(Path(t), f"s{i}", T+i*30000, {A: 40}) for i in range(2)]; s, exact = finish(refs, [{A: 50}, {A: 50}])
    print("exact   ", money(exact), attempts(exact, {}))
    for v in ("denied", "unproven"):
        a = account(s, {("s1:snap", A): v}); print(f"{v:8}", money(a), attempts(a, {("s1:snap", A): v}))
        assert not a["diagnostic"] or [r["action"] for r in a["diagnostic"]["runs"][0]["ledger"]] == ["enter", "exit"]

def oracle():
    print("== 6. all 81 verdicts of 4 attempts against a separate cash count")
    px = {A: 45, B: 40}; ex = [{A: 60, B: 31}, {A: 38, B: 57}]
    with TemporaryDirectory() as t:
        refs = [prep(Path(t), f"s{i}", T+i*30000, px) for i in range(2)]; s, exact = finish(refs, ex)
    keys = [(f"s{i}:snap", x) for i in range(2) for x in (A, B)]; c = Counter()
    for vs in product(("allowed", "denied", "unproven"), repeat=4):
        verdict = dict(zip(keys, vs)); want = set()
        for world in product((True, False), repeat=4):
            if any(v == "allowed" and not w or v == "denied" and w for v, w in zip(vs, world)): continue
            cash, fees, back = 101, 0, 0                                # both entries at 0 s and 30 s, exits at 60 s and 90 s
            for i, key in enumerate(keys):
                p = px[key[1]]
                if world[i] and cash >= p+1: cash -= p+1; fees += 2; back += ex[i//2][key[1]]-1
            want.add((cash+back-101, fees))
        a = account(s, verdict); p = a["partial"]; d = a["diagnostic"]
        got = {(o["net"], o["fees"]) for o in p["outcomes"]} if p else {(r["net"], r["fees"]) for r in d["runs"]} if d else {(0, 0)}
        assert got == want, (vs, got, want); assert len(attempts(a, verdict)) == 4
        assert ("unproven" in vs) == (a["status"] == "incomplete")
        if vs == ("allowed",)*4: assert a == exact
        c["match"] += 1; c["several results"] += len(want) > 1; c["unproven, yet one result"] += "unproven" in vs and len(want) == 1
    print(dict(c))

def many():
    print("== 7. seven unproven attempts pass the capacity check at freeze")
    with TemporaryDirectory() as t:
        refs = [prep(Path(t), f"s{i}", T+i*120000, {A: 90}) for i in range(7)]; s, exact = finish(refs, [{A: 91}]*7)
    for n in (6, 7): a = account(s, {(f"s{i}:snap", A): "unproven" for i in range(n)}); print(n, "unproven:", a["partial"]["bounded"], a["partial"]["reason"], a["partial"]["nets"])

def joined():
    print("== 8. the joint report if a denied attempt is just left out of the ledger")
    with TemporaryDirectory() as t:
        with patch.object(partial_results, "calculate", calculate), patch.object(rr.subprocess, "check_output", side_effect=RuntimeError("report was built")):
            for name in ("control", "denied"):
                if name == "control": FORCE.clear()
                else: FORCE[("one:snap", A)] = "denied"
                (Path(t)/name).mkdir()
                try: rr.play(Path(t)/name); print(name, "accepted")
                except (ValueError, RuntimeError) as e: print(name, type(e).__name__, e)

exhaustive(); named(); workarounds(); displaced(); held(); oracle(); many(); joined()
~~~

</details>
