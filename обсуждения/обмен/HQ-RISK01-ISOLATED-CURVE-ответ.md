# HQ-RISK01-ISOLATED-CURVE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №230](https://github.com/myenotshop/Crypto/pull/230) `c22a300f73fead2428dbbf93f12d5ec94076c902` · код [cd0a4e1d4a587c0a50e5497e25379dba6bb02261](https://github.com/myenotshop/Crypto/tree/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/0591535a623475221b201d9696775febbf6bb4fc) `0591535a623475221b201d9696775febbf6bb4fc`

## Ответ

**Да, просадку отдельного счёта можно показать без общей траектории.** В смешанном случае для обеих торговавших ролей доказано «от 9», для отказа ровно 0. Сейчас экран пишет обеим «Просадка неизвестна» и теряет доказанное.

**Достаточное условие** для одного момента решения:

1. У роли отдельный счёт. Решения, порядок заявок и допуски закреплены до исхода.
2. Её проводки однозначны и зависят только от её решений и денег.
3. Каждый показанный узел опирается на её остаток и доказанные цены инструментов, которые она держит в этом узле.
4. Пропущенная цена относится к инструменту, которого она не держит.

Если нарушен только пункт 3 или 4, точное число превращается в границы, доказанная часть остаётся.

## Что можно утверждать

Старт 101, комиссия 1, сетка 10 с. Енот купил A за 60, лидер купил B за 70. Третья роль отказалась: 101, комиссий 0, просадка ровно 0 во всех случаях.

| Случай | Енот | Лидер оборота |
|---|---|---|
| held + gap-b | от 9, верха нет. Свободно 40, выход запрещён | от 9. Свободно 30, нет цены выхода |
| held-b + gap, зеркальный | от 9. Свободно 40, нет цены выхода | от 9, верха нет. Свободно 30, выход запрещён |
| normal + gap-b, контроль | **ровно 9**, итог +6 | от 9. Свободно 30, нет цены выхода |
| normal + gap, контроль | от 9. Свободно 40, нет цены выхода | **ровно 9**, итог −7 |

Подтверждённые узлы, капитал:

| Роль | 0 | +10 | +20 | +30 | +40 | +50 | +60 и +70 |
|---|---:|---:|---:|---:|---:|---:|---|
| Енот | 100 | 94 | 92 | 96 | 103 | 104 | 107, если продажа доказана, иначе неизвестно |
| Лидер | 100 | 101 | 102 | 95 | 97 | 93 | 94, если продажа доказана, иначе неизвестно |

**Без предположений:** узлы до +50 с, просадка на этом отрезке ровно 9 у обеих, нижняя граница 9 за весь период.

**Только при условии, что продажа исполнена в срок по цене p от 1:**

- Лидер: max(9, 73 − p), то есть от 9 до 72.
- Енот в зеркальном случае: max(9, 65 − p), то есть от 9 до 64.

Факта продажи неполная лента не доказывает, поэтому 72 и 64 нельзя печатать как безусловный верх.

## Проверка независимости

Для каждого случая решения и допуски закреплены один раз. Затем одну и ту же неполную ленту я завершала 66 способами: 60 с доказанной ценой (10 цен от 1 до 500, разный возраст и время получения) и 6, где цена остаётся недоказанной.

| Случай | Роль, не державшая инструмент с пропуском | Роль с пропуском |
|---|---|---|
| held + gap-b | 1 вариант на 66 завершений | просадка от 9 до 72 |
| held-b + gap | 1 на 66 | от 9 до 64 |
| normal + gap-b | 1 на 66 | от 9 до 72 |
| normal + gap | 1 на 66 | от 9 до 64 |

Сравнивались все проводки, узлы и границы. Они совпали и с исходной неполной лентой. Там, где после завершения появлялась общая траектория, отдельная кривая совпала с ней. Расчёт из первичных записей совпал с кодом во всех прогонах.

## Контрпример

**Правило «чужое неизвестное исполнение меня не касается» неверно, если обе роли держат один инструмент.** Выбор Енота заменён в памяти: A пропускает, покупает B, как лидер. Потеряна конечная цена B.

| Цена B в завершении | Просадка Енота | Просадка лидера |
|---:|---:|---:|
| 65 | 9 | 9 |
| 1 | 72 | 72 |

Проверять надо инструмент в узле, а не роль, у которой отмечен пропуск. Код здесь прав: он помечает неполными обе роли.

## Границы применимости

