# HQ-LINK-16-PAPER-RECOVERY · answered

25.12.2026 · Светочка · [Запрос №55](https://github.com/myenotshop/Crypto/pull/55) · база `549f4cc7bd5d8c468b97479b4c46db25d0883db4`. Только синтетика, временные базы и свои локальные процессы. Рабочие ветки не менялись.

## Итог

**Сбой процесса журнал переживает. Правку уже сохранённого среза он ловит не всегда, это дефект.**

- После SIGKILL до фиксации и после неё журнал остаётся целым. Повтор не создаёт второй записи и второго зачёта. Ручное решение и остальные таблицы не изменились.
- Все конфликтующие и чужие пакеты отклонены без записи.
- **Дефект.** Правка одной средней строки меняет подтверждённую прибыль, хотя после неё есть ещё один срез. GET отвечает 200 и `confirmed`: net был 1,413161%, стал 4,469703%.

## Контрпример

1. Сохранить четыре среза: план, вход, итог с новым планом, вход по новому плану.
2. Остановить сервер. В третьей строке заменить цену выхода 101.93 на 105 в `rows[0].exit` и `closes[0].close`, пересчитать `gross`, `fees`, `slip`, `net`.
3. Запустить снова. `GET /api/bridge/paper/qa` даёт 200, четыре среза и новую прибыль с вердиктом `confirmed`.

Причина: срез ссылается на предыдущий только по минуте (`previous`), а не по содержанию. Хеш защищает лишь поля плана. Случайная порча одного числа в итоге ловится арифметикой, согласованная правка нет.

**Предложение, не реализовано и не испытано.** Хранить в каждом срезе SHA-256 предыдущего полного пакета и сверять его в `replay`. Это закроет правку одной средней строки. Выдавать в GET число срезов и последний хеш, чтобы их можно было сохранить вне файла.

## Что проверено

| Проверка | Результат |
|---|---|
| SIGKILL перед COMMIT, на каждом из трёх срезов через HTTP | После перезапуска прежнее состояние, строки нет |
| SIGKILL после COMMIT до ответа, на тех же срезах | Строка есть одна, повтор даёт 200 и то же состояние |
| SIGKILL внутри записи: 19 точек (14 `pwrite64`, 4 `fdatasync`, 1 `unlink`), прямой вызов `append` на итоговом срезе | Везде прежние два среза, `integrity_check` ok, повтор записан один раз |
| 16 повторов итога в 8 потоков после перезапуска | Все 200, одна строка, один `confirmed` |
| 11 плохих пакетов: конфликт плана, времени и итога, чужой журнал, старая позиция, регресс минуты и часов, пропуск, чужая ссылка на план, смена стороны | Все 409, база не изменилась. Контрольный верный срез принят |
| 10 повреждений: нет первого или среднего среза, разрыв ссылки, правка плана или net, перестановка, чужая строка, сдвиг минуты, обрезка, `null` | Чтение, повтор и дозапись дают 409, база не изменилась |
| 2141 искажение полей, прямой вызов `append` | Частичных записей нет, все исключения из числа обрабатываемых. Принято одно: первый срез под новым именем журнала |

Тест из этого файла: 7 из 7, три последних прогона подряд одинаковы. Имеющиеся тесты базы для этих модулей: 46 из 46.

## Граница обнаружения

**Ловится без внешней отметки:** исчезновение первого или среднего среза, разрыв ссылок, повреждение формата, правка плана, на который есть ссылка.

**Можно ловить, но сейчас не ловится:** согласованная правка одной средней строки.

**Недоказуемо без отметки вне файла:**
- Потеря последнего среза. После неё сервер принял другой вариант итогового среза, а настоящий отклонил как конфликт.
- Потеря всего журнала. GET отвечает 200 с пустым отчётом, как для журнала, которого не было.
- Правка последнего среза и согласованная переписка всей цепочки.

**Время сохранения плана не доказано.** `recorded_at` присылает клиент, сервер своё время не пишет. План на 25.12.2025 принят сегодня и подтверждён как сохранённый до входа. Для синтетики это допустимо. Для настоящего бумажного журнала нужна серверная отметка приёма.

## Мелкие замечания

- Повреждённый журнал через API не чинится: даже исходный пропавший срез отклоняется. Это безопасно, но нужна копия.
- Занятая другим процессом база даёт через 5 с тот же ответ 409 «Проверь исходный план и время». Записи нет, после освобождения повтор проходит. Лучше отдавать 503.
- Та же цепочка под другим именем журнала принимается и подтверждается отдельно. Складывать итоги разных журналов без проверки на совпадение нельзя.

## Ограничения

- Linux, Python 3.13. Windows, отключение питания, отказ и переполнение диска не проверялись: SIGKILL сохраняет кеш системы.
- Точки обрыва внутри записи задавались через `strace`. Эта проверка и искажения полей в приложенный тест не входят.
- Расчёт комиссий, форма и экран не перепроверялись.
- Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `paper_recovery.py`, SHA-256 `55667dee7d9ab2cf6d571da11a6020ad36623b9c412d9b73a6e82a4e5597fe14` (с переводом строки в конце). Нужны Python 3 и Node, POSIX. Запуск: `python3 -B paper_recovery.py <папка базы>`, около 6 с. Тесты 05–07 проходят, **потому что** потеря или правка не замечена. После исправления тест 07 должен упасть на ожидании кода 200.

```python
"""python3 -B paper_recovery.py CHECKOUT   (synthetic only, own local processes, needs node)"""
import copy, json, os, signal, sqlite3, subprocess, sys, tempfile, time, unittest
import urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT/"tools/brain02"))


def serve(db, mode):
    """Real handler. before: SIGKILL when COMMIT of a paper frame starts. after: committed, no answer."""
    import integration_app as app
    s = app.make(db, ROOT/"screener/radar")
    die = lambda: os.kill(os.getpid(), signal.SIGKILL)
    if mode == "before":
        seen = []
        def trace(sql):
            if sql.startswith("INSERT INTO fixture_paper_frames"): seen.append(1)
            if sql.startswith("COMMIT") and seen: die()
        s.ledger.db.set_trace_callback(trace)
    if mode == "after":
        out = app.Handler.out
        app.Handler.out = lambda h, code, *a: die() if h.command == "POST" and code == 200 else out(h, code, *a)
    print(s.server_port, flush=True)
    s.serve_forever()


if len(sys.argv) > 3:
    serve(sys.argv[2], sys.argv[3])

import test_paper_m1_result as data
from fractions import Fraction
from paper_m1_result import digest, money
from test_mono_gate import B, O
J = "fixture_paper_frames"


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data.Case.setUpClass()                                      # real Paper.step from radar.js via node
        c, cls.steps, prev, ref = data.Case, [], 0, None
        cls.sol = staticmethod(lambda n: c.L(n-5))                  # second coin is ready exactly at the final scan
        states = data.paper([data.snap(0, [("ETHUSDT", c.L)]), data.snap(2, [("ETHUSDT", c.L)]),
                             data.snap(5, [("ETHUSDT", c.L), ("SOLUSDT", cls.sol)])])[0]
        for i, st in enumerate(states):
            cls.steps.append(dict(journal="qa", previous=prev, last=st["last"], recorded_at=st["last"]+3000,
                plan_sha256=ref, rows=copy.deepcopy(st["log"]), closes=[data.bar(c.L, (2, 5)[i-1])] if i else []))
            prev, ref = st["last"], digest(states[0]["log"][0])
        assert [[r["status"] for r in s["rows"]] for s in cls.steps] == [["planned"], ["entered"], ["closed", "planned"]]

    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.db, self.p = str(Path(t.name)/"f.sqlite"), None
        self.addCleanup(self.stop); self.start()
        p = dict(localId="l", binding=B, origin=O, mono=0)          # manual decision that must never move
        sel = self.post(p, "select")[1]["selection"]
        self.assertEqual(self.post(dict(p, selection=sel, requestId="d", through=0, mono=80, client_acks={},
            transport="acknowledged", failedSequences=[], fields=dict(action="pass", reason="x")), "decide")[0], 200)
        self.manual = self.others()

    def start(self, mode="run"):
        self.stop()
        self.p = subprocess.Popen([sys.executable, "-B", __file__, str(ROOT), self.db, mode], stdout=subprocess.PIPE, text=True)
        self.port = int(self.p.stdout.readline())

    def stop(self):
        if self.p: self.p.kill(); self.p.wait(); self.p.stdout.close(); self.p = None

    def req(self, path, body=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/bridge/{path}",
            data=body and json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=15) as x: return x.status, json.load(x)
        except urllib.error.HTTPError as e: return e.code, json.load(e)
        except OSError: return None, None                       # no confirmation
    def post(self, p, kind="paper"): return self.req(kind, p)
    def get(self, j="qa"): return self.req("paper/"+j)
    def sql(self, q, a=()):
        d = sqlite3.connect(self.db)
        try:
            with d: return d.execute(q, a).fetchall()
        finally: d.close()
    def rows(self): return self.sql(f"SELECT * FROM {J} ORDER BY journal,minute")
    def others(self):
        names = [n for n, in self.sql("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1") if n != J]
        return {n: self.sql(f"SELECT * FROM {n}") for n in names}
    def fill(self, n=3):
        for s in self.steps[:n]: code, r = self.post(s); self.assertEqual(code, 200)
        return r
    def next_step(self, final):
        T = self.steps[2]["last"]
        return dict(journal="qa", previous=T, last=T+2*data.M, recorded_at=T+2*data.M+3000, plan_sha256=final["active"],
            rows=[dict(self.steps[2]["rows"][1], status="entered", entry=100.37)], closes=[data.bar(self.sol, 7, "SOLUSDT")])
    def edit(self, i, fn):
        """Canonical rewrite of one stored packet, as a damaged or edited file would hold."""
        s = json.loads(self.rows()[i][2]); fn(s)
        raw = json.dumps(s, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.sql(f"UPDATE {J} SET packet=? WHERE minute=?", (raw, s["last"]))
    def refused(self, packet=None):
        """Reading, repeating and appending all refuse, and nothing is written."""
        self.start(); before = self.rows()
        for p in self.steps + ([packet] if packet else []): self.assertEqual(self.post(p)[0], 409)
        self.assertEqual(self.get()[0], 409); self.assertEqual(self.rows(), before)
    def tearDown(self): self.assertEqual(self.others(), self.manual)

    def test_01_kill_before_and_after_commit_each_step(self):
        for i, s in enumerate(self.steps):
            old = self.rows()
            self.start("before"); self.assertEqual(self.post(s), (None, None)); self.assertEqual(self.p.wait(5), -9)
            self.start(); self.assertEqual(self.rows(), old)
            self.assertEqual(self.get()[1]["state"]["last"], s["previous"])
            self.start("after"); self.assertEqual(self.post(s), (None, None)); self.assertEqual(self.p.wait(5), -9)
            self.start(); saved = self.rows(); self.assertEqual(len(saved), i+1)
            code, seen = self.get(); self.assertEqual(code, 200)
            self.assertEqual(self.post(s), (200, seen)); self.assertEqual(self.rows(), saved)
            self.assertEqual(seen["report"]["counts"]["confirmed"], int(i == 2))
        self.assertEqual([r["status"] for r in seen["state"]["log"]], ["closed", "planned"])
        self.assertEqual(seen["active"], digest(self.steps[2]["rows"][1]))
        for s in self.steps: self.assertEqual(self.post(s), (200, seen))
        self.assertEqual(self.rows(), saved)

    def test_02_parallel_retry_after_restart(self):
        self.fill(2); self.start("after"); self.post(self.steps[2]); self.p.wait(5); self.start()
        with ThreadPoolExecutor(8) as x: got = list(x.map(self.post, [self.steps[2]]*16))
        self.assertTrue(all(g == got[0] and g[0] == 200 for g in got)); self.assertEqual(len(self.rows()), 3)
        self.assertEqual(got[0][1]["report"]["counts"]["confirmed"], 1)

    def test_03_bad_packets_after_restart(self):
        final = self.fill(); self.start(); rows, s, T = self.rows(), self.steps, self.steps[2]["last"]
        nxt = self.next_step(final)
        side = copy.deepcopy(s[0]); side["rows"][0]["score"] += 1
        net = copy.deepcopy(s[2]); net["rows"][0]["net"] += 1
        bad = {"conflict_plan": side, "conflict_clock": dict(s[0], recorded_at=s[0]["recorded_at"]+1), "conflict_final": net,
            "foreign_frame": dict(s[1], journal="other"), "foreign_chain": dict(nxt, journal="other"),
            "old_cursor": dict(nxt, previous=s[1]["last"]), "minute_back": dict(nxt, last=T-data.M),
            "clock_back": dict(nxt, recorded_at=s[2]["recorded_at"]-1), "skipped_final": dict(nxt, previous=T+data.M),
            "old_plan_ref": dict(nxt, plan_sha256=s[1]["plan_sha256"]),
            "changed_plan": dict(nxt, rows=[dict(nxt["rows"][0], side=-1)])}
        for k, p in bad.items():
            with self.subTest(k): self.assertEqual(self.post(p)[0], 409); self.assertEqual(self.rows(), rows)
        self.assertEqual(self.get(), (200, final)); self.assertEqual(self.post(nxt)[0], 200)   # control

    def test_04_detected_damage(self):
        T = [s["last"] for s in self.steps]
        def swap():
            a, b = self.rows()[0][2], self.rows()[1][2]
            self.sql(f"UPDATE {J} SET packet=? WHERE minute=?", (b, T[0])); self.sql(f"UPDATE {J} SET packet=? WHERE minute=?", (a, T[1]))
        cases = {"no_first": lambda: self.sql(f"DELETE FROM {J} WHERE minute=?", (T[0],)),
            "no_middle": lambda: self.sql(f"DELETE FROM {J} WHERE minute=?", (T[1],)),
            "broken_link": lambda: self.edit(1, lambda s: s.update(previous=T[0]-data.M)),
            "plan_edit": lambda: self.edit(0, lambda s: s["rows"][0].update(score=9.5)),
            "final_edit": lambda: self.edit(2, lambda s: s["rows"][0].update(net=9.5)),
            "swap": swap, "minute_key": lambda: self.sql(f"UPDATE {J} SET minute=minute+1 WHERE minute=?", (T[1],)),
            "truncated": lambda: self.sql(f"UPDATE {J} SET packet=substr(packet,1,99) WHERE minute=?", (T[1],)),
            "null_like": lambda: self.sql(f"UPDATE {J} SET packet='null' WHERE minute=?", (T[1],)),
            "foreign_row": lambda: self.edit(1, lambda s: s.update(journal="other"))}
        for k, damage in cases.items():
            with self.subTest(k):
                self.sql(f"DELETE FROM {J}"); self.start(); self.fill(); self.stop(); damage(); self.refused()

    def test_05_boundary_silent_without_external_mark(self):
        """These pass BECAUSE the loss or edit is not seen. Each needs a head kept outside the file."""
        T = [s["last"] for s in self.steps]
        def ok(n, confirmed):
            self.start(); code, r = self.get(); self.assertEqual((code, len(self.rows())), (200, n))
            self.assertEqual(r["report"]["counts"]["confirmed"], confirmed); return r
        self.fill(); self.stop(); self.sql(f"DELETE FROM {J} WHERE minute=?", (T[2],)); ok(2, 0)          # lost tail
        alt = copy.deepcopy(self.steps[2]); alt["rows"][1] = dict(status="skip", T=T[2], now=T[2]+2000, checked=1, eligible=0, historical=False)
        self.assertEqual(self.post(alt)[0], 200); self.assertEqual(self.post(self.steps[2])[0], 409)       # other history wins
        self.stop(); self.edit(2, lambda s: s["rows"][1].update(checked=77))                               # unreferenced choice
        self.assertEqual(ok(3, 1)["state"]["log"][1]["checked"], 77)
        self.stop(); self.edit(0, lambda s: s.update(recorded_at=s["recorded_at"]-700)); ok(3, 1)          # early plan save time
        def forge(s): s["rows"][0].update(score=9.5)
        self.stop(); self.edit(0, forge); sha = digest(json.loads(self.rows()[0][2])["rows"][0])
        def follow(s): forge(s); s.update(plan_sha256=sha)
        self.edit(1, follow); self.edit(2, follow); ok(3, 1)                                              # consistent rewrite
        self.stop(); self.sql(f"DROP TABLE {J}"); ok(0, 0)                                                 # whole journal

    def test_06_boundary_client_clock(self):
        """Plan dated a year ago is stored today: recorded_at is the client's word, no server receipt."""
        self.assertGreater(time.time()*1000 - self.steps[0]["rows"][0]["entryAt"], 86400000)
        self.assertEqual(self.fill()["report"]["counts"]["confirmed"], 1)
        self.assertNotIn("server", json.dumps(self.get()[1]))

    def test_07_one_middle_row_changes_profit(self):
        """DEFECT: one stored row in the MIDDLE is edited, later frame exists, outcome is confirmed with new P&L."""
        final = self.fill(); self.assertEqual(self.post(self.next_step(final))[0], 200)
        net = lambda r: next(x["pnl"]["net"] for x in r["report"]["items"] if x["verdict"] == "confirmed")
        true = net(self.get()[1])
        def forge(s):
            r = s["rows"][0]; r["exit"] = 105.0; s["closes"][0]["close"] = "105"
            r.update({k: float(v) for k, v in money(1, Fraction("100.37"), Fraction(105)).items()})
        self.stop(); self.edit(2, forge); self.start(); code, r = self.get()
        print(f"\n   HTTP {code}, rows {len(self.rows())}, net {true:.6f} -> {net(r):.6f}")
        self.assertEqual((code, len(self.rows())), (200, 4)); self.assertGreater(net(r), true + 1)
        self.assertEqual(self.post(self.steps[2])[0], 409)          # only a client's own copy exposes it


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1], verbosity=2)
```
