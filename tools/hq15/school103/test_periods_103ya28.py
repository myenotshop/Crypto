"""Technical acceptance of an optional H1 input. Artificial prices only."""
import sys
from pathlib import Path
import unittest

if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve()))
    from prices import snapshot, stream
    from terms import classify

    class H1(unittest.TestCase):
        def setUp(self):
            self.data = [[i*60, "100", "101", "99", "100"] for i in range(960)]
            for i in (15, 59, 179):
                self.data[i][2] = "105"
            self.data[60][3] = "95"
            self.data[240][2] = "106"
            self.data[479][3] = "94"

        def test_outer(self):
            self.assertEqual(snapshot(self.data[:480], 60),
                             [60, 28800, [[1, 3], [5], 10, "higher"],
                              [[2], [8], 13, "lower"]])

        def test_inner(self):
            for row in self.data[240:480]:
                row[2:4] = ["102", "97"]
            self.assertEqual(snapshot(self.data[:480], 60)[2:],
                             [[[1, 3], [5, 6, 7, 8], 12, "lower"],
                              [[2], [5, 6, 7, 8], 11, "higher"]])

        def test_no_future(self):
            def split(n):
                return list(stream(self.data[:n], periods=(15, 60)))
            self.assertEqual([len(split(n)) for n in (119, 120, 479, 480, 959, 960)],
                             [0, 1, 3, 5, 8, 10])
            head = split(480)
            self.data[480][2] = "550"
            self.assertEqual([x for x in split(960) if x[1] <= 28800], head)

        def test_unsuitable(self):
            for bad in (self.data[15:495], self.data[:479], self.data[:481],
                        self.data[:42]+self.data[43:481], self.data[:42]+self.data[41:479]):
                with self.assertRaises(ValueError):
                    snapshot(bad, 60)
            with self.assertRaises(ValueError):
                next(stream(self.data[15:], periods=(15, 60)))

        def test_scales(self):
            for p, q in ((15, 60), (60, 15)):
                reply = classify(["pair", "H", 100, p, "H", 105, q])
                self.assertEqual((reply["term"], reply["reason"]), (0, "different_scale"))
            for t in (True, 1.0, 60.0, 1440, "60", -1):
                with self.assertRaises(ValueError):
                    classify(["pair", "L", 100, t, "L", 105, 60])
                with self.assertRaises(ValueError):
                    snapshot(self.data[:8], t)
            for invalid in ((15, 60, 60), (15, False), (), (15, 1440)):
                with self.assertRaises(ValueError):
                    next(stream(self.data, periods=invalid))

        def test_default(self):
            self.assertEqual([x[0] for x in stream(self.data[:360])],
                             [1]*45 + [3]*15 + [5]*9 + [15]*3)

    unittest.main()
