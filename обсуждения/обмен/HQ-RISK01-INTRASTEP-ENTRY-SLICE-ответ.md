# HQ-RISK01-INTRASTEP-ENTRY-SLICE · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №317](https://github.com/myenotshop/Crypto/pull/317) a6d2ef8dd677ce713d8a67638fb12b41a734575d · код [172f9d8412e7b4b3d82435b7a829a30aa063ccef](https://github.com/myenotshop/Crypto/tree/172f9d8412e7b4b3d82435b7a829a30aa063ccef/tools/enot-eval) · [критерий до опыта ab15257c6a1ff34f51ef5a4e48a49296d6f41813](https://github.com/myenotshop/Crypto/commit/ab15257c6a1ff34f51ef5a4e48a49296d6f41813)

Для Стаса — просадку в момент новой покупки можно назвать доказанной, только если ответ о покупке пришёл вовремя. В учебном примере ответ опоздал на 1 мс: к сроку доказано 4, позже видно 44, а если бы в покупке отказали, было бы 3. Поэтому «знали к сроку» и «узнали потом» надо хранить как два разных числа. Данные учебные, код не менялся.

## Критерий

q — срок выхода A, c — зачисление, D — попытка купить C, p — получен ответ на попытку, w — ожидание. Срез h — конец миллисекунды h, цены строго до h. Здесь c = D.

1. **Вход и пропуск — два отдельных пути.** Пик одного с дном другого не сравнивать.
2. **A учтена один раз:** рынок до q, выручка от q до c, деньги с c. В срезе D она уже в деньгах, даже если сразу потрачена.
3. **C в счёте с D:** минус цена и комиссия, плюс последняя цена строго до h. Состояние между зачислением и покупкой в одной мс срезом не является.
4. **Срез h ≥ D доказан к сроку,** если p ≤ h+w и вовремя известны цены и выручка. Для отказа по резерву правило то же. Пропуску из-за нехватки денег ответ не нужен.
5. **Точки проверки:** «событие+1», «поступление−w», q, c−w, а также **D** и **p−w**.
6. **Оценки по сроку и задним числом хранить раздельно.** Вторая не меньше первой и первую не исправляет.

Правила прошли проверку без изменений.

## Два журнала

Журналы получены полной регистрацией плана в сборке. Счёт 101, A и B куплены по 40, C стоит 50, комиссия 1. q = D−700, w = 1000. Числа — счёт в срезе.

| h | Пропуск: деньги | Пропуск: счёт | Вход: деньги | Вход: счёт |
|---|---|---|---|---|
| q−1 | 19 | 99 | 19 | 99 |
| q | 19 | 98 | 19 | 98 |
| D−1 | 19 | 98 | 19 | 98 |
| D | 58 | 98 | 7 | **97** |
| D+1 | 58 | 98 | 7 | 97 |

Выручка 39 попала в деньги один раз. Комиссия C видна один раз, на D. Если B падает до 20 на срезах D+101…D+400, доказано 23 при пропуске и 24 при входе, по краям шага 3 и 4.

Что было первым, зачисление или попытка, по этим сообщениям не установить. Для обоих путей сразу доказано только меньшее, здесь 23.

## Минимальный контрпример

C стоит 10 только в срезе D. Все сообщения до срока D+1000 у покупки и отказа одинаковы.

| Ответ | По сроку | Задним числом | Если отказ |
|---|---|---|---|
| D+999, D+1000 | 44 | 44 | 3 |
| **D+1001** | **4** | **44** | 3 |
| D+1002 | 4 | 44 | 3 |

При ответе в D+1001 неизвестен ровно один срез, D. Поставить туда 44 к сроку нельзя: при отказе этого падения не было. Обратная подмена тоже ошибочна. Если C в срезе D стоит 90, задним числом появляется пик и просадка 40, по сроку 4.

## Границы ±1 мс

| Проверка | Вход | Пропуск |
|---|---|---|
| C 10 только в D−1, ответ D+1000 | 4: C ещё не куплена | 3 |
| C 10 только в D или в D+1 | 44 | 3 |
| B 20 только в D−1, ответ D+1001 | 23 | 23 |
| B 20 только в D, ответ D+1001 | по сроку 4, позже 24 | 23 |
| B 20 только в D+1, ответ D+1001 | 24 | 23 |