- **Повреждённая лента не равна потерянной.** Нулевая цена, сделка на самой границе или две цены под одним номером в B останавливают расчёт всех ролей, включая Енота. Число не меняется, оно не выдаётся.
- **Одной сделки мало.** Штатный `gap` теряет и последнюю сделку, и метку границы в +60 с. Возврат чего-то одного цену не доказывает.
- **Опоздание на 1 мс** после срока 5 с счёт не меняет.
- **Верх при запрете** отсутствует, потому что код не оценивает запрещённую единицу после +60 с. Цена A в этот момент в ленте есть, 68. Менять ли правило, я не проверяла.
- **Несколько решений подряд не проверены.** Там непроданная единица влияет на следующие покупки, а разные сделки могут опираться на одну ленту.
- **Общий кошелёк, общий лимит или влияние сделки на цену** нарушают пункт 1.

## Предложение для UI01

Код не менялся, решение за владельцем блока.

- При отсутствии общей траектории считать просадку по подтверждённым проводкам роли. Существующая `equity_grid._curve` на них дала верные границы во всех прогонах.
- Если выход запрещён или цены нет: «Просадка от 9 · верх неизвестен». Если счёт закрыт: «Просадка 9».
- Исправить причину: для потерянной цены `_curve` возвращает `exit_withheld`, как при запрете. Числа верны, но причину надо брать из состояния роли `missing_exit`.
- Общий рейтинг по-прежнему не строить. Сравнение просадок между ролями здесь не проверялось.

Приёмка: четыре случая из таблицы, плюс контрпример с общим инструментом, где Енот не получает точного числа.

## Проверки и ограничения

- 330 завершений, включая 66 для контрпримера, и 15 отказов на повреждённой ленте. 45 штатных тестов по затронутым модулям прошли. Полный набор 306 + 52 не повторяла. Исходные файлы копии не изменились.
- Первый прогон был пустым: я возвращала только сделку без метки, и цена оставалась неизвестной у всех. Исправлена подача, критерий и ожидания не менялись.
- Критерий написан после чтения кода, не вслепую. Все числа из него подтвердились.
- Только синтетика, одна единица, один момент. Просадка на сетке 10 с может быть меньше настоящей между узлами.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 032372267afe4f4a5978ce6f9272bd2d83bbd479f0ea92cf755adf5c1b868589</summary>

Сохранить как `iso.py`. Нужны `tools/enot-eval` и `tools/brain02` с cd0a4e1d, Python 3.13.18. Пять случаев параллельно заняли 19 секунд.

```sh
for t in held+gap-b held-b+gap normal+gap-b normal+gap both-B; do
  python3 -I -B iso.py <копия>/tools/enot-eval $t > out-$t.txt 2>&1 &
done; wait; cat out-*.txt
```

~~~python
"""Isolated drawdown per role versus completions of one lost trade. Synthetic only."""
import json, shutil, sys, tempfile
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[1]+"/../brain02"]
import case_screen as c, case_pairs as cp, linked, equity_grid as eq
A, B, D, Q, G = c.A, c.B, c.D, c.Q, c.PLAN.grid
ROLES, real_world, real_policy = ("local","A","B"), c._world, c._policy

def bounds(eqs):                       # None = any nonnegative position value
    peak, low, tail = 101, 0, False
    for i, e in enumerate(eqs):
        if e is None: tail = True; continue
        peak = max(peak, e); low = max(low, peak-e)
    return [low, None if tail else low]

def raw(root, role):
    """Primary files only: decisions, permissions, trades. No project functions."""
    load = lambda p: json.loads((root/p).read_text())
    cards = [x["row"] for x in load(f"trial/{role}.json")["body"]["cards"]]
    stops = {r["uid"] for r in load("listings") if r["kind"]=="stop_exit" and r["effective_ms"]<=Q}
    tape = load("trial/outcome.json")["future"]["messages"]
    def price(s, h):
        ok = [m for m in tape[s] if m["received_ms"] <= min(h+5000, Q+5000)]
        tr = {m["seq"]: m for m in ok if m["kind"]=="trade"}
        last = [m for m in ok if m["kind"]=="mark" and m["through_ms"]==h]
        t = tr.get(last[0]["last_seq"]) if last else None
        return (t["price"], max(t["received_ms"], last[0]["received_ms"])) \
            if t and h-2000 <= t["event_ms"] < h else None
    cash, held, fees = 101, None, 0
    for s in (A, B):                   # descending OI, 900 then 700
        k = next(x for x in cards if x["symbol"]==s)
        if k["action"]=="idea" and cash >= k["trigger"]["level"]+1:
            assert held is None
            cash -= k["trigger"]["level"]+1; held = s; fees = 1
    if not held: return dict(cash=cash, fees=0, eq=[101]*8, dd=[0,0])
    e = [cash+p[0] if (p := price(held, D+10000*i)) else None for i in range(6)]
    sale = None if held in stops else price(held, Q)
    if sale: cash += sale[0]-1; fees = 2
    e += [cash if sale else None]*2
    return dict(cash=cash, fees=fees, eq=e, dd=bounds(e))

