"""Open tables only. Never run the lesson or infer a hidden student answer."""
from pathlib import Path
import sys, unittest, runpy, json, contextlib, io
check = runpy.run_path(str(Path(__file__).with_name("check.py")))
hq, lesson = [Path(x) for x in sys.argv[1:]]
sys.argv[:] = sys.argv[:1]

class Logged(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (hq / "tools/hq19/recheck/variants.log").read_text(encoding="utf8")
        p = lesson / "tools/hq19/l1_4/source"
        cls.targets = check["addresses"](json.loads((p/"points.json").read_text(encoding="utf8")),
                                         (p/"variants.js").read_text(encoding="utf8"))

    def test_original(self):
        with contextlib.redirect_stdout(io.StringIO()):
            check["main"](hq, lesson)

    def test_damaged_records(self):
        edits = [
            ("50 из 71", "51 из 71"), ("6 из 9", "5 из 9"),
            ("05-04 10:30", "05-04 14:37"), ("05-04 10:30", "05-04 10:30,05-04 10:30"),
            ("BOS линия 04-03 16:00 событие 05-12 08:00", "BOS линия 04-03 16:00 событие"),
        ]
        for old,new in edits:
            changed = self.raw.replace(old, new, 1)
            self.assertNotEqual(changed, self.raw)
            with self.subTest(old=old, replacement=new), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(ValueError):
                    check["parse"](changed, self.targets)

    def test_summary_cannot_identify_unique_matches(self):
        # Neighbours at distance one in an abstract three-bar segment.
        want = (0, 2)
        def summary(got):
            return ([w for w in want if all(abs(w-g)>1 for g in got)],
                    [g for g in got if all(abs(w-g)>1 for w in want)])
        self.assertEqual(summary([1]), ([], []))
        self.assertEqual(summary([1]), summary([0, 2]))
        self.assertEqual(summary([]), ([0,2], []))

if __name__ == "__main__":
    unittest.main()
