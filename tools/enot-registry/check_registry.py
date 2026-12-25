"""python3 check_registry.py — синтетика во временных папках, без сети и рабочей базы."""
import copy, json, random, shutil, sqlite3, subprocess, tempfile, unittest
from pathlib import Path
import registry as R
from alive import alive

HERE = Path(__file__).resolve().parent
FLOW = HERE.parent / "enot-flow"
MIN = 60_000
T0, T1, T2, T3, END = (1_800_000_000_000 + i * 30 * MIN for i in range(5))
SIX = set(R.LEGACY)
SEVEN = SIX | {("spot", "ZECUSDT"), ("um", "ZECUSDT")}
PAUSE = SEVEN - {("um", "LINKUSDT")}


def history():
    r1 = R.initial()
    r2 = R.change(r1, T1, SEVEN, "добавлена ZEC")
    r3 = R.change(r2, T2, PAUSE, "LINK um отключён")
    return r1, r2, r3, R.change(r3, T3, SEVEN, "LINK um вернулся")


def node(code, *args):
    r = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", code, *map(str, args)],
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return r.stdout


def database(path, reg, lo, hi):
    """Схему и ряды 0–11 до T1 пишет настоящий store.mjs, остальное — SQL: он не принимает коды от 12."""
    node(f"""import {{openStore,name}} from {json.dumps((FLOW/'store.mjs').as_uri())};
      const [f,lo,hi]=process.argv.slice(1).map((x,i)=>i?+x:x), s=openStore(f);
      for(let t=lo;t<hi;t+=60000) s.batch([...Array(12).keys()].map(k=>({{k,via:'ws',received:t+50,
        x:{{a:t/60000,T:t,p:'2',q:'1',m:false}}}})));
      for(let t=lo;t<hi;t+=30000) for(let k=6;k<12;k++){{const y=name(k).split('/')[1];
        s.interest(y,t,{{symbol:y,time:t,openInterest:'5'}});}}
      s.db.close();""", path, lo, min(hi, T1))
    con = sqlite3.connect(path)
    for v, a, b in R.periods(reg, max(lo, T1), hi):
        for t in range(a, b, MIN):
            con.executemany("INSERT INTO trades VALUES(?,?,?,?,'2','1',0,'ws')",
                            [(k, t//MIN, t, t+50) for k in v["trades"]])
        for t in range(a, b, MIN//2):
            con.executemany("INSERT INTO oi VALUES(?,?,?,'5',NULL)", [(k, t, t) for k in v["oi"]])
    if hi > T3:  # такой разрыв номеров запишет store.mjs при возврате ряда
        con.execute("INSERT INTO gaps VALUES(11,?,?)", (T2//MIN, T3//MIN-1))
    con.commit()
    return con


class Codes(unittest.TestCase):
    def test_file_is_initial(self):
        self.assertEqual(R.load(HERE/"registry.json"), R.initial())

    def test_order_does_not_matter(self):
        want = list(SEVEN)
        for _ in range(20):
            random.shuffle(want)
            self.assertEqual(R.change(R.initial(), T1, want, "добавлена ZEC"), history()[1])
        with self.assertRaisesRegex(R.Bad, "не изменился"):
            R.change(R.initial(), T1, reversed(R.LEGACY), "перестановка")

    def test_add_off_return(self):
        r1, r2, r3, r4 = history()
        self.assertEqual([(s["k"], s["market"], s["symbol"]) for s in r2["series"][12:]],
                         [(12, "spot", "ZECUSDT"), (13, "um", "ZECUSDT")])
        self.assertEqual(r2["versions"][1]["oi"], [6, 7, 8, 9, 10, 11, 13])
        self.assertNotIn(11, r3["versions"][-1]["trades"])
        self.assertEqual(r4["series"], r2["series"])
        self.assertEqual(r4["versions"][-1]["trades"], list(range(14)))
        for r in (r2, r3, r4):
            self.assertEqual(r["series"][:12], r1["series"])
            R.extends(r1, r)

    def test_futures_only_and_new_life(self):
        r = R.change(R.initial(), T1, SIX | {("um", "NEWUSDT")}, "без спота")
        self.assertEqual(r["versions"][-1]["trades"], list(range(13)))
        r = R.change(r, T2, SIX, "сняли")
        r = R.change(r, T3, SIX | {("um", "NEWUSDT")}, "другой контракт", {("um", "NEWUSDT")})
        self.assertEqual((r["series"][13]["gen"], r["versions"][-1]["oi"][-1]), (2, 13))

    def test_replaced_code_refused(self):
        def spoil(f, fix=False):
            bad = copy.deepcopy(history()[1])
            f(bad)
            if fix:  # подмена вместе с пересчётом всех хешей
                prev = ""
                for v in bad["versions"]:
                    v["prev"] = prev
                    prev = v["sha"] = R._sha(bad, v)
            return bad
        def rename(k):
            return lambda r: r["series"][k].update(symbol="TONUSDT")
        with self.assertRaisesRegex(R.Bad, "0–11"):
            R.validate(spoil(rename(11), True))
        with self.assertRaisesRegex(R.Bad, "содержимое версии"):
            R.validate(spoil(rename(13)))
        forged = spoil(rename(13), True)
        R.validate(forged)  # сам по себе непротиворечив, выдаёт только сравнение с прежним
        with self.assertRaisesRegex(R.Bad, "переопределён"):
            R.extends(history()[1], forged)
        with self.assertRaisesRegex(R.Bad, "переопределён"):
            R.extends(history()[1], history()[0])
        moved = spoil(lambda r: r["versions"][1].update({"from": T2}), True)
        with self.assertRaisesRegex(R.Bad, "переписана"):
            R.extends(history()[1], moved)

    def test_node_reads_the_same(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"r.json"
            p.write_text(json.dumps(history()[3]), "utf8")
            out = json.loads(node(f"""import * as S from {json.dumps((FLOW/'store.mjs').as_uri())};
              import {{openRegistry}} from {json.dumps((HERE/'registry.mjs').as_uri())};
              const r=openRegistry(process.argv[1]), t=+process.argv[2];
              const same=[...Array(12).keys()].every(k=>{{const [m,s]=S.name(k).split('/');
                return r.name(k)===S.name(k)&&r.code(m,s,0)===S.code(m,s)}});
              let off=false; try{{r.code('um','LINKUSDT',t)}}catch{{off=true}}
              console.log(JSON.stringify([same,off,r.code('um','ZECUSDT',t),r.active('oi',t),S.name(12)]));""", p, T2))
            self.assertEqual(out, [True, True, 13, [6, 7, 8, 9, 10, 13], "undefined/BTCUSDT"])


class Archive(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir, self.reg = Path(d.name), history()[3]
        self.con = database(self.dir/"flow.sqlite", self.reg, T0, END)
        self.addCleanup(self.con.close)

    def problems(self, lo=T0, hi=END, reg=None):
        return R.check(self.con, reg or self.reg, lo, hi)["problems"]

    def test_clean_across_all_changes(self):
        r = R.check(self.con, self.reg, T0, END)
        self.assertEqual((r["problems"], r["holes"]), ([], []))
        self.assertEqual((len(r["trades"]), len(r["oi"])), (14, 7))

    def test_gap_straddling_composition_change(self):
        self.con.execute("DELETE FROM oi WHERE k=6 AND received>? AND received<?", (T1-MIN, T1+MIN))
        r = R.check(self.con, self.reg, T0, END)
        self.assertEqual(r["holes"], [["oi", 6, T1-MIN, T1+MIN]])

    def test_planned_pause_is_not_an_oi_hole(self):
        r = R.check(self.con, self.reg, T2-MIN, T3+MIN)
        self.assertEqual(r["holes"], [])

    def test_same_count_other_code(self):
        self.con.execute("UPDATE trades SET k=12 WHERE k=11 AND t<?", (T1,))
        n, = self.con.execute("SELECT count(DISTINCT k) FROM trades WHERE t<?", (T1,)).fetchone()
        self.assertEqual(n, 12)  # условие действующего backup.py выполнено
        self.assertEqual(sorted(self.problems(hi=T1)), [["trades", 11, 1, "ряд отсутствует"], ["trades", 12, 1, "лишний ряд"]])

    def test_oi_has_its_own_composition(self):
        self.con.execute("UPDATE oi SET value=NULL,error='timeout' WHERE k=13 AND received<?", (T2,))
        self.assertEqual(self.problems(), [["oi", 13, 2, "ряд отсутствует"]])
        self.con.execute("INSERT INTO oi VALUES(11,?,?,'5',NULL)", (T2+5, T2+5))
        self.assertIn(["oi", 11, 3, "лишний ряд"], self.problems())

    def test_oi_hole_and_early_end(self):
        self.con.execute("DELETE FROM oi WHERE k=6 AND received BETWEEN ? AND ?", (T0+5*MIN, T0+9*MIN))
        self.con.execute("DELETE FROM oi WHERE k=7 AND received BETWEEN ? AND ?", (T1-9*MIN, T1-1))
        r = R.check(self.con, self.reg, T0, T1)
        self.assertEqual(r["problems"], [["oi", 7, 1, "оборвался раньше"]])
        self.assertEqual([h[:2] for h in r["holes"]], [["oi", 6]])

    def test_gaps_per_code(self):
        i = T0//MIN + 9
        self.con.execute("DELETE FROM trades WHERE k=2 AND id=?", (i,))
        self.con.execute("INSERT INTO gaps VALUES(3,?,?)", (i, i))
        # Сумма по всей базе сходится, как в watch.py, но два ряда неверны.
        self.assertEqual([p[1] for p in self.problems()], [2, 3])
        self.con.execute("UPDATE gaps SET k=2 WHERE k=3")
        r = R.check(self.con, self.reg, T0, END)
        self.assertEqual((r["problems"], r["holes"]), ([], [["trades", 2, i, i]]))

    def test_loss_before_pause_is_not_hidden(self):
        lost = T2//MIN - 10
        self.con.execute("DELETE FROM trades WHERE k=11 AND id>=? AND id<?", (lost, T2//MIN))
        self.con.execute("UPDATE gaps SET lo=? WHERE k=11", (lost,))
        r = R.check(self.con, self.reg, T0, END)
        self.assertEqual(r["problems"], [["trades", 11, 2, "оборвался раньше"]])
        self.assertEqual(len(r["holes"]), 1)

    def test_manifest(self):
        man = json.loads(json.dumps(R.manifest(self.con, history()[1], T0, T2)))
        self.assertEqual(R.verify(self.con, man, self.reg)["problems"], [])
        late = R.change(history()[1], T2-MIN, PAUSE, "задним числом")
        with self.assertRaisesRegex(R.Bad, "задним числом"):
            R.verify(self.con, man, late)
        self.con.execute("DELETE FROM trades WHERE k=0 AND id=?", (T0//MIN,))
        with self.assertRaisesRegex(R.Bad, "изменилось"):
            R.verify(self.con, man, self.reg)

    def test_rollback_keeps_new_rows(self):
        before = self.con.execute("SELECT * FROM trades ORDER BY k,id").fetchall()
        back = R.change(self.reg, END, SIX, "откат к шести парам")
        self.assertEqual(back["versions"][-1]["trades"], list(range(12)))
        self.assertEqual((back["series"][13]["symbol"], self.problems(reg=back)), ("ZECUSDT", []))
        self.assertEqual(before, self.con.execute("SELECT * FROM trades ORDER BY k,id").fetchall())

    def test_old_scripts_after_rollback(self):
        """Действующий backup.py запускается как есть, но в копии временной папки."""
        def run():
            return subprocess.run(["python3", "-I", str(FLOW/"backup.py")], cwd=self.dir, capture_output=True, text=True)
        if shutil.disk_usage(self.dir).free < 7 * 1024**3:
            self.skipTest("backup.py требует 6 ГиБ свободного места")
        self.assertIn("Missing series", run().stderr)
        self.con.execute("DELETE FROM trades WHERE k>=12")
        self.con.commit()
        self.assertIn("Verified", run().stdout)


class Alive(unittest.TestCase):
    def test_cases(self):
        flat = [100.0] * 1440
        bounce = [100.0, 100.5] * 720                 # прыжки между покупкой и продажей
        spike = flat[:700] + [130.0] * 60 + flat[760:]  # один рывок за сутки
        prints = [160.0 if i % 60 == 7 else 100.0 for i in range(1440)]  # одиночные прострелы
        wave = [100 + (i % 60) / 40 for i in range(1440)]
        for x in (flat, spike, prints):
            self.assertFalse(alive(x, .12)["ok"])
        # Прыжки отсеивает только спред внутри издержек: 0,1% комиссий + 0,5% спреда.
        self.assertTrue(alive(bounce, .1)["ok"])
        self.assertFalse(alive(bounce, .6)["ok"])
        self.assertEqual(alive(wave, .12), {"hours": 24, "ok": True})
        self.assertIsNone(alive(wave[1:], .12))
        self.assertIsNone(alive([None] + wave[1:], .12))


if __name__ == "__main__":
    unittest.main()