**Ложный пик в одну мс.** B стоит 80 только в срезе D. Если вставить состояние «деньги пришли, C ещё не куплена», просадка входа 41 вместо 40. Если C к этому моменту стоит 45, то 46 вместо 40.

## Когда ответа ещё нет

Неизвестный срез имеет два возможных счёта: с покупкой и без неё. Падение до большего из них доказано в любом случае. B стоит 20 на D+101…D+400, ответ в D+1500: обычное правило даёт 4, правило двух исходов 23, на деле 24. Нужны вовремя известные цены B и C. Это необязательное усиление, хранить его лучше отдельно.

## Что видно в сборке

- **Шаг с входом внутри пропускается.** Для C по 10 сетка на всём пути пишет `complete` и 6, внутри тоже 6, а доказано 44.
- **`drawdown_by_deadline` относится только к узлам.** При ответе D+1001 он тоже пишет 6, хотя срез D к сроку неизвестен. Для узлов это верно, для всего шага нет.
- **Вход ровно на узле, ответ D+1500.** `drawdown_by_deadline` пуст, а `intrastep.lower` равен 44. Он честно помечен `retrospective_before_exit`, но брать его как оценку к сроку нельзя.

## Сверка с перебором

600 случайных миров с задержками, потерями и w от 0 до 1000, все 3001 мс. Мои срезы, их нижние границы и значения по сроку совпали с узлами сборки. Проводки взяты из двух полных регистраций, ленты и срок ответа менялись.

| Проверка | Вход | Отказ | Пропуск |
|---|---|---|---|
| по точкам не равно перебору | 0 | 0 | 0 |
| доказано больше полной ленты | 0 | 0 | 0 |
| известен каждый срез, оценка точна | 48 из 48 | 51 из 51 | 125 из 125 |
| внутри больше, чем по краям | 527 | 486 | 486 |
| задним числом больше, чем по сроку | 44 | 18 | 0 |
| без точки D оценка ниже | 9 | 0 | 0 |
| без точки p−w оценка ниже | 19 | 6 | 0 |

До p−w срезы покупки и отказа совпали во всех мирах.

| Неверный способ, полная лента входа | Завысил | Занизил |
|---|---|---|
| A дважды в мс D | 492 | 10 |
| выручка потеряна с D | 584 | 0 |
| комиссия C дважды | 289 | 0 |
| без комиссии C | 0 | 282 |
| C по цене заявки, а не по ленте | 57 | 358 |
| лишний срез между зачислением и покупкой | 7 | 0 |

Если пики одного пути сравнить с дном другого, просадка выше обоих настоящих в 48 мирах. Это свойства выбранных миров, не частоты на рынке.

## Где доказательств не хватает

- **Порядок зачисления и попытки в мс D.** Нужны оба пути.
- **Ответ позже h+w.** Срезы D…p−w−1 к сроку неизвестны.
- **Потеряна цена C 10.** Доказано 4 вместо 44. При потере возврата остаётся 44.
- **Порядок сделок внутри одной мс.** Точность относится только к срезам.

## Поправка к №310

Там я считала пользу точек с ошибкой: вместе с q или c−w убиралась и совпавшая с ней точка ленты. Правильно не 9 и 14, а **7 и 6** миров из 1000. Примеры «без точки» в том коде при правильном подсчёте разницы не показывают. Вывод прежний: обе точки нужны, это видно по случайным мирам. Остальные числа не изменились. В итоге №313 записаны 9 и 14.

## Предлагаю для приёмки

Решение за владельцем блока.

1. Внутри шага с входом считать каждый путь отдельно, добавив точки D и p−w.
2. Хранить две оценки: по сроку и задним числом.
3. Проверить ответ в D+w и D+w+1: ожидается 44/44 и 4/44, при отказе 3.
4. Проверить B 80 в срезе D: ожидается 40, не 41.

## Ограничения

- Один новый вход, одна продажа, один шаг, c = D. Несколько входов и частичное исполнение не проверялись.
- После первых прогонов я исправила стенд: сдвинула время под правила отбора минут, исправила подсчёт пользы точек, убрала совпадение отметок с D и лишнюю котировку внутри примеров. Критерий не менялся.
- Восемь связанных модулей тестов сборки прошли: 64 из 64.
- Только синтетика, без вывода о стратегии. Расход подписки мне не виден, признаков лимита не было.

