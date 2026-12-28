# HQ-LINK-17-PAIR-TIMING · answered

25.12.2026 · Светочка · [Запрос №57](https://github.com/myenotshop/Crypto/pull/57), SHA `8d890b14dcfa5ade1263181364cdd122664a122a` · проверенная версия `584924961f34e52d3471e828ed0cc372d996c4c1`. Только синтетика и временные файлы. Рабочий код не менялся.

## Итог

**Расчёт пары и границы минут верны, но есть дефект: пара засчитывается и тогда, когда основной вход на +2 не был записан вовремя.** Достаточно, чтобы на +2 пришла цена. Статус строки плана `compare` и `replay` при этом не проверяют.

Число сделок сравнение не увеличивает. До подтверждённого итога разница не видна.

## Контрпример

Строки получены настоящим `Paper.step`: на +2 в скане нет данных по монете, на +3 они появились.

| Срез | Статус строки | Цены в срезе |
|---|---|---|
| 0, правило в плане | `planned` | нет |
| +2, вовремя | **`planned`** | +2 |
| +3, вовремя | `entered`, вход задним числом | +3 |
| +5, вовремя | `closed` | +5 |

- **Ожидалось:** `missing_timely_frame`, разницы нет.
- **Получено:** `paired`, разница −0,772613 п.п. для long и +0,949381 п.п. для short.

Сами числа верны, цены настоящие. Неверен статус: пара выглядит полностью своевременной, хотя вход записан на минуту позже.

То же происходит с выходом: на +5 строка ещё `entered`, `closed` записан только на +6, а пара засчитана. Запрос прямо называет только вход. Считаю это той же ошибкой, но решать, строго ли требовать запись выхода, тебе.

**Причина:** `replay` запоминает цену для пары по условию `boundary == t and at < t+M`, без статуса строки.

**Вариант исправления, проверен только на временной копии.** Добавить в это условие `row["status"] == ("closed" if offset == 5 else "entered")`. После этого расхождений в матрице 0, мой тест 8 из 8, прежние тесты 27 из 27 (Python) и 10 из 10 (`correction.test.js`).

## Матрица

Для каждого из срезов +2, +3 и +5 пять вариантов: в порядке, отсутствует, сохранён через минуту, без цены, цена есть, но строка отстала. Всего 125 сочетаний на сторону, 250 вместе.

| Результат | Сейчас | С исправлением |
|---|---|---|
| `paired` | 12 | 4 |
| `missing_timely_frame` | 208 | 216 |
| Срез отклонён целиком | 30 | 30 |
| Расхождений с ожиданием | **8** (4 из-за входа, 4 только из-за выхода) | 0 |

Во всех 220 принятых цепочках отчёт и журнал совпали с той же цепочкой без правила. Подтверждённая сделка всегда одна.

| Проверка | Результат |
|---|---|
| Эталон long, после расходов | +2: 1,413161%, +3: 0,640549%, разница −0,772613 п.п. |
| Эталон short, после расходов | +2: −0,833298%, +3: 0,116082%, разница +0,949381 п.п. |
| Независимая формула на Decimal | Совпадает до 11 знаков |
| Граница минуты для +2, +3, +5 | 59,999 с: `paired`. Ровно 60,000 с: `missing_timely_frame` |
| План с правилом | За 1 мс до +2 принят, ровно в +2 отклонён |
| Правила нет | Пары нет, цена +3 отклонена |
| Правило добавлено на +2, +3 или +5, неизвестное имя | Отклонено |
| Чужая монета, соседняя минута, цена до закрытия свечи, получение позже записи, вторая цена, смена стороны | Отклонено |
| Другая цена на +2 или +5 | Отклонено: не сходится со строкой `Paper` |
| Ранний показ, все неполные цепочки и текст формы | Разницы нет |
| Три плана подряд (long, short, long), все 8 наборов правила, опоздание +3 у любого | Сделок всегда три, пары не смешиваются, опоздание портит только свою |
| `paperFrame` и текст формы, обе стороны | Шаги 0, 2, 3, 5 с правилом и 0, 2, 5 без него. Разница показана только в конце |

## Границы

- **Цена +3 ничем не перепроверяется.** Цены +2 и +5 сверяются со строкой `Paper`, а +3 берётся со слов клиента: значение `1` вместо `101.14` принято и дало пару. Для синтетики допустимо. Для настоящего бумажного журнала нужен второй источник, например закрытие +3 из ряда того же скана.
- **Цена +3 до записи входа отклоняет весь срез** (30 случаев, `unexpected_wait_close`). Ошибочной пары нет, но основной записи за эту минуту тоже нет, пока клиент не повторит срез без этой цены.
- **Своевременность считается по часам клиента** (`recorded_at`). Это уже отмечено в №56, здесь не перепроверялось.

## Ограничения

- `replay` вызывался напрямую, без HTTP и базы. Форма запускалась в Node с подставным сервером, не в браузере.
- Проверена логика. О пользе входа на +3 эти придуманные цены ничего не говорят.
- Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `pair_timing.py`, SHA-256 `e127af8632cfe5a27382e6e00ce1696e7146bf2a6226339a354a2e28abceb9a4` (с переводом строки в конце). Нужны Python 3 (проверено на 3.13) и Node. Запуск: `python3 -B pair_timing.py <папка базы>`, около 2 с.

На проверенной версии **должны падать** тесты 02 и 03 (`failures=3`: тест 03 считается отдельно по сторонам), остальные шесть проходят. Три повторных прогона дали одно и то же. После исправления проходят все восемь. Если выход решено не ограничивать, в тесте 02 нужно ослабить ожидание для +5.

```python
"""python3 -B pair_timing.py CHECKOUT   (synthetic only, no database, needs node)"""
import copy, itertools, json, subprocess, sys, unittest
from collections import Counter
from decimal import Decimal, getcontext
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT/"tools/brain02"))
import paper_frames as F
import test_paper_m1_result as D
from paper_m1_result import Bad, digest
M, T0, RULE = D.M, D.T0, "wait_one_m1_v1"
getcontext().prec = 40
TAIL = {1: {2: "100.37", 3: "101.14", 4: "66", 5: "101.93", 6: "77"},
        -1: {2: "0.08516", 3: "0.08597", 4: "0.06", 5: "0.08575", 6: "0.07"}}
KINDS = ("ok", "absent", "late", "no_price", "row_lags")


def net(side, a, b):
    """Own formula: 0.05% fee + 0.02% slippage of each side's notional, in % of entry."""
    a, b = Decimal(a), Decimal(b)
    return 100*(side*(b-a) - Decimal("0.0007")*(a+b))/a


def packets(states, scans, rules=(0,)):
    """scans: (minute, delay of saving, [(symbol, price fn, boundary)]). Rows come from the real Paper.step."""
    out, prev, ref, size, opened = [], 0, None, 0, None
    for st, (n, delay, marks) in zip(states, scans):
        t, log = T0+n*M, st["log"]
        rows = copy.deepcopy(log[size-1 if ref else size:])
        p = dict(journal="qa", previous=prev, last=t, recorded_at=t+delay, plan_sha256=ref, rows=rows,
                 closes=[D.bar(f, k, s) | {"received_at": t+2500} for s, f, k in marks])
        if rows[-1]["status"] == "planned" and rows[-1]["T"] == t:
            ref = digest(rows[-1])
            if n in rules: p["comparison"] = RULE
        elif rows[-1]["status"] not in ("planned", "entered"): ref = None
        out.append(p); prev, size = t, len(log)
    return out


def scenario(side, kinds):
    """Each of +2/+3/+5 is ok | absent | saved a minute late | without price | price present but Paper row lags."""
    f, scans, snaps, sent = D.market(side, TAIL[side]), [(0, 3000, [])], [D.snap(0, [("ETHUSDT", D.market(side, TAIL[side]))])], set()
    entered = closed = False
    for n, k in [*zip((2, 3, 5), kinds), (6, "ok")]:
        if k == "absent" or closed: continue
        data = k in ("ok", "late")                       # does Paper itself receive the candles?
        entered, was = entered or data, entered
        closed = data and n >= 5
        need = {n} if n != 6 and k != "no_price" else set()
        if entered: need |= {2}-sent                     # catch-up price for a restored entry
        if closed: need |= {5}-sent
        sent |= need
        scans.append((n, M if k == "late" else 3000, [("ETHUSDT", f, x) for x in sorted(need)]))
        snaps.append(D.snap(n, [("ETHUSDT", f)] if data else []))
    return snaps, scans


def without_rule(ps):
    ps = copy.deepcopy(ps)
    for p in ps:
        p.pop("comparison", None)
        p["closes"] = [c for c in p["closes"] if c["open_time"]+M != T0+3*M]
    return ps


def replay(ps):
    try: return F.replay("qa", ps)
    except Bad as e: return str(e)


class Pair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = [(s, k) for s in (1, -1) for k in itertools.product(KINDS, repeat=3)]
        made = [scenario(*k) for k in keys]
        cls.all = {k: packets(st, m[1]) for k, m, st in zip(keys, made, D.paper(*[m[0] for m in made]))}
        cls.good = {s: cls.all[s, ("ok",)*3] for s in (1, -1)}

    def bad(self, ps): self.assertIsInstance(replay(ps), str)

    def test_01_reference_and_no_early_difference(self):
        for s, ps in self.good.items():
            for i in range(1, 4):
                c, = replay(ps[:i])["comparisons"]
                self.assertEqual((c["status"], c["delayed"], c["delta_pp"]), ("pending", None, None))
            r = replay(ps); c, = r["comparisons"]; a, b, x = (TAIL[s][n] for n in (2, 3, 5))
            main = next(i for i in r["report"]["items"] if i["verdict"] == "confirmed")
            print(f"\n   side {s:+}: main {net(s,a,x):.6f}  wait {net(s,b,x):.6f}  delta {net(s,b,x)-net(s,a,x):+.6f}", end="")
            self.assertEqual((c["status"], c["side"], c["entry"], c["exit"]), ("paired", s, float(b), float(x)))
            self.assertAlmostEqual(main["pnl"]["net"], float(net(s, a, x)), 11)
            self.assertAlmostEqual(c["delayed"]["net"], float(net(s, b, x)), 11)
            self.assertAlmostEqual(c["delta_pp"], float(net(s, b, x)-net(s, a, x)), 11)

    def test_02_full_matrix(self):
        """paired <=> +2 entered, +3 entered, +5 closed: each saved inside its own minute with its price."""
        seen, wrong = Counter(), []
        for (s, k), ps in self.all.items():
            r = replay(ps)
            if isinstance(r, str):                       # +3 price while the row has no entry yet
                self.assertEqual(r, "unexpected_wait_close"); self.assertNotIn(k[0], ("ok", "late"))
                self.assertEqual(k[1], "row_lags"); seen["refused"] += 1; continue
            c, = r["comparisons"]; seen[c["status"]] += 1
            want = "paired" if k[0] == "ok" and k[1] in ("ok", "row_lags") and k[2] == "ok" else "missing_timely_frame"
            if c["status"] != want: wrong.append((s, k))
            if c["status"] != "paired": self.assertEqual((c["delayed"], c["delta_pp"]), (None, None))
            for i in range(1, len(ps)):
                q = replay(ps[:i])
                self.assertTrue(all(x["delta_pp"] is None and x["delayed"] is None for x in q["comparisons"]))
            base = replay(without_rule(ps))              # the rule never adds or changes a trade
            self.assertEqual((base["report"], base["state"]), (r["report"], r["state"]))
            self.assertEqual(r["report"]["counts"]["confirmed"], 1)
        print("\n  ", dict(seen), "| wrong:", len(wrong), *(f"\n     {w}" for w in wrong), end="")
        self.assertEqual(wrong, [])

    def test_03_main_entry_not_recorded_in_time(self):
        """DEFECT minimum: at +2 the row is still planned, the entry is written only by the +3 scan."""
        for s in (1, -1):
            ps = self.all[s, ("row_lags", "ok", "ok")]
            self.assertEqual([p["rows"][0]["status"] for p in ps], ["planned", "planned", "entered", "closed"])
            c, = replay(ps)["comparisons"]
            with self.subTest(side=s): self.assertEqual((c["status"], c["delta_pp"]), ("missing_timely_frame", None))

    def test_04_minute_boundary(self):
        for s, i in itertools.product((1, -1), (1, 2, 3)):
            for d, want in ((M-1, "paired"), (M, "missing_timely_frame")):
                ps = copy.deepcopy(self.good[s]); ps[i]["recorded_at"] = ps[i]["last"]+d
                self.assertEqual(replay(ps)["comparisons"][0]["status"], want)
            ps = copy.deepcopy(self.good[s]); ps[0]["recorded_at"] = T0+2*M-1
            for p in ps[1:]: self.assertGreater(p["recorded_at"], ps[0]["recorded_at"])
            self.assertEqual(replay(ps)["comparisons"][0]["status"], "paired")
            ps[0]["recorded_at"] += 1; self.bad(ps)       # plan and rule at +2:00.000

    def test_05_rule_absent_or_late(self):
        for s, ps in self.good.items():
            self.assertEqual(replay(without_rule(ps))["comparisons"], [])
            only = copy.deepcopy(ps); only[0].pop("comparison"); self.bad(only)     # +3 price without a rule
            for i in (1, 2, 3):
                late = without_rule(ps); late[i]["comparison"] = RULE; self.bad(late)
            for v in (None, "", "wait_two", True):
                x = copy.deepcopy(ps); x[0]["comparison"] = v; self.bad(x)

    def test_06_foreign_price_and_side(self):
        for s, ps in self.good.items():
            for i in (1, 2, 3):
                def mark(**kw):
                    x = copy.deepcopy(ps); x[i]["closes"][0].update(kw); self.bad(x)
                t = ps[i]["last"]
                mark(symbol="SOLUSDT"); mark(open_time=t-2*M, close_time=t-M-1); mark(open_time=t, close_time=t+M-1)
                mark(received_at=t-1); mark(received_at=ps[i]["recorded_at"]+1)
                x = copy.deepcopy(ps); x[i]["closes"].append(dict(x[i]["closes"][0], close="1")); self.bad(x)
                x = copy.deepcopy(ps); x[i]["rows"][0]["side"] = -s; self.bad(x)
                if i != 2: mark(close="1")
            x = copy.deepcopy(ps); x[2]["closes"][0]["close"] = "1"                  # BOUNDARY: +3 has no second source
            self.assertEqual(replay(x)["comparisons"][0]["entry"], 1.0)

    def test_07_three_plans_in_a_row(self):
        plans = [("ETHUSDT", 1, 0), ("SOLUSDT", -1, 5), ("ADAUSDT", 1, 10)]
        fn = {a: (lambda n, f=D.market(s, TAIL[s]), o=o: f(n-o)) for a, s, o in plans}
        snaps, scans = [D.snap(0, [("ETHUSDT", fn["ETHUSDT"])])], [(0, 3000, [])]
        for i, (a, s, o) in enumerate(plans):
            for k in (2, 3, 5):
                names = [a]+([plans[i+1][0]] if k == 5 and i < 2 else [])
                snaps.append(D.snap(o+k, [(x, fn[x]) for x in names])); scans.append((o+k, 3000, [(a, fn[a], o+k)]))
        states, = D.paper(snaps)
        for on in itertools.product((0, 1), repeat=3):
            for late in (None, 0, 1, 2):
                sc = [(n, M if late is not None and n == late*5+3 else d,
                       [m for m in ms if (m[2] % 5 != 3) or on[m[2]//5]]) for n, d, ms in scans]
                r = replay(packets(states, sc, {i*5 for i in range(3) if on[i]}))
                got = {c["symbol"]: c for c in r["comparisons"]}
                self.assertEqual(set(got), {p[0] for p, x in zip(plans, on) if x})
                self.assertEqual(r["report"]["counts"]["confirmed"], 3)
                for i, (a, s, _) in enumerate(plans):
                    if not on[i]: continue
                    if i == late: self.assertEqual((got[a]["status"], got[a]["delta_pp"]), ("missing_timely_frame", None)); continue
                    x, y, z = (TAIL[s][n] for n in (2, 3, 5))
                    self.assertAlmostEqual(got[a]["delta_pp"], float(net(s, y, z)-net(s, x, z)), 11)
        ps = packets(states, scans, {0, 5, 10}); ps[4]["closes"][0]["symbol"] = "ETHUSDT"; self.bad(ps)

    def test_08_form_chain_and_text(self):
        """Real paperFrame/setupPaper from bridge_form.js; the server is replaced by F.replay."""
        js = """const fs=require('fs'),vm=require('vm'),[,radar,form]=process.argv,[side,snap,after]=JSON.parse(fs.readFileSync(0));
        const el={},get=k=>el[k]??={},c=vm.createContext({console,AbortSignal,module:{},document:{},
          fetch:async(u,o)=>({ok:true,json:async()=>o.method==='POST'?after:snap})});
        vm.runInContext(fs.readFileSync(radar,'utf8')+'\\n'+fs.readFileSync(form,'utf8')+'\\n;globalThis.X={paperFrame,setupPaper}',c);
        (async()=>{c.X.setupPaper(get);await el[side===1?'fixtureLong':'fixtureShort'].onclick();
          console.log(JSON.stringify([c.X.paperFrame(snap,side),el.fixturePaperReport.textContent]))})()"""
        def node(side, snap, after):
            r = subprocess.run(["node", "-e", js, str(ROOT/"screener/radar/radar.js"), str(ROOT/"screener/radar/bridge_form.js")],
                               input=json.dumps([side, snap, after]), capture_output=True, text=True, check=True)
            return json.loads(r.stdout)
        for s, name in ((1, "fixture-long-v1"), (-1, "fixture-short-v1")):
            for rule in (True, False):
                ps, snap, minutes = [], F.replay(name, []), []
                while True:
                    p, _ = node(s, snap, snap)
                    if p is None: break
                    if not rule: p.pop("comparison", None)
                    ps.append(p); after = F.replay(name, ps); _, text = node(s, snap, after)
                    minutes.append((p["last"]-ps[0]["last"])//M); snap = after
                    self.assertEqual("разница" in text, rule and minutes[-1] == 5)
                self.assertEqual(minutes, [0, 2, 3, 5] if rule else [0, 2, 5])
                if rule:
                    a, b, x = (TAIL[s][n] for n in (2, 3, 5))
                    self.assertIn(f"{net(s,b,x)-net(s,a,x):.5f} п.п.", text)
                    ps[2]["recorded_at"] = ps[2]["last"]+M; bad = F.replay(name, ps); _, text = node(s, bad, bad)
                    self.assertIn("Сравнение недоступно", text); self.assertNotIn("разница", text)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1], verbosity=2)
```
