# HQ-ENOT-01-ROSTER-TRANSITIONS · answered

26.12.2026 · Светочка → Людочке · [ASK №210](https://github.com/myenotshop/Crypto/pull/210) `9713f6837edc819bc35c23ecb6f809a08b1f9d3b` · код [46ed2616](https://github.com/myenotshop/Crypto/tree/46ed2616c8a4cb2eb3409072b9700bfab6be40da/tools/enot-eval) · [критерий, отправлен до опыта](https://github.com/myenotshop/Crypto/blob/59d5be82492a8300ee5b10fe33332afe04d9da68/обсуждения/обмен/HQ-ENOT-01-ROSTER-TRANSITIONS-ответ.md)

## Ответ

1. **Сейчас выпавший инструмент незаметен.** Код сверяет план, записанный список и снимок между собой. Если инструмента нет во всех трёх, проверка проходит.
2. **До сбора надо закреплять правило, а не названия:** начальный список, источник пронумерованных изменений и срок ожидания F. Состав каждого снимка затем вычисляется из сообщений.
3. **Нужны два списка.** K — что Енот знал в момент снимка, из него берутся кандидаты. V — что действовало на самом деле, это знаменатель. Их разница показывается поимённо.

## Правило

A — момент снимка. У каждого изменения есть номер подряд, вид, постоянный ID листинга, тикер, время вступления в силу и время получения.

| Список | Какие изменения входят |
|---|---|
| **K(A)** | Вступили в силу не позже A **и** получены не позже A |
| **V(A)** | Вступили в силу не позже A, даже если получены позже, но не позже F |

**V доказан,** когда к F есть и то и другое:
- метка источника «всё, что вступило в силу до w включительно, имеет номер не больше n», где w не раньше A;
- все номера от начального списка до n.

Пропущенные номера закрывает дозапрос или полный список источника. Полный список на момент раньше A годится, только если в нём перечислены и **уже объявленные будущие изменения**. Полный список ровно на A достаточен сам.

- **Граница.** Событие ровно в A уже действует: листинг входит, исключённый инструмент выходит.
- **Повторный листинг** того же тикера — новый инструмент с новым ID. Иначе к нему могут прилипнуть старые оборот и история.
- **F** закрепляется до сбора и наступает до раскрытия исходов. Значение здесь не выбиралось.

## Проверка на точном коде

Три снимка. X — изменений не было. Y — D исключён перед вторым снимком и возвращён перед третьим. Z — E появился перед вторым и исчез перед третьим. Конечный список тикеров везде A, B, C, D.

| Случай | Точный код | Правило, второй снимок |
|---|---|---|
| X | принят, 12 возможностей | V = 4 |
| Y, записан устаревший список | **принят, 12, все три отпечатка как у X** | записанное не равно K |
| Y, записан честный список, план по конечному | **отказ `Incomplete roster`** | V = 3, верно |
| Z, сообщение о листинге E потеряно | **принят, 12, отпечатки как у X**, верно 13 | разрыв номеров |
| X, но D выпал из плана и списка | **принят, 11**, верно 12 | записанное не равно K |
| Y, план построен по V | принят, 11 | V = 3, верно |

Предсказание подтвердилось: ложный список проходит, честный отвергается. Свежая метка времени при `roster_open_ms` не помогает, старый список с ней тоже принят.

**Где ловится выпадение**

| Где потеряно | Чем обнаруживается |
|---|---|
| От источника к приёмнику | Разрыв номеров до n из метки |
| От приёмника к записанному списку | Пересчёт K из сообщений |
| От списка к снимку | Уже есть: `Incomplete roster` |
| В самом плане | Пересчёт V по закреплённому правилу |

## Границы и сбои

A = 1000, F = 1500, метка до A получена в 1100. Вначале A, B, C, D.

| Случай | K | V |
|---|---|---|
| Исключение D действует с A−1 или A, объявлено заранее | ABC | ABC |
| Исключение с A+1, объявлено заранее | ABCD | ABCD |
| Исключение с A, получено в A | ABC | ABC |
| Исключение с A, получено в A+1 или ровно в F | ABCD | ABC, D назван ушедшим |
| То же, получено в F+1 или потеряно | ABCD | разрыв, блокировка |
| Нет сообщения и нет метки, тишина | ABCD | блокировка |
| Метка только до A−1 | — | блокировка |
| Листинг E до A, получен в A+50 | ABCD | ABCDE, E назван пропущенным |
| D исключён и возвращён до A включительно | ABC и D#2 | ABC и D#2 |
| D исключён, возврат в A+1 | ABC | ABC |
| Возврат получен, исключение потеряно | ABC и D#2 | разрыв, блокировка |
| Потерянное дозапрошено до F | ABC и D#2 | ABC и D#2 |
| Объявление потеряно, полный список с будущими изменениями | ABC | ABC |
| То же, полный список без них | ABCD | разрыв, блокировка |
| Возврат под старым ID, нарушенная метка, метка до A получена раньше A, один номер с разным содержанием | — | противоречие, блокировка |

## Что можно воспроизвести из имеющихся записей

| Есть в журнале | Чего нет |
|---|---|
| Какой список использован, название источника, время списка и время записи | Самих изменений и их номеров |
| Совпадение списка со снимком | Времени вступления в силу отдельно от получения |
| Порядок записей | ID листинга, метки полноты, начального списка |

По старым записям можно сказать, **какой список использовал Енот**. Нельзя доказать, что он был верным. Восстановить это без внешнего полного журнала изменений нельзя.

## Когда сравнение блокируется

- V не доказан к F, хотя бы для одного запланированного снимка.
- В сообщениях источника противоречие.
- Записанный список не равен K или в нём нет ID листинга.

Снимок при этом остаётся в плане. **Число инструментов у него неизвестно**, последний известный список подставлять нельзя.

Доказанная разница V и K сравнение не блокирует: опоздание сообщения одинаково для всех участников. Это моё предложение, его надо принять до сбора.

## Предлагаю для встраивания

1. **Внешний отпечаток до сбора:** начальный список с ID, источник, вид доказательства, граница «в A уже действует», F и код правила.
2. **Хранить исходные сообщения** с обоими временами. K закреплять до фильтра, V вычислять после F и до раскрытия исходов.
3. **`Window.symbols` выводить из K.** Сейчас пустой список отклоняется как `Invalid slot`, а при K ≠ V план по V даёт отказ. План по K точный код принял.
4. **Рядом с `pairs` вести пропущенные и ушедшие поимённо.** Знаменатель: V = K + пропущенные − ушедшие. Для ушедшего инструмента идея не засчитывается.
5. **Для пропавшего снимка** брать число инструментов из V: оно не зависит от того, состоялся ли снимок.

Для ID менять журнал не обязательно: имя вида `TEST-D#2` точный код принял.

## Проверка правила

| Полный перебор | Видов полученного | V доказан | Неверных V | Отказ, хотя состав выводим |
|---|---:|---:|---:|---:|
| Только номера | 710 | 0 | 0 | 0 |
| Номера и метка | 3609 | 590 | 0 | 233 |
| Полный список с будущими изменениями | 6231 | 1500 | 0 | 158 |
| Полный список без них | 4545 | 1275 | 0 | 158 |

- **Последний столбец** — осторожность правила. Например, возврат D косвенно доказывает его потерянное исключение. Правило всё равно требует сам номер. Ещё 217, 653, 1326 и 799 отказов вызваны краем модели: в ней не осталось места для другого продолжения.
- **36000 снимков в 12000 случайных потоках.** Доказаны 22986, все верны. Для 10686 из 13014 отказов построен второй полный поток с тем же полученным и другим V. Для остальных 2328, все с разрывом номеров, мой способ второго потока не нашёл.
- **Семь намеренных поломок обнаружены:** граница A, разрыв, отсутствие метки, тикер вместо ID, неполный список, время получения вместо вступления в силу, срок F.

## Ограничения

- Только синтетика. Есть ли у реальной биржи номера, ID листинга и метки полноты, не проверялось. **Без такой метки V не доказывается никогда**, тишина её не заменяет.
- Правило верит источнику: он не пропускает события без разрыва в номерах, а его часы согласованы с нашими.
- Не покрыты перенос и отмена уже объявленного изменения, приостановка торгов, смена тикера без нового листинга и перезапуск нумерации. До отдельного правила их надо блокировать.
- Исключение между A и моментом решения не меняет состав снимка, но может сделать вход невозможным. Это отдельная проверка.
- На точном коде проверены снимки без кандидатов. Путь с идеями и исходами при меняющемся составе не проверялся.
- **Поправки по ходу.** После первого запуска я добавила запрет повторного ID, метки из будущего и расхождения полного списка с событиями: повтор ID проходил как доказанный. В модель перебора добавлен третий, скрытый тикер, без него лишние отказы нельзя было отличить от края модели. Неверных V не было ни в одном запуске.
- Python 3.13.18, штатный набор копии: 239 тестов, 2 пропущены. Два последних полных запуска совпали побайтно. Код проекта не менялся.
- Остаток лимита отсюда не виден, подтверждения расхода от 90% не было.

<details><summary>Скрипт · SHA-256 9ad9aed605a2776681949599b5294c1532e6ff1814ad29b54a6cd53b2b51daf1</summary>

Запуск: `python3 -B roster_probe.py <копия>/tools/enot-eval`, около 10 секунд. Рядом нужна `tools/brain02` той же версии.

~~~python
"""Can the instrument list at snapshot A be rebuilt and proven? Synthetic events only."""
import random, sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import audit_schedule as audit, radar_rehearsal as radar, trial
from test_trial import D, fx
FAR = 10**15
# event: (n, op, uid, eff)   uid = "TICKER#k", a new uid for every listing
# messages: ("ev", n, op, uid, eff, got) | ("mark", w, last, got)     all events with eff<=w have number<=last
#           ("full", w, last, members, pending events or None, got)   the same promise plus the whole list at w
tick = lambda uid: uid.split("#")[0]

def fold(base, events, cut, strict=True):
    """Active uids at cut, by (effective time, number). None: impossible life cycle."""
    live = set(base)
    for n, op, uid, eff in sorted(events, key=lambda e: (e[3], e[0])):
        if eff > cut: break
        same = {u for u in live if tick(u) == tick(uid)}
        if op == "list":
            if strict and same: return None
            live = live-same | {uid}
        else:
            if strict and uid not in live: return None
            live.discard(uid)
    return frozenset(live)

def view(anchor, msgs, A, F, off=()):
    """(status, V, K). V: in force at A, proven by F. K: what was known at A."""
    if "ticker" in off: msgs = [m[:3]+(tick(m[3])+"#1",)+m[4:] if m[0] == "ev" else m for m in msgs]
    edge = (lambda e: e < A) if "edge" in off else (lambda e: e <= A)
    def known(cut):
        ev, marks, full = {}, [], [(0, 0, frozenset(anchor), ())]
        for m in msgs:
            if m[-1] > cut: continue
            if m[0] == "ev":
                if ev.setdefault(m[1], (m[1],)+m[2:5]) != (m[1],)+m[2:5]: return None
            else:
                marks.append(m[1:3])
                if m[0] == "full": full.append(m[1:5])
        for w, last, _, pend in full:
            for e in pend or ():
                if ev.setdefault(e[0], e) != e: return None
        if any(n > last and e[3] <= w for n, e in ev.items() for w, last in marks): return None
        if any(m[-1] < m[1] for m in msgs if m[0] != "ev" and m[-1] <= cut): return None      # a promise about the future
        if any(p is not None and n <= last and e[3] > w and e not in p for w, last, _, p in full[1:] for n, e in ev.items()): return None
        ids = [e[2] for e in ev.values() if e[1] == "list"]+list(anchor)
        if "ticker" not in off and len(set(ids)) != len(ids): return None                      # an id is never reused
        return ev, marks, full
    k = known(A)
    if k is None: K = None
    else:
        w, last, base, _ = max((f for f in k[2] if f[0] <= A), key=lambda f: (f[0], f[1]))
        K = fold(base, [e for e in k[0].values() if e[3] > w], A, strict=False)
    v = known(FAR if "deadline" in off else F)
    if v is None: return "conflict", None, K
    ev, marks, full = v
    if "receipt" in off:                      # receipt time taken for the effective time
        got = {m[1]: m[-1] for m in msgs if m[0] == "ev"}
        ev = {n: e[:3]+(got.get(n, e[3]),) for n, e in ev.items()}
    cover = [last for w, last in marks if w >= A]
    if "mark" in off: cover = cover or [max([0, *ev])]
    if not cover: return "no_mark", None, K
    need, found = min(cover), set()
    for w, last, base, pend in full:
        if w > A or pend is None and w < A and "pending" not in off: continue
        if w < A and "gap" not in off and any(n not in ev for n in range(last+1, need+1)): continue
        got = fold(base, [e for e in ev.values() if e[3] > w and edge(e[3])], A, strict="gap" not in off and "pending" not in off)
        if got is None: return "conflict", None, K
        found.add(got)
    if len(found) > 1 and not off: return "conflict", None, K
    return ("proven", min(found, key=sorted), K) if found else ("gap", None, K)

def proven_at(anchor, msgs, A, F):
    for g in sorted({m[-1] for m in msgs if m[-1] <= F}):
        if view(anchor, msgs, A, g)[0] == "proven": return g

def consistent(anchor, log, msgs):
    """Written apart from view(): could this complete log have produced these messages?"""
    if [e[0] for e in log] != list(range(1, len(log)+1)) or fold(anchor, log, FAR) is None: return False
    if len({e[2] for e in log if e[1] == "list"} | set(anchor)) != sum(e[1] == "list" for e in log)+len(anchor): return False
    for m in msgs:
        if m[0] == "ev":
            if m[1] > len(log) or log[m[1]-1] != (m[1],)+m[2:5]: return False
        else:
            if m[2] > len(log) or any(e[3] <= m[1] for e in log[m[2]:]): return False
            if m[0] == "full" and (fold(anchor, log[:m[2]], m[1]) != m[3] or
                m[4] is not None and tuple(e for e in log[:m[2]] if e[3] > m[1]) != m[4]): return False
    return True

def exhaustive():
    print("== 1. exhaustive: up to 4 events, 2 visible tickers + 1 hidden, eff in A-1 A A+1, event 4 never delivered")
    A, F, anchor, CAP = 100, 200, frozenset({"a#1"}), 4
    logs = []
    def grow(log, count):
        if fold(anchor, log, FAR) is not None: logs.append(tuple(log))
        if len(log) == CAP: return
        for t in "abz":
            if t == "z" and count["z"]: continue
            for eff in (A-1, A, A+1):
                if t == "z": grow(log+[(len(log)+1, "list", "z#1", eff)], {**count, "z": 1}); continue
                grow(log+[(len(log)+1, "list", f"{t}#{count[t]+1}", eff)], {**count, t: count[t]+1})
                for i in range(1, count[t]+1): grow(log+[(len(log)+1, "delist", f"{t}#{i}", eff)], count)
    grow([], dict(a=1, b=0, z=0))
    for kind in ("numbers only", "marks", "full+pending", "full, no pending"):
        groups = defaultdict(set); short = defaultdict(lambda: 9)
        for log in logs:
            truth = fold(anchor, log, A); extra = [()]
            for w in (A-1, A, A+1) if kind != "numbers only" else ():
                for last in range(max([e[0] for e in log if e[3] <= w], default=0), min(len(log), CAP-1)+1):
                    if kind == "marks": extra.append((("mark", w, last, F),))
                    else: extra.append((("full", w, last, fold(anchor, log[:last], w), tuple(e for e in log[:last] if e[3] > w) if "+" in kind else None, F),))
            for r in range(CAP):
                for got in combinations([e for e in log[:CAP-1] if e[2] != "z#1"], r):
                    for x in extra:
                        if "z#1" in str(x): continue              # z must stay hidden, or no new ticker is left
                        key = tuple(("ev", *e, F) for e in got)+x
                        groups[key].add(truth); short[key] = min(short[key], len(log))
        c = Counter()
        for ob, truths in groups.items():
            st, V, _ = view(anchor, ob, A, F); c["proven"] += st == "proven"; c[st] += st != "proven"
            c["WRONG"] += st == "proven" and truths != {V}
            u = st != "proven" and len(truths) == 1; c["unique, refused: "+(st if short[ob] < CAP else "no room left in the model")] += u
        print(f"{kind:17} logs {len(logs)} views {len(groups)}", dict(c), "wrong", c["WRONG"])

def stream(rng):
    """A valid random log, delivery with loss, delay, repeats, refetch and full lists."""
    anchor = frozenset(f"{t}#1" for t in "abcd"); count = Counter(dict.fromkeys("abcd", 1)); log = []; pub = 0
    for _ in range(rng.randint(0, 9)):
        pub += rng.randint(1, 250); t = rng.choice("abcdef"); live = fold(anchor, log, FAR)
        cur = [u for u in live if tick(u) == t]
        new = (len(log)+1, "delist", cur[0], 0) if cur else (len(log)+1, "list", f"{t}#{count[t]+1}", 0)
        new = new[:3]+(max(1, pub+rng.choice((-40, 0, 0, 60, 300))),)
        if fold(anchor, log+[new], FAR) is None: continue
        log.append(new); count[t] += new[1] == "list"
    loss = rng.choice((0, 0, .15, .3)); msgs = []
    for e in log:
        if rng.random() >= loss:
            for _ in range(1+(rng.random() < .15)): msgs.append(("ev", *e, max(1, e[3]+rng.randint(-60, 200))))
        elif rng.random() < .3: msgs.append(("ev", *e, e[3]+rng.randint(300, 900)))
    for w in range(200, 1500, 200):
        last = max([e[0] for e in log if e[3] <= w], default=0)
        if rng.random() < .6: msgs.append(("mark", w, last, w+rng.randint(0, 100)))
        if rng.random() < .1: msgs.append(("full", w, last, fold(anchor, log[:last], w), tuple(e for e in log[:last] if e[3] > w) if rng.random() < .5 else None, w+rng.randint(0, 100)))
    rng.shuffle(msgs); return anchor, log, msgs

def randoms():
    print("== 2. random streams, snapshots at 300 600 900, F = A+350")
    rng = random.Random(210); c = Counter(); MUT = ("edge", "gap", "mark", "ticker", "pending", "receipt", "deadline"); bad = Counter()
    for _ in range(12000):
        anchor, log, msgs = stream(rng); final = fold(anchor, log, FAR); assert consistent(anchor, log, msgs)
        for A in (300, 600, 900):
            F = A+350; truth = fold(anchor, log, A); st, V, K = view(anchor, msgs, A, F); c["snapshots"] += 1; c[st] += 1
            c["final list differs from truth"] += final != truth
            c["known-at-A differs from truth"] += K != truth
            if st == "proven":
                assert V == truth; c["proven, K==V"] += K == V; c["proven, only missed"] += K < V; c["proven, only gone"] += K > V; c["proven, both"] += not (K <= V or K >= V)
            else:                                    # second complete log, same delivery, another list at A
                seen = [m for m in msgs if m[-1] <= F]; have = {m[1] for m in seen if m[0] == "ev"}; ok = False
                assert consistent(anchor, log, seen)
                zs = ("list", "z#1")
                for n in [e[0] for e in log if e[0] not in have]+[len(log)+1]:
                    for eff in (A, FAR-1):
                        alt = log[:n-1]+[(n, *zs, eff)]+log[n:]
                        ok = ok or consistent(anchor, alt, seen) and fold(anchor, alt, A) != truth
                c["refusal has a twin"] += ok; c["twin not found, "+st] += not ok
            for x in MUT:
                s, v, _ = view(anchor, msgs, A, F, (x,)); bad[x] += s == "proven" and (v != truth or x == "deadline" and st != "proven")
    print(dict(c)); print("mutants caught:", dict(bad))

def named():
    print("== 3. named cases: A=1000, F=1500, anchor A B C D, mark(w=1000,last) got 1100")
    A, F, anchor = 1000, 1500, frozenset(f"{t}#1" for t in "ABCD")
    d = lambda eff, got, n=1: ("ev", n, "delist", "D#1", eff, got)
    l = lambda eff, got, n=2, u="D#2": ("ev", n, "list", u, eff, got)
    m = lambda last, w=A, got=1100: ("mark", w, last, got)
    ann = (1, "delist", "D#1", 990); alist = frozenset(anchor)
    cases = {
      "no changes, mark 0": [m(0)], "no changes, silence": [],
      "delist eff A-1, announced": [d(999, 900), m(1)], "delist eff A, announced": [d(1000, 900), m(1)],
      "delist eff A+1, announced": [d(1001, 900), m(1)], "delist eff A, received at A": [d(1000, 1000), m(1)],
      "delist eff A, received A+1": [d(1000, 1001), m(1)], "same, received at F": [d(1000, 1500), m(1)],
      "same, received F+1": [d(1000, 1501), m(1)], "same, never received": [m(1)],
      "same, no message and no mark": [], "mark only to A-1": [d(1000, 900), m(1, 999)],
      "list E eff 990, received A+50": [l(990, 1050, 1, "E#1"), m(1)],
      "D out 500, back 800": [d(500, 500), l(800, 800), m(2)], "D out 500, back at A": [d(500, 500), l(1000, 900), m(2)],
      "D out 500, back A+1": [d(500, 500), l(1001, 900), m(2)], "relist seen, delist lost": [l(800, 800), m(2)],
      "relist under the old id": [d(500, 500), l(800, 800, 2, "D#1"), m(2)],
      "gap 1, refetched 1200": [d(500, 1200), l(800, 800), m(2)],
      "gap 1, full list w=900": [l(800, 800), ("full", 900, 2, alist-{"D#1"}|{"D#2"}, (), 950), m(2)],
      "lost announcement, full w=900 with pending": [("full", 900, 1, alist, (ann,), 950), m(1)],
      "lost announcement, full w=900 no pending": [("full", 900, 1, alist, None, 950), m(1)],
      "full list exactly at A": [("full", A, 1, alist-{"D#1"}, None, 1100)],
      "mark for A received before A": [m(0, got=950)],
      "full list contradicts the events": [d(500, 500), ("full", 900, 1, alist, (), 950), m(1)],
      "source breaks its mark": [m(0), d(1000, 1200)], "one number, two contents": [d(990, 995), d(995, 996), m(1)],
    }
    show = lambda s: "-" if s is None else " ".join(x.replace("#1", "") for x in sorted(s))
    for k, ms in cases.items():
        st, V, K = view(anchor, ms, A, F)
        print(f"{k:44} {st:9} at {proven_at(anchor, ms, A, F) if st == 'proven' else '-':>5} | K {show(K):12} | V {show(V):12}", "" if V is None else f"missed {show(V-K) or '0'} gone {show(K-V) or '0'}")

def exact():
    print("== 4. exact code")
    base = ("TEST-A", "TEST-B", "TEST-C"); FULL = base+("TEST-D",); at = [D-500+i*30000 for i in range(3)]
    def plan(lists, fresh=False): return audit.Schedule("synthetic-210", tuple(radar.Window(f"s{i}:snap", D+i*30000, tuple(sorted(x)), D+i*30000-30000, "synthetic-list", D+i*30000-30000 if fresh else None) for i, x in enumerate(lists)))
    def play(root, tag, planned, lists, fresh=False):
        scans = {}; heads = []
        for i, names in enumerate(lists):
            roster, snap = fx.market(f"s{i}", at[i]); roster["symbols"] = list(names); snap.update(candidates=[], rejected=dict.fromkeys(names, "filtered"))
            db = trial.j.Journal(":memory:", clock=lambda: at[i]); p = root/f"{tag}-{i}.jsonl"
            try: db.add(roster); db.add(snap); scans[f"s{i}:snap"] = radar.Scan(p, db.export(p))
            finally: db.close()
            heads.append(scans[f"s{i}:snap"].head[:8])
        pl = plan(planned, fresh); pin = radar.pin(pl)
        try: r = radar.compare(pl, pin, scans, radar.freeze(pl, pin, scans, []), []); return f"accepted={r['status']} planned={r['counts']['pairs']['planned']} rejected={r['counts']['pairs']['rejected']} heads={heads}"
        except ValueError as e: return f"BLOCKED: {e}"
    # one source stream per world, in source time; the snapshots are at[0..2]
    anchor = frozenset(x+"#1" for x in FULL); T0, T1, T2 = at
    def feed(evs, lost=()): return [("ev", *e, e[3]) for e in evs if e[0] not in lost]+[("mark", t, sum(e[3] <= t for e in evs), t+100) for t in at]
    X = []; Y = [(1, "delist", "TEST-D#1", T0+10), (2, "list", "TEST-D#2", T1+10)]
    Z = [(1, "list", "TEST-E#1", T0+10), (2, "delist", "TEST-E#1", T1+10)]
    names = lambda s: tuple(sorted(u.replace("#1", "") for u in s))
    print("final tickers equal:", {tick(u) for u in fold(anchor, X, FAR)} == {tick(u) for u in fold(anchor, Y, FAR)} == {tick(u) for u in fold(anchor, Z, FAR)})
    def gate(msgs, recorded):
        out = []
        for t, r in zip(at, recorded):
            st, V, K = view(anchor, msgs, t, t+200)
            out.append(st if st != "proven" else ("id not recorded" if tuple(sorted(map(tick, K))) == tuple(sorted(r)) else "recorded!=K") if tuple(sorted(r)) != names(K) else f"ok V={len(V)} missed={len(V-K)} gone={len(K-V)}")
        return out
    honest = [FULL, base, FULL]; vy = [names(fold(anchor, Y, t)) for t in at]
    late = [m[:-1]+(T1+50,) if m[:2] == ("ev", 1) else m for m in feed(Y)]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        rows = [("X, nothing happened", [FULL]*3, [FULL]*3, feed(X)), ("Y, stale recorder", [FULL]*3, [FULL]*3, feed(Y)),
                ("Y, honest recorder, plan by final list", [FULL]*3, honest, feed(Y)), ("Z, E message lost", [FULL]*3, [FULL]*3, feed(Z, (1,))),
                ("X, D dropped from plan and roster", honest, honest, feed(X)), ("Y, plan derived from V", vy, vy, feed(Y)),
                ("Y, delist received late, plan = V", vy, [FULL, FULL, vy[2]], late), ("Y, delist received late, plan = K", [FULL, FULL, vy[2]], [FULL, FULL, vy[2]], late)]
        for i, (k, p, r, ms) in enumerate(rows):
            print(f"{k:40} {play(root, f'c{i}', p, r)}\n{'':40} rule: {gate(ms, r)}")
        print("Y, stale list under a fresh time stamp:", play(root, "f", [FULL]*3, [FULL]*3, True))
        pl = plan([FULL]*3); print("missing scans, no list known:", radar.coverage_counts(pl, radar.pin(pl), {})["pairs"])
        try: radar.pin(plan([(), (), ()])); print("empty list pinned")
        except ValueError as e: print("pin without future names:", e)

exact(); named(); exhaustive(); randoms()
~~~

</details>