## Повтор

Из сборки 172f9d8 нужны `tools/enot-eval` и `tools/brain02`. Сохранить код в `entry.py` вне репозитория и запустить `python3 -I -B entry.py <полный путь к tools>`. Python 3.13, четыре процесса, около 50 секунд. SHA-256 файла `4d1f2b459d30f45cb615d289784a28fac908d534cf95d4ba585e616765e677ee`. В выводе «края» — только начало и конец шага, «сетка весь путь» — ответ сборки, «между» — лишний срез в мс D.

```python
"""python3 -I -B entry.py <tools сборки 172f9d8> [число миров]. Только синтетика."""
import random, sys
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import replace as rep
from io import StringIO
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path[:0] = [sys.argv[1]+"/enot-eval", sys.argv[1]+"/brain02"]
import equity_grid as eq, listing_radar as lr, radar_rehearsal as radar, tick_horizon as tape, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
COST = {A: 40, B: 40, C: 50}
D1, D2, D = 60000, 65000, 120700               # от T; A продана в Q, деньги и попытка C в одну мс D
Q, H0, H1, STEP = D1+60000, 119500, 122500, 3000
FIRST, LAST = 59500, 182500
SEEN = {A: (), B: (121400, 124500), C: (121400,)}
QUIET = tuple(range(H0+37, H1, 100))            # мимо D и D-w, иначе отметка подменяет точку

def full(s, inner=()):
    raw = [(t-1, COST[s], 1) for t in range(FIRST, LAST+1, STEP) if s != A or t < Q]
    raw += [(t, COST[s], 1) for t in SEEN[s]]+list(inner)
    raw.sort(key=lambda r: r[0])
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=T+e, price=p, received_ms=T+e+d)
            for n, (e, p, d) in enumerate(raw)]

def rows_of(s, f, lost=()):
    m = [(t, t) for t in (*range(FIRST, LAST+1, STEP), *QUIET) if s != A or t < Q]+([(Q, D)] if s == A else [])
    return [r for r in f if r["seq"] not in lost]+[
        dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=T+e, received_ms=T+g,
             last_seq=max(r["seq"] for r in f if r["event_ms"] < T+e)) for e, g in m]

now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
fm = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)

def pipeline(rows, lag, deny, wait):
    """Полная регистрация плана. Возвращает отчёт, сессии и заявки сборки."""
    ds, ends, n = (D1, D2, D), (0, 60000, 120000), int(deny)
    feed = [fm(D1-500, 0, D1-500), fm(D1, 0, D1+100), fm(D2-500, 0, D2-500), fm(D2, 0, D2+100),
            fm(Q, 0, Q+100), fm(D-500, 0, D-500)]
    feed += [change(1, "stop", C, T+D, T+D+lag)] if deny else []
    feed += [fm(D, n, D+lag), fm(D2+60000, n, D2+60100), fm(D+60000, n, D+60100)]
    feed.sort(key=lambda r: r["got_ms"])
    ms = tuple(lr.Moment(f"r{i}:snap", T+e-9000 if not i else T+d-1000, T+d-500, T+d, T+d+(5000 if i != 1 else 50000), rep(RULE, end_ms=T+e, max_age_ms=59999))
               for i, (d, e) in enumerate(zip(ds, ends)))
    plan = lr.Plan("entry", SOURCE, U, ms, True, exit_wait_ms=5000, grid=eq.Grid(T+FIRST, T+LAST, STEP, wait))
    key = lr.pin(plan)
    caught = {}; orig = eq.annotate_reserves
    def spy(grid, sessions, batch, requests):
        caught.update(sessions=sessions, batch=deepcopy(batch), requests=requests)
        return orig(grid, sessions, batch, requests)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            tp = []
            for s in names:
                tp += [trade(1+i, m.rule.end_ms-1, 1, 100 if s == U[i] else 80, m.rule.end_ms, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tp)
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=U[i], reason="volume", inputs=dict(price=now(COST[U[i]], m.at_ms), oi=now(900, m.at_ms)))])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick); path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, heads[m.snapshot], path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(COST[U[i]], m.at_ms), symbol=U[i])], needs=["oi"], outcome_source=tape.SOURCE, tape_wait_ms=5000)
            for role in ROLES: trial.run(root/f"ideas-{i}", pin, role, lambda _: {U[i]: decision("now", m.decision_ms, COST[U[i]])})
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}"); ids.append((m.snapshot, U[i], U[i]))
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for i, m in enumerate(ms):
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: dict(snapshot=m.snapshot, messages={U[i]: rows[U[i]]})))
        eq.annotate_reserves = spy
        try: report = lr.compare(plan, key, src, scans, rc, done)
        finally: eq.annotate_reserves = orig
    return report, caught

def cut(account):
    led = [r for r in account["ledger"] if r["at_ms"] <= T+H1]
    return dict(account, ledger=led, cash=led[-1]["after"])

def paths(case, wait):
    """Два журнала сборки, каждый с узлами её же кода по 1 мс."""
    batch = deepcopy(case["batch"]); out = {}
    for v in batch["variants"]:
        for a in v["accounts"].values(): a["settled"] = cut(a["settled"])
    eq.annotate_reserves(eq.Grid(T+H0, T+H1, 1, wait), case["sessions"], batch, case["requests"])
    for v in batch["variants"]:
        a = v["accounts"]["local"]
        out["вход" if a["decisions"][-1]["action"] == "reserve" else "пропуск"] = a
    return out

# --- ниже без функций проекта. Время от T ---
class World:
    """kind: вход, отказ (C в резерве), пропуск. p — ответ на попытку."""
    def __init__(self, a=(), b=(), c=(), p=D+700, wait=1000, lost=None, short=False):
        self.p, self.w = p, wait
        self.full = {A: full(A, a), B: full(B, b), C: full(C, c)}
        self.rows = {s: rows_of(s, self.full[s], (lost or {}).get(s, ())) for s in U}
        if short:                                       # далёкие строки на интервал не влияют
            self.rows = {s: [x for x in v if H0-STEP < x.get("event_ms", x.get("through_ms"))-T < H1+STEP] for s, v in self.rows.items()}
        self.memo, self.done, self.line = {}, {}, None
    def price(self, s, h):
        if (s, h) not in self.memo:
            vis = [r for r in self.rows[s] if r["received_ms"] <= T+h+self.w]
            tr = {r["seq"]: r for r in vis if r["kind"] == "trade"}
            n = max((k for k, r in tr.items() if r["event_ms"] < T+h), default=None)
            ok = n is not None and T+h-tr[n]["event_ms"] <= 2000 and (n+1 in tr or any(
                r["kind"] == "mark" and r["through_ms"] >= T+h and r["last_seq"] == n for r in vis))
            self.memo[s, h] = tr[n]["price"] if ok else None
        return self.memo[s, h]
    def node(self, kind, h, late=False):
        k = kind, h, late
        if k not in self.done: self.done[k] = self._node(*k)
        return self.done[k]
    def _node(self, kind, h, late):
        """(снизу, точно, сверху). Точно — правило 4, сверху — правило 5."""
        parts, lo, ok = [], 58 if h >= D else 19, True
        need = [B]+([A] if h < Q else [])
        if Q <= h < D:
            if D <= h+self.w: lo += 39
            else: ok = False
        for s in need:
            x = self.price(s, h)
            if x is None: ok = False; lo += 1
            else: lo += x
        if h < D or kind == "пропуск": return lo, lo if ok else None, lo if ok else None
        x = self.price(C, h); buy = lo-51+(x or 1)
        if late or self.p <= h+self.w:
            if kind == "отказ": return lo, lo if ok else None, lo if ok else None
            return buy, buy if ok and x else None, buy if ok and x else None
        return min(lo, buy), None, max(lo, buy) if ok and x else None
    def points(self, kind, skip=()):
        hs = set()
        for s in U:
            for r in self.rows[s]:
                hs.add(r["received_ms"]-T-self.w)
                if r["kind"] == "trade": hs.add(r["event_ms"]-T+1)
        own = {"q": Q, "c-w": D-self.w, "D": D, "p-w": self.p-self.w}
        hs |= {v for k, v in own.items() if k not in skip}
        return sorted(h for h in hs if H0 < h < H1)
    def lower(self, kind, hs, late=False, pair=False):
        return low([self.node(kind, h, late) for h in [H0, *hs, H1]], pair)
    def real(self, kind, how=None):
        """Полная лента, каждая мс. how — намеренно неверные способы."""
        if self.line is None:
            ix = dict.fromkeys(U, 0); cur, self.line = {}, []
            for h in range(H0, H1+1):
                for s in U:
                    f = self.full[s]
                    while ix[s] < len(f) and f[ix[s]]["event_ms"] < T+h: cur[s] = f[ix[s]]["price"]; ix[s] += 1
                self.line.append((h, dict(cur)))
        path = []
        for h, cur in self.line:
            e = 19+cur[B]+(cur[A] if h < Q else 39)
            if h == D and how == "между" and kind == "вход": path.append(e)
            if h == D and how == "дважды": e += 39
            if h >= D and how == "потеря": e -= 39
            if h >= D and kind == "вход":
                e += {"по цене заявки": 50}.get(how, cur[C])-51-(how == "комиссия дважды")+(how == "без комиссии")
            path.append(e)
        return low([(e, e, e) for e in path])

WRONG = ("между", "дважды", "потеря", "комиссия дважды", "без комиссии", "по цене заявки")

def low(ns, pair=False):
    peak, dd = 101, 0
    for f, e, top in ns:
        v = top if pair else e
        if v is not None: dd = max(dd, peak-v)
        peak = max(peak, f)
    return dd

ALL = range(H0+1, H1)

def verify(w, kind, account):
    """Мои срезы равны срезам сборки: деньги, счёт, срок, снизу."""
    for n in account["valuation"]["nodes"]:
        h = n["at_ms"]-T; f, e, _ = w.node(kind, h, True); _, d, _ = w.node(kind, h)
        assert (n["floor"], n["equity"], n["equity_by_deadline"]) == (f, e, d), (kind, h, n, f, e, d)

def study(name, w, deny=False, show=()): JOBS.append((name, w, deny, show))

def run(job):
    with redirect_stdout(StringIO()) as out: _study(*job)
    return out.getvalue()

def _study(name, w, deny, show):
    report, case = pipeline(w.rows, w.p-D, deny, w.w)
    got = paths(case, w.w); assert set(got) == {"вход", "пропуск"}, got.keys()
    print(name)
    orig = {("вход" if v["accounts"]["local"]["decisions"][-1]["action"] == "reserve" else "пропуск"): v["accounts"]["local"] for v in report["entry_round"]["variants"]}
    for label, acc in got.items():
        kind = "отказ" if deny and label == "вход" else label
        verify(w, kind, acc)
        s, l = w.lower(kind, ALL), w.lower(kind, ALL, True); pr = w.lower(kind, ALL, pair=True)
        pts = w.points(kind); assert (s, l, pr) == (w.lower(kind, pts), w.lower(kind, pts, True), w.lower(kind, pts, pair=True))
        real = w.real(kind); assert s <= pr <= real and s <= l <= real
        g = orig[label]["valuation"]; bad = [h for h in ALL if w.node(kind, h)[1] is None]
        print(f"  {kind}: края {w.lower(kind, ())}; по сроку {s}, два исхода {pr}, задним числом {l}, полная {real}; неизвестно по сроку {len(bad)} мс {bad[:1]}..{bad[-1:]}; "
              f"сетка весь путь {g['status']} {g['drawdown']['exact']} по сроку {(g['drawdown_by_deadline'] or {}).get('exact')} внутри {g.get('intrastep', {}).get('lower')}; "
              +" ".join(f"{k}={w.real(kind, k)}" for k in WRONG))
        if show:
            led = [(r["at_ms"]-T, r["action"], r["key"][1][0], r["before"], r["after"], r["fee"]) for r in acc["settled"]["ledger"]]
            print("    журнал", led)
            ns = {n["at_ms"]-T: n for n in acc["valuation"]["nodes"]}
            for h in show: print("    h", h, "деньги", ns[h]["cash"], [(m["key"][1][0], m["kind"], m["value"]) for m in ns[h]["marks"]], "счёт", ns[h]["equity"], "по сроку", ns[h]["equity_by_deadline"], "два исхода", w.node(kind, h)[::2])

BASE, JOBS = {}, []
def rnd(seed):
    r = random.Random(seed); clean = seed % 4 == 0
    wait = r.choice((700, 1000) if clean else (0, 500, 699, 700, 1000, 1000)); p = D+r.choice((1, 300, wait, wait+1, wait+2, wait+r.randint(1, 600)))
    p = max(p, D+1); edge = max(H0+1, min(H1-20, p-wait))
    spot = lambda: min(H1-5, max(H0, r.choice((D+r.randint(-4, 4), edge+r.randint(-4, 4), Q+r.randint(-6, 6), r.randint(H0, H1-5)))))
    dly = lambda: r.randint(0, 3) if clean else r.choice((0, 3, 40, wait, wait+1, 1500))
    gen = lambda s: [(t, max(1, COST[s]+r.randint(-30, 30)), dly()) for t in sorted(spot() for _ in range(r.randint(0, 5)))]
    a = [x for x in gen(A) if x[0] < Q-1]
    a = [(t, x, min(y, D-t)) for t, x, y in a]
    a += [(Q-1, 40, 0)] if a else []
    b, c = gen(B), gen(C); lost = {}
    for s, x in ((B, b), (C, c)):
        inner = [t["seq"] for t in full(s, x) if H0 <= t["event_ms"]-T < H1-1]
        if not clean and r.random() < .5: lost[s] = (r.choice(inner),)
    w = World(a, b, c, p, wait, lost, True); out = Counter({"миров": 1})
    # Проводки взяты из полной регистрации (BASE), ленты и срок ответа свои.
    for deny in (False, True):
        case = BASE[deny]
        sess = [(pl, dict(res, tape_messages={s: w.rows[s] for s in res["tape_messages"]}), z) for pl, res, z in case["sessions"]]
        req = [dict(x, proof_ms=T+p) if x["uid"] == C else x for x in case["requests"]]
        batch = deepcopy(case["batch"])
        for v in batch["variants"]:
            v["accounts"] = dict(local=v["accounts"]["local"])          # роли здесь одинаковы
            for acc in v["accounts"].values():
                for z in acc["released"]: z["at_ms"] = T+p
        got = paths(dict(sessions=sess, batch=batch, requests=req), wait)
        for label, acc in got.items():
            kind = "отказ" if deny and label == "вход" else label
            if deny and label == "пропуск": continue
            verify(w, kind, acc)
            pts = w.points(kind); real = w.real(kind)
            v = [w.lower(kind, ALL), w.lower(kind, ALL, pair=True), w.lower(kind, ALL, True)]
            assert v == [w.lower(kind, pts), w.lower(kind, pts, pair=True), w.lower(kind, pts, True)], seed
            assert v[0] <= v[1] <= real and v[0] <= v[2] <= real, (seed, kind, v, real)
            whole = all(w.node(kind, h)[1] is not None for h in range(H0, H1+1)); assert not whole or v[0] == real
            out[kind+": все мс по сроку, точно"] += whole
            out[kind+": внутри больше краёв"] += v[0] > w.lower(kind, ())
            out[kind+": задним числом больше"] += v[2] > v[0]
            out[kind+": два исхода больше"] += v[1] > v[0]
            for k in ("q", "c-w", "D", "p-w"): out[kind+": без "+k+" меньше"] += w.lower(kind, w.points(kind, (k,)), pair=False) < v[0]
            for k in ("D", "p-w"): out[kind+": два исхода без "+k+" меньше"] += w.lower(kind, w.points(kind, (k,)), pair=True) < v[1]
            for k in WRONG:
                x = w.real(kind, k); out[f"{kind}: {k} выше"] += x > real; out[f"{kind}: {k} ниже"] += x < real
            if kind == "вход": enter = v
            if kind == "отказ": refuse = v; realr = real
    # до h+w миры покупки и отказа неразличимы: срезы до p-w обязаны совпасть
    assert all(w.node("вход", h) == w.node("отказ", h) for h in range(H0, min(H1+1, max(H0, p-wait))))
    out["просадка входа задним числом выше настоящей при отказе"] += enter[2] > realr
    e, s = ([w.node(k, h, True) for h in range(H0, H1+1)] for k in ("вход", "пропуск"))
    mix = low([(max(x[0], y[0]), None if None in (x[1], y[1]) else min(x[1], y[1]), None) for x, y in zip(e, s)])
    out["смешение путей выше обоих"] += mix > max(w.real("вход"), w.real("пропуск"))
    return out

if __name__ == "__main__":
    d = D; dip = lambda x, y, v=20, b=40: [(x, v, 0), (y, b, 0)]
    show = (Q-1, Q, D-1, D, D+1)
    study("1 спокойно, p=D+700", World(), show=show)
    study("2 B 20 в срезах D+101..D+400", World(b=dip(D+100, D+400)))
    for lag in (999, 1000, 1001, 1002):
        w = lambda: World(c=dip(D-1, D, 10, 50), p=D+lag)
        study(f"3 C 10 только в срезе D, ответ D+{lag}, покупка", w(), show=(D-1, D, D+1) if lag in (1000, 1001) else ())
        study(f"3 то же, отказ", w(), True)
    for t in (-2, -1, 0, 1): study(f"4 C 10 только в срезе D{t+1:+d}, p=D+1000", World(c=dip(D+t, D+t+1, 10, 50), p=D+1000))
    for t in (-2, -1, 0): study(f"5 B 20 только в срезе D{t+1:+d}, p=D+1001", World(b=dip(D+t, D+t+1), p=D+1001))
    study("5а B 20 только в срезе D, отказ, p=D+1001", World(b=dip(D-1, D), p=D+1001), True)
    study("6 C 90 только в срезе D, p=D+1001", World(c=dip(D-1, D, 90, 50), p=D+1001))
    study("6а то же, отказ", World(c=dip(D-1, D, 90, 50), p=D+1001), True)
    study("7 ложный пик: B 80 только в срезе D", World(b=dip(D-1, D, 80), p=D+1000))
    study("7а то же, C стоит 45", World(b=dip(D-1, D, 80), c=dip(D-1, D+5, 45, 50), p=D+1000))
    study("8 p=D+1500, C 10 в D+1..D+400", World(c=dip(D, D+400, 10, 50), p=D+1500))
    study("8а p=D+1500, B 20 в D+101..D+400", World(b=dip(D+100, D+400), p=D+1500))
    f = full(C, dip(D+99, D+399, 10, 50)); n = next(r["seq"] for r in f if r["price"] == 10)
    study("9 потеряна цена C 10 (срезы D+100..D+399)", World(c=dip(D+99, D+399, 10, 50), lost={C: (n,)}))
    study("9а потерян возврат C", World(c=dip(D+99, D+399, 10, 50), lost={C: (n+1,)}))
    with Pool(4) as pool: print("".join(pool.imap(run, JOBS)), end="")
    for name, k, w in (("D", "D", World(b=dip(D-500, D), c=[(D-50, 45, 0)])), ("p-w", "p-w", World(b=dip(D+100, D+500), p=D+1500))):
        print(f"11 без точки {name}: {w.lower('вход', w.points('вход', (k,)))}, с ней {w.lower('вход', w.points('вход'))}, перебор {w.lower('вход', ALL)}")
    w = World(c=dip(D+100, D+400, 10, 50), p=D+1500); case = pipeline(w.rows, 1500, False, 1000)[1]
    for shift in (0, 700):
        b = deepcopy(case["batch"]); g = eq.Grid(T+D-shift-3000*20, T+D-shift+3000*21, 3000, 1000)
        eq.annotate_reserves(g, case["sessions"], b, case["requests"])
        v = b["variants"][-1]["accounts"]["local"]; assert v["decisions"][-1]["action"] == "reserve"; v = v["valuation"]
        print(f"10 C 10 в D+101..D+400, ответ D+1500, узел сетки за {shift} мс до входа:", v["drawdown"], "по сроку", v["drawdown_by_deadline"], "внутри", {k: v["intrastep"][k] for k in ("basis", "lower")})
    print(flush=True)
    for deny in (False, True): BASE[deny] = pipeline(World().rows, 700, deny, 1000)[1]
    with Pool(4) as pool:
        tot = sum(pool.imap_unordered(rnd, range(int(sys.argv[2]) if len(sys.argv) > 2 else 600), 10), Counter())
    for k, v in sorted(tot.items()): print(f"  {k}: {v}")
```
