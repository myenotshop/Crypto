"""Artificial controls. No student imports or market data."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from verify67_103ya27 import check_record, load_bars


class Prefix(unittest.TestCase):
    def setUp(self):
        self.rows = [(1, 2, 1, 2)] * 5
        self.one = dict(at=300, observed={"1": 1, "3": 1, "5": 1,
                        "15": [None, 1, 5, False], "60": [None, 1, 5, False]},
                        trend=None, correction=None, reason="price_change_only")

    def test_controls(self):
        check_record(self.one, 0, self.rows)
        for key, value in (("at", 301), ("trend", 1), ("correction", False),
                           ("side", 1), ("reason", None)):
            with self.assertRaises(ValueError):
                check_record(dict(self.one, **{key: value}), 0, self.rows)
        for key, value in (("3", -1), ("5", True), ("15", [0, 1, 5, False]),
                           ("60", [None, 1, 5, 0]), ("60", [None, 1, 10, False])):
            bad = deepcopy(self.one)
            bad["observed"][key] = value
            with self.assertRaises(ValueError):
                check_record(bad, 0, self.rows)

    def test_m3_last_complete(self):
        rows = self.rows[:3] + [(2, 2, 1, 1)] * 2
        self.one.update(observed={"1": -1, "3": 1, "5": 0,
                        "15": [None, 0, 5, False], "60": [None, 0, 5, False]})
        check_record(self.one, 0, rows)

    def test_hour_boundary(self):
        self.one.update(at=3600, observed={"1": 1, "3": 1, "5": 1,
                        "15": [1, 1, 15, True], "60": [1, 1, 60, True]})
        check_record(self.one, 0, self.rows*12)
        self.one.update(at=3900, observed={"1": -1, "3": -1, "5": -1,
                        "15": [1, -1, 5, False], "60": [1, -1, 5, False]})
        check_record(self.one, 0, self.rows*12 + [(2, 2, 1, 1)]*5)

    def test_bad_bars(self):
        rows = [[t, "1", "2", "1", "2", 0, t+3599999, 0, 0, 0, 0, 0]
                for t in range(0, 21600000, 3600000)]
        with TemporaryDirectory() as d:
            path = Path(d) / "dummy"
            path.write_text(json.dumps(rows))
            self.assertEqual(len(load_bars(path, 0, 60)), 6)
            for field, value in ((0, 0), (6, 7200000), (2, "1"), (3, "0")):
                invalid = deepcopy(rows)
                invalid[1][field] = value
                path.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    load_bars(path, 0, 60)


if __name__ == "__main__":
    unittest.main()
