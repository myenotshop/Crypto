import json
import os
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import memory as m


def obs(k, mins, side="long", volume=1.0):
    return m.Observation(k, m.START + timedelta(minutes=mins), "X", side, volume)


class TestProtocol(TestCase):
    def test_lookahead(self):
        # Only one label is knowable. The rest must not even be requested.
        rows = [obs("old",-421), obs("boundary",-420), obs("a",0), obs("b",0)]
        y = m.predict(rows, {"old":1})
        self.assertEqual([r["train"] for r in y], [1,1])
        self.assertEqual([r["memory"] for r in y], [1,1])

    def test_volume(self):
        self.assertEqual(obs("x",0,volume=None).cell[1], "missing")
        self.assertEqual(obs("x",0,volume=0.999).cell[1], "<1")
        self.assertEqual(obs("x",0,volume=1).cell[1], ">=1")

    def test_no_training_data(self):
        with self.assertRaises(ValueError):
            m.predict([obs("a",0)], {})

    def test_shrinkage(self):
        events = [obs("a",-600),obs("b",-601,side="short"),obs("c",0)]
        r, = m.predict(events, {"a":2, "b":0})
        self.assertEqual(r["base"],1)
        self.assertAlmostEqual(r["memory"],22/21)
        self.assertEqual(r["memory"],r["frozen"])

    def test_ties(self):
        rows = [dict(id=k,t=t,base=0,memory=p,frozen=p)
                for k,t,p in [("a",1,1),("b",1,2),("c",1,2),("d",2,1)]]
        stats = m.score(rows, dict(a=-3,b=2,c=4,d=10))
        self.assertEqual(stats["simultaneous"]["base"],1)
        self.assertEqual(stats["simultaneous"]["memory"],3)

    def test_duplicate_and_empty(self):
        with self.assertRaises(ValueError):
            m.predict([obs("x",-600),obs("x",0)], {"x":0})
        with self.assertRaises(ValueError):
            m.score([], {})

    def test_reopen(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"output"
            m.persist(path,b"first")
            m.persist(path,b"first")
            with self.assertRaises(ValueError):
                m.persist(path,b"change")
            self.assertEqual(path.read_bytes(),b"first")


class TestData(TestCase):
    @classmethod
    def setUpClass(cls):
        if "BT_ARCHIVE" not in os.environ:
            from unittest import SkipTest
            raise SkipTest("Set BT_ARCHIVE to audit.zip")
        cls.archive = Path(os.environ["BT_ARCHIVE"])
        cls.events, cls.labels = m.source(cls.archive)
        cls.rows = m.predict(cls.events,cls.labels)

    def test_restart_and_report(self):
        with TemporaryDirectory() as d:
            stats = m.run(self.archive,Path(d))
            self.assertEqual(stats, m.run(self.archive,Path(d)))
            self.assertEqual(stats,json.loads(Path(__file__).with_name("metrics.json").read_bytes()))
            self.assertEqual(stats["all"]["n"],761)
            self.assertTrue(all("pct" not in row and "exit" not in row for row in self.rows))

    def test_shuffle(self):
        self.assertEqual(self.rows,m.predict(self.events[::-1],self.labels))

    def test_poison_all_future_labels(self):
        for delta in (0, 21, 44, 59):
            day = m.START + timedelta(days=delta)
            cutoff = day - m.LAG
            poisoned = {e.key: self.labels[e.key] if e.at < cutoff else 1000.0 for e in self.events}
            r = m.predict(self.events,poisoned)
            until = (day + timedelta(days=1)).isoformat()
            self.assertEqual([x for x in self.rows if x["t"]<until], [x for x in r if x["t"]<until])
            if delta < 59:
                self.assertNotEqual(r, self.rows)

    def test_reveal_after_decision(self):
        first = self.rows[0]
        self.assertEqual(first["frozen"],first["memory"])
        r = m.score(self.rows, self.labels)
        self.assertNotEqual(r["frozen"]["mse"],r["memory"]["mse"])