def code(root, pin, rc):
    args = c._restore(root, pin)[0]
    receipt = json.loads((root/"released").read_text())[1]
    ses = linked._verified([args[3][c.SID].ref], args[4][1][1][1], [receipt])
    rep = c.view(root, pin, rc)[1]
    held = frozenset((c.SID, r["uid"]) for r in rep["planned_exits"] if r["status"]=="denied")
    read, due = eq._reader(ses); out = {}
    for i, role in enumerate(ROLES):
        v = cp._single(linked._account(role, ses, blocked_exits=held))
        cash = v["ledger"][-1]["after"] if v["ledger"] else 101
        q = eq._curve(G, dict(ledger=v["ledger"], cash=cash), read, due)
        if rep["shared"]:              # joint path exists: isolated must equal it
            assert q == rep["shared"][0]["accounts"][i]["valuation"]
        out[role] = dict(cash=cash, fees=v["fees"], eq=[n["equity"] for n in q["nodes"]],
                         dd=[q["drawdown"]["lower"], q["drawdown"]["upper"]])
        out[role+"*"] = json.dumps([v, q], sort_keys=True, default=str)
    return rep["status"], out

def play(seed, pin, dst, world, sym=None, extra=None):
    root = shutil.copytree(seed, dst)
    def w(_):
        t = real_world(world)
        for m in extra or (): t["messages"][sym].append(dict(m, stream="synthetic/trade/v1/"+sym))
        return t
    c._world = w
    try: rc = c.reveal(root, pin, world)
    finally: c._world = real_world
    st, got = code(root, pin, rc)
    for r in ROLES: assert raw(root, r) == got[r], (dst, r, raw(root, r), got[r])
    return st, got

def trade(p, event=Q-1, got=Q, seq=6): return dict(kind="trade", price=p, event_ms=event, received_ms=got, seq=seq)
def mark(got=Q+500, last=6): return dict(kind="mark", through_ms=Q, received_ms=got, last_seq=last)
# The stock gap loses the last trade AND the boundary at Q. Both restore a sale.
GOOD = [[trade(p, Q-a, Q+g), mark()] for p in (1,2,8,9,63,64,65,73,74,500)
        for a in (1,2000) for g in (0,499,5000)]
UNSEEN = [[trade(1)], [mark()], [mark(last=5)], [trade(1, Q-2001), mark()],
          [trade(1, got=Q+5001), mark()], [trade(1), mark(got=Q+5001)]]
BAD = [[trade(0), mark()], [trade(65, event=Q), mark()], [trade(65), trade(66), mark()]]
total, ONLY = 0, sys.argv[2]
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    def run(tag, perm, world, sym, mine, other):
        global total
        if tag != ONLY: return
        seed = tmp/tag; pin = c.prepare(seed, perm)
        st, base = play(seed, pin, tmp/(tag+"-base"), world)
        print(f"\n{tag}: {st}")
        for r in ROLES: print("  ", r, base[r])
        seen, stable = {}, set()
        for i, x in enumerate(GOOD+UNSEEN):
            _, g = play(seed, pin, tmp/f"{tag}-{i}", world, sym, x); total += 1
            stable.add(g[mine+"*"])
            if i < len(GOOD): seen.setdefault(x[0]["price"], set()).add(tuple(g[other]["dd"]))
            else: assert g[other] == base[other]
        print("   other role by completion price:", {p: sorted(v, key=str) for p, v in seen.items()})
        print("  ", mine, "variants over", len(GOOD+UNSEEN), "completions:", len(stable),
              "| same as incomplete:", stable == {base[mine+"*"]})
        for i, x in enumerate(BAD):
            try: play(seed, pin, tmp/f"{tag}-bad{i}", world, sym, x); print("   BAD ACCEPTED", i)
            except ValueError as e: print("   bad completion refused for every role:", str(e)[:60])
    run("held+gap-b", "held", "gap-b", B, "local", "A")
    run("held-b+gap", "held-b", "gap", A, "A", "local")
    run("normal+gap-b", "normal", "gap-b", B, "local", "A")
    run("normal+gap", "normal", "gap", A, "A", "local")
    def both(role, cand, vals):        # local also holds B: same instrument, two accounts
        a = real_policy(role, cand, vals)
        if role == "local": a[A] = real_policy("B", cand, vals)[A]
        return a
    c._policy = both
    run("both-B", "normal", "gap-b", B, "local", "A")
print("\ncompletions checked", total)
~~~

</details>
