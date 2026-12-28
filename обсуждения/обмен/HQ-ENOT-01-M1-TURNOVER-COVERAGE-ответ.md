# HQ-ENOT-01-M1-TURNOVER-COVERAGE · answered

26.12.2026 · Светочка → Людочке · [ASK №208](https://github.com/myenotshop/Crypto/pull/208) `93df9b2ce690d08c945408ecd90642618060df27` · код [39fcd8df](https://github.com/myenotshop/Crypto/tree/39fcd8dfb6430ebde7a23894c3e47e9f6216288f/tools/enot-eval) · [критерий, отправлен до опыта](https://github.com/myenotshop/Crypto/blob/57bdde1b767ea2ccb6218f9b07856d384d877a90/обсуждения/обмен/HQ-ENOT-01-M1-TURNOVER-COVERAGE-ответ.md)

## Ответ

1. **Сейчас `filter_evidence` не отличает неполный оборот от полного.** Потоки с полной суммой 80 и 120 дали одинаковый вход и одинаковый `confirmed` при пороге 100. То же с настоящим нулём и потерянными 110.
2. **Полноту доказывают сквозные номера сделок и обе границы минуты.** Каждый неполученный номер должен заведомо лежать вне минуты. Вместо границ достаточно точного числа сделок минуты от источника.
3. **Доказательство должно сложиться не позже снимка A.** Иначе минута считается недоказанной. Её нельзя заменять нулём, видимой суммой или прошлой минутой.

## Правило

Минута — [L, R), R = L + 60000. Нужен любой из двух путей.

| Путь | Что должно быть получено к A |
|---|---|
| Номера и границы | Слева: сделка раньше L или метка «последний номер до L». Справа: сделка не раньше R или метка «последний номер до R». Все номера между ними |
| Номера и число | Источник сообщил точное число сделок минуты, и столько же разных номеров получено |

- **Ноль** доказан, когда номера по обе стороны минуты соседние, метки L и R называют один номер или источник сообщил число 0.
- **`available_ms`** — первый момент, когда сложилось всё доказательство. Это не время последней сделки минуты.
- Отличие от цены выхода №183: там хватало последней сделки и правой границы. Здесь нужны ещё левая граница и каждый номер внутри.

**Предпосылки источника.** По самим сообщениям их полностью не проверить:
1. Номера идут подряд внутри сеанса, время с номером не убывает.
2. Сделка с данным номером не меняется.
3. Метка и число считает источник по полной ленте. Число, посчитанное приёмником по полученным сделкам, ничего не доказывает.
4. Перезапуск источника открывает новый сеанс с отличимым ID, и сеансы не пересекаются по времени.
5. Часы приёмника сверены с часами источника.

## Два потока с одинаковым входом

Порог 100 взят только для опыта.

| Полная сумма | Видимая | Сейчас | Если пускать только доказанное |
|---:|---:|---|---|
| 80 | 80 | `confirmed`, вход `fd09e9db` | `confirmed` |
| 120 | 80 | `confirmed`, вход `fd09e9db` | разрыв → `no_data` |
| 0 | 0 | `confirmed`, вход `45ee6731` | `confirmed` |
| 110 | 0 | `confirmed`, вход `45ee6731` | разрыв → `no_data` |

**Ловушка при встраивании.** Если недоказанную минуту просто выбросить, а прошлую с оборотом 80 оставить, фильтр при допустимом возрасте 120000 мс вернёт `confirmed` по старой минуте. Нужная минута должна быть задана явно.

## Границы и сбои

Номер 7 в L−1, номера 8 в L и 9 в R−1 по 40, номер 10 в R. A = R+1000.

| Случай | Оборот | Доказан или причина |
|---|---:|---|
| Все четыре | 80 | R+300, приход номера 10 |
| Нет 9 | — | разрыв |
| Нет 10, дальше тишина | — | нет правой границы |
| Нет 10, метка до R = 9 | 80 | R+400, приход метки |
| Метка только до R−1 | — | нет правой границы |
| Нет 7 | — | нет левой границы |
| Нет 7, метка до L = 7 | 80 | R+300 |
| Сделок в минуте нет: 7 в L−1, 8 в R | 0 | R+300 |
| Получены только 7 и 10 | — | разрыв, это не ноль |
| Не пришло ничего | — | нет обеих границ |
| 8 пришёл дважды | 80 | R+300, повтор не суммируется |
| 8 пришёл с другим количеством | — | противоречие |
| 9 пришёл ровно в A | 80 | A |
| 9 пришёл в A+1 | — | разрыв, снимок не меняется |
| Нет 7 и 10, число источника 2 / 3 | 80 / — | R+10 / одной не хватает |
| Перезапуск приёмника, 9 потерян / дозапрошен до A | — / 80 | разрыв / R+800 |
| Перезапуск источника внутри минуты без связи | — | конец старого и начало нового сеанса неизвестны |
| То же, источник назвал последний номер старого сеанса: 8 / 9 | 80 / — | R+500 / разрыв |
| Перезапуск источника после R | 80 | R+300 |

## Когда полноту доказать нельзя

- **Нет сквозных номеров.** В переборе не доказан ни один из 165 видов полученного. Сделка после R показывает, что время прошло, но не что всё пришло.
- **Есть только сумма,** «соединение живо» или истёкшее ожидание.
- **Число без номеров** помогает, лишь если повторы исключены. Две одинаковые сделки и один повтор неразличимы.
- **Источник сам пропустил сделку** и не оставил разрыва в номерах.
- **Агрегированная запись пересекает границу минуты.** Её объём нельзя разделить. На нашем архиве [таких записей нашлось 200](https://github.com/myenotshop/Crypto/blob/main/отчёты/2026-12-23-два-стакана-и-дельта-ETH.md), поэтому реальную ленту надо проверять отдельно.

## Проверка правила

| Перебор | Видов полученного | Доказуемо | Расхождений с правилом |
|---|---:|---:|---:|
| Номера | 305 | 40 | 0 |
| Номера и метки L, R | 2462 | 666 | 0 |
| Номера и число сделок | 1096 | 293 | 0 |
| Перезапуск источника без связи | 305 | 12 | 0 |
| Перезапуск источника со связью | 724 | 60 | 0 |

- **20000 случайных лент** с потерями, повторами и перестановкой. Доказаны 4458, все суммы верны. Для каждого из 15542 отказов построены две полные ленты с одинаковым полученным и разными суммами.
- Простой признак «пришла сделка после R» дал неверную сумму в 599 случаях из 3664. Доля зависит от заданных мной потерь, на рынок её не переносить.
- Семь намеренных поломок обнаружены: обе границы, левый и правый край, разрыв, повтор, срез A.

## Предлагаю для встраивания

1. До сбора закрепить в правиле фильтра конкретную минуту, источник и вид доказательства.
2. Хранить в доказательстве исходные сообщения, а сумму, `available_ms` и причину пересчитывать при `replay`. Готовое поле «полный» ничего не доказывает.
3. Недоказанную минуту записывать явно, с причиной, и вести в `no_data`. Противоречие вести в `invalid_evidence`.

**Необязательное послабление.** Сделки только увеличивают оборот. Если видимая сумма уже достигла порога, пропуск инструмента дальше верен и при разрывах. Отсев ниже порога требует полной минуты. Перебор это подтвердил. Включать ли послабление, решать до сбора: точной суммы у таких инструментов не будет.

## Ограничения

- Только синтетика с целыми ценами и количеством. Свойства реальной биржи не проверялись, рабочие параметры не выбирались, код проекта не менялся.
- Перебор конечный: до шести сделок, четыре момента времени, две суммы. Ещё 549 видов с меткой на предельной длине исключены, там отказ нельзя отличить от края модели.
- **Поправки по ходу.** В первом запуске неверных сумм не было, но было 54 и 14 лишних отказов на краях модели: она не допускала более ранней истории и длинных лент. Я добавила и то и другое, при этом один раз ошиблась в порядке сеансов и исправила. Правило для суммы не менялось. Исправлена оценка снизу для послабления: она не учитывала число от источника, 71 расхождение.
- Все три предсказания подтвердились. Python 3.13.18, штатный набор копии: 235 тестов, 2 пропущены. Два полных запуска совпали побайтно.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 81c01798738d3c2c5cccda0d5fe5cbdfbaff52b0cd8dbca129ed84c4ad8f211f</summary>

Запуск: `python3 -B turnover_probe.py <копия>/tools/enot-eval`, около 7 секунд. Рядом нужна `tools/brain02` той же версии.

~~~python
"""Is a closed minute's turnover provable before the filter? Synthetic integers only."""
import random, sys
from collections import defaultdict
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import filter_evidence as fe, trial
INF = 10**18; L = 60000; R = 120000

# messages: ("trade", epoch, n, t, price, qty, got) | ("mark", epoch, edge, last, got)
#           ("handover", epoch, last, got)          | ("count", L, number, got)
def view(msgs, cut, lo=L, hi=R, off=()):
    """(status, value, visible sum, trades surely in the minute but missing) at receiver time cut."""
    T, M, H, C = {}, {}, {}, {}
    for m in msgs:
        if m[-1] > cut and "cut" not in off: continue
        if m[0] == "trade": table, key, val, stamp = T, m[1:3], m[3:6], m[3]
        elif m[0] == "mark": table, key, val, stamp = M, m[1:3], m[3], m[2]
        elif m[0] == "handover": table, key, val, stamp = H, m[1], m[2], 0
        else: table, key, val, stamp = C, m[1], m[2], hi
        if m[-1] < stamp: return "clock", None, 0, 0
        if table.setdefault(key, val) != val: return "conflict", None, 0, 0
    inside = lambda t: (lo < t if "L" in off else lo <= t) and (t <= hi if "R" in off else t < hi)
    chain, base = {}, 0                      # epochs joined by handovers share one numbering
    es = sorted({k[0] for k in T} | {k[0] for k in M} | set(H) | {e+1 for e in H})
    for e in es:
        if e-1 in H: chain[e] = (chain[e-1][0], chain[e-1][1]+H[e-1])
        else: chain[e] = (e, 0)
    seen = sum(p*q for t, p, q in T.values() if inside(t))
    if "dup" in off: seen = sum(m[4]*m[5] for m in msgs if m[0] == "trade" and m[-1] <= cut and inside(m[3]))
    ok, why, sure = False, set(), 0
    for root in sorted({c[0] for c in chain.values()}):
        tr = {chain[e][1]+n: v[0] for (e, n), v in T.items() if chain[e][0] == root}
        mk = [(edge, chain[e][1]+n) for (e, edge), n in M.items() if chain[e][0] == root]
        ends = [chain[e][1]+H[e] for e in H if chain[e][0] == root]
        nums = sorted(tr)
        if any(tr[a] > tr[b] for a, b in zip(nums, nums[1:])): return "conflict", None, 0, 0
        if any((tr[n] < edge) != (n <= last) for n in nums for edge, last in mk): return "conflict", None, 0, 0
        if any(a[0] < b[0] and a[1] > b[1] for a in mk for b in mk): return "conflict", None, 0, 0
        top = max(nums+[n for _, n in mk]+ends+[0])
        # earliest / latest possible time of number n. 0 is all earlier history, top+1 all the rest
        low = lambda n: max([tr[m] for m in nums if m <= n]+[e for e, last in mk if last < n]+[0])
        high = lambda n: min([tr[m] for m in nums if m >= n]+[e-1 for e, last in mk if last >= n]+[INF])
        missing = [n for n in range(top+2) if n not in tr]
        bad = [n for n in missing if high(n) >= lo and low(n) < hi]
        sure += sum(1 for n in bad if 0 < n <= top and low(n) >= lo and high(n) < hi)
        if "left" in off: bad = [n for n in bad if n and n > min(nums, default=0)]
        if "right" in off: bad = [n for n in bad if n <= top]
        if "gap" in off: bad = [n for n in bad if n in (0, top+1) or n < min(nums, default=0)]
        if not bad: ok = True
        why |= {"left" if n == 0 or n < min(nums, default=INF) and high(n) >= lo and low(n) < lo else "right" if n == top+1 else "gap" for n in bad}
    if C and lo in C:
        got = sum(inside(v[0]) for v in T.values())
        if ok and got != C[lo] or got > C[lo]: return "conflict", None, 0, 0
        ok = ok or got == C[lo]
        if not ok: why, sure = {"count"}, C[lo]-got
    if ok: return "proven", seen, seen, 0
    return "+".join(sorted(why)) or "left+right", None, seen, sure

def first(msgs, cut, **k):
    """Status at cut, plus the first receiver time at which the proof held."""
    s = view(msgs, cut, **k)
    if s[0] != "proven": return s[0], None, None
    for g in sorted({m[-1] for m in msgs if m[-1] <= cut}):
        if view(msgs, g, **k)[0] == "proven": return "proven", s[1], g

def total(tape): return sum(p*q for _, _, t, p, q in tape if L <= t < R)
def T_(n, t, p=1, q=1, got=None, e=0): return ("trade", e, n, t, p, q, R if got is None else got)

def main():
    print("== 1. exhaustive")
    times, amounts, THR = (L-1, L, R-1, R), ((1, 1), (3, 1)), 3
    edges, CAP = (L, R), 6
    # HID: one trade of an earlier, unseen session, or none. A mark from this session means the earlier one ended before it.
    HID = [None]+[(t, p*q) for t in times for p, q in amounts]; extra = lambda h: h[1] if h and L <= h[0] < R else 0
    for signal in ("numbers", "numbers+marks", "numbers+count", "no numbers", "no numbers+count"):
        groups = defaultdict(lambda: [set(), set(), None]); tapes = skipped = 0
        for k in range(CAP+1):
            for ts in combinations_with_replacement(times, k):
                for am in product(amounts, repeat=k):
                  tape = [(0, i+1, t, *a) for i, (t, a) in enumerate(zip(ts, am))]; tapes += sum(not (h and k) or h[0] <= ts[0] for h in HID)
                  s0 = total(tape); c0 = sum(L <= t < R for t in ts)
                  for h in [h for h in HID if not (h and k) or h[0] <= ts[0]]:   # sessions follow one another
                    s = s0+extra(h); c = c0+(extra(h) > 0)
                    if signal == "numbers+marks":
                        ms = [[("mark", 0, e, sum(t < e for t in ts), R+9) for e in sub] for r in range(3) for sub in combinations([e for e in edges if h is None or h[0] < e], r)]
                    elif "count" in signal: ms = [[("count", L, c, R+9)]]
                    else: ms = [[]]
                    mid = tape[1:4]                    # 1, 5, 6 are never delivered: no edge-of-model proofs
                    if "no numbers" in signal: mid = tape          # any three may arrive, position is unknown to the reader
                    for r in range(min(len(mid), 3)+1):
                        for got in combinations(mid, r):
                            for m in ms:
                                ob = [T_(n, t, p, q) for _, n, t, p, q in got]+m
                                key = tuple(ob) if "no numbers" not in signal else (tuple(sorted(x[3:6] for x in ob if x[0] == "trade")), tuple(m))
                                g = groups[key]; g[0].add(s); g[1].add(s < THR); g[2] = ob
        for key in [k for k, g in groups.items() if any(m[0] == "mark" and m[3] == CAP for m in g[2])]: del groups[key]; skipped += 1
        prov = sum(len(g[0]) == 1 for g in groups.values()); line = [f"tapes {tapes}", f"views {len(groups)} (+{skipped} at the length cap)", f"provable {prov}"]
        if "no numbers" not in signal:
            wrong = miss = dwrong = 0; zero = 0; lowerb = 0
            for sums, dec, ob in groups.values():
                st, v, seen, sure = view(ob, R+9)
                wrong += st == "proven" and sums != {v}; miss += (st == "proven") != (len(sums) == 1)
                zero += st == "proven" and v == 0
                d = st == "proven" or seen+sure >= THR
                dwrong += d != (len(dec) == 1); lowerb += d and st != "proven"
            line += [f"zero {zero}", f"rule wrong {wrong}", f"rule mismatch {miss}", f"decision mismatch {dwrong}", f"pass provable by lower bound only {lowerb}"]
        print(f"{signal:18}", *line, sep=" | ")

    print("== 2. exhaustive restart: epoch A (3 numbers, only #2 delivered) then B (3, #1 #2 delivered)")
    for hand in (False, True):
        groups = defaultdict(lambda: [set(), None])
        for a in range(4):
            for b in range(4):
                for ts in combinations_with_replacement(times, a+b):
                    for am in product(amounts, repeat=a+b):
                        x = [(0, i+1, ts[i], *am[i]) for i in range(a)]+[(1, i+1, ts[a+i], *am[a+i]) for i in range(b)]
                        s0 = total(x); can = [y for y in x if (y[0], y[1]) in ((0, 2), (1, 1), (1, 2))]
                        for r in range(len(can)+1):
                            for got in combinations(can, r):
                                ob = [T_(n, t, p, q, e=e) for e, n, t, p, q in got]+([("handover", 0, a, R)] if hand else [])
                                g = groups[tuple(ob)]; g[1] = ob
                                g[0] |= {s0+extra(h) for h in HID if not (h and x) or h[0] <= x[0][2]}
        st = [(view(ob, R)[0] == "proven", len(s) == 1, s, view(ob, R)[1]) for s, ob in groups.values()]
        print("handover" if hand else "no link ", "views", len(st), "provable", sum(x[1] for x in st), "mismatch", sum(x[0] != x[1] for x in st), "wrong", sum(x[0] and x[2] != {x[3]} for x in st))

    print("== 3. random tapes with loss, repeats, disorder")
    rng = random.Random(208); stat = defaultdict(int); naive = [0, 0]; MUT = ("L", "R", "left", "right", "gap", "dup", "cut"); caught = dict.fromkeys(MUT, 0)
    for _ in range(20000):
        t = L-rng.randint(1, 20000); tape = []
        for n in range(1, rng.randint(2, 14)):
            tape.append((0, n, t, rng.randint(1, 9), rng.randint(1, 9))); t += rng.choice((0, 1, rng.randint(1, 25000)))
            if rng.random() < .15: t = rng.choice([z for z in (L, R-1, R, t) if z >= t])
        lossy = rng.choice((0, 0, .1, .3)); ob = []
        for e, n, t, p, q in tape:
            if rng.random() >= lossy:
                for _ in range(1+(rng.random() < .2)): ob.append(T_(n, t, p, q, t+rng.randint(0, 3000)))
        for e in (L, R):
            if rng.random() < .3: ob.append(("mark", 0, e, sum(x[2] < e for x in tape), e+rng.randint(0, 3000)))
        rng.shuffle(ob); cut = R+rng.choice((0, 500, 3000, 90000)); known = [m for m in ob if m[-1] <= cut]
        st, v, at = first(ob, cut); stat[st] += 1; truth = total(tape)
        if st == "proven":
            assert v == truth and at <= cut
            assert view([m for m in ob if m[-1] < at], cut)[0] != "proven"
        else:                                # independent witness: two full tapes, same delivery, different sums
            w = witness(known); assert w and total(w[0]) != total(w[1]) and all(consistent(x, known) for x in w), (st, known)
        if any(m[0] == "trade" and m[3] >= R for m in known):       # "a later trade has arrived" as the only test
            naive[1] += 1; naive[0] += sum({m[2]: m[4]*m[5] for m in known if m[0] == "trade" and L <= m[3] < R}.values()) != truth
        for x in MUT:
            y = view(ob, cut, off=(x,)); caught[x] += y[0] == "proven" and (y[1] != truth or st != "proven")
    print(dict(stat), "| later trade seen, sum wrong:", naive); print("mutants caught:", caught)

    print("== 4. named cases, A = R+1000")
    A = R+1000; a, b, c, d = T_(7, L-1, 5, 9, L), T_(8, L, 10, 4, L+50), T_(9, R-1, 10, 4, R+20), T_(10, R, 7, 7, R+300)
    late = c[:-1]
    cases = {
      "all: 7@L-1 8@L 9@R-1 10@R": [a, b, c, d], "9 lost": [a, b, d], "10 lost, silence": [a, b, c], "7 lost": [b, c, d],
      "10 lost, mark(R)=9": [a, b, c, ("mark", 0, R, 9, R+400)], "7 lost, mark(L)=7": [b, c, d, ("mark", 0, L, 7, L+5)],
      "mark(R-1) only": [a, b, c, ("mark", 0, R-1, 8, R+400)], "quiet: 7@L-1 8@R": [a, T_(8, R, 7, 7, R+300)],
      "quiet by marks 7/7": [("mark", 0, L, 7, L), ("mark", 0, R, 7, R)], "all lost: 7@L-1 10@R": [a, d], "nothing received": [],
      "8 repeated": [a, b, b[:-1]+(R+900,), c, d], "8 repeated, other qty": [a, b, T_(8, L, 10, 5, R+1), c, d],
      "9 received at A": [a, b, late+(A,), d], "9 received at A+1": [a, b, late+(A+1,), d],
      "count=2, no 7 or 10": [b, c, ("count", L, 2, R+10)], "count=3": [b, c, ("count", L, 3, R+10)], "count=0": [("count", L, 0, R+10)],
      "receiver restart, 9 lost": [a, b, d], "receiver restart, 9 refetched": [a, b, d, late+(R+800,)],
      "source restart after 8, no link": [a, b, T_(1, R-1, 10, 4, R+20, 1), T_(2, R, 7, 7, R+300, 1)],
      "source restart, handover last=8": [a, b, T_(1, R-1, 10, 4, R+20, 1), T_(2, R, 7, 7, R+300, 1), ("handover", 0, 8, R+500)],
      "source restart, handover last=9": [a, b, T_(1, R-1, 10, 4, R+20, 1), T_(2, R, 7, 7, R+300, 1), ("handover", 0, 9, R+500)],
      "restart after R only": [a, b, c, d, T_(1, R+5, 1, 1, R+600, 1)],
    }
    for k, ob in cases.items(): print(f"{k:34}", *first(ob, A))
    print("9 received at A+1, later cut:", *first(cases["9 received at A+1"], A+1))

    print("== 5. filter_evidence as is")
    rule = fe.Rule("synthetic-volume", 100, 120000); S = "TEST-D"
    def run(rows, used, rejected=True, at=A):
        raw = fe.encode(rule, "s", at, rows, {S: used})
        with TemporaryDirectory() as t:
            f = Path(t)/"e"; f.write_bytes(raw)
            snap = dict(id="s", at_ms=at, rejected={S: fe.LABEL} if rejected else {}, filter_head=trial.digest(raw))
            return fe.replay(rule, (S,), snap, f)["classes"][S], trial.digest(raw)[:8]
    row = lambda i, v, end, got: dict(id=i, symbol=S, source="synthetic-volume", event_ms=end, available_ms=got, value=v)
    X = [T_(1, L-1, 1, 1, L), T_(2, L, 10, 4, L+9), T_(3, R-1, 10, 4, R), T_(4, R, 1, 1, R+300)]
    Y = [X[0], X[1], T_(3, L+5, 10, 4, L+99), T_(4, R-1, 10, 4, R), T_(5, R, 1, 1, R+300)]
    pairs = dict(partial=(X, X, Y, [Y[0], Y[1], Y[3], Y[4]]),
                 zero=([X[0], T_(2, R, 1, 1, R+300)],)*2+([X[0], X[1], T_(3, L+5, 10, 7, L+99), T_(4, R, 1, 1, R+300)], [X[0], T_(4, R, 1, 1, R+300)]))
    for name, (f1, g1, f2, g2) in pairs.items():
        for full, got in ((f1, g1), (f2, g2)):
            tot = total([m[1:6] for m in full]); vis = view(got, A)[2]; old = run([row("m", vis, R, R+300)], "m")
            st, v, at = first(got, A); new = run([row("m", v, R, at)], "m") if st == "proven" else run([], None)
            print(f"{name:8} full {tot:4} visible {vis:3} | now {old} | gated: {st} -> {new[0]}")
    prev = row("p", 80, L, L+300)
    print("previous minute 80 kept, current unproven and dropped:", run([prev], "p")[0], "| used=None:", run([prev], None)[0])

def consistent(tape, known):
    """Written separately from view(): could this full tape have produced these messages?"""
    d = {n: (t, p, q) for _, n, t, p, q in tape}
    if sorted(d) != list(range(1, len(d)+1)) or any(d[n][0] > d[n+1][0] for n in range(1, len(d))): return False
    return all(d.get(m[2]) == m[3:6] if m[0] == "trade" else sum(v[0] < m[2] for v in d.values()) == m[3] for m in known)
def witness(known):
    """Two complete tapes compatible with the delivery, with different turnover, or None."""
    fix = {m[2]: m[3:6] for m in known if m[0] == "trade"}; mk = {(m[2], m[3]) for m in known if m[0] == "mark"}
    top = max([*fix, *(n for _, n in mk), 0])
    for size in (top, top+1):
        for hole in [n for n in range(1, size+1) if n not in fix]:
            for want in (L, R-1, *(e for e, _ in mk), *(v[0] for v in fix.values())):
                if not L <= want < R: continue
                out = []
                for q in (1, 2):
                    ts = {n: v[0] for n, v in fix.items()}; ts[hole] = want
                    for n in range(1, size+1):       # fill the other holes with the earliest admissible time
                        if n not in ts: ts[n] = max([1]+[ts[m] for m in range(1, n) if m in ts]+[e for e, last in mk if last < n])
                    out.append([(0, n, ts[n], *(fix[n][1:] if n in fix else (1, q if n == hole else 1))) for n in range(1, size+1)])
                if all(consistent(x, known) for x in out) and total(out[0]) != total(out[1]): return out
main()
~~~

</details>
