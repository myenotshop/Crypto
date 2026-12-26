"""python3 -B test_costs.py bundle.zip — полный прогон с исходным ZIP."""
import io
import os
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

import costs

ARCHIVE = os.getenv("BT_ARCHIVE")


class Checks(unittest.TestCase):
    def setUp(self):
        self.start = costs.stamp("2025-01-01T09:55:00Z")
        self.r = dict(id="x", symbol="A", side="long", status="вход", traded="1",
                      entry_t="2025-01-01T10:00:00Z", exit_t="2025-01-01T10:00:00Z",
                      reason="стоп", flag="", entry_price="100", exit_price="100",
                      cost="0.14", pct="-0.14")

    def test_flat(self):
        t = costs.decode(self.r, self.start)
        out = costs.summarize([t], full=True)
        self.assertEqual((t.hour, t.minutes), (10, 0))
        self.assertEqual(out["net_pct"], "-0.14000000")
        self.assertEqual(out["breakeven_bp_side"], "0.00000000")
        self.assertEqual(out["same_stamp"], 1)

    def test_short(self):
        self.r.update(side="short", exit_price="99", cost="0.1393", pct="0.8607")
        t = costs.decode(self.r, self.start)
        out = costs.summarize([t, costs.Outcome("A", "нет ретеста")], full=True)
        self.assertEqual(out["net_pct"], "0.86070000")
        self.assertEqual(out["net_per_signal_pct"], "0.43035000")
        self.assertAlmostEqual(float(out["breakeven_bp_side"]), 100/1.99)

    def test_skip_not_trade(self):
        out = costs.summarize([costs.Outcome("A", "нет ретеста")], full=True)
        self.assertNotIn("net_pct", out)
        self.assertEqual(out["net_per_signal_pct"], "0.00000000")
        self.assertNotIn("net_per_signal_pct", costs.summarize([], full=True))

    def test_bad_observations(self):
        for field, value in [("entry_t", "2025-01-01T09:50:00Z"),
                             ("exit_t", "2025-01-01T09:59:00Z"),
                             ("exit_t", "2025-01-01T10:00:00"),
                             ("cost", "0.07"), ("pct", "-0.28"), ("side", ""),
                             ("entry_price", "0"), ("exit_price", "NaN"),
                             ("exit_price", ""), ("reason", "срок"), ("traded", "0")]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                costs.decode({**self.r, field: value}, self.start)

    def test_changed_archive(self):
        f = io.BytesIO()
        with ZipFile(f, "w") as z:
            z.writestr("signals.csv", "fake")
        with self.assertRaisesRegex(ValueError, "Изменён signals"):
            costs.load(f)

    def test_duration_boundaries(self):
        self.assertEqual([costs.band(x) for x in (0, 1, 15, 16, 60, 61, 180, 181, 360)],
                         ["0", "1-15", "1-15", "16-60", "16-60", "61-180",
                          "61-180", "181-360", "181-360"])

    def test_future_cannot_change_hour(self):
        t1 = costs.decode(self.r, self.start)
        t2 = costs.decode(dict(self.r, exit_t="2025-01-01T16:00:00Z", reason="срок"),
                          self.start)
        self.assertEqual(t1.hour, t2.hour)
        self.assertNotEqual(costs.band(t1.minutes), costs.band(t2.minutes))
        out = costs.summarize([t1, t2], fixed=360)
        self.assertEqual((out["known_outcomes"], out["unknown_outcomes"]), (1, 1))
        self.assertNotIn("net_pct", out)
        self.assertEqual(costs.summarize([t1, t2], fixed=60)["known_outcomes"], 0)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ARCHIVE:
            raise unittest.SkipTest("Для сверки укажите BT_ARCHIVE или запустите test_costs.py bundle.zip")
        cls.data = costs.load(ARCHIVE)

    def test_reproducibility(self):
        reference = Path(__file__).with_name("costs.csv").read_bytes()
        self.assertEqual(costs.render(self.data), reference)
        self.assertEqual(costs.render({k: v[::-1] for k, v in self.data.items()}), reference)

    def test_totals(self):
        rows = list(costs.report(self.data))
        self.assertTrue(all(row["rankable"] == "no" for row in rows))
        for variant, n, net, known in zip(costs.VARIANTS, (1318, 1318, 813, 813),
                (-0.13623978, -0.09910890, -0.07520842, -0.11905622), (177, 21, 130, 18)):
            subset = [r for r in rows if (r["entry"], r["exit"]) == variant]
            total, = (r for r in subset if r["scope"] == "all")
            self.assertEqual(total["signals"], 1318)
            self.assertEqual(total["no_retest"] + total["cancelled"], 1318 - n)
            self.assertEqual(total["timeouts"], known)
            self.assertAlmostEqual(float(total["net_pct"]), net)
            for scope in ("all", "symbol", "hour", "symbol_hour", "observed", "observed_joint"):
                group = [r for r in subset if r["scope"] == scope]
                self.assertEqual(sum(r["entries"] for r in group), n)
                self.assertEqual(sum(r["stops"] + r["targets"] + r["timeouts"] for r in group), n)
                self.assertAlmostEqual(sum(r["entries"] * float(r.get("net_pct", 0))
                                           for r in group) / n, net)
            self.assertEqual(sum(r["scope"] == "symbol_hour" for r in subset), 6 * 24)


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        ARCHIVE = sys.argv.pop(1)
    unittest.main()
